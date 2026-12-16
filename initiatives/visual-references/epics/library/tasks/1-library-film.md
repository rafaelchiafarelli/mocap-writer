## 1. The library

- **Type:** code
- **Depends on:** film-bible/links/4 (`biblelinks.copyItem`, done);
  Rafael's decision 2 (`../../../visual-references.md`)
- **Contract:**
  - In: a folder chosen in Settings → Misc
  - Requires: the library is an ordinary film root; a folder without a
    `film.json` is offered to be made one; the path is kept in the global
    settings; a library that is missing or invalid is reported when it is
    used, never at start. Save to library, in an item's menu, copies the
    item with its files and child items into it; when the library has an
    item of that map and name, it asks: keep both, or cancel
  - Delivers: the setting, Save to library, and the function that opens
    the library's `Bible`
- **Pre-work:** Rafael's decision 2
- **Out of scope:** syncing a film's item with its library copy; sharing
  the library between people
- **Tests:** copy into the library and back keeps values, states, sources
  and files, and has no scenes; the name clash; a missing library
