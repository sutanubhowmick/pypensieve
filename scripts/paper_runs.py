"""Run Pensieve on the demo photos and save every number that the white paper shows.

    python scripts/paper_runs.py <folder with the 60 demo photos> <Pensieve folder with the models>

The photos are listed on the documentation's "Photo credits" page.  The script uses the same
code as the app and prepares the photos in a temporary folder.  It takes about two minutes and
writes ``paper-runs/demo.npz``.
"""

from __future__ import annotations

import argparse
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np

from pypensieve.captions import CaptionReader
from pypensieve.database import open_database
from pypensieve.index import (
    list_photos,
    open_library,
    open_photo,
    process_photos,
)
from pypensieve.search import Search
from pypensieve.tagger import Tagger, load_tags

CAPTIONS = (
    "a bicycle in the snow",
    "a sleeping cat",
    "a red car",
    "city skyline at night",
    "sunset at the beach",
    "a dog",
    "a dog in the water",
    "a cup of coffee",
    "a garden with flowers",
    "a train station",
    "a palm tree",
    "a mountain lake",
    "a mountain lake at night",
    "a city",
    "a city, but not at night",
    "a photo without a dog",
    "two dogs",
    "a truck full of dogs",
    "happy",
    "puppy",
    "a velocipede in a blizzard",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("pensieve", type=Path)
    parser.add_argument("--out", type=Path, default=Path("paper-runs"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)

    models = args.pensieve.expanduser() / "models"
    names, limits = load_tags()
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder).resolve()
        (home / "models").symlink_to(models.resolve())
        (home / "thumbnails").mkdir()
        with closing(open_database(home / "pensieve.db")) as db:
            library, photos = open_library(db, args.photos, home)
            list_photos(db, library, photos, home / "thumbnails")
            process_photos(
                db,
                library,
                photos,
                home / "thumbnails",
                Tagger(models),
                lambda done, total, left: print(f"photo {done} of {total}", flush=True),
            )
            rows = db.execute(
                "SELECT id, path, scores, vector FROM photos JOIN features ON photo_id = id "
                "ORDER BY id"
            ).fetchall()
        files = [row["path"] for row in rows]
        saved = {
            "files": np.array(files),
            "scores": np.array([np.frombuffer(row["scores"], "<f2") for row in rows], np.float32),
            "vectors": np.array([np.frombuffer(row["vector"], "<f2") for row in rows], np.float32),
            # Tiny versions, to compare photos by their colours alone.
            "pixels": np.array(
                [np.asarray(open_photo(photos / f).resize((32, 32)), np.float32) for f in files]
            ),
            "limits": limits,
            "tags": np.array(names),
        }

        search = Search(home)
        reader = CaptionReader(models)
        saved["captions"] = np.array(CAPTIONS)
        saved["caption_vectors"] = np.array([reader.vector(caption) for caption in CAPTIONS])
        for i, caption in enumerate(CAPTIONS):
            saved[f"caption_tags_{i}"] = np.array(reader.find_tags(caption))
            found = search.by_caption(caption, count=60)
            saved[f"caption_order_{i}"] = np.array(
                [files.index(p.path.relative_to(photos).as_posix()) for p in found]
            )
        orders = []
        for scores in saved["scores"]:
            found = search.by_scores(scores, count=60)
            orders.append([files.index(p.path.relative_to(photos).as_posix()) for p in found])
        saved["photo_orders"] = np.array(orders)
    np.savez_compressed(args.out / "demo.npz", **saved)
    print(f"saved {args.out / 'demo.npz'}")


if __name__ == "__main__":
    main()
