# Changelog

## [0.1.0] - 2026-12-19

The first version with search.

- `pensieve` opens the app in your browser. On the first visit it asks for your photo folder,
  downloads the models (1.3 GB, once) and prepares your photos in the background. You can pause
  and continue at any time.
- Search by caption or by example photo, narrowed by year and tag.
- Browse by year and month, or by tag.
- Every photo has a large view with its date, tags and folder. From there you can open the
  original or show it in its folder.
- Select photos on any screen and copy them to a folder. Originals are never changed, and nothing
  is overwritten.
- `pensieve index`, `pensieve search` and `pensieve download` do the same without the browser.
- HEIC photos are supported.
- Only your own computer can connect to the app.
- New documentation: <https://sutanubhowmick.github.io/pypensieve/>

## [0.0.1] - 2026-12-19

The first, early release.

- `pensieve scan <folder>` counts the photos in a folder by the year they were taken.
