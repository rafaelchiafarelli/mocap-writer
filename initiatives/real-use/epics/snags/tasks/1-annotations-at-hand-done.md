# 1 — Annotations at hand

**Found:** 2026-12-22, Rafael on Yara: after marking shots he could not see
them nor find where to edit them. View → Show annotations starts unchecked
each time (`trelby/trelbyframe.py:87`), and editing is only through Script →
Annotations here… (`OnAnnotationsHere`, `trelby/trelbyframe.py:1331`).

**In:** the film's annotations as they are (`trelby/annotations.py`), the
annotation painting (`MyCtrl.annotationMarks`, `trelby/trelbyctrl.py:384`,
which keeps `annotationPlaces`), the double click
(`MyCtrl.OnLeftDClick` / `multiClick`, `trelby/trelbyctrl.py:945`).

**Out:**
- View → Show annotations is checked when the writer starts, and the
  choice is kept from one run to the next (with the window's other state,
  `globaldata`).
- With annotations shown, a double click on text that an annotation marks
  opens that annotation's Edit dialog (`AnnotationDlg`); on text marked by
  several, the list of Annotations here with those. Elsewhere, and with
  annotations hidden, a double click selects the word as today.
- Docs: the as-built of the files changed, `trelby.process.md`, the
  architecture overview (the editor page) and the cheat sheet
  (`doc/cheatsheet.html`) if it lists the double click.

**Needs:** nothing new. **Decided with Rafael (2026-12-22):** shown by
default and double click to edit, his choice from the two improvements
offered.

**Done when:** tests for the kept setting and for which annotation a
double click at a line and column finds (no wx: the lookup is a function
over `annotationPlaces`); the double click checked by Rafael in the
installed writer.

## Done (2026-12-22)

- `GlobalData.stateVars` (the state file's variables, moved out of `__init__` so a test can read them without a wx app) gains `showAnnotations`, default on; View → Show annotations starts checked from it and writes it back.
- `MyCtrl.annotationsClicked` (the double click, through `Annotations.at`, already used by the hover text) and `MyFrame.annotationsClicked` (one: Edit; several: Annotations here, without Attach).
- Docs: `trelby.process.md`, `trelby/CLAUDE.md`, `trelby/trelbyctrl.as-built.md`, `tests/CLAUDE.md`, both architecture pages. The cheat sheet lists no mouse actions, so it is unchanged.
- Tests: Docker 521 passed; Windows 520 passed, 1 skipped. The real double click is for Rafael in the installed writer.
- In the installed writer 2026.12.22.3 since 2026-12-22; Rafael has not reported on the double click yet.
