"""Search by caption or by example photo.

Streamlit runs this file again after every click, so slow things are kept between runs: the
models in `cache_resource`, the results in `session_state`. The form makes sure that typing
alone does not start a search.
"""

import streamlit as st

from pypensieve.app.grid import show_grid
from pypensieve.app.text import plain
from pypensieve.errors import PensieveError
from pypensieve.home import get_home
from pypensieve.models import are_ready
from pypensieve.search import Search

MOST = 300  # photos per search
TYPES = ["jpg", "jpeg", "png", "webp", "heic", "heif"]
KEEP = {"persist_state": "session"}  # remember the choice when another screen is opened


@st.cache_resource(show_spinner=False)
def engine(home):
    """One search engine for all browser tabs: the models are loaded only once."""
    return Search(home)


def search_form():
    """The search box and filters. Returns the search to do, or None."""
    tags = st.session_state.tags
    kinds = ["Caption", "Example photo"]
    kind = st.radio("Search by", kinds, horizontal=True, key="kind", **KEEP)
    with st.form("search"):
        if kind == "Caption":
            query = st.text_input(
                "What are you looking for?", placeholder="dog on a beach", key="caption", **KEEP
            )
        else:
            query = st.file_uploader(
                "Find photos like this one (it stays on your computer)", type=TYPES
            )
        left, right = st.columns([1, 3])
        year = left.selectbox(
            "Year",
            list(st.session_state.months),
            index=None,
            placeholder="Any year",
            key="search-year",
            **KEEP,
        )
        names = right.multiselect(
            "Tags (a photo must have all of them)",
            list(tags),
            format_func=lambda name: f"{name} ({tags.get(name, 0):,})",
            placeholder="Any tag",
            key="search-tags",
            **KEEP,
        )
        if not st.form_submit_button("Search", type="primary"):
            return None
    return kind, query, {"count": MOST, "year": year, "tags": names}


def search(home, kind, query, filters):
    """The found photos and a name for the search."""
    if kind == "Caption":
        with st.spinner("Searching..."):
            return engine(home).by_caption(query, **filters), f"“{query.strip()}”"
    if query is None:
        raise PensieveError("Choose an example photo first.")
    with st.spinner("Looking at your photo. The first time takes a few seconds longer..."):
        return engine(home).by_photo(query, **filters), f"photos like {query.name}"


def main():
    home = get_home()
    if not are_ready(home / "models"):
        raise PensieveError("The models are missing. Open the Library screen and press Continue.")
    request = search_form()
    if request:
        st.session_state.pop("found", None)  # an error must not show the old photos
        found, title = search(home, *request)
        st.session_state.found = [photo.id for photo in found]
        st.session_state.title = title
        st.session_state.searches = st.session_state.get("searches", 0) + 1
    if "found" not in st.session_state:
        return
    if not st.session_state.found:
        st.info("No photos match these filters.")
        return
    st.subheader(f"Results for {plain(st.session_state.title)}")
    st.write(
        "Sorted by similarity to your search: the most similar photos come first, "
        "the least similar last."
    )
    show_grid(home, st.session_state.found, ("search", st.session_state.searches))


main()
