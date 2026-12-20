import os
from datetime import datetime

import pytest
from PIL import Image

from pypensieve import __version__
from pypensieve.cli import main
from pypensieve.home import MARKER
from pypensieve.scan import DATE_CHANGED, DATE_TAKEN, EXIF_BLOCK, scan


def make_photo(path, taken=None, changed=None, file_year=2015, colour="red", size=(8, 8)):
    path.parent.mkdir(parents=True, exist_ok=True)
    exif = Image.Exif()
    if taken:
        exif[EXIF_BLOCK] = {DATE_TAKEN: taken}
    if changed:
        exif[DATE_CHANGED] = changed
    Image.new("RGB", size, colour).save(path, exif=exif)
    moment = datetime(file_year, 6, 15).timestamp()
    os.utime(path, (moment, moment))


def test_counts_by_year_in_subfolders(tmp_path):
    make_photo(tmp_path / "a.jpg", taken="2019:07:01 10:00:00")
    make_photo(tmp_path / "trip" / "B.JPG", taken="2019:08:01 10:00:00")
    make_photo(tmp_path / "trip" / "été 寿司" / "c.png", taken="2021:01:01 00:00:00")
    result = scan(tmp_path)
    assert result.years == {2019: 2, 2021: 1}
    assert result.total == 3
    assert result.from_file_date == 0


def test_other_date_inside_is_used_before_the_file_date(tmp_path):
    make_photo(tmp_path / "a.jpg", taken="0000:00:00 00:00:00", changed="2018:03:04 05:06:07")
    assert scan(tmp_path).years == {2018: 1}


def test_file_date_when_there_is_no_date_inside(tmp_path):
    make_photo(tmp_path / "a.webp", file_year=2012)
    result = scan(tmp_path)
    assert result.years == {2012: 1}
    assert result.from_file_date == 1


def test_damaged_hidden_and_other_files(tmp_path):
    make_photo(tmp_path / ".hidden.jpg")
    make_photo(tmp_path / ".cache" / "a.jpg")
    (tmp_path / "damaged.jpg").write_bytes(b"not a photo")
    (tmp_path / "notes.txt").write_text("hello")
    result = scan(tmp_path)
    assert result.total == 0
    assert result.unreadable == 1


def test_photos_are_not_changed(tmp_path):
    path = tmp_path / "a.jpg"
    make_photo(path, taken="2019:07:01 10:00:00")
    before = path.read_bytes(), path.stat().st_mtime_ns
    scan(tmp_path)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    assert [p.name for p in tmp_path.iterdir()] == ["a.jpg"]


def test_command(tmp_path, capsys):
    make_photo(tmp_path / "a.jpg", taken="2019:07:01 10:00:00")
    make_photo(tmp_path / "b.jpg", file_year=2020)
    assert main(["scan", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "2019           1" in output
    assert "Total          2 photos" in output
    assert "1 photo with no date inside" in output


def test_heic(tmp_path):
    make_photo(tmp_path / "phone.HEIC", taken="2022:05:06 07:08:09")
    result = scan(tmp_path)
    assert result.years == {2022: 1}
    assert result.from_file_date == 0


def test_folders_that_are_not_entered(tmp_path):
    make_photo(tmp_path / "Photos Library.photoslibrary" / "originals" / "a.jpg")
    make_photo(tmp_path / "Pensieve" / "thumbnails" / "1.jpg")
    (tmp_path / "Pensieve" / MARKER).write_text("ours")
    result = scan(tmp_path)
    assert result.total == 0
    assert result.closed == [tmp_path / "Photos Library.photoslibrary"]


def test_missing_folder(tmp_path, capsys):
    assert main(["scan", str(tmp_path / "nowhere")]) == 1
    assert "Folder not found" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert capsys.readouterr().out.strip() == f"pensieve {__version__}"
