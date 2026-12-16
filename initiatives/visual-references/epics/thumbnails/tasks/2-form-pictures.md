## 2. Pictures in the item's form

- **Type:** code
- **Depends on:** 1; film-bible/maps (`BibleForm.addField`, done)
- **Contract:**
  - In: the item selected in the bible panel
  - Requires: an image file in a file field is shown as a thumbnail, other
    files by name as today; dropping files and Add… work as before and the
    new picture appears at once; a double click on a thumbnail shows
    it large in a window of the writer, since the Docker image has no
    image viewer (`docker/Dockerfile`); its right-click menu has Remove (asking
    first, since it deletes the copy in the film) and Make main picture,
    which moves it to the front of its field; thumbnails load after the
    form is shown; the row wraps to the panel's width
  - Delivers: the pictures in `trelby/bibleform.py`, the order change in
    `trelby/bibleedit.py`
- **Pre-work:** —
- **Out of scope:** editing or cropping images
- **Tests:** Make main picture keeps every value's state, source and
  author and is logged once. By hand in the real window: drop, open,
  remove, a narrow panel, the dark theme
