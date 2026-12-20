import os
import sqlite3
from pathlib import Path

import numpy as np
import pytest

from pypensieve import cache, search
from pypensieve.captions import CaptionReader
from pypensieve.cli import main
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.search import Search

TAGS = ["beach", "dog", "car", "Palm tree"]
random = np.random.default_rng(0)


class FakeReader:
    """Every caption means: a dog on a beach."""

    def vector(self, text):
        return np.array([1, 0, 0], np.float32)

    def find_tags(self, caption):
        return [0, 1]


def add_photos(db, count, year=2020):
    """Photos with random scores. A photo has a tag if its score is above 0.5."""
    with db:
        folder = str(Path("/photos").resolve())  # on Windows this adds the drive, such as D:
        db.execute("INSERT OR IGNORE INTO libraries VALUES (1, ?)", (folder,))
        db.executemany("INSERT OR IGNORE INTO tags VALUES (?, ?)", enumerate(TAGS))
        for _ in range(count):
            photo_id = db.execute(
                "INSERT INTO photos (library_id, path, size, modified, taken, status) "
                "VALUES (1, hex(randomblob(8)), 1, ?, ?, 'done')",
                (int(random.integers(10**18)), f"{year}-05-06 07:08:09"),
            ).lastrowid
            set_features(db, photo_id)


def set_features(db, photo_id):
    scores = random.random(len(TAGS)).astype("<f2")
    vector = random.normal(size=3)
    vector = (vector / np.linalg.norm(vector)).astype("<f2")
    row = (photo_id, scores.tobytes(), vector.tobytes())
    db.execute("INSERT OR REPLACE INTO features VALUES (?, ?, ?)", row)
    tags = [(int(tag), photo_id) for tag in np.flatnonzero(scores > 0.5)]
    db.executemany("INSERT OR IGNORE INTO photo_tags VALUES (?, ?)", tags)


@pytest.fixture
def db(tmp_path):
    db = open_database(tmp_path / "pensieve.db")
    add_photos(db, 30)
    yield db
    db.close()


@pytest.fixture
def engine(db, tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "SEGMENT", 8)  # so that 30 photos need several segments
    monkeypatch.setattr(cache, "TAGS_AT_ONCE", 3)
    engine = Search(tmp_path)
    engine.reader = FakeReader()
    return engine


def everything(db):
    rows = db.execute("SELECT photo_id, scores, vector FROM features ORDER BY photo_id").fetchall()
    numbers = [np.array([np.frombuffer(row[i], "<f2") for row in rows], float) for i in (1, 2)]
    return np.array([row[0] for row in rows]), *numbers


def expected_caption(db):
    ids, scores, vectors = everything(db)
    together = np.sqrt(scores[:, 0] * scores[:, 1])
    closeness = vectors[:, 0]
    values = sum((x - x.mean()) / x.std() for x in (together, closeness))
    return ids[np.argsort(-values)].tolist()


def expected_photo(db, query):
    ids, scores, _ = everything(db)
    usual = scores.mean(axis=0)
    centred, query = scores - usual, query - usual
    values = centred @ query / np.linalg.norm(centred, axis=1)
    return ids[np.argsort(-values)].tolist()


def numbers(found):
    return [photo.id for photo in found]


def test_caption(db, engine):
    assert numbers(engine.by_caption("dog on a beach", count=10)) == expected_caption(db)[:10]


def test_photo(db, engine):
    query = np.array([0.9, 0.1, 0.4, 0.6])
    assert numbers(engine.by_scores(query, count=10)) == expected_photo(db, query)[:10]


def test_new_changed_and_deleted_photos(db, engine, tmp_path):
    engine.by_caption("x")
    files = {path.name for path in (tmp_path / "search-cache").iterdir()}
    add_photos(db, 3)
    with db:
        db.execute("DELETE FROM photos WHERE id = 2")
    assert numbers(engine.by_caption("x", count=99)) == expected_caption(db)
    with db:  # changed, but the number of photos is the same
        db.execute("UPDATE photos SET modified = modified + 1 WHERE id = 20")
        set_features(db, 20)
    assert numbers(engine.by_caption("x", count=99)) == expected_caption(db)
    now = {path.name for path in (tmp_path / "search-cache").iterdir()}
    assert len(files & now) == 1  # photos 8 to 15: not touched, so not written again
    assert len(now) == 5  # and nothing old is left behind


