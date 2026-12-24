# Pensieve

Find your photos by describing them. Pensieve is a private photo library that runs on your own
computer: your photos are never uploaded, changed or moved.

![Searching a photo library for "dog in the forest"](https://raw.githubusercontent.com/sutanubhowmick/pypensieve/main/docs/images/search.jpg)

- **Search with a caption**, such as "dog on a beach", or with an example photo.
- **Browse** by year, month, or what is in the photos.
- **Copy** the photos you select to a folder.
- **Private:** after one download of the models (1.3 GB), it works without internet.

**[Documentation](https://sutanubhowmick.github.io/pypensieve/)**

The [white paper](https://sutanubhowmick.github.io/pypensieve/paper/) explains how it works, with
pictures and simple maths.

## Install

You need Python 3.11, 3.12, 3.13 or 3.14. Python 3.15 does not work yet.

**Mac**, with [Homebrew](https://brew.sh/):

```bash
brew install python@3.14 pipx
pipx ensurepath
```

**Windows**, after installing Python 3.14 from [python.org](https://www.python.org/downloads/windows/):

```bash
py -3.14 -m pip install --user pipx
py -3.14 -m pipx ensurepath
```

Open a new terminal, then install Pensieve with the same Python version:

```bash
pipx install --python python3.14 pypensieve
```

On Windows, write `--python 3.14`. For Linux, updates and other ways, see
[Install](https://sutanubhowmick.github.io/pypensieve/install/).

`pensieve --version` should print 0.1.0 or newer. If it prints 0.0.1, it was installed with a Python
that is [too new](https://sutanubhowmick.github.io/pypensieve/install/#install-it-again-with-another-python).

## Start

```bash
pensieve
```

The app opens in your browser. The first time, it asks for your photo folder, downloads the models
(1.3 GB) and starts to prepare your photos. You can already search the photos that are ready.

The same in the terminal:

```bash
pensieve download
pensieve index ~/Pictures
pensieve search "dog on a beach" --open
```

[Getting started](https://sutanubhowmick.github.io/pypensieve/getting-started/) explains each step.

## Good to know

- **Preparing photos takes time.** On an Apple M1 Mac with 8 GB of memory it takes about 1.1
  seconds per photo: 20 minutes for 1,000 photos, and about 8 hours for 25,000. You can pause
  whenever you like, and it happens only once per photo.
- **It needs memory.** Preparing uses up to about 3 GB, so close other large programs meanwhile.
- **It reads JPEG, PNG, WebP and HEIC.** Videos, RAW files and Apple Photos libraries are not
  supported.
- **Captions work best in English**, and no search is perfect: some results will be wrong.
- **This is an early version.** It was used and timed on one Mac. On Windows and Linux, only the
  automatic tests were run so far.

[More limits and solutions to problems](https://sutanubhowmick.github.io/pypensieve/problems/)

## Privacy

Pensieve has no account, no tracking and no uploads. It uses the internet only to download the
models. The details are in
[PRIVACY.md](https://github.com/sutanubhowmick/pypensieve/blob/main/PRIVACY.md).

## License

Apache-2.0. See [LICENSE](https://github.com/sutanubhowmick/pypensieve/blob/main/LICENSE). The
models and libraries have
[their own licenses](https://github.com/sutanubhowmick/pypensieve/blob/main/THIRD_PARTY_LICENSES.md).
The photos in the screenshots are CC0, from Wikimedia Commons
([list](https://sutanubhowmick.github.io/pypensieve/photo-credits/)).

This is an independent project. It is not affiliated with or endorsed by Warner Bros. or
J.K. Rowling.
