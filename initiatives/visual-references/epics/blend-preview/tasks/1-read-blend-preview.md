## 1. Read the preview of a .blend

- **Type:** code
- **Depends on:** thumbnails/1
- **Contract:**
  - In: the path of a `.blend`
  - Requires: the preview image Blender stores in the file when saving is
    read without Blender, reading only the start of the file; both the
    header used since Blender 5 and the older one; a compressed file too,
    if the pre-work finds a way that needs no undeclared dependency; a
    file with no preview, cut short or of an unknown version returns None
  - Delivers: `thumbs.blendPreview(path)`, and `thumbnail` accepting
    `.blend`
- **Pre-work:** small neutral `.blend` files saved by Blender 5.2: with a
  preview, without one, compressed; the header layout confirmed against
  Blender's own thumbnailer. Compressed files use zstd, which Python 3.12
  lacks: a new package is Rafael's decision, with its licence
- **Out of scope:** reading anything else from the `.blend`
- **Tests:** one per fixture; a truncated file; a file that is not a
  `.blend`
