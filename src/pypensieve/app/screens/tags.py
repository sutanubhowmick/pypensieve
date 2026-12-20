"""Browse the photos by tag."""

from contextlib import closing

import streamlit as st

from pypensieve.app.grid import show_grid
from pypensieve.app.text import plain
from pypensieve.database import open_database
from pypensieve.home import get_home
from pypensieve.library import tagged

MOST = 60  # tags shown at a time


def main():
    home = get_home()
    tags = st.session_state.tags
    words = st.text_input(
        "Find a tag", placeholder="dog", live=True, key="tag-filter", persist_state="session"
    )
    matches = [name for name in tags if words.strip().lower() in name.lower()]
    if not matches:
        st.info("None of your photos has a tag like this.")
        return
    text = f"{len(matches):,} tags"
    if len(matches) > MOST:
        text = f"The {MOST} most common of {len(matches):,} tags. Type above to find the others."
    name = st.pills(
        text,
        matches[:MOST],
        format_func=lambda name: f"{plain(name)} ({tags[name]:,})",
        key="tag",
        persist_state="session",
    )
    if name is None:
        return
    with closing(open_database(home / "pensieve.db")) as db:
        ids = tagged(db, name)
    st.subheader(plain(name))
    st.write("Newest photos first.")
    show_grid(home, ids, ("tag", name))


main()
