"""Show an original photo in the programs of this computer. Never changes a file."""

import os
import subprocess
import sys
from pathlib import Path

from pypensieve.errors import PensieveError


def open_file(path):
    """Open the photo in the program the user normally uses for photos."""
    check(path)
    open_path(path)


def open_folder(path):
    if not Path(path).is_dir():
        raise PensieveError(f"The folder is not there any more: {path}")
    open_path(path)


def open_path(path):
    if sys.platform == "win32":
        try:
            os.startfile(path)
        except OSError as error:
            raise PensieveError(f"Cannot open {path}: {error.strerror}") from error
    elif sys.platform == "darwin":
        start(["open", str(path)])
    else:
        start(["xdg-open", str(path)])


def show_in_folder(path):
    """Open the folder of the photo, with the photo selected where the system can do that."""
    check(path)
    if sys.platform == "win32":
        start(f'explorer /select,"{path}"')  # explorer wants exactly these quotes
    elif sys.platform == "darwin":
        start(["open", "-R", str(path)])
    else:  # Linux has no common way to select a file
        start(["xdg-open", str(Path(path).parent)])


def check(path):
    if not Path(path).is_file():
        raise PensieveError(f"The photo is not there any more: {path}")


def start(command):
    try:
        subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except OSError as error:
        raise PensieveError(f"This computer could not open the photo: {error}") from error
