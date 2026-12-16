## 2. Poly Haven in the picker

- **Type:** code
- **Depends on:** 1; library/2 (the source object)
- **Contract:**
  - In: the picker's Poly Haven tab, for props and sets
  - Requires: nothing is fetched before the creator presses Search;
    thumbnails arrive in the background and closing the window stops them;
    the tab shows "Powered by Poly Haven", and that its names are in
    English. Use picture adds the asset's picture to `general.references`
    of the selected item, or of a new one, with the source
    `Poly Haven <asset id>` and the note `CC0`
  - Delivers: the tab, and Use picture
- **Pre-work:** —
- **Out of scope:** translating the search; the 3D model (task 3)
- **Tests:** Use picture on a new and on an existing item: file, source,
  note and one history entry. By hand: search, close while loading,
  offline
