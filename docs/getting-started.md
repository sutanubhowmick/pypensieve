# Getting started

## 1. Check what you need

- Python 3.11 or newer. To check: `python3 --version` (on Windows: `py --version`).
- About 2.5 GB of free disk space for the models and libraries, plus about 45 MB for every 1,000
  photos.
- 8 GB of memory or more is advisable. Preparing photos uses up to about 3 GB.
- A Mac with an Apple chip, Windows or Linux. Intel Macs were not tested.

## 2. Install

[pipx](https://pipx.pypa.io/stable/installation/) installs Python programs separately from each
other, so Pensieve cannot disturb your other Python projects. If you don't have it yet
("command not found: pipx"), install it first.

Mac, with [Homebrew](https://brew.sh/):

```bash
brew install pipx
pipx ensurepath
```

Windows:

```bash
py -m pip install --user pipx
py -m pipx ensurepath
```

Linux: see the [pipx page](https://pipx.pypa.io/stable/installation/).

Open a new terminal, then install Pensieve:

```bash
pipx install pypensieve
```

With `pip install pypensieve`, use a virtual environment.

## 3. Start

```bash
pensieve
```

Your browser opens with the app. Keep the terminal open: the app runs as long as that command
does. To close Pensieve, press Ctrl+C there.

## 4. Choose your folders

![The welcome screen asks for two folders](images/welcome.jpg)

**Your photo folder** is where your photos are. Subfolders are included. You can paste the path:

- Mac: right-click the folder in Finder, hold the Option key and choose *Copy as Pathname*.
- Windows: right-click the folder in Explorer and choose *Copy as path*.

**Pensieve's own folder** holds the models, the database and small previews. The suggested folder
is fine for most people. If you choose another, take a new or empty one that is not synced with a
cloud service.

Press **Start**.

## 5. Let it work

![The library screen shows the progress](images/library.jpg)

Pensieve downloads the models (1.3 GB, only once), then looks at every photo, the newest first.
The Library screen shows the time left.

| Photos | Time on an Apple M1 Mac with 8 GB |
|---|---|
| 1,000 | about 20 minutes |
| 5,000 | about 1.5 hours |
| 25,000 | about 8 hours |

Other computers can be faster or slower. You don't have to wait:

- search the photos that are ready;
- close the browser tab, and the work goes on;
- press **Pause**, or Ctrl+C in the terminal, and continue another day. Finished photos are kept.

## 6. Search

Open **Search**, type a caption such as `dog on a beach` and press Enter. Describe what can be
seen in the photo. Names of people and your own words for a place are not known to Pensieve.

[Using the app](app.md) shows the rest.

## Updating

```bash
pipx upgrade pypensieve
```

Your library is kept.
