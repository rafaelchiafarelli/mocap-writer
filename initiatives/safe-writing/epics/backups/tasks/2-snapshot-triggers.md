## 2. When a copy is taken

- **Type:** code
- **Depends on:** backups/1; decision 3 of `safe-writing.md`
- **Contract:**
  - In: the editor's Open film and Save of a film's script (or the
    autosave timer, per decision 3)
  - Requires: a copy on the events decided, after the event succeeded,
    off the typing path (a worker thread or `wx.CallAfter`; the zip of a
    text film takes milliseconds, a large `source/` PDF is excluded by
    size); then `prune`; the status area shows `backup hh:mm`, a failure
    once
  - Delivers: the calls in `trelbyframe.py` / `trelbyctrl.py`
- **Out of scope:** scripts outside a film (they have autosave only)
- **Tests:** a Save makes one copy; a failed Save makes none; the limit
  holds after many saves
