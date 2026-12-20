"""Download the models once and check them. After that, no internet is needed."""

import hashlib
import shutil
import time
from dataclasses import dataclass

import requests

from pypensieve.errors import PensieveError

# One exact version of the model repository. A new upload there changes nothing for users
# until this line changes too.
REVISION = "7acbaaedae9848b57dd3bd4e6c1808bcc6674181"
BASE_URL = f"https://huggingface.co/sutanubhowmick/pypensieve-models/resolve/{REVISION}"
BLOCK = 1024 * 1024  # 1 MB
SPARE = 500_000_000  # disk space to leave free
TRIES = 5  # failures in a row before giving up


@dataclass(frozen=True)
class ModelFile:
    name: str
    size: int
    sha256: str


MODELS = (
    ModelFile(
        "ram_plus.onnx",
        2_382_615,
        "49abdddcf4d1f462e203028a4e1fd91b6ca25de279fb0e33b51e9c5b244a3864",
    ),
    ModelFile(
        "ram_plus.onnx.data",
        731_279_312,
        "a4410491998581abb2513c33fb4bf45bf4085c3beb6ebdd90ad06eeb4a946ac0",
    ),
    ModelFile(
        "clip_image.onnx",
        345_891_013,
        "14602d0d5cf50cb480f8d1bda84fe7fe37088a34176734a8bcd9a35c055819dd",
    ),
    ModelFile(
        "clip_text.onnx",
        255_006_539,
        "87fa86ff7a927d28f31784bbb921d7678be86fe5ace2d47a64a69f81495c9142",
    ),
)


def download_models(folder, progress=lambda name, step, done, size: None):
    """Put every model in `folder`. Finished files are kept, unfinished ones continue.

    `progress` is called with the file name, the step ("checking", "downloading" or
    "ready"), the bytes so far and the bytes expected.
    """
    folder.mkdir(parents=True, exist_ok=True)
    missing = []
    for model in MODELS:
        progress(model.name, "checking", 0, model.size)
        if is_correct(folder / model.name, model):
            progress(model.name, "ready", model.size, model.size)
        else:
            missing.append(model)

    needed = SPARE + sum(model.size - size_of(part_of(folder, model)) for model in missing)
    free = shutil.disk_usage(folder).free
    if missing and free < needed:
        raise PensieveError(
            f"Not enough disk space in {folder}: "
            f"{needed / 1e9:.1f} GB needed, {free / 1e9:.1f} GB free."
        )

    for model in missing:
        part = part_of(folder, model)
        fetch(model, part, progress)
        progress(model.name, "checking", model.size, model.size)
        if not is_correct(part, model):
            part.unlink()
            raise PensieveError(f"{model.name} arrived damaged and was removed. Please try again.")
        part.replace(folder / model.name)  # only a checked file gets the real name
        progress(model.name, "ready", model.size, model.size)


def are_ready(folder):
    """A quick look, without reading the files: they were checked when they were saved."""
    return all(size_of(folder / model.name) == model.size for model in MODELS)


def part_of(folder, model):
    return folder / f"{model.name}.part"


def size_of(path):
    return path.stat().st_size if path.exists() else 0


def is_correct(path, model):
    """True if the file is exactly the one we published."""
    if size_of(path) != model.size:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == model.sha256


def fetch(model, part, progress):
    """Download into `part`, continuing from what is already there."""
    failures = 0
    while (have := size_of(part)) < model.size:
        reason = "the connection closed early"
        try:
            receive(model, part, have, progress)
        except requests.HTTPError as error:
            code = error.response.status_code
            if code < 500 and code not in (408, 429):  # trying again would not help
                raise PensieveError(f"The server refused {model.name} (error {code}).") from error
            reason = f"server error {code}"
        except requests.RequestException as error:
            reason = type(error).__name__
        except OSError as error:
            raise PensieveError(f"Cannot write {part}: {error.strerror}") from error

        now = size_of(part)
        if now >= model.size:
            break
        failures = 1 if now > have else failures + 1  # progress earns new tries
        if failures == TRIES:
            raise PensieveError(
                f"Could not download {model.name} ({reason}).\n"
                "Check your internet connection and try again. "
                "It will continue where it stopped."
            )
        time.sleep(2**failures)


def receive(model, part, have, progress):
    headers = {"User-Agent": "pypensieve", "Accept-Encoding": "identity"}
    if have:
        headers["Range"] = f"bytes={have}-"  # only the part we do not have yet
    url = f"{BASE_URL}/{model.name}"
    with requests.get(url, headers=headers, stream=True, timeout=30) as response:
        response.raise_for_status()
        if response.status_code != 206:  # the server sends the whole file, not the rest
            have = 0
        with part.open("ab" if have else "wb") as file:
            for block in response.iter_content(BLOCK):
                file.write(block)
                have += len(block)
                progress(model.name, "downloading", have, model.size)
