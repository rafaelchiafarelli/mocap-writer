## 1. The thumbnail module

- **Type:** code
- **Depends on:** film-bible/contract/2 (`Bible.values`, done); Pillow,
  already in `docker/requirements.lock` through pdfplumber: declared in
  `docker/requirements.in` now that it is used directly
- **Contract:**
  - In: a `Bible`, an item, a size in pixels
  - Requires: a module with no wx. `pictures(b, item)` → the item's images
    in order: `general.photos`, then `general.references`, then the other
    file fields, only files that `bible.isImage` accepts and that exist;
    the first is the item's **main picture**. `thumbnail(path, size)` → RGB
    bytes and their width and height, proportions kept, the photo's EXIF
    rotation applied, transparency over white. Results are cached in memory
    by path, modification time and size, with a limit. A file that is
    broken or too large to decode returns None, never an exception
  - Delivers: `trelby/thumbs.py`
- **Pre-work:** neutral images of a few KB in `tests/fixtures/images/`
  (PNG with transparency, JPEG with EXIF rotation, WebP, a broken file)
- **Out of scope:** anything on screen; `.blend` files (blend-preview);
  files written to disk: the film root gets no thumbnail
- **Tests:** order and main picture; each format; the rotation; a missing
  and a broken file; a changed file is read again; the cache limit
