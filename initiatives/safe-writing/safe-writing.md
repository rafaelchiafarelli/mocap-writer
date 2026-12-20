# safe-writing — mocap-writer

**Status:** Planned — not started (2026-12-20). Waits for the open
decisions below.

**Goal:** no writing is lost. A crash, a closed window or a power cut costs
at most 5 minutes of typing, and a wrong change to the script or the bible
can be undone from a copy of the whole film taken before it.

**Why:** the writer has no autosave and no backup (found 2026-12-20), and
Rafael made it the project's main line that day.

**Decided (Rafael, 2026-12-20):**
- Autosave every **5 minutes**.
- A backup copy holds the **whole film root except pictures, `.blend`
  files and other binaries** (option B): script, bible records,
  annotations, settings, front matter, history, ids, the original
  imported script in `source/` if it is text. Script and bible come back
  together, consistent.

**Keep in mind:**
- Only `script.fountain` waits for Save: the bible, annotations and
  settings are written on each change (`trelby.process.md`). So autosave
  is about the script; backups are about mistakes, in the script or the
  bible.
- **Autosave never runs the real Save.** Save numbers scenes and can stop
  to ask "Renumber all scenes?" (`MyCtrl.numberScenes`,
  `trelby/trelbyctrl.py:346`), rewrites the title block and renames
  records (`MyCtrl.saveFile`, `trelby/trelbyctrl.py:209`). Every 5 minutes
  that would interrupt typing and change numbers by itself. Autosave
  writes a recovery copy instead; the script file changes only on Save.
- Writing comes first: autosave and backups never hold up typing; a
  failure is shown once in the status area, never as a dialog every 5
  minutes.
- No change to `mocap-contracts` expected: a backups folder inside the
  film root is a new part added with `Film.addPart`, as `source/` is
  (`trelby/film.py:188`).

**Open decisions for Rafael** (before the tasks that need them):
1. **Where the backups go** (before `backups/1`) — inside the film root
   (`backups/`, travels with the film) or one folder on G: for every
   film (`G:\mocap-writer-backups\<film>\`, survives the film folder being
   deleted). Neither protects against the disk failing: both are on G:.
   Proposed: inside the film root.
2. **How many are kept** (before `backups/1`) — proposed: the last 20.
3. **When a copy is taken** (before `backups/2`) — proposed: on opening
   the film, before anything changes, and on every Save (Ctrl+S).
   Alternative: at every autosave that found changes (5-minute history,
   20 copies = 100 minutes back).
4. **Restoring** (before `backups/3`) — from inside the writer (File →
   Restore backup…) or by hand (unzip a copy). Proposed: by hand first,
   `backups/3` only if it is missed.

**Initiative gate:** on the neutral film (`tools/make_fixture_film.py`):
type, kill the container, start again: the writer offers the recovered
script, at most 5 minutes old; save three times: three backup copies, no
picture or `.blend` inside, the oldest dropped past the limit; a copy
unzipped over a damaged film opens as it was.

Epics: `epics/README.md`.
