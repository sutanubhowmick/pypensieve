"""Find photos and read their dates. Nothing in the photo folder is ever changed."""

import os
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image
from pillow_heif import register_heif_opener

from pypensieve.home import MARKER

register_heif_opener()  # teaches Pillow to open HEIC, the iPhone format

PHOTOS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
EXIF_BLOCK = 0x8769  # where cameras store the details of the shot
DATE_TAKEN, DATE_DIGITIZED, DATE_CHANGED = 0x9003, 0x9004, 0x0132


@dataclass
class ScanResult:
    years: Counter = field(default_factory=Counter)
    from_file_date: int = 0  # photos without a date inside
    unreadable: int = 0
    closed: list = field(default_factory=list)  # folders that were skipped

    @property
    def total(self):
        return sum(self.years.values())


def find_photos(folder, closed):
    """Yield the path of every photo. Folders that cannot be read are added to `closed`."""
    for parent, folders, names in os.walk(
        folder, onerror=lambda e: closed.append(Path(e.filename))
    ):
        open_folders = []
        for name in folders:
            path = Path(parent, name)
            if name.endswith(".photoslibrary"):  # Apple Photos: private format, not supported
                closed.append(path)
            elif not name.startswith(".") and not os.path.exists(path / MARKER):
                open_folders.append(name)
        folders[:] = open_folders  # os.walk only enters the folders left in this list
        for name in names:
            path = Path(parent, name)
            if path.suffix.lower() in PHOTOS and not name.startswith("."):
                yield path


def date_taken(path):
    """The photo's date, and whether it was inside the photo (else it is the file's date).

    Raises an error if the file is not a real image.
    """
    with Image.open(path) as photo:
        exif = photo.getexif()
    details = exif.get_ifd(EXIF_BLOCK)
    for value in (details.get(DATE_TAKEN), details.get(DATE_DIGITIZED), exif.get(DATE_CHANGED)):
        try:
            return datetime.strptime(str(value).strip("\0 ")[:19], "%Y:%m:%d %H:%M:%S"), True
        except ValueError:
            continue
    return datetime.fromtimestamp(int(path.stat().st_mtime)), False


def scan(folder):
    result = ScanResult()
    for path in find_photos(folder, result.closed):
        try:
            taken, inside = date_taken(path)
        except Exception:  # one damaged file must never stop the scan
            result.unreadable += 1
            continue
        result.years[taken.year] += 1
        result.from_file_date += not inside
    return result
