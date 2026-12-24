# Pensieve

Pensieve finds your photos when you describe them. Type "dog on a beach", or give it a photo
like the one you are looking for. It runs on your own computer, and your photos are never
uploaded, changed or moved.

![Searching a photo library for "dog in the forest"](images/search.jpg)

## Install

You need Python 3.11, 3.12, 3.13 or 3.14, and [pipx](https://pipx.pypa.io/stable/how-to/install-pipx.html):

```bash
pipx install --python python3.14 pypensieve
```

On Windows, write `--python 3.14`. [Install](install.md) explains each step for Mac, Windows and
Linux, including Python and pipx.

## In thirty seconds

```bash
pensieve
```

The app opens in your browser and asks for your photo folder. It downloads its models once
(1.3 GB), then prepares your photos in the background, the newest first. You can search the
photos that are ready while it works on the rest.

## Where next

- [Install](install.md): Python, pipx and Pensieve, step by step.
- [Getting started](getting-started.md): download the models, prepare your photos, first search.
- [Using the app](app.md): search, timeline, tags, copying photos.
- [Command line](command-line.md): the same without a browser.
- [Problems and limits](problems.md): what it cannot do, and what to try when it goes wrong.
- [How it works](how-it-works.md): the models, the database, speed and accuracy.
- [White paper](paper/index.md): the ideas behind Pensieve, explained from the start.
- [Privacy](privacy.md): what is stored, and when the internet is used.

## Credits

Pensieve uses two published models:

- **RAM++** recognizes what is in a photo: X. Huang et al., "Open-Set Image Tagging with
  Multi-Grained Text Supervision" (2023). [arXiv:2310.15200](https://arxiv.org/abs/2310.15200)
- **CLIP** connects photos and captions: A. Radford et al., "Learning Transferable Visual Models
  From Natural Language Supervision" (2021). [arXiv:2103.00020](https://arxiv.org/abs/2103.00020)

This is an independent project. It is not affiliated with or endorsed by Warner Bros. or
J.K. Rowling.
