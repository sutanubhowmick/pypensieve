"""Select photos on any screen and copy them to a folder."""

from contextlib import closing
from pathlib import Path

import streamlit as st

from pypensieve.app.folders import HELP, full_path
from pypensieve.app.text import plain
from pypensieve.copying import copy_photos
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.files import open_folder
from pypensieve.library import find_photos


def selected():
    """The numbers of the selected photos, in the order they were chosen."""
    return st.session_state.setdefault("selected", [])


def toggle(photo_id):
    chosen = selected()
    if photo_id in chosen:
        chosen.remove(photo_id)
    else:
        chosen.append(photo_id)


def select_all(ids):
    chosen = selected()
    chosen.extend([photo_id for photo_id in ids if photo_id not in chosen])


def clear():
    st.session_state.selected = []


def show_checkbox(photo_id):
    # Our own list decides: Streamlit forgets a checkbox that is not on the screen.
    key = f"select-{photo_id}"
    st.session_state[key] = photo_id in selected()
    st.checkbox("Select", key=key, on_change=toggle, args=(photo_id,))


def ask_to_copy():
    st.session_state.copying = True
    st.session_state.pop("copied", None)


def show_bar(home):
    """What is selected, always visible at the bottom of the window."""
    number = len(selected())
    if number:
        with st.bottom.container(horizontal=True, vertical_alignment="center"):
            st.write(f"{number:,} selected")
            st.button("Copy to a folder", type="primary", on_click=ask_to_copy)
            st.button("Clear selection", on_click=clear)
    if st.session_state.pop("copying", False):  # only right after the click
        show_copy(home)


def show_result(result):
    st.success(f"{result.copied:,} copied.")
    if result.already_there:
        st.write(f"{result.already_there:,} were already there.")
    if result.missing:
        st.warning(f"{len(result.missing):,} originals could not be read:")
        for path in result.missing[:20]:
            st.write(plain(str(path)))


def copy(home, text):
    folder = full_path(text, "a folder for the copies")
    with closing(open_database(home / "pensieve.db")) as db:
        photos = find_photos(db, home, selected())
        library = db.execute("SELECT path FROM libraries").fetchone()["path"]
    bar = st.progress(0.0, "Copying...")
    try:
        result = copy_photos(
            [photo.path for photo in photos],
            folder,
            forbidden=(library, home),
            progress=lambda done, total: bar.progress(done / total, f"{done:,} of {total:,}"),
        )
    except PensieveError:
        bar.empty()  # only the message should stay
        raise
    bar.empty()
    return folder, result


@st.dialog("Copy to a folder")
def show_copy(home):
    try:
        if "copied" not in st.session_state:
            with st.form("copy", border=False):
                st.write(f"Copy {len(selected()):,} selected. The originals stay where they are.")
                text = st.text_input(
                    "Folder for the copies (created if it does not exist)",
                    value=str(Path.home() / "Desktop" / "Pensieve copies"),
                    key="copy-folder",
                    help=HELP,
                    persist_state="session",
                )
                if not st.form_submit_button("Copy", type="primary"):
                    return
            st.session_state.copied = copy(home, text)
            st.rerun(scope="fragment")
        folder, result = st.session_state.copied
        show_result(result)
        if st.button("Open the folder"):
            open_folder(folder)
        if st.button("Done", type="primary"):
            clear()
            st.rerun()
    except PensieveError as error:
        st.error(plain(str(error)))
