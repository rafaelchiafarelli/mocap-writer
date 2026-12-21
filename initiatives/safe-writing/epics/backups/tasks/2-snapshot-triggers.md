## 2. When a copy is taken

- **Status:** Done (2026-12-20) — `backups.take`, `MyFrame.backupFilm` on Open film (before anything changes) and in `MyCtrl.saveFile`; no copy when nothing changed; checked through the real window.
- **Type:** code
- **Depends on:** backups/1; decision 3 of `safe-writing.md` (on Open film and on Save)
- **Contract:**
  - In: the editor's Open film and Save of a film's script
  - Requires: a copy on the events decided, after the event succeeded,
    off the typing path (a worker thread or `wx.CallAfter`; the zip of a
    text film takes milliseconds, a large `source/` PDF is excluded by
    size); then `prune`; the status area shows `backup hh:mm`, a failure
    once
  - Delivers: the calls in `trelbyframe.py` / `trelbyctrl.py`
- **Out of scope:** scripts outside a film (they have autosave only)
- **Tests:** a Save makes one copy; a failed Save makes none; the limit
  holds after many saves
