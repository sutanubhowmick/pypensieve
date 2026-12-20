"""A copy of the search data, arranged for speed. It can be deleted at any time.

The database keeps the scores photo by photo, but a caption needs all photos for a few tags.
So the copy is arranged tag by tag. It is split into segments of photo numbers: when photos
are added or changed, only their segments are written again.
"""

import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

SEGMENT = 4096  # photo numbers per segment
TAGS_AT_ONCE = 64  # keeps the memory use low


class Segment:
    def __init__(self, folder):
        self.name = folder.name
        self.ids = np.load(folder / "ids.npy")
        self.vectors = np.load(folder / "vectors.npy")  # CLIP, one row per photo
        self.sums = np.load(folder / "sums.npy")  # per tag
        self.squares = np.load(folder / "squares.npy")  # per photo
        self.scores = np.load(folder / "scores.npy", mmap_mode="r")  # RAM++, one row per tag


class SearchCache:
    def __init__(self, folder):
        self.folder = folder
        self.segments = {}

    def refresh(self, db):
        """Bring the copy up to date with the database."""
        db.execute("BEGIN")  # one unchanging view, even while photos are being indexed
        try:
            wanted = {
                number: f"{number}-{count}-{changes}"
                for number, count, changes in db.execute(
                    # The file times are part of the name, so a changed photo is noticed too.
                    "SELECT id / ?, count(*), sum(modified % 1000000007) FROM photos "
                    "WHERE status = 'done' GROUP BY 1",
                    (SEGMENT,),
                )
            }
            self.folder.mkdir(exist_ok=True)
            fresh = {}
            for number, name in wanted.items():
                segment = self.segments.get(number)
                if segment is None or segment.name != name:
                    if not (self.folder / name).exists():
                        self.write(db, number, name)
                    segment = Segment(self.folder / name)
                fresh[number] = segment
        finally:
            db.rollback()
        self.segments = fresh
        self.clean_up(set(wanted.values()))

    def write(self, db, number, name):
        rows = db.execute(
            "SELECT photo_id, scores, vector FROM features JOIN photos ON photos.id = photo_id "
            "WHERE status = 'done' AND photo_id >= ? AND photo_id < ? ORDER BY photo_id",
            (number * SEGMENT, (number + 1) * SEGMENT),
        ).fetchall()
        scores = np.array([np.frombuffer(row["scores"], "<f2") for row in rows])
        exact = scores.astype(np.float64)
        unfinished = Path(tempfile.mkdtemp(prefix="unfinished-", dir=self.folder))
        np.save(unfinished / "ids.npy", np.array([row["photo_id"] for row in rows]))
        np.save(
            unfinished / "vectors.npy",
            np.array([np.frombuffer(row["vector"], "<f2") for row in rows]),
        )
        np.save(unfinished / "sums.npy", exact.sum(axis=0))
        np.save(unfinished / "squares.npy", (exact**2).sum(axis=1))
        np.save(unfinished / "scores.npy", np.ascontiguousarray(scores.T))
        try:
            os.rename(unfinished, self.folder / name)  # complete, or not there at all
        except OSError:
            shutil.rmtree(unfinished, ignore_errors=True)
            if not (self.folder / name).exists():  # else another window was faster
                raise

    def clean_up(self, wanted):
        for old in self.folder.iterdir():
            if old.name in wanted or old.name.startswith("unfinished-"):
                continue
            trash = old.with_name(f"unfinished-{old.name}")
            try:
                os.rename(old, trash)  # fails on Windows while another window still reads it
            except OSError:
                continue
            shutil.rmtree(trash, ignore_errors=True)

    def collect(self, function):
        """Run `function` on every segment, a few at a time, and join the answers."""
        with ThreadPoolExecutor(4) as pool:
            return np.concatenate(list(pool.map(function, self.segments.values())))

    def ids(self):
        return np.concatenate([segment.ids for segment in self.segments.values()])

    def closeness(self, vector):
        """How well every photo fits a CLIP vector."""
        return self.collect(lambda segment: segment.vectors.astype(np.float32) @ vector)

    def tag_scores(self, tags):
        """The scores of a few tags: one row per tag, one column per photo."""
        return self.collect(lambda segment: np.array(segment.scores[tags]).T).T

    def likeness(self, scores):
        """How similar every photo is to a photo with these tag scores.

        The average of every tag is subtracted first. Otherwise tags that nearly all photos
        have would make everything look alike.
        """
        usual = sum(segment.sums for segment in self.segments.values()) / len(self.ids())
        query = scores - usual
        both = np.array([query, usual], np.float32)

        def compare(segment):
            total = np.zeros((2, len(segment.ids)))
            for start in range(0, len(usual), TAGS_AT_ONCE):
                part = slice(start, start + TAGS_AT_ONCE)
                total += both[:, part] @ segment.scores[part].astype(np.float32)
            with_query, with_usual = total
            lengths = np.sqrt(np.maximum(segment.squares - 2 * with_usual + usual @ usual, 0))
            return (with_query - usual @ query) / (lengths * np.linalg.norm(query) + 1e-9)

        return self.collect(compare)
