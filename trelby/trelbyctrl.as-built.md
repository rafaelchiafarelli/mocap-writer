# trelbyctrl.py — as built

`trelby/trelbyctrl.py` (1706 lines) is `MyCtrl`, the wx widget that edits
one script. One instance per tab, inside a `MyPanel`
(`trelby/trelbypanel.py:35`). It owns the `Screenplay`, turns keys and mouse
events into `Screenplay` commands, paints the result through the active view
mode, and runs the file, dialog and report actions for its script. The
frame (`trelby/trelbyframe.py`) forwards most menu items to the current tab's
`MyCtrl`.

## State

Set in `__init__` / `clearVars` / `createEmptySp` / `refreshCache`
(`trelby/trelbyctrl.py:59-143`):
- `sp` — the `Screenplay`; `gd` — the shared `GlobalData`; `panel` — parent
  `MyPanel`.
- `untitledKey` — names the tab's recovery copy while it has no file
  (`autosave.newUntitledKey`, set by `createEmptySp`,
  `trelby/trelbyctrl.py:123`; safe-writing/autosave/1).
- `fileName` (None for a new or imported script), `fileNameDisplay` (unique
  among open tabs: `name`, `name-2`, …, `trelby/trelbyctrl.py:592`).
- `chX`, `chY` — Courier character width and line height in mm at the
  script's font size; `pageW`, `pageH` — page size in pixels; `mm2p` —
  pixels per mm (`trelby/trelbyctrl.py:132-143`).
- `mouseSelectActive`; the find dialog's last settings `findDlg*`.
- Class attribute `screenBuf` — the double-buffer bitmap on platforms that
  need it (`trelby/trelbyctrl.py:891-906`).

## Key functions

Files
- `loadFile(fileName)` (`trelby/trelbyctrl.py:150`: a name ending in
  `.trelby` is refused; a pending recovery copy is offered by
  `askRecovery(fileName, ask)` (`trelby/trelbyctrl.py:201`,
  safe-writing/autosave/2) and, accepted, read instead of the file and the
  tab marked changed; `recovered` (`trelby/trelbyctrl.py:176`) says so to
  `MyFrame.loadFilmSettings`, which would otherwise mark it unchanged; after the open, `scenenumbers.report` problems
  are shown, never fixed, `trelby/trelbyctrl.py:185-195`; anything else → `readFountain`,
  `trelby/trelbyctrl.py:237`: `fountain.load` on the UTF-8 bytes, after
  `fountain.importOptions` when an import passes options; errors
  through `loadError`, `trelby/trelbyctrl.py:254`),
  `saveFile(fileName)` (`trelby/trelbyctrl.py:264`: adds `.fountain` unless
  the name ends in it, gives the scene numbers (`numberScenes`,
  `trelby/trelbyctrl.py:410`: `scenenumbers.prepareSave`; if it refuses,
  asks to renumber all, else the save is cancelled), `fountain.generate`; after writing, stores the new
  `fountainSource`, updates MRU, writes the film records of the tab's own
  film (`openFilm`, `trelby/trelbyctrl.py:310`: the open film whose
  script this tab holds, not the current tab's, bugs/editor/20; then
  `saveFilmSettings`, `renameFilmScenes`, `saveFilmAnnotations`,
  `trelby/trelbyctrl.py:317-364`) and shows `showLost`,
  `trelby/trelbyctrl.py:470`, if some elements will not read back the
  same; a successful save clears the recovery copies of the old and the
  new name and the untitled key, and a film's script starts a copy of the
  film (`MyFrame.backupFilm`, `trelby/trelbyctrl.py:298`), `trelby/trelbyctrl.py:289`); `setFile` tells the frame (`scriptFileChanged`), so the current
  tab's film follows a new file name,
  `OnRenumberScenes` (Script → Renumber all scenes, with a warning,
  `trelby/trelbyctrl.py:444`),
  `importFile(fileName)` → True when imported (`trelby/trelbyctrl.py:504`; a `.fountain`, any
  case, first asks the Import → Fountain options (`askFountainOptions`,
  `trelby/trelbyctrl.py:486`, front-matter/import/1: remove emphasis
  markup, sections and synopses as notes, title page lines as action,
  keep the title page; only the last ticked at first; Cancel imports
  nothing), then is read by `readFountain` with them and the tab stays untitled,
  `trelby/trelbyctrl.py:507-521`; other files by file-name ending to
  `myimport`; `.pdf`, any case, → `importPdf`,
  `trelby/trelbyctrl.py:533`), `OnSave` / `OnSaveScriptAs`
  (`trelby/trelbyctrl.py:1648-1673`; Save As offers Fountain and All
  files), `OnRevertScript`
  (`trelby/trelbyctrl.py:1317`), `canBeClosed` (`trelby/trelbyctrl.py:1258`;
  once the changes are given up, or there were none, it clears the
  recovery copy, so Close, the tab's X and Revert all do,
  `trelby/trelbyctrl.py:1275`), `clearAutosave(otherFileName)` (the
  file's, the untitled key's and another name's copies; never raises,
  `trelby/trelbyctrl.py:1281`).
