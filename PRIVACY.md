# Privacy

Your photos stay on your computer. Pensieve has no account, no tracking and no uploads.

## When it uses the internet

Pensieve connects to the internet for one thing: downloading its models (1.3 GB) from
[Hugging Face](https://huggingface.co/sutanubhowmick/pypensieve-models). Hugging Face then sees
your IP address and the name "pypensieve", as with any download. Nothing about you or your
photos is sent. Once the models are there, Pensieve works offline.

Installing or updating with `pipx` or `pip` downloads the program from PyPI, which is separate
from Pensieve itself.

## What it stores

Everything is in the Pensieve folder you choose (`Pensieve` in your home folder unless you
change it):

- the models;
- a database with the path, date, size and tags of every photo, and the numbers used for search;
- a small preview of every photo;
- `last-search.html`, the latest result page, if you use `pensieve search --open`.

A small file, `.pensieve.json` in your home folder, remembers which folder that is.

These files are not encrypted. Anyone who can open your user account's files can see the
previews, so treat the Pensieve folder like the photos themselves.

## What it does with your photos

It only reads them. It never changes, moves or deletes a photo. When you copy selected photos to
a folder, the copies are complete files: a location stored inside a photo is also in its copy.

## Who can open the app

The app opens in your browser, but it is served by your own computer at `127.0.0.1`. Other
computers on your network cannot connect to it. Other people who are logged in to the same
computer at the same time could, while it is running.

## Cloud folders

If your photo folder is synced with a service such as iCloud or OneDrive, opening a photo that
is stored only online may make that service download it. Do not put the Pensieve folder in a
synced folder: its files would be uploaded by that service.

## Removing everything

Delete the Pensieve folder and `.pensieve.json`, then run `pipx uninstall pypensieve`. Your
photos are not affected.
