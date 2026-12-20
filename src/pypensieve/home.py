"""The Pensieve folder: where the models, the database and the thumbnails are kept."""

import json
import os
from pathlib import Path

from pypensieve.errors import PensieveError

SETTINGS = Path.home() / ".pensieve.json"  # remembers which folder was chosen
DEFAULT = Path.home() / "Pensieve"
MARKER = "ABOUT THIS FOLDER.txt"
ABOUT = """This folder belongs to Pensieve (https://github.com/sutanubhowmick/pypensieve).
It holds the models, the database and the thumbnails. Your photos are not stored here.
"""
CLOUD = ("cloudstorage", "mobile documents", "dropbox", "onedrive", "google drive", "icloud")


def get_home():
    """The folder chosen earlier, or None if no folder was chosen yet."""
    if fixed := os.environ.get("PENSIEVE_HOME"):  # for Docker and tests
        return prepare(fixed)
    try:
        folder = Path(json.loads(SETTINGS.read_text(encoding="utf-8"))["home"])
    except FileNotFoundError:
        return None
    except (ValueError, KeyError, TypeError) as error:
        raise PensieveError(
            f"The settings file is damaged: {SETTINGS}\nChoose your folder again with --folder."
        ) from error
    if not folder.is_dir():  # never recreate it silently: the drive may just be unplugged
        raise PensieveError(
            f"Your Pensieve folder is missing: {folder}\n"
            "If it is on an external drive, plug it in. To choose another, use --folder."
        )
    return folder


def set_home(folder):
    """Prepare the folder and remember it for next time."""
    folder = prepare(folder)
    SETTINGS.write_text(json.dumps({"home": str(folder)}), encoding="utf-8")
    return folder


def prepare(folder):
    """Create the folder if needed. Refuses a folder that holds the user's own files."""
    folder = Path(folder).expanduser().resolve()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        ours = (folder / MARKER).exists()
        if not ours and any(not item.name.startswith(".") for item in folder.iterdir()):
            raise PensieveError(
                f"This folder already has other files in it: {folder}\n"
                "Choose a new or empty folder. Never use your photo folder."
            )
        (folder / MARKER).write_text(ABOUT, encoding="utf-8")
    except OSError as error:
        raise PensieveError(f"Cannot use {folder}: {error.strerror}") from error
    return folder


def looks_synced(folder):
    """True if the path looks like a cloud-synced folder. Only a guess from the names."""
    return any(name in part.lower() for part in Path(folder).parts for name in CLOUD)