- `getExportable(action)` (`trelby/trelbyctrl.py:858`) → paginated script
  (a copy without notes if `pdfRemoveNotes`), after an optional error check.
- `OnExportScript` (`trelby/trelbyctrl.py:1675`) — format by the save
  dialog's filter index 0–5: PDF, RTF, FDX, HTML, Fountain, text;
  `getExportText` / `getExportHtml` ask their one option first
  (`trelby/trelbyctrl.py:551-579`). `OnPrint` (`trelby/trelbyctrl.py:1727`); both make the PDF with
  `makePDF` (`trelby/trelbyctrl.py:1738`; for a film's script it first sets
  `sp.frontPages` to the film's front matter pages, front-matter/print/1), which shows a `TrelbyError`
  (an unusable custom PDF font) and returns None.

Keyboard
- `OnKeyChar(ev)` (`trelby/trelbyctrl.py:1930`): see
  `../trelby.process.md`, stage 3. The key code is `util.eventKeyCode(ev)`: the Unicode
  character, or the `WXK_` code for keys that have none (arrows, Home, End,
  F-keys). Plain characters go to `sp.addCharCmd`;
  other keys through `gd.mainFrame.kbdCommands` to `MyFrame.On<Name>` (menu
  commands) or `self.cmd<Name>(cs)`. Then `cmdPost`, timed re-pagination,
  scroll into view, `updateScreen`.
- `cmd<Name>` methods (`trelby/trelbyctrl.py:1773-1928`) are one-line
  forwards to `Screenplay`; `cmdDelete` / `cmdDeleteBackward` cut the
  selection instead when there is one (`trelby/trelbyctrl.py:1799-1809`);
  `cmdMovePageUp/Down` → `pageCmd` (`trelby/trelbyctrl.py:1297`, also pages
  the completion list). `cmdSpeedTest` and `cmdTest` are developer hooks
  (`trelby/trelbyctrl.py:1868-1924`).

Mouse and scrolling
- `OnLeftDown` / `OnMotion` / `OnLeftUp` select with the mouse through
  `gd.vm.pos2linecol` (`trelby/trelbyctrl.py:910-1019`); two clicks select the word under the
  pointer and three or more the whole element (`OnLeftDClick`,
  `multiClick`, `trelby/trelbyctrl.py:945-981`, bugs/editor/14-16, fixed
  2026-10-28): wx reports no triple click, so a `clicks.ClickCounter`
  counts presses on the same line within 0.5 s; a double click on text
  shown as annotated opens those annotations instead
  (`annotationsClicked`, `trelby/trelbyctrl.py:956`, real-use/snags/1:
  `Annotations.at` over `annotationPlaces`, then
  `MyFrame.annotationsClicked`); a double click on a space
  or punctuation selects the element; `OnLeftDown` first takes the keyboard
  focus, because wxGTK does not give it to this control on a click; a
  click on a scene number (`gd.vm.sceneNumberAt`) puts the cursor on the
  heading and shows `sceneNumberWarning` (`trelby/trelbyctrl.py:982`:
  numbers are permanent, with "do not show this again for the next 5
  clicks", `scenenumbers.clickWarning`) instead of selecting; `OnRightDown` shows
  the element-type menu (`trelby/trelbyctrl.py:1039`); `OnMouseWheel` moves
  the top line by `mouseWheelLines`, or zooms in / out with Ctrl held
  (`trelby/trelbyctrl.py:1054-1061`), or, with a horizontal wheel or Shift
  held, scrolls sideways three characters (`trelby/trelbyctrl.py:1063-1074`,
  bugs/editor/12); `OnScroll` follows the scroll bar
  (`trelby/trelbyctrl.py:1088`), `OnHScroll` the horizontal one
  (`trelby/trelbyctrl.py:1084`).
- `makeLineVisible`, `isLineVisible`, `adjustScrollBar`
  (`trelby/trelbyctrl.py:623-692`). `hOffset` is how far a page wider than
  the widget is scrolled left (`trelby/trelbyctrl.py:68`, bugs/editor/12):
  `makeLineVisible` ends with `followCursor`, which keeps the cursor's
  column in view (`viewmode.followOffset`, `trelby/trelbyctrl.py:644`),
  and `adjustScrollBar` shows the panel's horizontal scroll bar only while
  `getContentWidth` is wider than the widget (`trelby/trelbyctrl.py:680-692`).

Painting
- `OnPaint` (`trelby/trelbyctrl.py:1996`): workspace fill, then either one
  endless page (draft, `dpages` empty) or a rectangle + shadow per
  `DisplayPage`; per `TextString`: a scene heading's hatch, the tint of
  annotated text and the margin mark where an annotation starts, when
  annotations are shown (`annotationMarks`, `trelby/trelbyctrl.py:384`,
  drawn at `trelby/trelbyctrl.py:2076`)
  (`cfgGui.sceneHatchBrush`, `trelby/trelbyctrl.py:2067`), note box, selection, show-formatting
  marks, page-break lines (draft only, by `cfgGl.pbi`), cursor; then
  underlines and text; then `drawAutoComp` (`trelby/trelbyctrl.py:2220`).
- Props: in an Action line, each run `propwords.find_prop_words` finds
  (with the cursor's column on the cursor's line, so a run being typed is
  not underlined yet)
  in the line's own text (not the screen text, which is all caps when the
  Action style is) gets an underline of the text pen; display only
  (`trelby/trelbyctrl.py:2184-2196`). A line already underlined by its
  style gets no extra underline.
- Text color: `cfgGui.textColor`, or the per-type color when
  `useCustomElemColors`; header/continued texts (line −1) use
  `textHdrColor` (`trelby/trelbyctrl.py:2168-2174`).
- `updateScreen` / `updateCommon` (`trelby/trelbyctrl.py:710-762`): first
  `scenenumbers.numberFinished` (`trelby/trelbyctrl.py:712`; a finished
  scene heading gets its number, fountain-native/scenes/6), then scroll
  bar, status area (page, element, next Tab/Enter types), the tab's act
  panel (`trelby/trelbyctrl.py:741`, `trelby/actpanel.py:40`), the bible
  panel's scene line (`BiblePanel.showScene`, `trelby/trelbyctrl.py:743-747`,
  film-bible/links/1), Undo/Redo enable. `applyGlobalCfg` repaints every tab's act panel for a theme
  change (`trelby/trelbyctrl.py:790`).

