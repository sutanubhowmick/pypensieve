import os
import subprocess
import sys

import pytest

from pypensieve.errors import PensieveError
from pypensieve.files import open_file, open_folder, show_in_folder


@pytest.fixture
def started(monkeypatch):
    commands = []
    monkeypatch.setattr(subprocess, "Popen", lambda command, **options: commands.append(command))
    monkeypatch.setattr(os, "startfile", lambda path: commands.append(path), raising=False)
    return commands


@pytest.fixture
def photo(tmp_path):
    photo = tmp_path / "my photo, 1.jpg"
    photo.write_bytes(b"")
    return photo


def test_open_file(photo, started, monkeypatch):
    for system, command in {
        "darwin": ["open", str(photo)],
        "linux": ["xdg-open", str(photo)],
        "win32": photo,
    }.items():
        monkeypatch.setattr(sys, "platform", system)
        open_file(photo)
        assert started.pop() == command


def test_show_in_folder(photo, started, monkeypatch):
    for system, command in {
        "darwin": ["open", "-R", str(photo)],
        "linux": ["xdg-open", str(photo.parent)],
        "win32": f'explorer /select,"{photo}"',
    }.items():
        monkeypatch.setattr(sys, "platform", system)
        show_in_folder(photo)
        assert started.pop() == command


def test_open_folder(tmp_path, started, monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")
    open_folder(tmp_path)
    assert started == [["open", str(tmp_path)]]
    with pytest.raises(PensieveError, match="not there any more"):
        open_folder(tmp_path / "gone")


def test_missing_photo(tmp_path, started):
    for action in (open_file, show_in_folder):
        with pytest.raises(PensieveError, match="not there any more"):
            action(tmp_path / "gone.jpg")
    assert started == []


def test_missing_program(photo, monkeypatch):
    def fail(command, **options):
        raise FileNotFoundError("xdg-open")

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(subprocess, "Popen", fail)
    with pytest.raises(PensieveError, match="could not open"):
        open_file(photo)
