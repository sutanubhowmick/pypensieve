"""Folders are typed or pasted, because a browser cannot choose a folder for another program."""

from pathlib import Path

from pypensieve.errors import PensieveError

HELP = (
    "Mac: right-click the folder in Finder, hold the Option key and choose Copy as Pathname. "
    "Windows: right-click the folder in Explorer and choose Copy as path."
)


def full_path(text, what):
    """The typed folder. Copied paths often have quotes around them."""
    text = text.strip().strip("'\"")
    if not text:
        raise PensieveError(f"Type {what}.")
    path = Path(text).expanduser()
    if not path.is_absolute():
        raise PensieveError(f"Type the full path of {what}, for example {Path.home() / 'Pictures'}")
    return path
