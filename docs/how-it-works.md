# How it works

This page is a summary. The [white paper](paper/index.md) explains the ideas from the start, with
pictures and simple maths.

## Preparing a photo

Each photo is read once, by two models:

- **RAM++** gives a score for each of 4,585 tags. The tags above their threshold are shown in the
  app, and all the scores together are used to find photos like an example.
- **CLIP** turns the photo into a list of numbers that can be compared with a caption.

Pensieve saves both, with the date and a small preview, as soon as the photo is finished. That is
why the work can stop at any moment.

## Searching

- **Caption:** CLIP rates how well every photo fits the caption. If the caption contains tags that
  Pensieve knows, such as *dog* and *beach*, the photos' scores for those tags count equally.
- **Example photo:** the example gets its own tag scores, which are compared with the scores of
  your photos. Only the RAM++ scores are used.

In a library of 25,000 photos, a caption search took about 0.1 seconds on an Apple M1 Mac with
8 GB of memory. The first search takes a few seconds longer, because the models are loaded.

## The files

| In the Pensieve folder | What it is |
|---|---|
| `models/` | the models, 1.3 GB |
| `pensieve.db` | an SQLite database with dates, tags and search data |
| `thumbnails/` | a small preview of every photo |
| `search-cache/` | a copy of the search data for speed, rebuilt when needed |

## Smaller models, same results

Both models run with [ONNX Runtime](https://onnxruntime.ai/) on the processor, so no graphics card
is needed. RAM++ is stored in 8-bit, which makes it smaller and faster. We compared it with the
full version on 1,006 photos: 98 to 99 percent of the photos in the top 10 results were the same.

## The app

The app is made with [Streamlit](https://streamlit.io/). Streamlit runs its script again after
every click, so the long work happens in a separate program. That is also why it goes on when you
close the browser tab.
