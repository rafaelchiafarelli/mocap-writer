## 2. The picker

- **Type:** code
- **Depends on:** 1; thumbnails/1
- **Contract:**
  - In: a search text and a map (sets, characters, props, wardrobe)
  - Requires: a window with a search box and a grid of main pictures with
    names. The search looks in name, aliases, tags and description, with
    no regard to case or accents, every word of the text required; empty
    text lists everything. Choosing an item copies it into the film and,
    when the cursor is in a numbered scene, offers to link it there.
    Opened from the panel (New from library…) and usable by keyboard
    alone. The grid takes its results from a **source** object (search,
    thumbnail, use), so another source is another tab
  - Delivers: `trelby/pickerdlg.py`, and the library source with its
    search, without wx, in `trelby/library.py`
- **Pre-work:** —
- **Out of scope:** Poly Haven (the next epic); editing the library from
  the picker
- **Tests:** the search (accents, several words, tags, no result); using a
  result copies it and links the scene once. By hand: 200 items scroll
  without stalling
