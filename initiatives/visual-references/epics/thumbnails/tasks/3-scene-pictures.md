## 3. Pictures of the cursor's scene

- **Type:** code
- **Depends on:** 1; film-bible/links/1 (`biblelinks.itemsInScene`,
  `BiblePanel.showScene`, done)
- **Contract:**
  - In: the scene holding the cursor
  - Requires: under the line that names the scene, a strip with the main
    picture of each item linked to it, in the order sets, characters,
    props, wardrobe; the item's name under the picture; an item without a
    picture shows its name in an empty frame; a click selects the item in
    the tree. The strip has a fixed height and scrolls sideways. It is
    rebuilt only when the scene, its items or their pictures change, never
    on each cursor move. A switch hides it, remembered between sessions
  - Delivers: the strip in `trelby/biblepanel.py`; the ordered list of
    items with their pictures, without wx, in `trelby/thumbs.py`
- **Pre-work:** —
- **Out of scope:** pictures over the script's page; linking items (This
  scene…, film-bible/links/6)
- **Tests:** the ordered list for a neutral film, with and without
  pictures; a cursor move inside a scene rebuilds nothing. By hand in the
  real window: typing stays fluid in a scene with 20 items
