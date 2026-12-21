## 1. Proof: the writer runs on Windows from source

- **Type:** investigation, with a script
- **Depends on:** `installer.md` decision 1 answered with A
- **Contract:**
  - In: this repository; a Windows Python 3.12
  - Requires: a venv on the Windows side, outside the repository, from a
    hashed lockfile for Windows. The source is not changed, except for what
    stops the window from opening at all
  - Delivers: `windows/requirements.lock`; `windows/test.sh`, which runs the
    test suite with the Windows Python from WSL; the suite's result; and a
    list, in this file, of every difference found against the Docker
    writer, each marked blocks writing / to fix / accept
  - The list covers at least: keys typed with a Brazilian keyboard (dead
    keys, `ç`), Tab and the arrows, the zoom, fonts and line widths,
    the dark theme in the menus, dialogs and bible panel (with wxPython
    4.2.5 and with 4.4.0), a high-DPI screen, the clipboard, the PDF
    viewer, start time against Docker's
  - A film saved on each side has the same bytes: line endings, `/` in
    every record's paths, the backup zip's names
- **Pre-work:** Python 3.12 for Windows from python.org, its version and
  hash pinned in `mocap-studio` `DEPENDENCIES.md` with the exception to
  the Docker rule; not the Store's Python
- **Out of scope:** fixing the list (task 2); any bundle
- **Tests:** the existing suite on Windows; the window checked on the
  neutral film. Rafael tries it with a copy of a film and decides: go on, or
  option B
