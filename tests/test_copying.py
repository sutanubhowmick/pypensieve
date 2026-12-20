import os
import shutil

import pytest

from pypensieve import copying
from pypensieve.copying import copy_photos
from pypensieve.errors import PensieveError


@pytest.fixture
def photos(tmp_path):
    """Two different photos with the same name, and another one."""
    paths = [tmp_path / "photos" / name for name in ("1/a.jpg", "2/a.jpg", "2/été 寿司.heic")]
    for number, path in enumerate(paths):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes([number]) * 3_000_000)
        os.utime(path, (1_500_000_000, 1_500_000_000))
    return paths


def content(folder):
    return {path.name: path.read_bytes()[:1] for path in folder.iterdir()}


def test_copies(photos, tmp_path):
    target = tmp_path / "new" / "copies"
    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in photos]
    seen = []
    result = copy_photos(photos, target, progress=lambda *numbers: seen.append(numbers))
    assert (result.copied, result.already_there, result.missing) == (3, 0, [])
    assert content(target) == {"a.jpg": b"\0", "a (2).jpg": b"\1", "été 寿司.heic": b"\2"}
    assert seen == [(1, 3), (2, 3), (3, 3)]
    assert (target / "a.jpg").stat().st_mtime == 1_500_000_000  # the date is kept
    assert before == [(path.read_bytes(), path.stat().st_mtime_ns) for path in photos]


def test_second_copy_adds_nothing(photos, tmp_path):
    copy_photos(photos, tmp_path / "copies")
    result = copy_photos(photos, tmp_path / "copies")
    assert (result.copied, result.already_there) == (0, 3)
    assert len(content(tmp_path / "copies")) == 3


def test_nothing_is_overwritten(photos, tmp_path):
    target = tmp_path / "copies"
    target.mkdir()
    (target / "a.jpg").write_bytes(b"mine")
    (target / "a (2).jpg").mkdir()
    assert copy_photos(photos[:1], target).copied == 1
    assert (target / "a.jpg").read_bytes() == b"mine"
    assert (target / "a (3).jpg").stat().st_size == 3_000_000


def test_missing_original(photos, tmp_path):
    photos[0].unlink()
    result = copy_photos(photos, tmp_path / "copies")
    assert (result.copied, result.missing) == (2, [photos[0]])


def test_forbidden_folder(photos, tmp_path):
    for target in (tmp_path / "photos", tmp_path / "copies" / ".." / "photos" / "new"):
        with pytest.raises(PensieveError, match="outside"):
            copy_photos(photos, target, forbidden=[tmp_path / "photos"])
    assert not (tmp_path / "photos" / "new").exists()


def test_full_disk(photos, tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "disk_usage", lambda folder: shutil._ntuple_diskusage(1, 1, 0))
    with pytest.raises(PensieveError, match="disk space"):
        copy_photos(photos, tmp_path / "copies")


@pytest.mark.parametrize("error", [OSError(28, "No space left"), KeyboardInterrupt()])
def test_no_half_photo_is_left(photos, tmp_path, monkeypatch, error):
    def fail(source, file, size):
        file.write(b"half")
        raise error

    monkeypatch.setattr(copying.shutil, "copyfileobj", fail)
    with pytest.raises((PensieveError, KeyboardInterrupt)):
        copy_photos(photos, tmp_path / "copies")
    assert content(tmp_path / "copies") == {}


def test_target_is_a_file(photos, tmp_path):
    (tmp_path / "file").write_bytes(b"")
    with pytest.raises(PensieveError, match="Cannot use"):
        copy_photos(photos, tmp_path / "file")
