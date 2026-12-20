## 3. Restore from the writer (only if asked, decision 4)

- **Type:** code
- **Depends on:** backups/1; Rafael asks for it
- **Contract:**
  - In: the open film and one of `backups.list(film)`
  - Requires: File → Restore backup… lists the copies (time, reason);
    restoring first takes a copy of the film as it is now (reason
    `before-restore`), then writes the chosen copy's files over the film
    root and removes the text records the copy does not have (never a
    picture or `.blend`), then reopens the film
  - Delivers: `backups.restore(film, copy)`, the menu item and dialog
- **Out of scope:** restoring one file or one bible item
- **Tests:** restore brings back a deleted bible item and an older
  script; the before-restore copy exists; pictures are untouched
