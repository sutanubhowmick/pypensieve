import os
import sqlite3

import numpy as np
import pytest
from PIL import Image
from test_scan import make_photo

from pypensieve import index, tagger
from pypensieve.cli import main
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.index import list_photos, only_one, open_library, process_photos, thumbnail_path


@pytest.fixture
def home(tmp_path):
    folder = tmp_path / "Pensieve"
    folder.mkdir()
    return folder


@pytest.fixture
def db(home):
    db = open_database(home / "pensieve.db")
    yield db
    db.close()


@pytest.fixture
def folder(tmp_path):
    """A photo folder with three photos."""
    folder = tmp_path / "photos"
    make_photo(folder / "a.jpg", taken="2019:07:01 10:00:00")
    make_photo(folder / "trip" / "été 寿司.heic", taken="2021:01:01 00:00:00")
    make_photo(folder / "trip" / "c.png", file_year=2015)
    return folder


def update(db, folder):
    library_id, folder = open_library(db, folder, folder.parent / "Pensieve")
    return list_photos(db, library_id, folder, thumbnails(folder))


class FakeModels:
    """Answers at once: every photo is a beach, and only red photos have a dog."""

    NAME = "fake"
    tags = ["beach", "dog", "car"]
    limits = np.array([0.5, 0.5, 0.5])

    def look(self, photo):
        red = photo.resize((1, 1)).getpixel((0, 0))[0] / 255
        return np.array([0.9, red, 0.1]), np.array([0.6, 0.8])


def thumbnails(folder):
    return folder.parent / "Pensieve" / "thumbnails"


def finish(db, folder, **options):
    library_id, folder = open_library(db, folder, folder.parent / "Pensieve")
    process_photos(db, library_id, folder, thumbnails(folder), FakeModels(), **options)


def column(db, query):
    return [row[0] for row in db.execute(query)]


def test_new_photos(db, folder):
    result = update(db, folder)
    assert (result.new, result.failed) == (3, 0)
    rows = db.execute("SELECT path, taken, taken_from, status FROM photos ORDER BY taken")
    assert [tuple(row) for row in rows] == [
        ("trip/c.png", "2015-06-15 00:00:00", "file", "waiting"),
        ("a.jpg", "2019-07-01 10:00:00", "photo", "waiting"),
        ("trip/été 寿司.heic", "2021-01-01 00:00:00", "photo", "waiting"),
    ]


def test_second_run_repeats_nothing(db, folder, monkeypatch):
    update(db, folder)
    finish(db, folder)
    monkeypatch.setattr(index, "date_taken", lambda path: pytest.fail("read again"))
    result = update(db, folder)
    assert (result.new, result.changed, result.unchanged, result.removed) == (0, 0, 3, 0)
    assert column(db, "SELECT DISTINCT status FROM photos") == ["done"]


def test_changed_photo_starts_again(db, folder):
    update(db, folder)
    finish(db, folder)
    before = column(db, "SELECT id FROM photos WHERE path = 'a.jpg'")
    make_photo(folder / "a.jpg", taken="2020:02:02 02:02:02", file_year=2020)
    result = update(db, folder)
    assert (result.changed, result.unchanged) == (1, 2)
    assert column(db, "SELECT path FROM photos WHERE status = 'waiting'") == ["a.jpg"]
    assert column(db, "SELECT taken FROM photos WHERE path = 'a.jpg'") == ["2020-02-02 02:02:02"]
    assert column(db, "SELECT id FROM photos WHERE path = 'a.jpg'") == before
    assert column(db, "SELECT count(*) FROM features") == [2]
    assert column(db, "SELECT count(DISTINCT photo_id) FROM photo_tags") == [2]


def test_deleted_photo_is_removed_everywhere(db, folder):
    update(db, folder)
    finish(db, folder)
    photo_id = column(db, "SELECT id FROM photos WHERE path = 'a.jpg'")[0]
    thumbnail = thumbnail_path(thumbnails(folder), photo_id)
    assert thumbnail.exists()
    (folder / "a.jpg").unlink()
    assert update(db, folder).removed == 1
    assert not thumbnail.exists()
    assert column(db, "SELECT count(*) FROM photos") == [2]
    assert column(db, "SELECT count(*) FROM features") == [2]
    assert column(db, "SELECT count(DISTINCT photo_id) FROM photo_tags") == [2]