Clipboard
- `OnCut(doUpdate, doDelete, copyToClip)` (`trelby/trelbyctrl.py:1338`),
  `OnCopy`, `OnPaste(clines)` (`trelby/trelbyctrl.py:1396`) — the internal
  clipboard lives on the frame (`MyFrame.clipboard`).
- `OnCopySystem(formatted)` (`trelby/trelbyctrl.py:1358`), `OnPasteSystemCb`
  (`trelby/trelbyctrl.py:1410`, each non-empty line → one Action element).

Settings and dialogs
- `applyCfg(newCfg)` (`trelby/trelbyctrl.py:759`) — script settings;
  `applyGlobalCfg(newCfgGl, writeCfg)` (`trelby/trelbyctrl.py:767`) — global
  settings: rebuilds `ConfigGui`, keyboard table, every tab's cache, writes
  `default.conf`.
- `OnSettings` / `OnScriptSettings` (`trelby/trelbyctrl.py:1749-1767`)
  open `CfgDlg` on a deep copy; Apply and OK call the apply function.
- Script dialogs on deep copies, stored back on OK: auto-completion, titles,
  headers, locations, script dictionary (`trelby/trelbyctrl.py:1099-1166`);
  watermark (`trelby/trelbyctrl.py:1168`); find (`trelby/trelbyctrl.py:1550`),
  spell check (`trelby/trelbyctrl.py:1564`), delete elements
  (`trelby/trelbyctrl.py:1614`), goto scene (a permanent number, `12.A`;
  a message when no scene has one yet) / page
  (`trelby/trelbyctrl.py:1456-1528`), find next error
  (`trelby/trelbyctrl.py:1533`).
