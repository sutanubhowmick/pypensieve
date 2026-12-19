"""The `pensieve` command."""

import argparse
from pathlib import Path

from pypensieve import __version__
from pypensieve.scan import scan


def photos(count):
    return f"{count:,} photo" if count == 1 else f"{count:,} photos"


def report(result):
    lines = [f"{year}  {count:10,}" for year, count in sorted(result.years.items())]
    lines.append(f"Total {result.total:10,} photos")
    notes = []
    if result.from_file_date:
        notes.append(
            f"{photos(result.from_file_date)} with no date inside: the date of the file was used."
        )
    if result.not_supported:
        notes.append(f"{photos(result.not_supported)} in HEIC format: not supported yet.")
    if result.unreadable:
        notes.append(f"{photos(result.unreadable)} skipped: the file could not be read.")
    if result.closed_folders:
        notes.append(f"{result.closed_folders:,} folder(s) skipped: they could not be opened.")
    return "\n".join(lines + [""] * bool(notes) + notes)


def main(arguments=None):
    parser = argparse.ArgumentParser(
        prog="pensieve", description="A private photo library that runs on your own computer."
    )
    parser.add_argument("--version", action="version", version=f"pensieve {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    scan_parser = commands.add_parser("scan", help="count the photos in a folder by year")
    scan_parser.add_argument("folder", type=Path)
    options = parser.parse_args(arguments)

    folder = options.folder.expanduser()
    if not folder.is_dir():
        parser.error(f"folder not found: {folder}")
    print(report(scan(folder)))
    return 0
