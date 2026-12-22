# windows — the writer as a native Windows program

**Role:** test and build the writer with Windows' own Python, from WSL
(`../initiatives/installer/`). Windows does not need WSL or Docker to run
what is made here; making it does.
**Entry points:** from WSL:
- `windows/test.sh [pytest args]` — the test suite with the Windows Python.
- `windows/make-setup.sh [folder]` — a version: all of the below, in order.
- `windows/build.sh <version>` — the program folder; prints its path.
- `windows/bring-settings.sh` — once: the Docker writer's settings for the
  installed one.
- `windows/installer.sh <program folder> <version> <setup.exe>`.
**Inputs → Outputs:** this repository, the unpacked Windows Python
(`mocap-studio` `DEPENDENCIES.md`, C), the Docker image (dictionary, manual)
→ `%LOCALAPPDATA%\mocap-writer-dev\`; nothing is written here.

## Files
- `requirements.in` / `requirements.lock` — the Windows libraries, hashed:
  the Docker image's versions, except wxPython 4.4.0 and the numpy it
  requires. The command that makes the lock is in its header; `/tmp/c.txt` there
  is `docker/requirements.lock`'s `name==version` lines without wxPython.
- `env.sh` — sourced by the others: makes the venv (one per lockfile),
  copies the repository to `src\`, and adds what the Docker image has: VERO's
  pt-BR files with their licence (`dictionaries/hunspell/`) and the manual as
  HTML (`trelby/manual.html`).
- `test.sh` — pytest on that copy.
- `build.sh` — refuses a tree with uncommitted changes, writes `version.txt`
  (version, commit), collects the licences, runs PyInstaller, then
  `check.exe` on the result in a folder with a space and an accent, and
  removes it (up to 10 tries a second apart: Windows may still hold it
  just after it exits). The folder: `mocap-writer.exe` and `_internal\`.
- `writer.spec` — PyInstaller's recipe: the data files read through
  `misc.getFullPath`, harpia's packages (imported by name).
- `check.py` — `check.exe`: a neutral film (its records in its
  database) opened in the real window, typed in, saved, opened again
  (bible, settings and the shot read back from the database);
  dictionary, manual, icon, PDF, version, text widths.
- `installer.sh` — writes the uninstaller's list (one `Delete` per file) and
  runs `makensis`; `Dockerfile` is its image (NSIS 3.09, zlib/libpng licence).
- `installer.nsi` — the installer: per user, in
  `%LOCALAPPDATA%\Programs\mocap-writer`, shortcuts `Mocap Writer`, entry in
  Windows' installed apps. Exit codes when silent (`/S`): 2 the writer is
  open, 3 the old version could not be removed, 4 a file was not written.
- `bring-settings.sh` / `bring_settings.py` — copies the settings, the recent
  files (`/mnt/g/…` → `G:\…`) and the personal dictionary; GTK's fonts are
  left out and the zoom adjusted so the text keeps its size. Refuses when
  either writer is open, when there are settings already, or when recovery
  copies wait in the Docker writer. `../tests/test_bring_settings.py`.
- `make-setup.sh` — only a commit of `dev`: both suites, `build.sh`,
  `installer.sh`, into `<folder>/<date>/` with its sha256 and commit; never
  over a version already there.
- `licenses.py` — the licence texts of every library in the bundle.

## Key facts / gotchas
- What differs on Windows is in the program itself (`../trelby/winui.py`).
- Hunspell opens a dictionary in a Windows path with an accent as empty,
  without an error, so `spellcheck.openHunspell` opens it from inside its
  folder and `loadLanguage` tries a word (found by `check.exe`).
- An update runs the installed version's own uninstaller (`/UPGRADE`: files
  only, shortcuts and entry kept), so each version removes exactly its files.
  Files it did not install stay, and so do the settings.
- A new file read by path must be added to `writer.spec`; a use of it to
  `check.py`.
- `src\` is replaced on every run.

## Touchpoints
- Runs: `../trelby/`, `../tests/`. Uses: `../docker/Dockerfile`,
  `../trelby/manual.py`.
