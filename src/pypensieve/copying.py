"""Copy photos to a folder. Originals are only read, and nothing is ever overwritten."""

import contextlib
import filecmp
import shutil
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path

from pypensieve.errors import PensieveError

SPARE = 100_000_000  # disk space to leave free


@dataclass
class CopyResult:
    copied: int = 0
    already_there: int = 0
    missing: list = field(default_factory=list)  # originals that could not be read


def copy_photos(paths, folder, forbidden=(), progress=lambda done, total: None):
    """Copy the photos into `folder`, which is created if needed.

    `forbidden` are folders that must not receive copies: in the photo folder, the copies
    would show up as new photos.
    """
    folder = Path(folder).resolve()
    for other in forbidden:
        if folder.is_relative_to(Path(other).resolve()):
            raise PensieveError(f"Choose a folder outside {other}")
    result = CopyResult()
    readable = []
    for path in paths:
        (readable if path.is_file() else result.missing).append(path)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        needed = SPARE + sum(path.stat().st_size for path in readable)
        free = shutil.disk_usage(folder).free
    except OSError as error:
        raise PensieveError(f"Cannot use the folder {folder}: {error.strerror}") from error
    if free < needed:
        raise PensieveError(
            f"Not enough disk space in {folder}: "
            f"{needed / 1e9:.1f} GB needed, {free / 1e9:.1f} GB free."
        )
    for number, path in enumerate(readable, 1):
        try:
            source = path.open("rb")
        except OSError:
            result.missing.append(path)
        else:
            with source:
                if copy_one(source, path, folder):
                    result.copied += 1
                else:
                    result.already_there += 1
        progress(number, len(readable))
    return result


def copy_one(source, path, folder):
    """Copy one open file. Returns False if the same photo is there already."""
    for number in count(1):
        name = path.name if number == 1 else f"{path.stem} ({number}){path.suffix}"
        target = folder / name
        try:
            file = target.open("xb")  # x: fails if the name is taken, so nothing is overwritten
        except OSError as error:
            if not target.exists():  # the name is free, so something else is wrong
                raise PensieveError(f"Cannot write {target}: {error.strerror}") from error
            if target.is_file() and filecmp.cmp(path, target, shallow=False):
                return False
            continue  # taken; for a folder, Windows says "permission denied" instead
        try:
            with file:
                shutil.copyfileobj(source, file, 1024 * 1024)
        except BaseException as error:  # also Ctrl+C: never leave half a photo behind
            target.unlink(missing_ok=True)
            if isinstance(error, OSError):
                raise PensieveError(f"Cannot copy {path}: {error.strerror}") from error
            raise
        with contextlib.suppress(OSError):  # some drives cannot store the date
            shutil.copystat(path, target)
        return True
