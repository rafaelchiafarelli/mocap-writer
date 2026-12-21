# windows — the writer as a native Windows program

**Role:** test the writer with Windows' own Python, from WSL
(`../initiatives/installer/`). Windows does not need WSL or Docker to run
what is made here; making it does.
**Entry points:** from WSL:
- `windows/test.sh [pytest args]` — the test suite with the Windows Python.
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

## Key facts / gotchas
- What differs on Windows is in the program itself (`../trelby/winui.py`).
- `src\` is replaced on every run.

## Touchpoints
- Runs: `../trelby/`, `../tests/`. Uses: `../docker/Dockerfile`,
  `../trelby/manual.py`.
