"""The photo grid that all screens use."""

from contextlib import closing

import streamlit as st

from pypensieve.app.photo import show_photo
from pypensieve.app.selection import select_all, show_checkbox
from pypensieve.app.text import plain
from pypensieve.database import open_database
from pypensieve.library import find_photos

COLUMNS = 4
STEP = 24  # photos shown at first, and added by "Show more"


def show_more():
    st.session_state.shown += STEP


def open_window(photo_id):
    st.session_state.opening = photo_id


def show_grid(home, ids, what):
    """Show the photos with these numbers. `what` names the list: a new list starts at the top."""
    if st.session_state.get("grid") != what:
        st.session_state.grid = what
        st.session_state.shown = STEP
    shown = ids[: st.session_state.shown]
    st.caption(f"Showing {len(shown):,} of {len(ids):,} photos. Click a name to see it large.")
    with closing(open_database(home / "pensieve.db")) as db:
        photos = find_photos(db, home, shown)
    st.button("Select all shown", on_click=select_all, args=(shown,))
    for start in range(0, len(photos), COLUMNS):
        row = photos[start : start + COLUMNS]
        for column, photo in zip(st.columns(COLUMNS), row, strict=False):
            with column, st.container(gap="xxsmall"):
                show_small(photo)
    if len(shown) < len(ids):
        st.button("Show more", on_click=show_more)
    opening = st.session_state.pop("opening", None)  # only right after a click on a photo
    if opening in ids:
        st.session_state.position = ids.index(opening)
        show_photo(home, ids)


def show_small(photo):
    if photo.thumbnail.exists():
        st.image(str(photo.thumbnail), width="stretch")
    else:
        st.write("No preview")
    st.button(
        plain(photo.path.name),
        key=f"photo-{photo.id}",
        type="tertiary",
        help="Show this photo large",
        on_click=open_window,
        args=(photo.id,),
    )
    with st.container(horizontal=True, vertical_alignment="center"):
        show_checkbox(photo.id)
        st.caption(photo.taken[:10] if photo.taken else "No date")
