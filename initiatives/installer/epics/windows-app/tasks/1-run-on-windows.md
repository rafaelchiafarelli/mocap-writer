## 1. Proof: the writer runs on Windows from source

- **Status:** Done (2026-12-20) — `windows/`; Rafael's trial and go-ahead still to come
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
- **Pre-work:** Python 3.12.10 for Windows, unpacked from the Python
  Software Foundation's NuGet package (the installer would have overwritten
  the registry entries of the Store's Python and Miniconda), its hash pinned in `mocap-studio` `DEPENDENCIES.md` with the exception to
  the Docker rule; not the Store's Python
- **Out of scope:** fixing the list (task 2); any bundle
- **Tests:** the existing suite on Windows; the window checked on the
  neutral film. Rafael tries it with a copy of a film and decides: go on, or
  option B

### Result (2026-12-20, Rafael's PC, neutral film, Windows at 150 %)

Suite on Windows: 487 passed, 1 skipped (the manual's DocBook stylesheets).
Without VERO's files the 2 pt-BR tests fail; nothing else does.

Works as in Docker:
- typing with the ABNT2 layout (`ç`, dead keys `´` and `~`), arrows, Home,
  End, Page Up and Down, Tab and Enter; the focus stays in the script;
- open film, save, backup, bible panel and form, front matter, settings;
  copy to the system clipboard; PDF made; pt-BR suggestions;
- the same film made on both sides has the same bytes in every file but the
  times in `history/`.

Better: from the click to the film open in 0.4 s, against about 20 s in Docker.

Differences:

| Difference | Mark | In the proof |
|---|---|---|
| On a scaled screen text is measured at 96 dpi and drawn at the screen's: text past the margin, underlines and cursor off | blocks writing | adjusted: measured on a `wx.ScreenDC` |
| wxPython 4.2.5 leaves menus, bible panel and dialogs light in the dark theme | to fix | 4.4.0, with `App.SetAppearance` |
| Without DPI awareness the window is blurred | to fix | system DPI; on a second screen with another scale Windows resizes the picture |
| Tab bar and status sizes are pixels for a 100 % screen: text cut | to fix | scaled |
| Default screen font 13 px, too small at 150 % | to fix | 10 points |
| pt-BR dictionary missing | to fix | from the Docker image |
| Manual needs the DocBook stylesheets | to fix | prebuilt HTML |
| `util.getPDFViewer` finds no viewer, though Acrobat is the default | to fix | `os.startfile` |
| `MyCtrl.OnSize` makes an empty bitmap when the window has no size yet: an error in the log, no effect seen | to fix | logged |
| Windows' look for buttons, lists and file dialogs | accept | — |

Not checked by script, left to Rafael's trial: drag and drop in the bible,
the mouse wheel, the PDF opening in the viewer, long writing.

Changing the theme in Settings changes the page at once, but the menus and
dialogs only at the next start, as in Docker.
