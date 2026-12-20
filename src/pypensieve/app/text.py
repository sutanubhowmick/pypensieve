"""Small helpers for texts on the screen."""

import re


def plain(text):
    """File names are not Markdown: show * and _ as they are."""
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|$:~])", r"\\\1", text)


def duration(seconds):
    """For example "about 2 h 05 min"."""
    minutes = round(seconds / 60)
    if minutes >= 60:
        return f"about {minutes // 60} h {minutes % 60:02} min"
    return f"about {minutes} min" if minutes else "less than a minute"
