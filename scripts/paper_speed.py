"""Time the searches in libraries of 1,000 to 100,000 photos.

    python scripts/paper_speed.py <Pensieve folder with the models>

The libraries hold random numbers instead of real photos: the time depends on how many numbers
there are, not on what they say.  The script needs 2 GB of free disk space for a minute or two
and writes ``paper-runs/speed.json``.
"""

from __future__ import annotations

import argparse
import json
import platform
import tempfile
import time
from contextlib import closing
from pathlib import Path

import numpy as np

from pypensieve.database import open_database
from pypensieve.search import Search
from pypensieve.tagger import load_tags

SIZES = (1_000, 5_000, 10_000, 25_000, 50_000, 100_000)
CAPTIONS = (
    "a bicycle in the snow",
    "a sleeping cat",
    "a red car",
    "city skyline at night",
    "sunset at the beach",
    "a dog in the water",
    "a cup of coffee",
    "a garden with flowers",
    "a train station",
    "a palm tree",
    "a mountain lake at night",
    "a truck full of dogs",
    "two people hiking in the mountains",
    "a child playing in the snow",
    "a birthday cake with candles",
    "an old man playing the guitar",
    "a boat on a river",
    "a bridge in the fog",
    "a bowl of soup",
    "a horse in a field",
)


def add_photos(db, first, last, rng):
    for start in range(first, last, 5_000):
        ids = range(start + 1, min(start + 5_000, last) + 1)
        scores = rng.random((len(ids), 4585), np.float32).astype("<f2")
        vectors = rng.normal(0, 512**-0.5, (len(ids), 512)).astype("<f2")
        with db:
            db.executemany(
                "INSERT INTO photos (id, library_id, path, size, modified, taken, status) "
                "VALUES (?, 1, ?, 1, 1, '2020-01-01 00:00:00', 'done')",
                [(i, f"{i}.jpg") for i in ids],
            )
            db.executemany(
                "INSERT INTO features VALUES (?, ?, ?)",
                [
                    (i, s.tobytes(), v.tobytes())
                    for i, s, v in zip(ids, scores, vectors, strict=True)
                ],
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pensieve", type=Path)
    parser.add_argument("--out", type=Path, default=Path("paper-runs"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)

    rng = np.random.default_rng(0)
    results = {"computer": platform.platform(), "sizes": []}
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder).resolve()
        (home / "models").symlink_to((args.pensieve.expanduser() / "models").resolve())
        search, reading = Search(home), [0.0]

        def timed(function):
            def run(text):
                start = time.perf_counter()
                answer = function(text)
                reading[0] += time.perf_counter() - start
                return answer

            return run

        reader = search.reader
        reader.vector("warm up")
        reader.vector = timed(reader.vector)  # `find_tags` uses it too, for unknown words

        with closing(open_database(home / "pensieve.db")) as db:
            with db:
                db.execute("INSERT INTO libraries VALUES (1, '/')")
                db.executemany("INSERT INTO tags VALUES (?, ?)", enumerate(load_tags()[0]))
            before = 0
            for size in SIZES:
                add_photos(db, before, size, rng)
                before = size
                search.by_caption("warm up")  # writes the search data
                search.by_scores(rng.random(4585, np.float32))
                captions, read, photos = [], [], []
                for caption in CAPTIONS:
                    reading[0] = 0.0
                    start = time.perf_counter()
                    search.by_caption(caption, count=24)
                    captions.append(time.perf_counter() - start)
                    read.append(reading[0])
                for _ in CAPTIONS:
                    scores = rng.random(4585, np.float32)
                    start = time.perf_counter()
                    search.by_scores(scores, count=24)
                    photos.append(time.perf_counter() - start)
                row = {
                    "photos": size,
                    "caption_ms": 1000 * np.median(captions),
                    "caption_worst_ms": 1000 * max(captions),
                    "reading_ms": 1000 * np.median(read),
                    "comparing_ms": 1000 * np.median(np.subtract(captions, read)),
                    "photo_ms": 1000 * np.median(photos),
                    "photo_worst_ms": 1000 * max(photos),
                }
                results["sizes"].append(row)
                print({key: round(float(value), 1) for key, value in row.items()}, flush=True)
    (args.out / "speed.json").write_text(json.dumps(results, indent=1, default=float))


if __name__ == "__main__":
    main()
