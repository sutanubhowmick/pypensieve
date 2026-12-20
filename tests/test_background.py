import time
from contextlib import closing

import pytest
from test_download import server  # noqa: F401  (a local server instead of Hugging Face)
from test_index import FakeModels, folder, home  # noqa: F401

from pypensieve import background, tagger
from pypensieve.database import open_database
from pypensieve.index import is_locked, only_one, open_library
from pypensieve.library import count_photos


@pytest.fixture
def library(home, folder, monkeypatch):  # noqa: F811
    """Three photos, chosen but not prepared."""
    with closing(open_database(home / "pensieve.db")) as db:
        open_library(db, folder, home)
    monkeypatch.setattr(tagger, "Tagger", lambda models: FakeModels())
    return home


def count(home):  # noqa: F811
    with closing(open_database(home / "pensieve.db")) as db:
        return count_photos(db)


def test_everything(library, monkeypatch):
    steps = []
    write = background.write
    monkeypatch.setattr(
        background,
        "write",
        lambda to, step, **rest: (steps.append(step), write(to, step, **rest)),
    )
    background.main([str(library)])
    assert count(library) == (3, 0, 0)
    state = background.read(library)
    assert (state["step"], state["new"], state["running"]) == ("finished", 3, False)
    assert list(dict.fromkeys(steps)) == [
        "listing", "checking", "downloading", "loading", "photos", "finished",
    ]  # fmt: skip
    assert len(list((library / "models").iterdir())) == 2


def test_pause_and_continue(library, monkeypatch):
    class Slow(FakeModels):
        def look(self, photo):
            background.pause(library)
            return super().look(photo)

    monkeypatch.setattr(tagger, "Tagger", lambda models: Slow())
    background.main([str(library)])
    assert background.read(library)["step"] == "paused"
    assert count(library) == (1, 2, 0)  # the photo in progress was finished
    monkeypatch.setattr(tagger, "Tagger", lambda models: FakeModels())
    (library / background.PAUSE).unlink()  # `start` does this
    background.main([str(library)])
    assert background.read(library)["step"] == "finished"
    assert count(library) == (3, 0, 0)


def test_pause_the_download(library, monkeypatch):
    def report(self, *details):
        background.pause(library)
        self.report("downloading")

    monkeypatch.setattr(background.DownloadReport, "__call__", report)
    background.main([str(library)])
    assert background.read(library)["step"] == "paused"


def test_unexpected_problem(library, monkeypatch, capsys):
    monkeypatch.setattr(tagger, "Tagger", lambda models: 1 / 0)
    background.main([str(library)])
    state = background.read(library)
    assert state["step"] == "failed" and "division by zero" in state["error"]
    assert "Traceback" in capsys.readouterr().err


def test_states_without_a_worker(home):  # noqa: F811
    assert background.read(home) == {"step": None, "running": False, "pausing": False}
    background.write(home, "starting")
    assert background.read(home)["running"]
    background.write(home, "photos", done=1, total=2)
    assert background.read(home)["step"] == "stopped"  # killed
    with only_one(home):
        assert is_locked(home)
        assert background.read(home)["running"]
        background.write(home, "finished")
        assert background.read(home)["step"] == "elsewhere"
    assert not is_locked(home)


def test_a_real_process(library, folder):  # noqa: F811
    """The worker really starts, and reports a problem that needs no models or internet."""
    for file in sorted(folder.rglob("*"), reverse=True):
        file.rmdir() if file.is_dir() else file.unlink()
    folder.rmdir()
    background.start(library)
    end = time.monotonic() + 60
    while background.read(library)["running"] and time.monotonic() < end:
        time.sleep(0.05)
    state = background.read(library)
    assert (state["step"], "not found" in state.get("error", "")) == ("failed", True)
    assert (library / background.LOG).read_text() == ""
