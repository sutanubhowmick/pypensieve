"""The `pensieve` command."""

import argparse
import sys
import time
import webbrowser
from contextlib import closing
from pathlib import Path

from pypensieve import __version__, home, launch
from pypensieve.app.text import duration
from pypensieve.background import forget
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.index import list_photos, only_one, open_library, process_photos
from pypensieve.models import are_ready, download_models
from pypensieve.preview import write_page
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
    if result.unreadable:
        notes.append(f"{photos(result.unreadable)} skipped: the file could not be read.")
    if result.closed:
        notes.append(skipped_folders(result.closed).rstrip())
    return "\n".join(lines + [""] * bool(notes) + notes)


def skipped_folders(folders):
    """A list of the folders we did not look into, or nothing."""
    if not folders:
        return ""
    lines = ["Folders skipped (no permission, or an Apple Photos library):"]
    return "\n".join(lines + [f"  {folder}" for folder in folders]) + "\n"


class ProgressLine:
    """Shows the download on one line that updates in place."""

    def __init__(self):
        self.file = None

    def __call__(self, name, step, done, size):
        now = time.monotonic()
        if step == "ready":
            self.show(f"{name:<19} ready", finished=True)
        elif step == "checking":
            self.show(f"{name:<19} checking...")
        elif name != self.file:  # the first block: measure the speed from here
            self.file, self.start, self.start_bytes, self.shown = name, now, done, now
        elif now - self.shown > 0.2:
            self.shown = now
            speed = max(done - self.start_bytes, 1) / (now - self.start)
            minutes, seconds = divmod(int((size - done) / speed), 60)
            self.show(
                f"{name:<19}{done / size:4.0%}  {done / 1e6:,.0f} of {size / 1e6:,.0f} MB  "
                f"{speed / 1e6:.1f} MB/s  {minutes} min {seconds:02} s left"
            )

    def show(self, text, finished=False):
        show_line(text)
        if finished:  # in a log file, only the finished lines
            print("" if sys.stdout.isatty() else text, flush=True)


def ask_home():
    print("Where should Pensieve keep its models and database? They need a few GB.")
    print("Choose a new or empty folder, not your photo folder.")
    try:
        answer = input(f"Press Enter for {home.DEFAULT}, or type a folder: ").strip()
    except EOFError as error:  # nobody is there to answer
        raise PensieveError("Choose a folder: pensieve download --folder <folder>") from error
    return answer or home.DEFAULT


def pensieve_folder(chosen=None):
    folder = home.set_home(chosen) if chosen else home.get_home() or home.set_home(ask_home())
    print(f"Pensieve folder: {folder}")
    if home.looks_synced(folder):
        print(
            "Warning: this looks like a cloud-synced folder. That would upload several GB\n"
            "and could damage the database. To choose another: pensieve download --folder <folder>"
        )
    return folder


def run_scan(options):
    folder = options.folder.expanduser()
    if not folder.is_dir():
        raise PensieveError(f"Folder not found: {folder}")
    print(report(scan(folder)))


def run_download(options):
    download_models(pensieve_folder(options.folder) / "models", ProgressLine())
    print("All models are ready.")


def run_index(options):
    home_folder = pensieve_folder()
    thumbnails = home_folder / "thumbnails"
    with only_one(home_folder), closing(open_database(home_folder / "pensieve.db")) as db:
        forget(home_folder)  # the app must not show the progress of an older run
        library_id, folder = open_library(db, options.folder, home_folder)
        print(f"Photo folder:    {folder}")

        print("\nStep 1: photos and dates")
        result = list_photos(db, library_id, folder, thumbnails, show_count)
        show_line("")
        print(f"{result.new:10,} new")
        print(f"{result.changed:10,} changed")
        print(f"{result.unchanged:10,} unchanged")
        print(f"{result.removed:10,} removed")
        print(skipped_folders(result.closed), end="")

        print("\nStep 2: tags, thumbnails and search data")
        if count_photos(db, "waiting"):
            if not are_ready(home_folder / "models"):
                print("The models are needed once (1.3 GB).")
                download_models(home_folder / "models", ProgressLine())
            # Imported here because it is slow to load and the other commands do not need it.
            from pypensieve.tagger import Tagger

            print("Newest photos first. Stop with Ctrl+C at any time; run again to continue.")
            tagger = Tagger(home_folder / "models")
            process_photos(db, library_id, folder, thumbnails, tagger, show_time_left)
            show_line("")
        print(f"{photos(count_photos(db, 'done'))} ready.")
        print(failed_photos(db), end="")


