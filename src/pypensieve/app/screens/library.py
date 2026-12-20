"""The state of the library: progress, pause and continue, and photos with problems."""

from contextlib import closing

import streamlit as st

from pypensieve import background
from pypensieve.app.text import duration, plain
from pypensieve.database import open_database
from pypensieve.home import get_home, looks_synced
from pypensieve.library import count_photos, problems
from pypensieve.models import are_ready

MOST = 100  # photos with problems in the list


def show_progress(state):
    """What is happening now, or how the last run ended."""
    step = state["step"]
    if state["pausing"]:
        st.info("Pausing. The photo that is being prepared is finished first...")
    elif step == "starting":
        st.progress(0.0, "Starting...")
    elif step == "listing":
        st.progress(0.0, f"Looking for photos: {state['count']:,} found")
    elif step == "checking":
        st.progress(state["done"] / state["total"], "Checking the models...")
    elif step == "downloading":
        text = f"{state['done'] / 1e6:,.0f} of {state['total'] / 1e6:,.0f} MB"
        left = f", {duration(state['left'])} left" if state["left"] is not None else ""
        st.progress(state["done"] / state["total"], f"Downloading the models, once: {text}{left}")
    elif step == "loading":
        st.progress(0.0, "Loading the models...")
    elif step == "photos":
        early = state["done"] < 5
        left = "measuring the speed..." if early else f"{duration(state['left'])} left"
        text = f"Preparing photos: {state['done']:,} of {state['total']:,}, {left}"
        st.progress(state["done"] / state["total"], text)
    elif step == "elsewhere":
        st.info("Pensieve is indexing in another window.")
    elif step == "paused":
        st.info("Paused. Everything that was finished is kept.")
    elif step == "stopped":
        st.warning("Indexing was interrupted. Everything that was finished is kept.")
    elif step == "failed":
        st.error(plain(state["error"]))
    elif step == "finished":
        st.success(
            f"Up to date. Last time: {state['new']:,} new, {state['changed']:,} changed and "
            f"{state['removed']:,} removed photos."
        )


def show_button(home, state, waiting):
    if state["step"] == "elsewhere":
        return
    if state["running"]:
        st.button("Pause", on_click=background.pause, args=(home,), disabled=state["pausing"])
        st.caption(
            "You can search the finished photos meanwhile, or close this browser tab. Closing "
            "Pensieve in the terminal pauses the work."
        )
        return
    unfinished = waiting or state["step"] in ("paused", "stopped", "failed")
    unfinished = unfinished or not are_ready(home / "models")
    label = "Continue" if unfinished else "Look for new and changed photos"
    st.button(label, type="primary", on_click=background.start, args=(home,))


def show_status(home):
    """This part refreshes itself while the worker is busy."""
    state = background.read(home)
    with closing(open_database(home / "pensieve.db")) as db:
        ready, waiting, failed = count_photos(db)
    now = (state["running"], state["step"] in background.OVER, ready > 0)
    before = st.session_state.get("status", now)
    st.session_state.status = now
    if now != before:  # it began or ended: the rest of the page must change too
        st.rerun()
    for column, name, count in zip(
        st.columns(3),
        ("Ready", "Not prepared yet", "Could not be read"),
        (ready, waiting, failed),
        strict=True,
    ):
        column.metric(name, f"{count:,}")
    show_progress(state)
    show_button(home, state, waiting)


def show_problems(home):
    with closing(open_database(home / "pensieve.db")) as db:
        rows = problems(db, MOST)
        failed = count_photos(db)[2]
    if rows:
        with st.expander(f"Photos that could not be read ({failed:,})"):
            st.write("They are tried again every time Pensieve looks for new photos.")
            for path, error in rows:
                st.write(f"**{plain(path)}**: {plain(error or 'unknown problem')}")
            if failed > len(rows):
                st.write(f"And {failed - len(rows):,} more.")
    closed = background.read_file(home).get("closed")
    if closed:
        with st.expander(f"Skipped folders ({len(closed):,})"):
            st.write("No permission, or an Apple Photos library.")
            for path in closed:
                st.write(plain(path))


def show_folders(home):
    with closing(open_database(home / "pensieve.db")) as db:
        folder = db.execute("SELECT path FROM libraries").fetchone()["path"]
    st.caption("Your photo folder")
    st.code(folder, language=None)
    st.caption("Pensieve's own files")
    st.code(str(home), language=None)
    if looks_synced(home):
        st.warning("Pensieve's folder looks cloud-synced. That could damage the database.")


def main():
    home = get_home()
    busy = background.read(home)["running"]
    st.fragment(show_status, run_every=1 if busy else None)(home)
    show_problems(home)
    show_folders(home)


main()
