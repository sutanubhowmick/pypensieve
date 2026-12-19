"""Count the photos in a folder by the year they were taken. Nothing is ever changed."""

import os
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image

PHOTOS = {".jpg", ".jpeg", ".png", ".webp"}
NOT_YET = {".heic", ".heif"}
EXIF_BLOCK = 0x8769  # where cameras store the details of the shot
DATE_TAKEN, DATE_DIGITIZED, DATE_CHANGED = 0x9003, 0x9004, 0x0132


@dataclass
class ScanResult:
    years: Counter = field(default_factory=Counter)
    from_file_date: int = 0  # photos without a date inside
    unreadable: int = 0
    not_supported: int = 0  # HEIC, for now
    closed_folders: int = 0  # folders we may not open

    @property
    def total(self):
        return sum(self.years.values())


def date_inside(path):
    """The date stored in the photo, or None. Raises an error if it is not a real image."""
    with Image.open(path) as photo:
        exif = photo.getexif()
    details = exif.get_ifd(EXIF_BLOCK)
    for value in (details.get(DATE_TAKEN), details.get(DATE_DIGITIZED), exif.get(DATE_CHANGED)):
        try:
            return datetime.strptime(str(value).strip("\0 ")[:19], "%Y:%m:%d %H:%M:%S")
        except ValueError:
            continue
    return None


def scan(folder):
    result = ScanResult()

    def closed(error):
        result.closed_folders += 1

    for parent, folders, names in os.walk(folder, onerror=closed):
        folders[:] = [name for name in folders if not name.startswith(".")]
        for name in names:
            path = Path(parent, name)
            kind = path.suffix.lower()
            if name.startswith("."):
                continue
            if kind in NOT_YET:
                result.not_supported += 1
            if kind not in PHOTOS:
                continue
            try:
                taken = date_inside(path)
                if taken is None:
                    taken = datetime.fromtimestamp(path.stat().st_mtime)
                    result.from_file_date += 1
            except Exception:  # one damaged file must never stop the scan
                result.unreadable += 1
                continue
            result.years[taken.year] += 1
    return result
