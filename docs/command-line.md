# Command line

Everything except browsing also works without the browser. `pensieve --help` lists the commands.

## Open the app

```bash
pensieve
```

## Prepare photos

```bash
pensieve index ~/Pictures
```

The folder is needed only the first time. Run `pensieve index` again after adding photos, or to
continue after Ctrl+C. If the models are missing, they are downloaded first.

Only one program can prepare photos at a time. If the app is doing it, the command says so.

## Search

```bash
pensieve search "dog on a beach"
pensieve search --photo example.jpg
pensieve search "sunset" --year 2019 --tag beach --open
```

| Option | Meaning |
|---|---|
| `--photo FILE` | find photos like this one, instead of a caption |
| `--year YEAR` | only photos from this year |
| `--tag TAG` | only photos with this tag; repeat it for several tags |
| `--count N` | how many photos to list (12) |
| `--open` | show the photos in the browser |

## Download the models

```bash
pensieve download
pensieve download --folder /Volumes/Big/Pensieve
```

This is only needed to download ahead of time, or to choose the Pensieve folder. An interrupted
download continues where it stopped, and every file is checked.

`--folder` also chooses another Pensieve folder later. Nothing is moved: to keep your library,
close Pensieve, move the folder yourself, then run the command with the new place.

## Count photos by year

```bash
pensieve scan ~/Pictures
```

This needs no models and stores nothing.

## Another library

Pensieve has one photo folder per Pensieve folder. For a second, separate library, set
`PENSIEVE_HOME` to another folder:

```bash
PENSIEVE_HOME=~/Pensieve-work pensieve
```

The models are then downloaded there too.
