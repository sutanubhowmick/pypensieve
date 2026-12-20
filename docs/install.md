# Install

Pensieve needs Python **3.11, 3.12, 3.13 or 3.14**. Python 3.15 does not work yet, because ONNX
Runtime, which runs the models, is not available for it.

The steps use [pipx](https://pipx.pypa.io/stable/how-to/install-pipx.html), which installs a Python
program in a place of its own. Pensieve then cannot disturb your other Python projects.

You also need:

- about 2.5 GB of free disk space, plus about 45 MB for every 1,000 photos;
- preferably 8 GB of memory or more;
- a Mac with an Apple chip, Windows or Linux. Intel Macs were not tested.

Type the commands in a terminal: *Terminal* on a Mac, *PowerShell* on Windows.

## Mac

With [Homebrew](https://brew.sh/), install Python 3.14 and pipx:

```bash
brew install python@3.14 pipx
```

```bash
pipx ensurepath
```

**Open a new terminal**, so that it finds the new programs. Then install Pensieve with Python 3.14:

```bash
pipx install --python python3.14 pypensieve
```

## Windows

Install Python 3.14 from [python.org](https://www.python.org/downloads/windows/). Then use this
Python to install pipx:

```bash
py -3.14 -m pip install --user pipx
```

```bash
py -3.14 -m pipx ensurepath
```

**Open a new terminal**, so that it finds the new programs. Then install Pensieve with Python 3.14:

```bash
pipx install --python 3.14 pypensieve
```

## Linux

On Ubuntu 23.04 or newer:

```bash
sudo apt update && sudo apt install pipx
```

On Fedora:

```bash
sudo dnf install pipx
```

Then, on both:

```bash
pipx ensurepath
```

**Open a new terminal** and look at your Python version:

```bash
python3 --version
```

Put that version in the next command if it is 3.11, 3.12, 3.13 or 3.14. For Python 3.12:

```bash
pipx install --python python3.12 pypensieve
```

If your version is older or newer, install one of these four next to it first. For other systems,
see the [pipx page](https://pipx.pypa.io/stable/how-to/install-pipx.html).

## Check it

```bash
pensieve --version
```

```text
pensieve 0.1.0
```

If it prints `pensieve 0.0.1`, it was installed with a Python that is too new.
[Install it again](#install-it-again-with-another-python) with the version named.

Next: [Getting started](getting-started.md).

## Install it again with another Python

Your photos and your library are kept.

```bash
pipx uninstall pypensieve
```

```bash
pipx install --python python3.14 pypensieve
```

On Windows, write `--python 3.14`.

## Update

```bash
pipx upgrade pypensieve
```

## Without pipx

`pip` works too, in a virtual environment. On a Mac or Linux:

```bash
python3.14 -m venv pensieve-env
```

```bash
pensieve-env/bin/pip install pypensieve
```

```bash
pensieve-env/bin/pensieve
```

## Remove it

```bash
pipx uninstall pypensieve
```

This keeps your library. To remove that as well, delete the Pensieve folder and the file
`.pensieve.json` in your home folder. Your photos are not affected.
