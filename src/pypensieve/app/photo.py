"""One photo, large, in a window on top of the search results.

Streamlit reruns only this window after a click inside it, so the results stay as they are.
"""

import io
from contextlib import closing

import numpy as np
import streamlit as st

from pypensieve.app.text import plain
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.files import open_file, show_in_folder
from pypensieve.index import open_photo
from pypensieve.library import find_photos

WIDTH, HEIGHT = 900, 600  # the largest size on the screen
SHARP = 2  # image pixels per screen pixel, for sharp displays


@st.cache_data(max_entries=20, show_spinner=False)
def large_view(path, modified):
    """A JPEG that every browser can show, also for HEIC. `modified` notices a changed file."""
    photo = open_photo(path)
    profile = photo.info.get("icc_profile")
    photo.thumbnail((WIDTH * SHARP, HEIGHT * SHARP))
    file = io.BytesIO()
    photo.save(file, "JPEG", quality=90, icc_profile=profile)
    return file.getvalue(), photo.width, photo.height


def load_details(db, photo_id):
    """What the database knows about the photo, with its strongest tags first."""
    row = db.execute(
        "SELECT taken, taken_from, width, height, size, scores FROM photos "
        "JOIN features ON photo_id = id WHERE id = ?",
        (photo_id,),
    ).fetchone()
    if row is None:
        return None, []
    scores = np.frombuffer(row["scores"], "<f2")
    tags = db.execute(
        "SELECT id, name FROM photo_tags JOIN tags ON tags.id = tag_id WHERE photo_id = ?",
        (photo_id,),
    ).fetchall()
    return row, [tag["name"] for tag in sorted(tags, key=lambda tag: -scores[tag["id"]])]


def show_image(photo):
    try:
        data, width, height = large_view(str(photo.path), photo.path.stat().st_mtime_ns)
    except Exception:  # moved, damaged, or on a drive that is not connected
        st.warning("The original photo cannot be opened.")
        if photo.thumbnail.exists():
            st.image(str(photo.thumbnail))
        return
    st.image(data, width=round(width * min(1, WIDTH / width, HEIGHT / height)))


def show_details(home, photo):
    with closing(open_database(home / "pensieve.db")) as db:
        row, tags = load_details(db, photo.id)
    st.markdown(f"**{plain(photo.path.name)}**")
    if row is None:  # it changed and waits to be prepared again
        return
    date = row["taken"][:16] if row["taken"] else "No date"
    if row["taken_from"] == "file":
        date += " (date of the file)"
    st.write(plain(date))
    if row["width"]:
        st.write(f"{row['width']:,} × {row['height']:,} pixels, {file_size(row['size'])}")
    st.caption("Folder")
    st.write(plain(str(photo.path.parent)))
    st.caption("Tags")
    st.write(plain(", ".join(tags)) or "No tags")


def file_size(size):
    return f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size / 1e3:.0f} KB"


def step(change):
    st.session_state.position += change


def show_buttons(path):
    try:
        if st.button("Open original", width="stretch"):
            open_file(path)
        if st.button("Show in folder", width="stretch"):
            show_in_folder(path)
    except PensieveError as error:
        st.error(plain(str(error)))


@st.dialog("Photo", width="large")
def show_photo(home, ids):
    position = st.session_state.position
    with closing(open_database(home / "pensieve.db")) as db:
        found = find_photos(db, home, [ids[position]])
    left, right = st.columns([3, 1])
    with left:
        if found:
            show_image(found[0])
        else:
            st.info("This photo is no longer in the library.")
    with right:
        back, forward = st.columns(2)
        back.button("Previous", on_click=step, args=(-1,), disabled=position == 0, width="stretch")
        last = position == len(ids) - 1
        forward.button("Next", on_click=step, args=(1,), disabled=last, width="stretch")
        st.caption(f"{position + 1:,} of {len(ids):,}")
        if found:
            show_buttons(found[0].path)
            show_details(home, found[0])