def test_number_of_a_deleted_photo_is_not_reused(db, folder):
    update(db, folder)
    last = column(db, "SELECT max(id) FROM photos")[0]
    path = column(db, f"SELECT path FROM photos WHERE id = {last}")[0]
    (folder / path).unlink()
    update(db, folder)
    make_photo(folder / "new.jpg")
    update(db, folder)
    assert column(db, "SELECT id FROM photos WHERE path = 'new.jpg'")[0] > last


def test_damaged_photo_is_listed_and_tried_again(db, folder):
    (folder / "damaged.jpg").write_bytes(b"not a photo")
    assert update(db, folder).failed == 1
    assert "damaged.jpg" in column(db, "SELECT error FROM photos WHERE status = 'failed'")[0]
    result = update(db, folder)
    assert (result.failed, result.changed, result.unchanged) == (1, 0, 3)
    make_photo(folder / "damaged.jpg")
    assert update(db, folder).failed == 0
    assert column(db, "SELECT count(*) FROM photos WHERE status = 'waiting'") == [4]


def test_empty_folder_does_not_wipe_the_database(db, folder, tmp_path):
    update(db, folder)
    folder.rename(tmp_path / "unplugged")
    folder.mkdir()
    with pytest.raises(PensieveError, match="Nothing was removed"):
        update(db, folder)
    assert column(db, "SELECT count(*) FROM photos") == [3]


def test_closed_folder_does_not_lose_its_photos(db, folder, monkeypatch):
    update(db, folder)
    real_scandir = os.scandir

    def scandir(path):
        if os.path.basename(path) == "trip":
            raise PermissionError(13, "Permission denied", path)
        return real_scandir(path)

    monkeypatch.setattr(os, "scandir", scandir)
    result = update(db, folder)
    assert result.closed == [folder.resolve() / "trip"]
    assert result.removed == 0
    assert column(db, "SELECT count(*) FROM photos") == [3]


def test_interrupted_run_keeps_what_was_saved(db, folder, monkeypatch):
    monkeypatch.setattr(index, "BATCH", 1)

    def stop(count):
        if count == 3:
            raise KeyboardInterrupt

    library_id, folder = open_library(db, folder, folder.parent / "Pensieve")
    with pytest.raises(KeyboardInterrupt):
        list_photos(db, library_id, folder, thumbnails(folder), stop)
    assert column(db, "SELECT count(*) FROM photos") == [2]
    result = update(db, folder)
    assert (result.new, result.unchanged) == (1, 2)


def test_only_one_photo_folder(db, folder, tmp_path, home):
    update(db, folder)
    assert open_library(db, None, home)[1] == folder.resolve()
    (tmp_path / "other").mkdir()
    with pytest.raises(PensieveError, match="already uses"):
        open_library(db, tmp_path / "other", home)


def test_folders_that_make_no_sense(db, tmp_path, home):
    with pytest.raises(PensieveError, match="Which photo folder"):
        open_library(db, None, home)
    with pytest.raises(PensieveError, match="not found"):
        open_library(db, tmp_path / "nowhere", home)
    with pytest.raises(PensieveError, match="own folder"):
        open_library(db, home, home.resolve())


def test_database_from_another_version(home):
    path = home / "pensieve.db"
    open_database(path).close()
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA user_version = 99")
    db.close()
    with pytest.raises(PensieveError, match="another version"):
        open_database(path)


def test_damaged_database(home):
    (home / "pensieve.db").write_bytes(b"this is not a database at all" * 100)
    with pytest.raises(PensieveError, match="Cannot use the database"):
        open_database(home / "pensieve.db")


