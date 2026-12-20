"""A simple page with search results, until the app has its own screens."""

from html import escape

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>
body {{ font: 15px system-ui, sans-serif; margin: 24px; }}
main {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }}
figure {{ margin: 0; }}
img {{ width: 100%; height: 220px; object-fit: contain; background: #eee; }}
figcaption {{ overflow-wrap: anywhere; }}
</style></head><body><h1>{title}</h1><main>
{photos}
</main></body></html>
"""
PHOTO = """<figure><a href="{path}"><img src="{thumbnail}" alt=""></a>
<figcaption>{number}. {taken} {name}</figcaption></figure>"""


def write_page(path, title, found):
    photos = [
        PHOTO.format(
            path=escape(photo.path.as_uri()),
            thumbnail=escape(photo.thumbnail.as_uri()),
            number=number,
            taken=photo.taken[:10],
            name=escape(photo.path.name),
        )
        for number, photo in enumerate(found, 1)
    ]
    page = PAGE.format(title=escape(title), photos="\n".join(photos))
    path.write_text(page, encoding="utf-8")
