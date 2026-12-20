"""The frame around all screens. Streamlit runs this file again after every click."""

from contextlib import closing

import streamlit as st

from pypensieve.app.selection import show_bar
from pypensieve.app.text import plain
from pypensieve.database import open_database
from pypensieve.errors import PensieveError
from pypensieve.home import get_home
from pypensieve.library import count_by_month, count_by_tag, count_photos

WELCOME = st.Page("screens/welcome.py", title="Welcome", default=True)
LIBRARY = st.Page("screens/library.py", title="Library")
SCREENS = [
    st.Page("screens/search.py", title="Search", default=True),
    st.Page("screens/timeline.py", title="Timeline"),
    st.Page("screens/tags.py", title="Tags"),
    LIBRARY,
]


def start_at_the_top():
    """Streamlit keeps the scroll position of the last screen, and has no command to change it."""
    st.session_state.opened = st.session_state.get("opened", 0) + 1  # new text, so it runs again
    script = "document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0, 0)"
    st.html(
        f"<script>/* {st.session_state.opened} */ {script}</script>", unsafe_allow_javascript=True
    )


def has_library():
    """True if a photo folder was chosen."""
    home = get_home()
    if home is None or not (home / "pensieve.db").exists():
        return False
    with closing(open_database(home / "pensieve.db")) as db:
        return db.execute("SELECT 1 FROM libraries").fetchone() is not None


def prepare(screen):
    """Read what the photo screens need, and show how many photos are ready."""
    with closing(open_database(get_home() / "pensieve.db")) as db:
        ready, waiting, _ = count_photos(db)
        # The years and tags to choose from are read again only when another screen opens.
        # If they changed while someone is choosing, Streamlit could forget the choice.
        if st.session_state.get("screen") != screen.title or "tags" not in st.session_state:
            st.session_state.months = count_by_month(db)
            st.session_state.tags = count_by_tag(db)
    if screen is LIBRARY:  # it shows the numbers itself
        return
    if not ready:
        if not st.session_state.get("guided"):  # once, then the user may look around
            st.session_state.guided = True
            st.switch_page(LIBRARY)
        raise PensieveError("No photos are ready yet. The Library screen shows the progress.")
    text = f"{ready:,} photos ready."
    if waiting:
        text += f" {waiting:,} are not prepared yet."
    st.caption(text)


def main():
    st.set_page_config(page_title="Pensieve", layout="wide")
    problem, chosen = None, False
    try:
        chosen = has_library()
    except PensieveError as error:
        problem = error
    screen = st.navigation(SCREENS if chosen else [WELCOME], position="top")
    st.title("Pensieve")
    try:
        if problem:
            raise problem
        is_new = st.session_state.get("screen") != screen.title
        if chosen:
            prepare(screen)
        st.session_state.screen = screen.title
        screen.run()
        if chosen and screen is not LIBRARY:
            show_bar(get_home())
        if is_new:
            start_at_the_top()
    except PensieveError as error:
        st.error(plain(str(error)))


main()
