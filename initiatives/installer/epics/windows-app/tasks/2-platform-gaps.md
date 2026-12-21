## 2. What Docker supplied, supplied on Windows

- **Status:** Done (2026-12-20) — `trelby/winui.py` and the Windows branches; Rafael chose to go on with A
- **Type:** code
- **Depends on:** 1 (its list; Rafael's go-ahead)
- **Contract:**
  - In: task 1's differences marked to fix, and the parts that today come
    from the image or from `docker/run.sh`
  - Delivers:
    - pt-BR spelling: the VERO dictionary shipped unmodified with its
      licence and found by `spellcheck.loadLanguage`; its "not installed"
      message no longer names only Docker
    - Help → Manual: a `manual.html` built beforehand (`manual.build`
      already takes one, `trelby/manual.py:27`)
    - the dark theme, as far as task 1 found possible
    - PDFs opened in Windows' default viewer
    - settings in `%APPDATA%\mocap-writer`, not upstream's
      `%USERPROFILE%\Trelby\conf`; the first folder
      shown in the dialogs is a setting, not `MOCAP_WRITER_WORK_DIR`
  - The Docker writer behaves as before
- **If the list is long:** what does not block writing becomes its own
  task; this one does not grow
- **Out of scope:** bringing Rafael's settings over (setup/2)
- **Tests:** the suite on both sides; the dictionary found from a folder;
  the settings folder per platform; the rest in the real window
