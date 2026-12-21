# windows — the writer on Windows' own Python (proof)

**Role:** run the writer and its tests on Windows without WSL or Docker at
run time (`../initiatives/installer/`, windows-app/1). A proof, not the way
Rafael runs the writer: that is still `../docker/run.sh`.
**Entry points:** from WSL:
- `windows/test.sh [pytest args]` — the test suite with the Windows Python.
- `windows/proof.sh <folder> [film-root]` — a frozen copy of the program and
  a shortcut in `folder` that opens it.
**Inputs → Outputs:** this repository, the unpacked Windows Python
(`mocap-studio` `DEPENDENCIES.md`, C), the Docker image (dictionary, manual,
icon) → `%LOCALAPPDATA%\mocap-writer-dev\`; nothing is written here.

## Files
- `requirements.in` / `requirements.lock` — the Windows libraries, hashed:
  the Docker image's versions, except wxPython 4.4.0 and the numpy it
  requires. The command that makes the lock is in its header; `/tmp/c.txt` there
  is `docker/requirements.lock`'s `name==version` lines without wxPython.
- `env.sh` — sourced by the other two: makes the venv (one per lockfile),
  copies the repository to `src\`, takes VERO's pt-BR files (`enchant\`) and
  the manual as HTML from the Docker image.
- `test.sh` — pytest on that copy.
- `proof.py` — starts the writer with what Windows needs adjusted from
  outside, the source unchanged: DPI, dark appearance, text measured on the
  screen, scaled status bar, PDFs in the default viewer, its own settings.
- `proof.sh` — the frozen copy (`proof\`) and its shortcut.

## Key facts / gotchas
- `test.sh` replaces `src\` on every run; only `proof.sh` changes the frozen
  copy, so a trial does not move under the person trying it.
- The proof's settings and recovery copies are in
  `%LOCALAPPDATA%\mocap-writer-dev\proof\profile\`, errors in its `log.txt`.
- On Windows a `wx.MemoryDC` measures text at 96 dpi and a window draws at
  its own, so `util.permDc` (`trelby/util.py:168`) gives wrong widths on a
  scaled screen; `proof.py` replaces it with a `wx.ScreenDC`.

## Touchpoints
- Runs: `../trelby/`, `../tests/`. Uses: `../docker/Dockerfile`,
  `../trelby/manual.py`.