def test_search_while_indexing(db, engine):
    with db:
        db.execute("UPDATE photos SET status = 'waiting' WHERE id > 10")
        db.execute("DELETE FROM features WHERE photo_id > 10")
    assert sorted(numbers(engine.by_caption("x", count=99))) == list(range(1, 11))


def test_deleted_cache_is_written_again(db, tmp_path, engine):
    first = numbers(engine.by_caption("x"))
    other = Search(tmp_path)
    other.reader = FakeReader()
    assert numbers(other.by_caption("x")) == first
    for file in (tmp_path / "search-cache").rglob("*.npy"):
        assert file.stat().st_size > 0


def test_filters(db, engine):
    add_photos(db, 10, year=2021)
    order = expected_caption(db)
    assert numbers(engine.by_caption("x", 99, year=2021)) == [i for i in order if i > 30]
    ids, scores, _ = everything(db)
    both = ids[(scores[:, 1] > 0.5) & (scores[:, 3] > 0.5)]
    found = numbers(engine.by_caption("x", 99, tags=["Dog", "palm tree"]))
    assert found == [i for i in order if i in both]
    assert 0 < len(found) < 40
    assert engine.by_caption("x", year=1999) == []


def test_unknown_tag(engine):
    with pytest.raises(PensieveError, match="Similar tags: beach"):
        engine.by_caption("x", tags=["beech"])


def test_nothing_to_search(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(PensieveError, match="No photos are ready"):
        Search(tmp_path / "empty").by_scores(np.zeros(4))
    with pytest.raises(PensieveError, match="Type what"):
        Search(tmp_path / "empty").by_caption("  ")


def test_one_photo(tmp_path):
    (tmp_path / "one").mkdir()
    db = open_database(tmp_path / "one" / "pensieve.db")
    add_photos(db, 1)
    db.close()
    engine = Search(tmp_path / "one")
    engine.reader = FakeReader()
    assert numbers(engine.by_caption("x")) == [1]
    assert numbers(engine.by_scores(np.ones(4))) == [1]


def test_tokens():
    reader = CaptionReader(None)
    tokens = reader.tokenize("A  photo of a dog!")[0]
    assert tokens[:8].tolist() == [49406, 320, 1125, 539, 320, 1929, 256, 49407]
    assert reader.tokenize("word " * 200)[0, -1] == 49407
    assert reader.tokenize("").tolist()[0][:3] == [49406, 49407, 0]


def test_tags_in_a_caption(monkeypatch):
    reader = CaptionReader(None)
    names = list(reader.tag_number)
    monkeypatch.setattr(reader, "vector", lambda text: reader.tag_vectors[names.index("dog")])
    found = [names[i] for i in reader.find_tags("My puppyish on the palm tree")]
    assert found == ["dog", "palm tree"]
    assert reader.find_tags("the 寿司") == []


def test_command(db, tmp_path, monkeypatch, capsys):
    home = tmp_path / "home"
    monkeypatch.setenv("PENSIEVE_HOME", str(home))
    assert main(["search", "dog"]) == 1
    assert "pensieve index" in capsys.readouterr().err
    with sqlite3.connect(home / "pensieve.db") as copy:
        db.backup(copy)
    copy.close()
    monkeypatch.setattr("pypensieve.cli.are_ready", lambda folder: True)
    monkeypatch.setattr(search, "CaptionReader", lambda models: FakeReader())
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    assert main(["search", "dog <b>", "--count", "3", "--open"]) == 0
    assert capsys.readouterr().out.count("2020-05-06") == 3
    page = (home / "last-search.html").read_text(encoding="utf-8")
    assert page.count("<figure>") == 3
    assert "dog &lt;b&gt;" in page
    assert opened == [(home / "last-search.html").as_uri()]
    assert main(["search", "dog", "--year", "1999"]) == 0
    assert "No photos match" in capsys.readouterr().out
    (tmp_path / "bad.jpg").write_bytes(b"no")
    assert main(["search", "--photo", str(tmp_path / "bad.jpg")]) == 1


MODELS = os.environ.get("PENSIEVE_MODELS")


@pytest.mark.skipif(not MODELS, reason="needs the real models (1.3 GB)")
def test_real_caption():
    reader = CaptionReader(Path(MODELS))
    drawing = np.load(Path(__file__).with_name("expected.npz"))[
        "vector"
    ]  # a house, see test_tagger
    fits = [reader.vector(text) @ drawing for text in ("a red house", "a cat", "a plate of food")]
    assert np.argmax(fits) == 0
    names = list(reader.tag_number)
    assert names[reader.find_tags("puppy")[0]] in ("puppy", "dog")
