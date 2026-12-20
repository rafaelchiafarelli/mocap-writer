## 1. The recovery copy

- **Type:** code
- **Depends on:** nothing new (stdlib, wx already in the image)
- **Contract:**
  - In: every open tab whose script has unsaved changes
  - Requires: a module with no wx, `trelby/autosave.py`: `recoveryPath(scriptPath)`
    → a file under the config dir (`$XDG_CONFIG_HOME/trelby/autosave/`,
    the host's `~/.config/mocap-writer/`), named from the script's real
    path so two scripts never share one; an untitled tab gets its own
    name; `write(scriptPath, text, savedText)` writes, atomically, the
    Fountain text (`fountain.generate`, **without** `prepareSave`: no
    numbering, no title block, no records touched) and a small JSON
    beside it (script path, time, the hash of the text on disk when it
    was taken); `clear(scriptPath)` on Save, Close without saving
    (after the user said no) and a clean exit. In the editor: a
    `wx.Timer` of 5 minutes (`AutosaveMinutes:5` in the global config)
    that writes the copy of every changed tab and shows `autosaved hh:mm`
    in the status area; a failure shows there once
  - Delivers: `trelby/autosave.py`, the timer in `trelbyframe.py`
- **Out of scope:** offering the copy back (task 2); the film's records
  (written on each change already); backups (`backups`)
- **Tests:** path per script, two scripts with the same name in different
  folders; write is atomic and holds unnumbered headings as typed; clear;
  nothing written for an unchanged tab; a read-only config dir reports,
  does not raise
