# pypensieve

A private photo library that runs on your own computer.

**Early development.** The goal is to browse and search your photos by date, by what is in
them, with a short caption, or with an example image, without uploading anything. **Search
is not available yet.** This first release does one small thing: it counts your photos by
year.

## Install

You need Python 3.11 or newer.

```bash
pipx install pypensieve
```

`pip install pypensieve` works too.

## Use

```bash
pensieve scan ~/Pictures
```

```text
2019         412
2020         980
Total      1,392 photos

37 photos have no date inside, so the date of the file was used.
```

- It reads JPEG, PNG and WebP files. HEIC files are counted but not read yet.
- It never changes, moves or deletes your photos.
- It sends nothing anywhere: no uploads, no account, no tracking.
- If a folder is synced with a cloud service, opening a photo that is stored only online may
  make that service download it.

## License

Apache-2.0. See [LICENSE](https://github.com/sutanubhowmick/pypensieve/blob/main/LICENSE).

This is an independent project. It is not affiliated with or endorsed by Warner Bros. or
J.K. Rowling.
