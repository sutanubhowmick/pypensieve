"""What is in the library: photos by date, by tag and by number."""

from dataclasses import dataclass
from pathlib import Path

from pypensieve.index import thumbnail_path


@dataclass(frozen=True)
class Found:
    id: int
    path: Path
    taken: str
    thumbnail: Path


def find_photos(db, home, ids):
    """The photos with these numbers, in the same order. Deleted photos are left out."""
    found = []
    for photo_id in ids:
        row = db.execute(
            "SELECT libraries.path AS folder, photos.path, taken FROM photos "
            "JOIN libraries ON libraries.id = library_id WHERE photos.id = ?",
            (photo_id,),
        ).fetchone()
        if row:
            thumbnail = thumbnail_path(home / "thumbnails", photo_id)
            found.append(Found(photo_id, Path(row["folder"], row["path"]), row["taken"], thumbnail))
    return found


def count_photos(db):
    """How many photos are ready, how many still wait and how many could not be read."""
    counts = dict(db.execute("SELECT status, count(*) FROM photos GROUP BY status").fetchall())
    return tuple(counts.get(status, 0) for status in ("done", "waiting", "failed"))


def problems(db, most):
    """The first photos that could not be read, and why."""
    rows = db.execute(
        "SELECT path, error FROM photos WHERE status = 'failed' ORDER BY path LIMIT ?", (most,)
    )
    return [tuple(row) for row in rows]


def count_by_month(db):
    """For example {2019: {7: 12, 8: 3}}, newest year first."""
    rows = db.execute(
        "SELECT substr(taken, 1, 7) AS month, count(*) FROM photos "
        "WHERE status = 'done' AND taken IS NOT NULL GROUP BY month ORDER BY month"
    ).fetchall()
    years = {}
    for month, count in rows:
        years.setdefault(int(month[:4]), {})[int(month[5:])] = count
    return dict(sorted(years.items(), reverse=True))


def count_by_tag(db):
    """For example {"sky": 332, "water": 229}, most common first."""
    rows = db.execute(
        "SELECT name, count(*) FROM photo_tags JOIN tags ON tags.id = tag_id "
        "GROUP BY tag_id ORDER BY 2 DESC, name"
    )
    return dict(rows.fetchall())


def taken_in(db, year, month=None):
    """The numbers of the photos from a year or a month, newest first."""
    start = f"{year:04}" if month is None else f"{year:04}-{month:02}"
    rows = db.execute(
        "SELECT id FROM photos WHERE status = 'done' AND taken >= ? AND taken < ? "
        "ORDER BY taken DESC, id DESC",
        (start, start + "~"),  # ~ sorts after every digit and dash
    )
    return [row["id"] for row in rows]


def tagged(db, name):
    """The numbers of the photos with a tag, newest first."""
    rows = db.execute(
        "SELECT photos.id FROM photo_tags JOIN photos ON photos.id = photo_id "
        "WHERE tag_id = (SELECT id FROM tags WHERE name = ?) AND status = 'done' "
        "ORDER BY taken DESC, photos.id DESC",
        (name,),
    )
    return [row["id"] for row in rows]
