import hashlib
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from pypensieve import home, models
from pypensieve.cli import main
from pypensieve.errors import PensieveError

REVISION = models.REVISION
CONTENT = {"small.onnx": b"small model", "big.onnx": bytes(range(256)) * 12_000}  # 3 MB


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        server = self.server
        server.ranges.append(self.headers.get("Range"))
        if server.errors:
            self.send_response(server.errors.pop(0))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        data = server.content[self.path.strip("/")]
        asked = re.match(r"bytes=(\d+)-", self.headers.get("Range") or "")
        start = int(asked[1]) if asked and server.can_resume else 0
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(len(data) - start))
        self.end_headers()
        end = server.cuts.pop(0) if server.cuts else len(data)
        self.wfile.write(data[start:end])  # ending too early looks like a lost connection

    def log_message(self, *args):
        pass


@pytest.fixture(autouse=True)
def server(monkeypatch, tmp_path):
    """A small local server instead of Hugging Face, and settings that are not the user's."""
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.content = dict(CONTENT)
        server.ranges, server.errors, server.cuts, server.can_resume = [], [], [], True
        files = tuple(
            models.ModelFile(name, len(data), hashlib.sha256(data).hexdigest())
            for name, data in CONTENT.items()
        )
        monkeypatch.setattr(models, "MODELS", files)
        monkeypatch.setattr(models, "BASE_URL", f"http://127.0.0.1:{server.server_port}")
        monkeypatch.setattr(models.time, "sleep", lambda seconds: None)
        monkeypatch.setattr(home, "SETTINGS", tmp_path / "settings.json")
        monkeypatch.setattr(home, "DEFAULT", tmp_path / "Pensieve")
        monkeypatch.delenv("PENSIEVE_HOME", raising=False)
        monkeypatch.setenv("NO_PROXY", "127.0.0.1")
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        yield server
        server.shutdown()


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path / "models"
    folder.mkdir()
    return folder


def files_in(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def test_downloads_only_once(folder, server):
    models.download_models(folder)
    models.download_models(folder)
    assert files_in(folder) == CONTENT
    assert len(server.ranges) == 2


def test_continues_an_earlier_download(folder, server):
    (folder / "big.onnx.part").write_bytes(CONTENT["big.onnx"][:1_000_000])
    models.download_models(folder)
    assert files_in(folder) == CONTENT
    assert server.ranges == [None, "bytes=1000000-"]


def test_continues_after_a_lost_connection(folder, server):
    server.cuts = [11, 1_500_000]  # small.onnx is complete, big.onnx stops halfway
    models.download_models(folder)
    assert files_in(folder) == CONTENT
    assert len(server.ranges) == 3
    assert server.ranges[2]


def test_starts_over_if_the_server_cannot_continue(folder, server):
    server.can_resume = False
    (folder / "big.onnx.part").write_bytes(b"x" * 1000)
    models.download_models(folder)
    assert files_in(folder) == CONTENT


def test_damaged_model_is_replaced(folder):
    damaged = b"X" + CONTENT["big.onnx"][1:]  # the right size, one byte wrong
    (folder / "big.onnx").write_bytes(damaged)
    models.download_models(folder)
    assert files_in(folder) == CONTENT


def test_damaged_download_is_removed(folder, server):
    server.content["big.onnx"] = b"X" + CONTENT["big.onnx"][1:]
    with pytest.raises(PensieveError, match="damaged"):
        models.download_models(folder)
    assert list(files_in(folder)) == ["small.onnx"]


def test_short_server_problems_are_retried(folder, server):
    server.errors = [503, 429]
    models.download_models(folder)
    assert files_in(folder) == CONTENT


def test_missing_file_is_not_retried(folder, server):
    server.errors = [404]
    with pytest.raises(PensieveError, match="404"):
        models.download_models(folder)
    assert len(server.ranges) == 1


def test_no_internet(folder, monkeypatch):
    def no_internet(*args, **kwargs):
        raise models.requests.ConnectionError

    monkeypatch.setattr(models.requests, "get", no_internet)
    with pytest.raises(PensieveError, match="internet connection"):
        models.download_models(folder)


def test_not_enough_disk_space(folder, monkeypatch, server):
    monkeypatch.setattr(models, "SPARE", 10**18)
    with pytest.raises(PensieveError, match="Not enough disk space"):
        models.download_models(folder)
    assert server.ranges == []


def test_command_asks_for_the_folder_once(tmp_path, monkeypatch):
    answers = [""]  # just Enter; a second question would fail
    monkeypatch.setattr("builtins.input", lambda question: answers.pop())
    assert main(["download"]) == 0
    assert main(["download"]) == 0
    assert files_in(tmp_path / "Pensieve" / "models") == CONTENT


def test_photo_folder_is_refused(tmp_path, capsys, server):
    (tmp_path / "photos").mkdir()
    (tmp_path / "photos" / "a.jpg").write_bytes(b"photo")
    assert main(["download", "--folder", str(tmp_path / "photos")]) == 1
    assert "other files" in capsys.readouterr().err
    assert files_in(tmp_path / "photos") == {"a.jpg": b"photo"}
    assert not home.SETTINGS.exists()
    assert server.ranges == []


def test_unplugged_folder_is_not_recreated(tmp_path, capsys):
    folder = home.set_home(tmp_path / "drive" / "Pensieve")
    folder.parent.rename(tmp_path / "unplugged")
    assert main(["download"]) == 1
    assert "plug it in" in capsys.readouterr().err
    assert not folder.exists()


def test_folder_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("PENSIEVE_HOME", str(tmp_path / "data"))
    assert main(["download"]) == 0
    assert files_in(tmp_path / "data" / "models") == CONTENT
    assert not home.SETTINGS.exists()


def test_damaged_settings(capsys):
    home.SETTINGS.write_text("not json")
    assert main(["download"]) == 1
    assert "--folder" in capsys.readouterr().err


def test_synced_folders_are_recognised():
    assert home.looks_synced("/Users/me/Library/CloudStorage/OneDrive-Home/Pensieve")
    assert home.looks_synced("/Users/me/Dropbox/Pensieve")
    assert not home.looks_synced("/Users/me/Pensieve")


def test_revision_is_an_exact_version():
    assert re.fullmatch("[0-9a-f]{40}", REVISION)  # not "main", which could change
