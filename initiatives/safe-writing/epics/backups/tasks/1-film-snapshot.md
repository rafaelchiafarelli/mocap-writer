## 1. The film snapshot

- **Type:** code
- **Depends on:** decisions 1 and 2 of `safe-writing.md` (inside the film root, 20 kept)
- **Contract:**
  - In: an open `Film`
  - Requires: a module with no wx, `trelby/backups.py`:
    `snapshot(film, reason)` → one zip named
    `<yyyymmddThhmmss>-<reason>.zip` in the backups folder (decision 1:
    inside the film root, a `backups` part added with
    `Film.addPart`, owner `writer`) holding every file of the film root
    by its relative path, **except**: the backups folder itself, pictures
    and `.blend` files (by extension, the list in the module), and any
    file over 5 MB; `prune(film, keep)` keeps the newest `keep`
    (decision 2, `BackupsKept:20` in the global config); `list(film)`
    → the copies, newest first. The zip is written to a temp name and
    renamed, so a crash leaves no half copy. The script on disk is what
    is copied (the unsaved text is autosave's)
  - Delivers: `trelby/backups.py`
- **Out of scope:** when it runs (task 2); restoring (task 3)
- **Tests:** on the fixture film with a PNG, a `.blend` and a big file
  dropped in: the zip has every record and none of those; the backups
  folder is never copied into itself; prune; names sort by time
