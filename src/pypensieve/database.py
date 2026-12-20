"""The database: one SQLite file in the Pensieve folder."""

import sqlite3

from pypensieve.errors import PensieveError

VERSION = 1  # goes up when the tables change, so old databases can be recognised

TABLES = """
CREATE TABLE libraries (
    id   INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE              -- the photo folder
);

CREATE TABLE photos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,  -- a deleted photo's number is never reused
    library_id INTEGER NOT NULL REFERENCES libraries (id) ON DELETE CASCADE,
    path       TEXT NOT NULL,              -- inside the photo folder, always with /
    size       INTEGER NOT NULL,           -- bytes
    modified   INTEGER NOT NULL,           -- file time in nanoseconds
    taken      TEXT,                       -- 2019-07-01 10:00:00, as the camera showed it
    taken_from TEXT CHECK (taken_from IN ('photo', 'file')),
    width      INTEGER,
    height     INTEGER,
    status     TEXT NOT NULL CHECK (status IN ('waiting', 'done', 'failed')),
    error      TEXT,                       -- why it failed
    UNIQUE (library_id, path)
);
CREATE INDEX photos_by_date ON photos (taken);
CREATE INDEX photos_by_status ON photos (status);

CREATE TABLE tags (
    id   INTEGER PRIMARY KEY,              -- position in the list of scores, from 0
    name TEXT NOT NULL
);

CREATE TABLE features (                    -- what the models say about a photo
    photo_id INTEGER PRIMARY KEY REFERENCES photos (id) ON DELETE CASCADE,
    scores   BLOB NOT NULL,                -- RAM++: 4,585 numbers, float16
    vector   BLOB NOT NULL                 -- CLIP: 512 numbers, float16
);

CREATE TABLE photo_tags (                  -- only the tags a photo really has
    tag_id   INTEGER NOT NULL REFERENCES tags (id),
    photo_id INTEGER NOT NULL REFERENCES photos (id) ON DELETE CASCADE,
    PRIMARY KEY (tag_id, photo_id)
) WITHOUT ROWID;
CREATE INDEX photo_tags_by_photo ON photo_tags (photo_id);

CREATE TABLE meta (                        -- for example, which models made the scores
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def open_database(path):
    """Open the database, creating it the first time."""
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            db.execute("PRAGMA journal_mode = WAL")  # the app can read while indexing writes
            db.executescript(f"BEGIN; {TABLES} PRAGMA user_version = {VERSION}; COMMIT;")
        elif version != VERSION:
            raise PensieveError(
                f"The database was made by another version of Pensieve: {path}\n"
                "Update Pensieve and try again."
            )
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA synchronous = NORMAL")
    except sqlite3.DatabaseError as error:
        db.close()
        raise PensieveError(f"Cannot use the database {path}: {error}") from error
    except PensieveError:
        db.close()
        raise
    return db
