"""The first visit: choose the folders and start."""

from contextlib import closing
from pathlib import Path

import streamlit as st

from pypensieve import background, home
from pypensieve.app.folders import HELP, full_path
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.index import open_library


def begin(photos, own):
    """Check both folders, remember them and start the worker."""
    photos = full_path(photos, "your photo folder")
    if not photos.is_dir():
        raise PensieveError(f"Photo folder not found: {photos}")
    folder = home.get_home()
    if folder is None:
        own = full_path(own, "the Pensieve folder")
        if home.looks_synced(own) and st.session_state.get("synced") != str(own):
            st.session_state.synced = str(own)
            raise PensieveError(
                f"{own} looks like a cloud-synced folder. That would upload several GB and "
                "could damage the database. Choose another folder, or press Start again to use "
                "it anyway."
            )
        folder = home.set_home(own)
    with closing(open_database(folder / "pensieve.db")) as db:
        open_library(db, photos, folder)
    background.start(folder)


def main():
    st.header("Welcome")
    st.write(
        "Find your photos by describing them. Everything happens on this computer: your photos "
        "are never uploaded, changed or moved."
    )
    folder = home.get_home()
    with st.form("welcome"):
        photos = st.text_input(
            "Your photo folder (subfolders are included)",
            placeholder=str(Path.home() / "Pictures"),
            help=HELP,
        )
        own = None
        if folder is None:
            own = st.text_input(
                "Where should Pensieve keep its own files?",
                value=str(home.DEFAULT),
                help="A new or empty folder for the models, the database and small previews. "
                "Not your photo folder, and not a cloud-synced folder.",
            )
        else:
            st.caption("Pensieve keeps its own files in")
            st.code(str(folder), language=None)
        st.write(
            "Pensieve first downloads its models (1.3 GB, only once). Then it looks at every "
            "photo, which can take hours for a large collection. You can pause at any time and "
            "search the photos that are ready."
        )
        if not st.form_submit_button("Start", type="primary"):
            return
    begin(photos, own)
    st.rerun()


main()