def run_app(options):
    launch.run()


def run_search(options):
    home_folder = home.get_home()
    if home_folder is None or not (home_folder / "pensieve.db").exists():
        raise PensieveError("No photos are ready yet. Use: pensieve index <folder>")
    if not are_ready(home_folder / "models"):
        raise PensieveError("The models are missing. Use: pensieve download")
    from pypensieve.search import Search  # slow to load, see above

    search = Search(home_folder)
    filters = {"count": options.count, "year": options.year, "tags": options.tag}
    if options.photo:
        title = f"Photos like {options.photo.name}"
        found = search.by_photo(options.photo.expanduser(), **filters)
    else:
        title = options.caption
        found = search.by_caption(options.caption, **filters)

    for number, photo in enumerate(found, 1):
        print(f"{number:3}  {photo.taken[:10]}  {photo.path}")
    if not found:
        print("No photos match these filters.")
    with closing(open_database(home_folder / "pensieve.db")) as db:
        if waiting := count_photos(db, "waiting"):
            print(f"{photos(waiting)} not searched yet. To prepare them: pensieve index")
    if options.open and found:
        page = home_folder / "last-search.html"
        write_page(page, title, found)
        webbrowser.open(page.as_uri())


def positive(text):
    number = int(text)
    if number < 1:
        raise ValueError
    return number


def count_photos(db, status):
    return db.execute("SELECT count(*) FROM photos WHERE status = ?", (status,)).fetchone()[0]


def failed_photos(db, most=10):
    """The photos that could not be read, and why."""
    count = count_photos(db, "failed")
    if not count:
        return ""
    rows = db.execute(
        "SELECT path, error FROM photos WHERE status = 'failed' ORDER BY path LIMIT ?", (most,)
    )
    lines = [f"{photos(count)} could not be read:"]
    lines += [f"  {row['path']}: {row['error']}" for row in rows]
    if count > most:
        lines.append(f"  and {count - most:,} more")
    return "\n".join(lines) + "\n"


def show_line(text):
    """Replace the current line on the screen. Writes nothing to a log file."""
    if sys.stdout.isatty():
        print(f"\r{text:<79}", end="" if text else "\r", flush=True)


def show_count(count):
    if count % 100 == 0:
        show_line(photos(count))


def show_time_left(done, total, left):
    time_left = f"{duration(left)} left"
    if done < 5:  # too early to tell
        time_left = "measuring the speed..."
    show_line(f"{done:,} of {total:,} photos ({done / total:.0%})  {time_left}")
    if done % 100 == 0 and not sys.stdout.isatty():
        print(f"{done:,} of {total:,} photos", flush=True)


def main(arguments=None):
    parser = argparse.ArgumentParser(
        prog="pensieve", description="A private photo library that runs on your own computer."
    )
    parser.add_argument("--version", action="version", version=f"pensieve {__version__}")
    commands = parser.add_subparsers(title="commands")  # without one, the app starts
    parser.set_defaults(run=run_app)

    command = commands.add_parser("scan", help="count the photos in a folder by year")
    command.add_argument("folder", type=Path)
    command.set_defaults(run=run_scan)

    command = commands.add_parser("download", help="download the models (1.3 GB, once)")
    command.add_argument("--folder", help="where Pensieve keeps its files")
    command.set_defaults(run=run_download)

    command = commands.add_parser("index", help="prepare your photos for browsing and search")
    command.add_argument("folder", nargs="?", help="your photo folder; needed only the first time")
    command.set_defaults(run=run_index)

    command = commands.add_parser("search", help="find photos by caption or by example photo")
    what = command.add_mutually_exclusive_group(required=True)
    what.add_argument("caption", nargs="?", help='what to look for, such as "dog on a beach"')
    what.add_argument("--photo", type=Path, help="find photos like this one")
    command.add_argument("--year", type=positive, help="only photos from this year")
    command.add_argument("--tag", action="append", default=[], help="only photos with this tag")
    command.add_argument("--count", type=positive, default=12, help="how many photos (12)")
    command.add_argument("--open", action="store_true", help="show the photos in the browser")
    command.set_defaults(run=run_search)

    options = parser.parse_args(arguments)
    try:
        options.run(options)
    except PensieveError as error:
        print(f"\n{error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Run the command again to continue.", file=sys.stderr)
        return 130
    return 0
