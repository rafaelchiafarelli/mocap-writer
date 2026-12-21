## 2. Offer the copy back

- **Status:** Done (2026-12-20) — `autosave.pending` / `untitledPending`, `MyCtrl.askRecovery` in `loadFile`, `MyFrame.offerUntitledRecovery` at start; both questions checked through the real window with a crashed run's copies.
- **Type:** code
- **Depends on:** autosave/1
- **Contract:**
  - In: a script being opened (Open, Open film, the files given at start)
    and the recovery copies left in the autosave folder
  - Requires: `autosave.pending(scriptPath)` → the copy when it exists
    and differs from the file; on open the writer asks once: "This
    script has unsaved changes from <time> (the writer did not close
    normally). Recover them?" Recover loads the copy's text into the tab,
    marked changed, so the next Save writes it (and numbers it then);
    Discard deletes the copy. A copy taken against an older version of
    the file (its saved hash no longer matches) says so in the question.
    At start, copies of untitled tabs open as new tabs, marked changed
  - Delivers: the open path in `trelbyframe.py` / `trelbyctrl.py`
- **Out of scope:** comparing the two texts line by line
- **Tests:** a pending copy is found and an identical one is not; recover
  gives a changed tab with the copy's text; discard deletes; the stale
  copy is flagged
