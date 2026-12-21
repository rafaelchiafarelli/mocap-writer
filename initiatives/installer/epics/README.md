# installer — epics (execution order)

1. **windows-app** — the writer runs on Windows without WSL or Docker (3 tasks)
2. **setup** — the installer, the settings brought over, one command per version (3 tasks)

`setup` needs `windows-app`. `windows-app/1` is a proof: Rafael looks at
its result before the rest starts (`installer.md`, decision 1).

**Epic gates**
- windows-app: the bundled folder, copied to a path with a space and an
  accent, opens the neutral film (`tools/make_fixture_film.py`), saves it,
  checks pt-BR spelling, shows the manual and prints a PDF, with WSL shut
  down.
- setup: the initiative gate.