- Reports (`trelby/trelbyctrl.py:1175-1193`) and compare
  (`trelby/trelbyctrl.py:1195`).

## Extension points

- **Colors** are read in `OnPaint` and `drawAutoComp` from `gd.cfgGui`
  pens/brushes/colours only; a new color is a `ConfigGlobal` color var plus
  its use here (`config.as-built.md`, Extension points).
- **Screen fonts / zoom**: `refreshCache` derives `pageW` and `mm2p` from
  the view mode's `getPageWidth` (`trelby/trelbyctrl.py:136-143`); any zoom
  has to change what `getPageWidth` / the fonts return and then call
  `refreshCache` on every tab, as `applyGlobalCfg` does
  (`trelby/trelbyctrl.py:783-787`). The zoom does exactly that:
  `OnZoomIn` / `OnZoomOut` / `OnZoomReset` change `cfgGl.zoom` and, if it
  changed, `applyZoom` rebuilds `ConfigGui`, refreshes every tab, updates
  the status area and writes the global config to `confFilename`
  (`trelby/trelbyctrl.py:809-832`). No re-pagination: the PDF layout does
  not change.
- **Theme from the menu**: `OnDarkTheme(dark)` (`trelby/trelbyctrl.py:834-847`)
  calls `cfgGl.setTheme`, rebuilds `ConfigGui`, repaints the frame (tab bar
  and status area use theme colors too) and writes the global config. GTK
  menus and dialogs only follow after a restart (`docker/run.sh` reads the
  theme at start).
- **Import formats**: one more `elif` on the file-name ending in
  `importFile` (`trelby/trelbyctrl.py:523-536`) plus the file-dialog
  wildcard in `MyFrame.askImportFile` (`trelby/trelbyframe.py:1383-1417`).
- **Export formats**: one more filter in the wildcard and branch in
  `OnExportScript` (`trelby/trelbyctrl.py:1684-1718`); the branch order is
  the filter index.
- **New command**: a `Command` in `ConfigGlobal` (alphabetical) and either a
  `cmd<Name>` here or, with `isMenu=True`, an `On<Name>` on `MyFrame`.

## Gotchas

- When `loadFile` fails, `MyFrame.openScript` has already made a new tab
  if the current one was touched (`trelby/trelbyframe.py:780-785`), so an
  empty tab stays open.
- `importFile` picks the importer by the lower-cased extension
  (`trelby/trelbyctrl.py:523`); anything not listed, a name without an
  extension included, is read as plain text.
- `OnCopySystem` lays the selection out in a temporary `Screenplay` with a
  copy of the script's `Config`, so a formatted copy has the script's
  indents and styles (`trelby/trelbyctrl.py:1358-1394`); the lines arrive
  already wrapped by the script.
- `OnPaint` keys its per-font text batches by testing
  `fi.font not in texts`, where `texts` is a list of `(font, data)` tuples
  (`trelby/trelbyctrl.py:2161-2164`); the test is always true, so every
  string gets its own `DrawTextList` call. Output is correct, just slower.
- Test-mode hotkeys (with `--test`): `å` loads `trelby/sample.fountain`,
  `¤` runs `cmdTest`, `½` `cmdSpeedTest`; written as `\xe5` / `\xa4` /
  `\xbd` escapes (`trelby/trelbyctrl.py:1950-1957`), the characters of
  upstream's 2006 code.
- `toolbarshown` and the `KC_CTRL_*` constants at the top
  (`trelby/trelbyctrl.py:43-54`) are unused, as are the same names in
  `trelby/trelby.py:21-32`.

## Tests

- None. `MyCtrl` needs a running wx app; the suite tests `Screenplay`
  directly. The import dispatch, export dispatch, painting and clipboard
  code have no automated coverage.
