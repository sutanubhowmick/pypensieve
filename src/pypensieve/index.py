"""Keep the database in step with the photo folder."""

import os
import sqlite3
import time
from collections import deque
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from pypensieve.errors import PensieveError
from pypensieve.scan import date_taken, find_photos

LOCK = "indexing.lock"
BATCH = 500  # photos saved together in step 1
THUMBNAIL = 400  # longest side, in pixels
Image.MAX_IMAGE_PIXELS = 300_000_000  # some phones make photos of 200 megapixels


@dataclass
class ListResult:
    new: int = 0
    changed: int = 0
    unchanged: int = 0
    removed: int = 0
    failed: int = 0
    closed: list = field(default_factory=list)  # folders that were skipped


@contextmanager
def only_one(home):
    """Make sure that only one program is indexing. The lock disappears with the program."""
    # It waits a second, because `is_locked` touches the lock for a moment.
    with closing(sqlite3.connect(home / LOCK, timeout=1, isolation_level=None)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            raise PensieveError("Pensieve is already indexing in another window.") from error
        yield


def is_locked(home):
    """True while a program is indexing."""
    if not (home / LOCK).exists():
        return False
    with closing(sqlite3.connect(home / LOCK, timeout=0)) as lock:
        try:
            lock.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except sqlite3.OperationalError:
            return True
        return False


def open_library(db, folder, home):
    """The photo folder and its id. Without `folder`, the one used before."""
    saved = db.execute("SELECT id, path FROM libraries").fetchone()
    if folder is None:
        if saved is None:
            raise PensieveError("Which photo folder? Use: pensieve index <folder>")
        folder = saved["path"]
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise PensieveError(
            f"Photo folder not found: {folder}\nIf it is on an external drive, plug it in."
        )
    if folder.is_relative_to(home):
        raise PensieveError(f"This is Pensieve's own folder, not a photo folder: {folder}")
    if saved is None:
        with db:
            added = db.execute("INSERT INTO libraries (path) VALUES (?)", (str(folder),))
        return added.lastrowid, folder
    if Path(saved["path"]) != folder:
        raise PensieveError(
            f"Pensieve already uses the photo folder {saved['path']}\n"
            "This version works with one photo folder."
        )
    return saved["id"], folder


def list_photos(db, library_id, folder, thumbnails, progress=lambda count: None):
    """Step 1 of indexing: record every photo and its date. Fast, needs no models.

    New and changed photos get the status 'waiting'. Photos that are gone are removed from
    the database. `progress` is called with the number of photos seen so far.
    """
    known = {
        row["path"]: row
        for row in db.execute(
            "SELECT id, path, size, modified, status FROM photos WHERE library_id = ?",
            (library_id,),
        )
    }
    result = ListResult()
    seen = set()
    batch = []
    for path in find_photos(folder, result.closed):
        name = path.relative_to(folder).as_posix()
        seen.add(name)
        progress(len(seen))
        try:
            name.encode()  # fails for the rare file name that is not valid text
            file = path.stat()
        except (OSError, UnicodeEncodeError):
            result.failed += 1
            continue
        old = known.get(name)
        same = old is not None and (old["size"], old["modified"]) == (
            file.st_size,
            file.st_mtime_ns,
        )
        if same and old["status"] != "failed":
            result.unchanged += 1
            continue

        row = {
            "library_id": library_id,
            "path": name,
            "size": file.st_size,
            "modified": file.st_mtime_ns,
            "old_id": old["id"] if old else None,
        }
        try:
            taken, inside = date_taken(path)
            row |= {"taken": taken.isoformat(" "), "taken_from": "photo" if inside else "file"}
            row |= {"status": "waiting", "error": None}
        except Exception as error:  # one damaged file must never stop the indexing
            row |= {"taken": None, "taken_from": None, "status": "failed", "error": str(error)}
            result.failed += 1
        if old is None:
            result.new += 1
        elif not same:
            result.changed += 1
        batch.append(row)
        if len(batch) == BATCH:
            save(db, batch)
            batch.clear()
    save(db, batch)

    if known and not seen:  # more likely an unplugged drive than an emptied library
        raise PensieveError(
            f"No photos found in {folder}, but there were {len(known):,} before.\n"
            "Nothing was removed from the database. Is the drive or the cloud folder available?"
        )
    skipped = tuple(f"{path.relative_to(folder).as_posix()}/" for path in result.closed)
    gone = [
        (row["id"],)
        for name, row in known.items()
        if name not in seen and not name.startswith(skipped)
    ]
    with db:
        db.executemany("DELETE FROM photos WHERE id = ?", gone)
    for (photo_id,) in gone:
        thumbnail_path(thumbnails, photo_id).unlink(missing_ok=True)
    result.removed = len(gone)
    return result


def save(db, batch):
    """Save all of the batch or, if anything goes wrong, none of it."""
    with db:
        for table in ("features", "photo_tags"):  # a changed photo needs new ones
            db.executemany(f"DELETE FROM {table} WHERE photo_id = :old_id", batch)
        db.executemany(
            """
            INSERT INTO photos
                (library_id, path, size, modified, taken, taken_from, status, error)
            VALUES
                (:library_id, :path, :size, :modified, :taken, :taken_from, :status, :error)
            ON CONFLICT (library_id, path) DO UPDATE SET
                size = excluded.size, modified = excluded.modified,
                taken = excluded.taken, taken_from = excluded.taken_from,
                width = NULL, height = NULL,
                status = excluded.status, error = excluded.error
            """,
            batch,
        )


def process_photos(
    db, library_id, folder, thumbnails, models, progress=lambda done, total, left: None
):
    """Step 2 of indexing: thumbnail, tags and search data for every waiting photo. Slow.

    Each photo is saved as soon as it is finished, so stopping loses at most one. The newest
    photos come first. `progress` is called with the photos done, the total, and the
    estimated seconds left.
    """
    remember_models(db, models)
    waiting = db.execute(
        "SELECT id, path FROM photos WHERE library_id = ? AND status = 'waiting' "
        "ORDER BY taken DESC, id",
        (library_id,),
    ).fetchall()
    recent = deque(maxlen=50)  # seconds per photo, to follow changes in speed
    for number, row in enumerate(waiting, 1):
        start = time.perf_counter()
        path = folder / row["path"]
        try:
            photo = open_photo(path)
        except Exception as error:  # one damaged file must never stop the indexing
            if not folder.is_dir():
                raise PensieveError(
                    f"The photo folder is gone: {folder}\n"
                    "If it is on an external drive, plug it in and try again."
                ) from error
            if os.path.exists(path):  # a file deleted meanwhile is simply left for the next run
                with db:
                    db.execute(
                        "UPDATE photos SET status = 'failed', error = ? WHERE id = ?",
                        (str(error), row["id"]),
                    )
        else:
            save_thumbnail(photo, thumbnail_path(thumbnails, row["id"]))
            scores, vector = models.look(photo)
            save_features(db, row["id"], photo.size, scores, vector, models.limits)
        recent.append(time.perf_counter() - start)
        left = (len(waiting) - number) * sum(recent) / len(recent)
        progress(number, len(waiting), left)


def remember_models(db, models):
    """Fill the tag table once, and never mix the scores of different models."""
    with db:
        db.execute("INSERT OR IGNORE INTO meta VALUES ('models', ?)", (models.NAME,))
        db.executemany("INSERT OR IGNORE INTO tags VALUES (?, ?)", enumerate(models.tags))
    used = db.execute("SELECT value FROM meta WHERE key = 'models'").fetchone()[0]
    if used != models.NAME:
        raise PensieveError(
            f"The database was made with other models ({used}).\n"
            "Use the version of Pensieve that made it, or delete the database and index again."
        )


def open_photo(path):
    """The photo in RGB and the right way up."""
    with Image.open(path) as file:
        photo = ImageOps.exif_transpose(file).convert("RGB")
        if file.mode != "RGB":  # a colour profile only fits the original kind of colours
            photo.info.pop("icc_profile", None)
    return photo


def thumbnail_path(thumbnails, photo_id):
    """At most 1,000 thumbnails per folder, because huge folders are slow to open."""
    return thumbnails / str(photo_id // 1000) / f"{photo_id}.jpg"


def save_thumbnail(photo, path):
    small = photo.copy()
    small.thumbnail((THUMBNAIL, THUMBNAIL))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        small.save(path, "JPEG", quality=80, icc_profile=photo.info.get("icc_profile"))
    except OSError as error:
        raise PensieveError(f"Cannot write the thumbnail {path}: {error}") from error


def save_features(db, photo_id, size, scores, vector, limits):
    """Save everything about one photo, or nothing."""
    blobs = [numbers.astype("<f2").tobytes() for numbers in (scores, vector)]  # float16
    tags = [(int(tag), photo_id) for tag in np.flatnonzero(scores > limits)]
    with db:
        db.execute("INSERT OR REPLACE INTO features VALUES (?, ?, ?)", (photo_id, *blobs))
        db.execute("DELETE FROM photo_tags WHERE photo_id = ?", (photo_id,))
        db.executemany("INSERT INTO photo_tags VALUES (?, ?)", tags)
        db.execute(
            "UPDATE photos SET width = ?, height = ?, status = 'done', error = NULL WHERE id = ?",
            (*size, photo_id),
        )
