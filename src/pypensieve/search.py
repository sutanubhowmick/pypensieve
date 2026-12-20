"""Search the photos by caption or by example photo."""

import difflib
import threading
from contextlib import closing
from functools import cached_property
from pathlib import Path

import numpy as np

from pypensieve.cache import SearchCache
from pypensieve.captions import CaptionReader
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.index import open_photo
from pypensieve.library import find_photos
from pypensieve.tagger import Tagger


class Search:
    """Keep one of these alive: the models and the search data are loaded only once."""

    def __init__(self, home):
        self.home = home
        self.cache = SearchCache(home / "search-cache")
        self.lock = threading.RLock()  # browser tabs share one engine: one search at a time

    @cached_property
    def reader(self):
        return CaptionReader(self.home / "models")

    @cached_property
    def tagger(self):
        return Tagger(self.home / "models")

    def by_caption(self, caption, count=12, year=None, tags=()):
        if not caption.strip():
            raise PensieveError("Type what you are looking for, for example: dog on a beach")
        with self.lock, closing(open_database(self.home / "pensieve.db")) as db:
            allowed = self.prepare(db, year, tags)
            values = standard(self.cache.closeness(self.reader.vector(caption)))
            if found := self.reader.find_tags(caption):
                scores = self.cache.tag_scores(found).astype(np.float32).clip(1e-6)
                together = np.exp(np.log(scores).mean(axis=0))  # high only if all tags fit
                values = (standard(together) + values) / 2
            return self.best(db, values, allowed, count)

    def by_photo(self, path, count=12, year=None, tags=()):
        """Photos like an example: a path, or an uploaded file."""
        try:
            photo = open_photo(path)
        except Exception as error:
            name = path if isinstance(path, (str, Path)) else path.name
            raise PensieveError(f"Cannot read the photo {name}: {error}") from error
        with self.lock:
            return self.by_scores(self.tagger.tag_scores(photo), count, year, tags)

    def by_scores(self, scores, count=12, year=None, tags=()):
        """Photos similar to one with these RAM++ scores."""
        with self.lock, closing(open_database(self.home / "pensieve.db")) as db:
            allowed = self.prepare(db, year, tags)
            return self.best(db, self.cache.likeness(scores), allowed, count)

    def prepare(self, db, year, tags):
        """Update the search data and apply the filters. None means that all photos count."""
        allowed = filtered(db, year, tags)
        self.cache.refresh(db)
        if not self.cache.segments:
            raise PensieveError("No photos are ready yet. Use: pensieve index <folder>")
        return allowed

    def best(self, db, values, allowed, count):
        ids = self.cache.ids()
        if allowed is not None:
            keep = np.isin(ids, allowed)
            ids, values = ids[keep], values[keep]
        order = np.argsort(-values, kind="stable")[:count]
        return find_photos(db, self.home, ids[order].tolist())


def standard(values):
    """Put two kinds of scores on the same scale before adding them."""
    return (values - values.mean()) / (values.std() + 1e-9)


def filtered(db, year, tags):
    """The numbers of the photos that pass every filter, or None without filters."""
    if year is None and not tags:
        return None
    query, values = "SELECT id FROM photos WHERE status = 'done'", []
    if year is not None:
        query += " AND taken >= ? AND taken < ?"
        values += [f"{year:04}", f"{year + 1:04}"]
    for name in tags:
        query += " AND id IN (SELECT photo_id FROM photo_tags WHERE tag_id = ?)"
        values.append(tag_number(db, name))
    return np.array([row["id"] for row in db.execute(query, values)], np.int64)


def tag_number(db, name):
    numbers = {row["name"].lower(): row["id"] for row in db.execute("SELECT id, name FROM tags")}
    if name.lower() in numbers:
        return numbers[name.lower()]
    similar = difflib.get_close_matches(name.lower(), numbers, n=5)
    hint = f" Similar tags: {', '.join(similar)}" if similar else ""
    raise PensieveError(f"There is no tag called '{name}'.{hint}")
