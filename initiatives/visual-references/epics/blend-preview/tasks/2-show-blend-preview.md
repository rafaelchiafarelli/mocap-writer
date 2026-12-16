## 2. Show the preview of a .blend

- **Type:** code
- **Depends on:** 1; thumbnails/2, thumbnails/3
- **Contract:**
  - In: an item with a file in `capture.blend` (prop), `size.blend` (set)
    or `files.blend` (wardrobe)
  - Requires: the form shows the `.blend`'s preview with a 3D mark; with no
    preview, the file name and how to get one (save the file in Blender
    with its preview on); an item with no photo or reference uses the
    preview as its main picture. Adding a `.blend` says that the film
    keeps **a copy**, and where, so the creator edits that one; Copy path
    puts its path on the clipboard
  - Delivers: the changes in `trelby/bibleform.py` and `thumbs.pictures`
- **Pre-work:** —
- **Out of scope:** opening Blender; keeping the copy in step with the
  original; linking to a file outside the film root
- **Tests:** main picture with a photo, with only a `.blend`, with
  neither. By hand: the `.blend` saved again in Blender shows its new
  preview when the item is selected again
