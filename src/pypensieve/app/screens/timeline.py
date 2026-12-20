"""Browse the photos by year and month."""

import calendar
from contextlib import closing

import streamlit as st

from pypensieve.app.grid import show_grid
from pypensieve.database import open_database
from pypensieve.home import get_home
from pypensieve.library import taken_in


def main():
    home = get_home()
    years = st.session_state.months
    if not years:
        st.info("None of your photos has a date.")
        return
    year = st.pills(
        "Year",
        list(years),
        default=next(iter(years)),
        required=True,
        format_func=lambda year: f"{year} ({sum(years[year].values()):,})",
        key="year",
        persist_state="session",
    )
    months = years[year]
    month = st.pills(
        "Month (choose none for the whole year)",
        list(months),
        format_func=lambda month: f"{calendar.month_abbr[month]} ({months[month]:,})",
        key=f"month-{year}",
        persist_state="session",
    )
    with closing(open_database(home / "pensieve.db")) as db:
        ids = taken_in(db, year, month)
    st.subheader(f"{calendar.month_name[month]} {year}" if month else str(year))
    st.write("Newest photos first.")
    show_grid(home, ids, ("timeline", year, month))


main()
