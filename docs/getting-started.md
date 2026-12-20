# Getting started

First [install Pensieve](install.md). Then three things happen before you can search:

1. You choose two folders: your photo folder, and a folder for Pensieve's own files.
2. Pensieve downloads its models (1.3 GB, only once). The models are what recognizes the content of
   your photos. Their files are also called *weights*.
3. Pensieve prepares your photos: it looks at each one and saves what it found. This is called
   *indexing*.

You can do all of it [in the browser](#in-the-browser), which is the easiest, or
[in the terminal](#in-the-terminal). Both use the same library, so you can switch at any time.

## In the browser

### 1. Start Pensieve

```bash
pensieve
```

```text
Starting Pensieve...
Pensieve is open in your browser: http://127.0.0.1:8501
To close it, press Ctrl+C here.
```

Your browser opens by itself. If it doesn't, open the address from the terminal. Keep the terminal
open: Pensieve runs as long as this command does.

### 2. Choose your folders

![The welcome screen asks for two folders](images/welcome.jpg)

**Your photo folder** is where your photos are. Subfolders are included. You can paste the path:

- Mac: right-click the folder in Finder, hold the Option key and choose *Copy as Pathname*.
- Windows: right-click the folder in Explorer and choose *Copy as path*.

**Pensieve's own folder** is for the models, the database and small previews. The suggested folder is
fine for most people. If you choose another, take a new or empty one that is not synced with a cloud
service.

Press **Start**.

### 3. Wait for the download

Pensieve downloads the models by itself and checks every file. If the connection breaks, press
**Continue**: it goes on where it stopped.

### 4. Let it prepare your photos

![The library screen shows the progress](images/library.jpg)

This starts by itself after the download, with the newest photos first. The Library screen shows the
time left. [How long it takes](#how-long-it-takes) depends on the number of photos.

You don't have to wait for the end:

- search the photos that are ready;
- close the browser tab, and the work goes on;
- press **Pause**, or Ctrl+C in the terminal, and continue another day. Finished photos are kept.

### 5. Search

Open **Search**, type a caption such as `dog on a beach` and press Enter. Describe what can be seen
in the photo. Names of people and your own words for a place are not known to Pensieve.

[Using the app](app.md) shows the rest.

## In the terminal

### 1. Download the models

```bash
pensieve download
```

The first time, it asks where to keep Pensieve's own files. Press Enter for the suggested folder:

```text
Where should Pensieve keep its models and database? They need a few GB.
Choose a new or empty folder, not your photo folder.
Press Enter for /Users/you/Pensieve, or type a folder:
```

It shows the progress of each file, and ends with:

```text
ram_plus.onnx       ready
ram_plus.onnx.data  ready
clip_image.onnx     ready
clip_text.onnx      ready
All models are ready.
```

If it is interrupted, run the same command again. It goes on where it stopped.

### 2. Prepare your photos

Give it your photo folder. Put quotes around a path with spaces:

```bash
pensieve index ~/Pictures
```

```text
Pensieve folder: /Users/you/Pensieve
Photo folder:    /Users/you/Pictures

Step 1: photos and dates
        60 new
         0 changed
         0 unchanged
         0 removed

Step 2: tags, thumbnails and search data
Newest photos first. Stop with Ctrl+C at any time; run again to continue.
60 photos ready.
```

While it works, the last line shows the number of finished photos and the time left. Stop with Ctrl+C
whenever you like. To continue, run it again, now without the folder:

```bash
pensieve index
```

### 3. Search

```bash
pensieve search "cat on a sofa" --count 3
```

```text
  1  2021-04-10  /Users/you/Pictures/cat-sleeping-curled-up.jpg
  2  2023-09-07  /Users/you/Pictures/cyprus-cat-sleeping.jpg
  3  2021-07-02  /Users/you/Pictures/sleeping-white-and-orange-cat.jpg
```

Add `--open` to see the photos in your browser. [Command line](command-line.md) lists all options.

To browse the same library in the app, type `pensieve`.

## How long it takes

Preparing is slow, but it happens only once per photo.

| Photos | Time on an Apple M1 Mac with 8 GB |
|---|---|
| 1,000 | about 20 minutes |
| 5,000 | about 1.5 hours |
| 25,000 | about 8 hours |

Other computers can be faster or slower. It uses up to about 3 GB of memory, so close other large
programs meanwhile. For a long run, connect the charger and turn off automatic sleep.

## When you add photos

Pensieve does not watch your photo folder. After adding, changing or deleting photos:

- in the app, open **Library** and press **Look for new and changed photos**;
- or run `pensieve index`.

Only new and changed photos are prepared.

## The next time

Type `pensieve`. The models and your library are still there, and no internet is needed.

If something doesn't work, see [Problems and limits](problems.md).