def test_processing(db, folder):
    make_photo(folder / "blue.jpg", taken="2022:01:01 00:00:00", colour="blue", size=(800, 200))
    update(db, folder)
    finish(db, folder)
    assert column(db, "SELECT DISTINCT status FROM photos") == ["done"]
    photo = db.execute("SELECT * FROM photos WHERE path = 'blue.jpg'").fetchone()
    assert (photo["width"], photo["height"]) == (800, 200)
    tags = "SELECT name FROM photo_tags JOIN tags ON tags.id = tag_id WHERE photo_id = "
    assert column(db, f"{tags} {photo['id']}") == ["beach"]
    red = column(db, "SELECT id FROM photos WHERE path = 'a.jpg'")[0]
    assert column(db, f"{tags} {red} ORDER BY name") == ["beach", "dog"]
    blob = column(db, f"SELECT vector FROM features WHERE photo_id = {red}")[0]
    assert np.frombuffer(blob, "<f2") == pytest.approx([0.6, 0.8], abs=0.001)
    with Image.open(thumbnail_path(thumbnails(folder), photo["id"])) as thumbnail:
        assert thumbnail.size == (400, 100)


def test_newest_first_and_stopping_loses_nothing(db, folder):
    update(db, folder)

    def stop(done, total, left):
        if done == 2:
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        finish(db, folder, progress=stop)
    assert column(db, "SELECT path FROM photos WHERE status = 'waiting'") == ["trip/c.png"]
    totals = []
    finish(db, folder, progress=lambda done, total, left: totals.append((done, total)))
    assert totals == [(1, 1)]


def test_rotated_photo(db, folder):
    path = folder / "rotated.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6  # the camera was held upright
    Image.new("RGB", (80, 40)).save(path, exif=exif)
    update(db, folder)
    finish(db, folder)
    size = db.execute("SELECT width, height FROM photos WHERE path = 'rotated.jpg'").fetchone()
    assert tuple(size) == (40, 80)


def test_half_a_photo_is_marked_as_failed(db, folder):
    path = folder / "half.jpg"
    noise = np.random.default_rng(0).integers(0, 255, (200, 200, 3), np.uint8)
    Image.fromarray(noise).save(path)
    path.write_bytes(path.read_bytes()[:5000])
    update(db, folder)
    finish(db, folder)
    assert column(db, "SELECT path FROM photos WHERE status = 'failed'") == ["half.jpg"]
    assert column(db, "SELECT count(*) FROM photos WHERE status = 'done'") == [3]


def test_deleted_or_unplugged_while_processing(db, folder, tmp_path):
    update(db, folder)
    (folder / "a.jpg").unlink()
    finish(db, folder)
    assert column(db, "SELECT path FROM photos WHERE status = 'waiting'") == ["a.jpg"]
    library_id, folder = open_library(db, folder, tmp_path / "Pensieve")
    folder.rename(tmp_path / "unplugged")
    with pytest.raises(PensieveError, match="plug it in"):
        process_photos(db, library_id, folder, thumbnails(folder), FakeModels())
    assert column(db, "SELECT count(*) FROM photos WHERE status = 'failed'") == [0]


def test_models_are_never_mixed(db, folder):
    update(db, folder)
    finish(db, folder)
    other = FakeModels()
    other.NAME = "other"
    with pytest.raises(PensieveError, match="other models"):
        process_photos(db, 1, folder, thumbnails(folder), other)


def test_only_one_indexer(home):
    with only_one(home), pytest.raises(PensieveError, match="already indexing"), only_one(home):
        pass
    with only_one(home):  # free again
        pass


def test_command(folder, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PENSIEVE_HOME", str(tmp_path / "home"))
    monkeypatch.setattr("pypensieve.cli.are_ready", lambda folder: True)
    monkeypatch.setattr(tagger, "Tagger", lambda folder: FakeModels())
    (folder / "damaged.jpg").write_bytes(b"not a photo")
    before = {path: path.stat().st_mtime_ns for path in folder.rglob("*")}
    assert main(["index", str(folder)]) == 0
    output = capsys.readouterr().out
    assert "4 new" in output
    assert "3 photos ready" in output
    assert "damaged.jpg: " in output
    assert main(["index"]) == 0  # remembers the folder
    assert "3 unchanged" in capsys.readouterr().out
    assert {path: path.stat().st_mtime_ns for path in folder.rglob("*")} == before
