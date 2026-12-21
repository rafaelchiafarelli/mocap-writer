# installer — mocap-writer

**Status:** Built (2026-12-20): all six tasks done, first version
`2026.12.20`. The folder stays until Rafael has installed it and decides
about the Docker shortcut.

**Goal:** Rafael installs mocap-writer on Windows like any other program:
one `mocap-writer-setup-<version>.exe`, an icon, an entry in Windows'
installed apps, and a version that changes only when he installs another.

**Why:** the desktop shortcut (`docker/windows-shortcut.sh`) runs whatever
branch is checked out in this clone, so a session working here changes the
editor Rafael writes with. An installed copy separates the two. Rafael
chose an installer over a second clone kept for daily use (2026-12-20).

**Scope:** the writer as a native Windows program, without WSL or Docker;
its installer, update, return to an earlier version and uninstall; his
settings brought over from the Docker writer.

**Out of scope:** automatic updates and any network use; a signed
installer; Mac and Linux packages; the storyboard and the other
repositories; distribution to other people (it would add a duty to offer
the source, GPL-2.0, and probably a paid signing certificate).

**Keep in mind:**
- A film stays the same folder: the same film opens in the installed
  writer and in the Docker one, with the same bytes written by both.
- Install, update and uninstall never touch a film or delete settings.
- Docker stays the place for development and for the test suite. The
  shortcut keeps working until the initiative gate passes.

**Open decisions for Rafael:**
1. **Native program or Docker underneath** — decided: A, after its proof
   (Rafael, 2026-12-20).
   - **A. Native (proposed):** Python and the libraries bundled in the
     program. No WSL or Docker to start or repair. Costs: the window is
     drawn by Windows instead of GTK, so look and behaviour change in
     places and need checking; and it departs from the rule that
     libraries live in Docker (`mocap-studio` `DEPENDENCIES.md`), which
     needs a written exception.
   - **B. Docker underneath:** an image with the code inside it, one per
     version, and the shortcut pointed at it. Much smaller work and the
     same window as today, but it still needs WSL and Docker.
   - Proposed path: A, with `windows-app/1` as a proof. If the proof finds
     the native window unfit for writing, stop and go to B; the tasks
     after it are then planned again.
2. **What becomes a version** — taken as proposed when Rafael said to go
   on to the installer (2026-12-20), open to change: an installer
   is built from a commit on `dev` that passes the tests, when Rafael asks
   for one, named by date (`2026.12.20`). Not a release: `main` and its
   tags stay as they are.

**Findings behind the plan (2026-12-20, read only):**
- Windows wheels for Python 3.12 exist on PyPI for wxPython 4.2.5,
  pyenchant 3.3.0, lxml and pypdfium2; ReportLab is pure Python.
- The code kept upstream's Windows branches (`misc.isWindows`: settings
  folder, fonts, PDF viewer), not run since the fork.
- Rafael uses the dark theme. In Docker, menus and dialogs get it from GTK
  (`GTK_THEME`, `docker/run.sh`), which Windows does not have. The page's
  own dark colors are the writer's and carry over. wxPython 4.2.5 leaves the
  rest light on Windows; 4.4.0 draws it dark (seen in the proof).
- PyInstaller (GPL-2.0 with an exception for the programs it bundles)
  makes the bundle. NSIS (zlib/libpng) makes the installer. Inno Setup was
  left out: since 6.5 its authors ask commercial users to buy a licence.
- PyInstaller cannot build a Windows program from Linux, so the bundle is
  built by Windows' own Python, called from WSL.

**Initiative gate:** on Rafael's PC, with WSL shut down: install, open a
copy of a real film, write, save, close; the settings are his; install a
newer version over it, then the earlier one again; uninstall; the film and
the settings are still there. The film then opens in the Docker writer with
no problem listed. After it, Rafael decides if the shortcut goes.

**Gate result (2026-12-20, Rafael's PC):** passed by script: installed,
updated, taken back to the earlier version, refused while the writer was
open, uninstalled; a copy of a real film opened in 0.4 s with his settings,
written in, saved and closed, the typed text the only difference, and no
problem in the Docker writer. Films and settings were the same before and
after. WSL was not shut down (it was in use): instead, the running program
loaded no file from outside its folder and Windows. Left for Rafael: the
first real install, and long writing.

Epics: `epics/README.md`.
