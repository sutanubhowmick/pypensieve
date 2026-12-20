"""Download and index in a process of its own, so that closing the browser does not stop it.

The worker and the app talk through two small files in the Pensieve folder: the worker writes
its progress to one, and the app creates the other to ask for a pause.
"""

import json
import os
import subprocess
import sys
import time
import traceback
from contextlib import closing
from pathlib import Path

from pypensieve import models
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.index import is_locked, list_photos, only_one, open_library, process_photos

STATE = "indexing.json"
PAUSE = "indexing.pause"
LOG = "indexing.log"  # only for problems
OVER = ("finished", "paused", "failed")
OFTEN = 0.3  # seconds between two progress reports
START = 30  # seconds a new worker may need before it has the lock


class Paused(Exception):
    pass


# For the app


def start(home):
    """Start the worker, unless something is indexing already."""
    if read(home)["running"]:
        return
    (home / PAUSE).unlink(missing_ok=True)
    write(home, "starting")
    # -P: never import files from the folder where the user happens to be
    command = [sys.executable, "-P", "-m", "pypensieve.background", str(home)]
    with (home / LOG).open("w", encoding="utf-8") as log:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log)


def pause(home):
    """Ask the worker to stop after the photo it is working on."""
    (home / PAUSE).touch()


def read(home):
    """What the worker is doing. `step` is None before the first run."""
    state = read_file(home)
    locked = is_locked(home)
    if locked and state["step"] in (None, *OVER):  # perhaps it ends at this very moment
        time.sleep(0.2)
        state, locked = read_file(home), is_locked(home)
    if locked and state["step"] in (None, *OVER):
        state = {"step": "elsewhere"}  # `pensieve index` in a terminal
    elif not locked and state["step"] not in (None, *OVER):
        young = state["step"] == "starting" and time.time() - state["time"] < START
        if not young:
            state["step"] = "stopped"  # for example, the computer was switched off
    state["running"] = state["step"] not in (None, "stopped", *OVER)
    state["pausing"] = state["running"] and (home / PAUSE).exists()
    return state


def read_file(home):
    try:
        return json.loads((home / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"step": None}


def forget(home):
    """Remove the last report, because another program starts indexing."""
    (home / STATE).unlink(missing_ok=True)


# For the worker


def write(home, step, **numbers):
    """Replace the report in one go, so that the app never reads half of it."""
    new = home / f"{STATE}.new"
    new.write_text(json.dumps({"step": step, "time": time.time(), **numbers}), encoding="utf-8")
    for _ in range(20):
        try:
            os.replace(new, home / STATE)
            return
        except PermissionError:  # Windows, while the app is reading it
            time.sleep(0.05)


class Report:
    """Pass the progress on, and stop when the app asks for a pause."""

    def __init__(self, home):
        self.home = home
        self.step, self.written = None, 0

    def __call__(self, step, **numbers):
        if (self.home / PAUSE).exists():
            raise Paused
        now = time.monotonic()
        if step != self.step or now - self.written > OFTEN:
            self.step, self.written = step, now
            write(self.home, step, **numbers)


class DownloadReport:
    """One progress for all model files together."""

    def __init__(self, report):
        self.report = report
        self.have = {}
        self.total = sum(model.size for model in models.MODELS)
        self.begin = None

    def __call__(self, name, step, done, size):
        self.have[name] = done
        have = sum(self.have.values())
        now = time.monotonic()
        if step == "checking":
            self.report("checking", done=have, total=self.total)
            return
        if self.begin is None:
            self.begin = now, have
        seconds, fresh = now - self.begin[0], have - self.begin[1]
        left = (self.total - have) * seconds / fresh if seconds > 2 and fresh > 0 else None
        self.report("downloading", done=have, total=self.total, left=left)


def work(home):
    """List the photos, get the models and prepare every waiting photo."""
    report = Report(home)
    thumbnails = home / "thumbnails"
    with closing(open_database(home / "pensieve.db")) as db:
        library_id, folder = open_library(db, None, home)
        report("listing", count=0)
        result = list_photos(
            db, library_id, folder, thumbnails, lambda count: report("listing", count=count)
        )
        if not models.are_ready(home / "models"):
            models.download_models(home / "models", DownloadReport(report))
        report("loading")
        # Imported here because it is slow to load.
        from pypensieve.tagger import Tagger

        process_photos(
            db,
            library_id,
            folder,
            thumbnails,
            Tagger(home / "models"),
            lambda done, total, left: report("photos", done=done, total=total, left=left),
        )
    return {
        "new": result.new,
        "changed": result.changed,
        "removed": result.removed,
        "closed": [str(path) for path in result.closed],
    }


def main(arguments=None):
    home = Path((arguments or sys.argv[1:])[0])
    with only_one(home):  # without the lock, the report belongs to somebody else
        try:
            write(home, "finished", **work(home))
        except (Paused, KeyboardInterrupt):  # Ctrl+C closes the app and pauses the worker
            write(home, "paused")
        except PensieveError as error:
            write(home, "failed", error=str(error))
        except Exception as error:
            traceback.print_exc()
            write(home, "failed", error=f"{error}\nThe details are in {home / LOG}")


if __name__ == "__main__":
    main()
