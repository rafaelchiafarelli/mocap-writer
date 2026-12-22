# Trelby pipeline

Trelby is a wxPython screenplay editor. It keeps a script as a flat list of
wrapped lines, lays those lines out in pages with the same arithmetic the PDF
uses, and opens and saves them as Fountain (`.fountain`). It imports seven
foreign formats (PDF through a layout profile) and exports six.

This file is the **stage-by-stage spec** of what the program does, in the
order a session runs. Per-module detail is in each folder's `CLAUDE.md` (and
`trelby/<module>.as-built.md` for the large modules). The user manual is
`doc/manual.xml`. Trelby's own `.trelby` format was removed (2026-10-25,
fountain-native/io/3 and io/4).

Baseline: Trelby 2.4.16.2 (`trelby/misc.py:21`) as forked into
`mocap-writer`.

---

## Inputs

- **command line** — `trelby.py [--test] [--conf <file>] [script ...]`,
  parsed by `opts.init()` (`trelby/opts.py:5`). Every argument that is not a
  flag is a script to open.
- **global config** — `<confPath>/default.conf` (`trelby/globaldata.py:67`),
  `key:value` lines read into `config.ConfigGlobal`. `confPath` is
  `$XDG_CONFIG_HOME/trelby`, else `~/.trelby` if it exists, else
  `~/.config/trelby` (`trelby/misc.py:57-64`); `%APPDATA%\mocap-writer` on
  Windows (`trelby/misc.py:71`), with `log.txt` beside it for what a
  program without a console prints (`trelby/winui.py:41`).
- **window state** — `<confPath>/state` (`trelby/globaldata.py:68`): window
  position and size, view mode, recently used files, whether annotations
  are shown (`GlobalData.stateVars`, `trelby/globaldata.py:32`).
- **global spell-checker dictionary** — `<confPath>/spell_checker_dictionary`
  (`trelby/globaldata.py:69`).
- **scripts** — `.fountain` files; foreign scripts through
  File → Import.
- **bundled data** — `trelby/dict_en.dat` (spell checker),
  `trelby/names.txt` (name database), `trelby/resources/` (icons, splash,
  quotes), `trelby/locales/` (gettext catalogs).

## Stage 0 — startup

- `trelby.py:6` calls `trelby.trelby.main()` (`trelby/trelby.py:146`).
- Importing `trelby/trelby.py` already loads the translation catalog
  (`trelby/trelby.py:35` → `translations.trelby_translations_load()`,
  `trelby/translations.py:10`). It picks the language from `$LANG`, falls back
  to the base language and then to `en`, and calls `gettext.install()`, which
  puts `_` into builtins. Every other module uses that builtin `_` without
  importing it.
- `main()` runs `opts.init()` (`trelby/trelby.py:147`), builds `MyApp` and
  enters the wx main loop (`trelby/trelby.py:152-154`).
- `MyApp.OnInit` (`trelby/trelby.py:40`), in order:
  1. refuses wxPython other than 4.x (`trelby/trelby.py:42`);
  2. `misc.init()` (`trelby/trelby.py:54`) sets the platform flags,
     `progPath` (the repository root, `trelby/misc.py:55`) and `confPath`,
     and creates `confPath`; `util.init()` (`trelby/trelby.py:55`) builds the
     character tables and the in-memory DC used to measure text;
  3. `GlobalData()` (`trelby/trelby.py:57`, `trelby/globaldata.py:17`) holds
     the paths, the MRU list and the three view-mode objects;
  4. `os.chdir(misc.progPath)` (`trelby/trelby.py:72`);
  5. **config load**: `ConfigGlobal()` + `setDefaults()`
     (`trelby/trelby.py:74-76`; `setDefaults` checks that the command list is
     alphabetical, picks the platform screen fonts and looks for a PDF
     viewer, `trelby/config.py:1563`). If `default.conf` exists it is loaded
     (`trelby/trelby.py:82`), otherwise the defaults are written out
     (`trelby/trelby.py:86`). `ConfigGui(cfgGl)` turns colors and font names
     into wx pens, brushes and fonts (`trelby/trelby.py:92`,
     `trelby/config.py:1631`). The file dialogs start in the config's
     `scriptDir`, or in `$MOCAP_WRITER_WORK_DIR` when that is a directory
     (set by `docker/run.sh`, `trelby/trelby.py:97-103`);
  6. window state and view mode (`trelby/trelby.py:109-111`) and the global
     spell-checker dictionary (`trelby/trelby.py:117`);
  7. `MyFrame` is created and `init()` adds the first, empty tab
     (`trelby/trelby.py:119-121`); each command-line script is opened with
     `openScript` (`trelby/trelby.py:124`), which offers a crashed run's
     unsaved changes to that script (`MyCtrl.askRecovery`); then the
     untitled tabs a crashed run left are offered back
     (`MyFrame.offerUntitledRecovery`, `trelby/trelby.py:127`,
     safe-writing/autosave/2);
  8. `checkFonts()` warns if a screen font is not fixed-width
     (`trelby/trelby.py:136`, `trelby/trelbyframe.py:845`);
  9. **splash**: if `splashTime > 0` (default 3 s, `trelby/config.py:1208`) a
     `SplashWindow` is shown and closes itself on a one-shot timer
     (`trelby/trelby.py:139`, `trelby/splash.py:61-64`, `trelby/splash.py:112`).

## Stage 1 — main window and editor

- `MyFrame.__init__` (`trelby/trelbyframe.py:61`) builds the menus
  (`trelby/trelbyframe.py:110-270`), the vertical toolbar from the SVG icons in `trelby/resources/`
  (recolored for dark system themes, `trelby/trelbyframe.py:278-323`), the tab bar
  (`misc.MyTabCtrl`), the status area (`misc.MyStatus`) and the right-click
  menus (`trelby/trelbyframe.py:384-407`).
- Each open script is one tab: a `MyPanel` (`trelby/trelbypanel.py:9`)
  holding a `MyCtrl` editor widget (`trelby/trelbyctrl.py:57`), a vertical
  scroll bar, a horizontal one under the editor while the page is wider
  than it (the view also follows the cursor sideways, bugs/editor/12) and,
  at the right, the act panel (`trelby/actpanel.py:12`):
  the acts, their sizes in scenes and the cursor's act, untouched by zoom
  and scrolling (story-structure/acts/2). `MyCtrl` owns one `Screenplay` (`self.sp`) and binds paint,
  mouse and key events (`trelby/trelbyctrl.py:70-79`).
- The **bible panel** (film-bible/tree/1, `trelby/biblepanel.py:27`) sits
  left of the tabs in a splitter (`MyFrame.splitter`,
  `trelby/trelbyframe.py:353`), unsplit while hidden; View → Bible
  (Ctrl+Shift+B) shows or hides it (`showBible`,
  `trelby/trelbyframe.py:1361`), and opening or making a film shows it
  (`setFilm`, `trelby/trelbyframe.py:969`). It always holds the bible of
  the current tab's film, or, for a script of no film, a line saying so
  (`showFilm`, `trelby/trelbyframe.py:980`, bugs/editor/20); another
  film's bible first saves the field being typed into its own film and
  selects nothing, since ids repeat from film to film (`setBible`,
  `trelby/biblepanel.py:145`). One
  tree per map (Sets, Characters, Props, Wardrobe), child items nested;
  New, New child, Rename, Delete (with confirmation, naming the child
  items and the scenes that use it), drag an item onto another item of its
  map to make it a child or onto the map to move it to the top level; every
  change is written to the film at once, as made by `creator`. The
  selected item's form is under the tree (film-bible/maps, `BibleForm`):
  every catalog field of its map by group, each with a state button; an
  edit is saved when the field loses the focus or on Enter, as
  `creator-approved`; a proposal is approved from its state button, which
  changes nothing but its state; files are copied into the item's folder
  (Add… or a drop); a per-scene group is filled for one scene at a time.
  Under the panel's buttons, the cursor's scene and the bible items linked
  to it, kept up to date by `MyCtrl.updateCommon`. From script → Link
  scenes to sets (film-bible/links/1) reads each numbered scene heading's
  location (no INT./EXT., no time of day) and lists the links to the sets
  named so (by name or alias, case and accents ignored, ticked) and a new
  set per unknown location (unticked: never made silently); scenes with
  no number yet are left out until a save numbers them. From script → Find
  props (film-bible/links/2) lists, per numbered scene, the runs of
  capitalized words in Action: links to known props (by name or alias, a
  plural `s` ignored, ticked) and new props (unticked); speaking
  characters, bible characters and the film's "not a prop" words are
  skipped, and the run being typed is left out; the runs not made can then
  be marked "not a prop" for the whole film (the `not-props` record in the
  film's database). From
  script → Find characters (film-bible/links/5) lists the speakers of the
  numbered scenes (no extension such as `(V.O.)`, no `^`): links to known
  characters (by name or alias, ticked) and new characters, named as the
  script writes them, with their scenes (unticked). A
  wardrobe item's form has Worn by: a character, then the scenes it wears
  it in (film-bible/links/3); From script → Wardrobe gaps lists, per
  numbered scene, the bible characters who speak there with no wardrobe
  linked to them there: a gap, not an error. A wardrobe item with no
  character is allowed. Scenes are also linked by hand (film-bible/links/6):
  the form of a set, character or prop has Scenes… (a checklist of the
  script's numbered scenes, `12 — INT. ROOM - DAY`, plus scenes the item
  names that the script no longer has; OK links the ticked and unlinks the
  unticked in one write, `bibleedit.setScenes`), and the panel's This
  scene…, enabled in a numbered scene, ticks every set, character and
  prop in the cursor's scene (child items indented under their parent) and
  writes only the items whose link changed (`bibleedit.setSceneItems`);
  wardrobe's character links are never touched. An unlink is not
  remembered: From script offers that link again. An item's right-click menu has Copy (a copy named
  `<name> copy` beside it, new ids, no scenes; the creator is told the
  scenes the original is used in) and Copy to another film… (a folder
  with a film: the item, its files and child items go into that film's
  bible with its ids, without scenes and without links to items of this
  film; a film open in the window is copied into through its open bible),
  film-bible/links/4. Delete names the scenes that still use the
  item before asking.
- `createEmptySp()` (`trelby/trelbyctrl.py:120`) starts a script with the
  default title page and header (`trelby/titles.py:13`,
  `trelby/headers.py:16`).
- Menu commands go to `MyFrame.On<Name>`, which mostly forwards to the
  current tab's `MyCtrl.On<Name>` (e.g. `trelby/trelbyframe.py:1375-1379`).
- Status area: page `x / y`, current element type, and what Tab and Enter
  will produce next (`MyCtrl.updateCommon`, `trelby/trelbyctrl.py:723`), and
  the zoom control `- 100 % +` (`trelby/misc.py:242-247`). The status area
  passes the keyboard focus back to the script when a click gives it focus
  (`MyFrame.OnStatusFocus`, `trelby/trelbyframe.py:1736`).

- **Front matter** (front-matter/record/1): the bible panel's tree starts
  with a Front matter node; selected, it shows the film's front matter in
  a form under the tree (title page, then the overview, pitch and
  argument pages with their Include ticks), saved to
  the film's database as it is edited (`frontmatter.save`). In
  a film the title page is the front matter's (front-matter/title/1):
  every save of the film's script writes its Fountain title block from
  the record (Title, Subtitle, Episode, Credit, Author(s), Contact; none
  when the title page is empty) and builds the title pages from it; an
  edit in the form marks the open script changed; Script → Title pages…
  points to the front matter instead of opening its dialog. A script of
  no film keeps its own title pages.

## Stage 2 — the screenplay model

- A `Screenplay` (`trelby/screenplay.py:51`) is a flat list `lines` of
  `Line(lb, lt, text)` (`trelby/line.py:16`), plus the cursor (`line`,
  `column`), the selection (`mark`), the page table (`pages`) and the undo
  chain. It also owns per-script `config.Config` (`cfg`), `Titles`,
  `Headers`, `Locations`, `AutoCompletion` and a script spell-checker
  dictionary (`trelby/screenplay.py:52-129`).
- **Line types** (`trelby/screenplay.py:17-25`): `SCENE`, `ACTION`,
  `CHARACTER`, `DIALOGUE`, `PAREN`, `TRANSITION`, `SHOT`, `NOTE`, `ACTBREAK`.
  Each has a one-character code and a name in `config._init`
  (`trelby/config.py:1812`).
- **Line breaks** (`trelby/screenplay.py:6-14`): `LB_SPACE` (soft wrap at a
  space), `LB_NONE` (soft wrap inside a word), `LB_FORCED` (hard line break
  inside an element), `LB_LAST` (end of element). `LB_SPACE2` exists only to
  read old files.
- **Element** = consecutive lines up to and including an `LB_LAST` line; all
  its lines have the same type. **Paragraph** = lines up to an `LB_FORCED` or
  `LB_LAST`. **Scene** = the elements from one `SCENE` (or `ACTBREAK`)
  element to the next (`trelby/screenplay.py:1148`).
- **Wrapping**: `wrapLine` cuts text at the element type's width in
  characters (`trelby/screenplay.py:868`); `rewrapPara` re-joins one
  paragraph and re-wraps it while keeping the cursor in place
  (`trelby/screenplay.py:934`). `reformatAll` re-wraps the whole script and
  must not run while there is undo history (`trelby/screenplay.py:832`).
- **Pages**: `paginate()` (`trelby/screenplay.py:1230`) fills
  `pages[i]` = index of the last line on page `i` (`pages[0] = -1`).
  Vertical space is counted in tenths of a line: each line is 10, plus the
  type's `beforeSpacing` / `intraSpacing`. Page capacity is
  `cfg.linesOnPage`, derived from paper height, margins and font size
  (`trelby/config.py:653-656`), minus header lines, `CONTINUED:` and
  `(cont'd)` lines. Breaks are moved back so that scene headings, shots and
  characters are not left at the bottom of a page and at least
  `pbActionLines` / `pbDialogueLines` lines of action / dialogue stay
  together (`trelby/screenplay.py:1298-1374`). `pagesNoAdjust` keeps the
  breaks before that adjustment.
- **Element-type sequencing rules** are only checked, not enforced, by
  `findError` (`trelby/screenplay.py:2155`): a character must be followed by
  a parenthetical or dialogue, a parenthetical must follow a character or
  dialogue, dialogue must follow a character or parenthetical.

## Stage 3 — editing and keyboard

- `MyCtrl.OnKeyChar` (`trelby/trelbyctrl.py:1930`) receives every key, with the
    key code from `util.eventKeyCode` (`trelby/util.py:215`): the Unicode
    character, or the `WXK_` code for arrows, Home, End and other keys that
    have none. A key that matches no command is skipped, and GTK then uses an
    arrow to move the keyboard focus to another widget.
  - A printable character without Ctrl/Alt (`util.isValidInputChar`:
    code 32–255 minus 0x7F–0x9F and 0xAD, `trelby/util.py:225`) replaces the
    selection if `overwriteSelectionOnInsert` and is inserted with
    `Screenplay.addCharCmd` (`trelby/trelbyctrl.py:1933-1959`).
  - Anything else is looked up in `MyFrame.kbdCommands`
    (`trelby/trelbyframe.py:758-776`, built from `cfgGl.commands`,
    `trelby/config.py:743`). Menu commands call `MyFrame.On<Name>`; the rest
    call `MyCtrl.cmd<Name>` (`trelby/trelbyctrl.py:1966-1972`), which mostly
    forward to `Screenplay.<name>Cmd`.
  - After every command: `cmdPost` fixes the column and refreshes
    auto-completion (`trelby/screenplay.py:2478`); the script is re-paginated
    if `paginateInterval` seconds (default 1) have passed
    (`trelby/trelbyctrl.py:1983-1989`); the cursor line is scrolled into view
    (and its column, sideways, when the page is wider than the editor)
    and the screen is redrawn (`trelby/trelbyctrl.py:1991-1994`).
- **Enter** (`NewElement`, `trelby/config.py:999`) →
  `Screenplay.splitElementCmd` (`trelby/screenplay.py:2856`): splits the
  element at the cursor and gives the new element the current type's
  `newTypeEnter`. If an auto-completion list is open, the selected item
  replaces the line first (`trelby/screenplay.py:1529-1534`).
- **Tab** (`trelby/config.py:1141`) → `Screenplay.tabCmd`
  (`trelby/screenplay.py:2865`): at the end of a non-empty element (or before
  the closing `)` of a parenthetical) it creates a new element of type
  `newTypeTab` (`tabMakesNew`, `trelby/screenplay.py:1713`); otherwise it
  converts the current element to the next one of the Tab cycle.
  **Shift-Tab** converts to the previous one (`trelby/screenplay.py:2879`).
  The cycle is `ConfigGlobal.tabOrder`, Scene → Action → Character →
  Dialogue → Scene by default; an element outside it converts to Action
  both ways (`ConfigGlobal.nextTypeTab`, `trelby/config.py:1459-1475`).
- The Enter/Tab table and the cycle are **global**, not per script:
  `ConfigGlobal.types` (`trelby/config.py:694-740`), one `TypeGlobal` per
  line type (`trelby/config.py:231`), editable in Settings → Elements; the
  cycle only in the config file (`TabOrder`).

  | current     | Enter      | Tab (new)  | Tab (convert) | Shift-Tab  |
  |-------------|------------|------------|---------------|------------|
  | Scene       | Action     | Character  | Action        | Dialogue   |
  | Action      | Action     | Character  | Character     | Scene      |
  | Character   | Dialogue   | Paren      | Dialogue      | Action     |
  | Dialogue    | Character  | Action     | Scene         | Character  |
  | Paren       | Dialogue   | Action     | Action        | Action     |
  | Transition  | Scene      | Transition | Action        | Action     |
  | Shot        | Action     | Character  | Action        | Action     |
  | Act break   | Scene      | Action     | Action        | Action     |
  | Note        | Action     | Character  | Action        | Action     |

- **Typing rules** in `addCharCmd` (`trelby/screenplay.py:2889`):
  - the first letter of a sentence is upper-cased when `capitalize` is on
    (`capitalizeNeeded`, `trelby/screenplay.py:2086`);
  - a lone `i` becomes `I` when `capitalizeI` is on
    (`trelby/screenplay.py:2950-2965`);
  - an element whose whole text becomes `INT.` or `EXT.` turns into a Scene
    (`trelby/screenplay.py:2971-2974`);
  - typing `(` as the only text of a Dialogue or Character element turns it
    into a Parenthetical `()` (`trelby/screenplay.py:2975-2981`).
- Element type changes: Alt+letter shortcuts (e.g. Alt+A Action,
  `trelby/config.py:767`) and the right-click menu call `convertTypeTo` (`trelby/screenplay.py:1412`, `trelby/trelbyctrl.py:87`).
- **Undo**: each edit records an `undo.*` object (`trelby/undo.py`) on a
  doubly linked list; consecutive typing and deleting are merged into word
  steps; history is trimmed past ~5 MB (`addUndo`,
  `trelby/screenplay.py:3040-3093`).
- **Auto-completion**: Scene, Character, Transition and Shot elements offer
  the matching earlier lines of the same type plus the configured list
  (`getMatchingText`, `trelby/screenplay.py:1764`).
- **Clipboard**: the internal clipboard keeps typed lines (`ClipData`,
  `trelby/screenplay.py:3184`); pasting from the system clipboard turns each
  non-empty text line into an Action element (`trelby/trelbyctrl.py:1410`).

## Stage 4 — screen rendering (`viewmode`)

- `MyCtrl.OnPaint` (`trelby/trelbyctrl.py:1996`) asks the active view mode
  (`gd.vm`, `trelby/globaldata.py:117`) for `getScreen(ctrl, True, True)` →
  `(texts, dpages)`: positioned `TextString`s and, outside draft mode, page
  rectangles (`trelby/viewmode.py:122`). It then paints the workspace, pages,
  scene-heading hatches (a diagonal hatch in the Scene heading hatch
  color behind every scene heading line, so a scene's start stands out
  from Action; screen only, Rafael 2026-10-28), note boxes, selection,
  page-break lines, cursor, the text (one font per
  `TextString`) and the auto-completion popup.
- **Draft** (`ViewModeDraft`, `trelby/viewmode.py:262`): one endless page;
  each line is `fontYdelta` pixels (default 18) below the previous one plus
  its spacing; x comes from the element indent times the screen font's
  character width.
- **Layout** (`ViewModeLayout`, `trelby/viewmode.py:341`) and **side by
  side** (`ViewModeSideBySide`, `trelby/viewmode.py:485`): pages are built
  with `Screenplay.generatePMLPage(..., forPDF=False, ...)`
  (`trelby/screenplay.py:566`), the same code the PDF uses, and their
  millimeter positions are scaled to pixels by `ctrl.mm2p`
  (`trelby/trelbyctrl.py:139`).
- **Scene numbers** are shown left of each heading in every mode (and
  right of it in the page modes), in the header color: the permanent
  number, or in parentheses the one it will get once its heading is
  finished (`(12.A)`),
  `?` when none fits (`scenenumbers.labels`). They are never part of the
  heading's text; a click on one shows a warning that numbers are
  permanent instead of placing the cursor in it
  (`MyCtrl.sceneNumberWarning`, fountain-native/scenes/4).
- Screen fonts are the four global `font*` settings (`trelby/config.py:1280`)
  turned into `wx.Font`s by `ConfigGui` (`trelby/config.py:1701-1752`); the
  element's screen style (caps/bold/italic/underline) comes from the script's
  `Type.screen` (`trelby/config.py:194`). In Action lines, runs of words
  written fully in capitals (accents included; a one-letter word only
  inside a run) are underlined as props, each run as one, on screen only;
  the run being typed at the cursor waits until something ends it (`propwords.find_prop_words`, `trelby/trelbyctrl.py:2184-2196`). **Zoom** (50–300 % in steps of
  10, Ctrl `+` / `-` / `0`, Ctrl + wheel, the status control) scales those
  fonts and the draft row height only; it is a global setting and never
  touches the PDF (`trelby/config.py:1743-1755`, `trelby/trelbyctrl.py:809`). Colors are the global `*Color`
  settings (`trelby/config.py:1293-1348`) of the chosen theme, Light or Dark
  (Settings → Colors, or the View → Dark theme check item, which switches
  at once and saves the config: `MyFrame.OnDarkTheme`,
  `trelby/trelbyframe.py:1687-1694`, `MyCtrl.OnDarkTheme`,
  `trelby/trelbyctrl.py:834-847`); each theme keeps its own colors
  (`trelby/config.py:1410-1439`). Under Docker, Dark also starts GTK's dark
  variant (`docker/run.sh:34-39`).

## Stage 5 — save / open (`.fountain`)

- **Fountain only** (fountain-native/io/3, 2026-10-25): Open and Save As
  offer Fountain and All files (`trelby/trelbyframe.py:939-952`,
  `trelby/trelbyctrl.py:1654-1673`); every file opened is read as
  Fountain, except a name ending in `.trelby`, which is refused with a
  message (`MyCtrl.loadFile`, `trelby/trelbyctrl.py:150-157`); Save adds
  `.fountain` unless the name ends in it (`MyCtrl.saveFile`,
  `trelby/trelbyctrl.py:264-406`). There is no `.trelby` reader or writer
  left (fountain-native/io/4).
- **Scene numbers while editing** (fountain-native/scenes/6): before each
  screen update `MyCtrl.updateScreen` calls `scenenumbers.numberFinished`
  (`trelby/scenenumbers.py:317`), which gives a finished heading (it has
  text and the cursor is not in it) its number by the rule; an opened or
  imported script with no number at all is numbered 1..n at once (it then
  counts as changed). Only `Line.num` changes: no undo step, and an undo
  that brings back a heading from before its number brings it back
  without one, until the cursor leaves it again.
- **Scene numbers before a save** (fountain-native/scenes/3,
  `MyCtrl.numberScenes`, `trelby/trelbyctrl.py:410`, →
  `scenenumbers.prepareSave`, `trelby/scenenumbers.py:426`): a number the
  script had at its open or last save and no longer on a heading comes
  back as an `OMITTED` heading at its place by number order (written as
  `.OMITTED #n#`); every scene still without a number (the heading being
  typed) gets one by the rule; one undo step. A duplicate number or a scene with no room stops the save
  and offers Renumber all. **Script → Renumber all scenes** (with a
  warning) numbers every scene 1, 2, 3... and removes the `OMITTED`
  headings (`scenenumbers.renumberAll`, `trelby/scenenumbers.py:512`).
- **Moved scenes** (fountain-native/scenes/5): at the save, a scene whose
  number vanished and a new scene with exactly its text (heading and body,
  `scenenumbers.sceneTexts`) are taken as the same scene, moved; Renumber
  all maps every kept scene's old number to its new one. Both go to
  `sp.sceneMoves` (composed, `scenenumbers.addMoves`,
  `trelby/scenenumbers.py:224`); after the file is written, the records
  of the film whose script it is (open in the window, current tab or not)
  that name those scenes follow (`MyCtrl.renameFilmScenes`,
  `trelby/trelbyctrl.py:337`, `Bible.renameScenes`), written as by
  `writer`, so the history has them (Rafael, 2026-10-30: records follow
  the save; an editor Undo changes only the script, a rewrite is taken back
  in the film's history, in its database).
- **Save**: `fountain.generate(sp)` (`trelby/fountain.py:576`)
  writes unchanged elements, the title page and everything the editor does
  not show (boneyard, synopses, `##` sections, page breaks, blank lines)
  from the source read at open, and edited or new elements in canonical
  Fountain, so open → save → open is byte-identical. Elements Fountain
  cannot hold the way they are (e.g. dialogue with no character) are listed
  in a warning after the save (`MyCtrl.showLost`,
  `trelby/trelbyctrl.py:470`). The `.fountain` holds no per-script
  settings; when the file is an open film's script, `saveFilmSettings`
  also writes them as that film's settings record (the tab's own film,
  found by `MyCtrl.openFilm`, `trelby/trelbyctrl.py:310`, so Save on exit
  writes every film's records, bugs/editor/20)
  (`scriptsettings.saveFor`, `trelby/trelbyctrl.py:317`;
  fountain-native/settings/1), and New film writes it after its first
  save. Outside a film, page setup and styles can be kept with Script →
  Settings → Save as / Load.
  Detail: `trelby/fountain.as-built.md`.
- **Open**: `MyFrame.openScript` (`trelby/trelbyframe.py:780`) reuses the
  current tab if it is untouched, else opens a new one, and calls
  `MyCtrl.loadFile`: `readFountain` reads the file as bytes, decodes it as
  UTF-8 (else an error box, `trelby/trelbyctrl.py:235-252`) and builds it by
  `fountain.load` (`trelby/fountain.py:497`): elements and title page from
  the file, default headers and settings, `reformatAll`, `paginate`,
  refresh locations; its parsed source is kept in `sp.fountainSource` for
  the next save; each heading's `#n#` becomes its line's `num`, and so
  does a number typed before a forced heading's text (`.12. INT. ROOM`;
  the next save writes that heading as `INT. ROOM #12#`,
  bugs/import-export/11). Problems
  with the scene numbers (duplicates, order, another tool's form, scenes
  with no number) are shown in a window, never fixed
  (`scenenumbers.report`, fountain-native/scenes/2). If the open fails, the
  new tab stays open, empty.
- **Film** (file-format/layout/4): File → New film… picks a folder, makes
  it a film root (`film.Film.create`: `film.json` marked as kept in its
  database, the folder parts, `workflow.sqlite`) and saves
  the current tab as its `script.fountain`
  (`MyFrame.OnNewFilm`, `trelby/trelbyframe.py:1005`); File → Open film…
  picks a folder, opens `film.json` and the film's database
  (`film.Film.open`; a missing, newer or busy database, or one on the
  other system's disk, gives the same message as a bad `film.json`, and
  so does a film of an older writer kept in files, with the command that
  converts it),
  shows the script
  part in its tab, applying the film's settings record when the tab is
  opened now (`loadFilmSettings`, `trelby/trelbyframe.py:1085`; an
  invalid record or a title page edited elsewhere is a film problem, and
  the script keeps the defaults or the Fountain title page; then the
  title page from the front matter, `frontmatter.syncTitle`: a record with
  an empty title page first takes the script's Fountain title block, so
  no title is lost, front-matter/title/1) (an already
  open tab is selected, `showScript`,
  `trelby/trelbyframe.py:834`) and lists the film's problems in one
  warning, `RelinkDlg` (file-format/layout/3): each missing file can be
  searched for or skipped (a problem with no file to search for is listed
  as a notice, its reason under the list; only notices: titled Film
  notices, no Search or Skip, bugs/editor/21), and the move a found file shows is offered for
  the others; accepted paths are saved in `film.json`, and a script found
  there is opened after the dialog; a folder with no or an invalid
  `film.json` gives a message, never a crash; the bible is read before the
  warning, so its invalid items, missing folders and missing files are in
  it (a missing folder relinks to where it went), and read again
  after it (`MyFrame.openFilm`,
  `trelby/trelbyframe.py:1044`). Every film opened or made stays open
  (`MyFrame.openFilms`, `trelby/openfilms.py`, one per root, opened again
  it is read again), each with its bible and annotations; a tab belongs
  to the film whose script it holds (`MyFrame.filmOf`,
  `trelby/trelbyframe.py:975`). The current tab's film is `MyFrame.film`
  (with `bible`, `annotations`): it follows a tab switch (`OnPageChange`,
  `trelby/trelbyframe.py:899`) and a change of the current tab's file
  (open into it, Save As, a new script, `scriptFileChanged`,
  `trelby/trelbyframe.py:997`, called by `MyCtrl.setFile`), and is None
  for a script of no film; the title bar names it;
  `MyFrame.filmListeners` are called when it changes (`showFilm`,
  `trelby/trelbyframe.py:980`). A `.fountain` opened with File → Open
  never loads a film (Rafael, 2026-10-28); one that is an open film's
  script is that film's tab.
- **Annotations** (fountain-native/notes/1): Script → Annotate…
  (Ctrl+Shift+A) anchors a new annotation to the selection's text inside
  one element, or to the cursor's whole element, in a numbered scene; its
  kind, text and the kind's fields are asked (`AnnotationDlg`), and the
  record is written to the film's database at once (a `ScriptNote`, or a
  shot's `ShotMark` and `ShotPicture`); nothing is written
  in the `.fountain`. View → Show annotations (Ctrl+Shift+N, on from the
  first run, the choice kept in the window state) tints the
  annotated text, marks the margin where each one starts, and shows its
  text when the pointer is over it (`MyCtrl.annotationMarks`,
  `annotationTip`); a double click on tinted text edits its annotation, or
  lists them when several mark it (`MyCtrl.annotationsClicked`,
  `MyFrame.annotationsClicked`, real-use/snags/1). Annotations here… lists
  those at the cursor (edit, delete); Unattached annotations… lists those not found (re-attach at the
  cursor, delete). Each tab shows and writes its own film's annotations.
  Saving the film's script renames the moved scenes in
  them, then places them again and writes the anchors that moved
  (`MyCtrl.saveFilmAnnotations`, `trelby/trelbyctrl.py:364`).
- **Revert** reloads from disk (`trelby/trelbyctrl.py:1317`). **Close** asks
  before discarding changes (`trelby/trelbyctrl.py:1258`). **Exit** with
  unsaved changes asks once; Save saves every modified tab, showing each
  (`MyFrame.saveAll`, `trelby/trelbyframe.py:1895`), and calls the exit off
  if one stays unsaved; then it writes the window state and removes
  temporary files (`trelby/trelbyframe.py:1908`).
- **Autosave** (safe-writing/autosave/1): every `AutosaveMinutes` (5) the
  frame's timer writes a recovery copy of each tab with unsaved changes
  into `<confDir>/autosave/` and removes the copy of each tab without
  (`MyFrame.autosaveAll`, `trelby/trelbyframe.py:686`; `trelby/autosave.py`).
  The copy is `fountain.generate(sp)`: the script file, the scene numbers
  and the film's records are never touched by it. The title bar shows
  `autosaved hh:mm`, or `autosave failed: …`. Save, a discard (Close,
  the tab's X, Revert: `canBeClosed`) and a clean exit remove the copies;
  only a crash or a killed window leaves them.
- **Film copies** (safe-writing/backups): Open film, before it changes
  anything, and every save of a film's script, after its records are
  written, put a zip of the film's text files and a whole copy of its
  database, if it has one, in `<film root>/backups/`
  (`MyFrame.backupFilm`, `trelby/trelbyframe.py:601`;
  `backups.take`, `trelby/backups.py:256`), unless nothing changed since
  the newest one; the newest `BackupsKept` (200) stay. The save's copy runs
  in a thread. Restoring is by hand: with the writer and the storyboarder closed,
  unzip a copy over the film root, and delete `workflow.sqlite-journal` if
  one is there (it belongs to the database being replaced).
- **Live** (film-database writer-storage/6): every 2 s each open film
  reads what another program (the storyboarder) saved in its database
  (`MyFrame.OnLiveTimer`, `trelby/trelbyframe.py:644`;
  `OpenFilm.refresh`, `trelby/openfilms.py:29`); the bible tree is
  rebuilt only if an item came, went, moved or was renamed, the open
  item's rows show the new values except the one being typed in, and the
  script is repainted when a note or shot changed. A save of a bible item
  or a shot that another program changed since it was read is merged:
  what only the other program changed stays (`merge.mergeRows`,
  `trelby/merge.py:29`), and a value both changed asks Keep mine / Keep
  the storyboard's (`MyFrame.askConflict`, `trelby/trelbyframe.py:659`).
- **Recovery** (safe-writing/autosave/2): opening a script whose copy is
  still there and differs from the file asks once (`MyCtrl.askRecovery`,
  `trelby/trelbyctrl.py:201`, called by `loadFile`,
  `trelby/trelbyctrl.py:165`, so Open, Open film, the recent files and
  the command line all ask); the question says when the copy was taken,
  and warns when the file changed after it (`autosave.Pending.stale`).
  Yes opens the copy's text instead of the file's, marked changed, before
  the film's settings are applied; No deletes the copy. At start the
  untitled copies are offered once, all together: Yes opens each in a new
  tab that takes its key (`MyFrame.offerUntitledRecovery`,
  `trelby/trelbyframe.py:792`), No deletes them.

## Stage 5b — Sync to spec (preprod-link/sync)

Script → Sync to spec… (F5, toolbar) on a film's script
(`MyFrame.OnSyncToSpec`, `trelby/trelbyframe.py:1139`):

1. An unsaved script is saved first, after asking (the save numbers new
   scenes); a script of no film gets a message.
2. `sync.run` (`trelby/sync.py:48`) builds the scene index of the saved
   script (`sceneindex.build`: per numbered scene its heading parts, set,
   characters, prop words, bible ids when known, page and line range,
   text hash) and diffs it against `<bible part>/sync/last-sync.json`
   (`changeset.diff`, scenes matched by number; none yet: every scene
   added). The change set is written to `<bible part>/sync/<time>-changes.json`;
   nothing else changes.
3. `SyncDlg` lists the changes grouped by scene, and under each scene,
   in bold, the bible values that need review: those whose per-scene key
   or source (the scene number that states them) is a scene that changed
   (`sync.affected`, sync/3; a move alone does not count; nothing is
   stored, no state changes). A line goes to its scene; Review… opens the
   review view.
4. Script → Review proposals… (also from the panel) lists every value in
   state proposal or TBD and those the latest sync marks needs review, by
   scene (`review.queue`); approve keeps the source and sets
   creator-approved, reject removes the value and puts back the one it
   replaced (from the database's history), edit makes it the creator's; a batch
   writes each item once (preprod-link/review/1).
   **Accept** (`sync.accept`) writes the run's index as `last-sync.json`
   and stores the index in the film's database for the agents. A run not accepted
   can be repeated with the same changes. The sync files are built from
   the script and are not in the history.
5. Script → Open in the storyboarder starts the storyboarder installed by
   mocap-storyboard (`storyboarder.start`, `trelby/storyboarder.py:50`)
   on the film's root at the cursor's scene and does not wait; it reads
   the film's database, so nothing is saved first. Not installed, or a
   script of no film: a message says so (`MyFrame.OnStoryboarder`,
   `trelby/trelbyframe.py:1318`).

## Stage 6 — import (`myimport`)

- `MyFrame.OnImportScript` (`trelby/trelbyframe.py:1442`) picks a file
  (`askImportFile`); with a film open it first asks: into this film, into
  a new folder (a new film, as Import into film) or just open it
  (import-to-film, decision 3). `importIntoTab` reuses
  the tab if it is untouched, and calls `MyCtrl.importFile`
  (`trelby/trelbyctrl.py:504`), which dispatches **on the file name's
  ending**:
  - `.fountain` (any case) → the Fountain import options first
    (`askFountainOptions`: remove emphasis markup, sections and synopses
    as notes, title page lines as forced action, keep the title page —
    in an import into a film it goes into the film's front matter and the
    saved script's title block is written from it; front-matter/import/1,
    `fountain.importOptions`), then read like Open (`readFountain`, so
    `fountain.load`), but the tab stays untitled and marked modified
    (`trelby/trelbyctrl.py:507-521`, fountain-native/io/5);
  - `fdx` → `importFDX` (`trelby/myimport.py:299`): Final Draft XML,
    `Content//Paragraph` by `Type`; script notes become Note elements;
  - `celtx` → `importCeltx` (`trelby/myimport.py:218`): the `script*` HTML
    inside the zip, `<p class=...>`;
  - `astx` → `importAstx` (`trelby/myimport.py:28`): Adobe Story XML;
  - `fadein` → `importFadein` (`trelby/myimport.py:98`): `document.xml` in the
    zip (Open Screenplay Format);
  - `.pdf` (any case) → `importPdf` (`trelby/myimport.py:399`): asks
    nothing; `pdfimport.importPdf` detects the layout from the PDF (scene
    headings, cues, dialogue, page numbers, title page) and classifies each
    text line by its position. It never stops on a doubtful line: each
    issue becomes an `IMPORT:` note before the text it is about, and a
    report window lists the layout found and the issues. With
    `$MOCAP_WRITER_PDF_TRACE` set, a `.trace.tsv` of every decision is
    written there. Detail: `trelby/pdfimport.as-built.md`;
  - anything else → `importTextFile` (`trelby/myimport.py:434`): plain text;
    groups lines by indentation, guesses a type per indent level, lets the
    user correct it in `ImportDlg` (`trelby/importdlg.py:8`).
- Every other importer returns a list of `Line`s, or `None` on failure. The result
  replaces the tab's script, then `reformatAll` + `paginate`, and the script
  is marked modified with no file name (`trelby/trelbyctrl.py:541-546`).
- **PDF without the GUI:** `python -m trelby.pdfimport import <pdf>...
  --out <dir> [--profile <toml>] [--strict] [--trace]` writes one
  `.fountain` per PDF with `fountain.generate` (elements it cannot write
  so they read back the same go to stderr as `lost:` lines,
  `trelby/pdfimport.py:1151-1158`), issues as `[[IMPORT: …]]` notes;
  `probe <pdf>` lists
  the indents found and the layout detected (`trelby/pdfimport.py:1076`).

- **Import into film** (File → Import into film…, import-to-film/flow/1,
  `MyFrame.importIntoNewFilm`, `trelby/trelbyframe.py:1497`): a file and a
  folder with no film; the file is imported as above (a failed or
  cancelled import makes no film), then the film is made as New film
  does, the script saved as its `script.fountain` (every scene numbered)
  with its settings record, and the original copied into the film's
  `source/` part (`importfilm.copySource`, the part added on first use).
  Then the **bible review** (import-to-film/flow/2, `biblereviewdlg`):
  sets, characters and props the script offers, links to known items and
  new items with their scenes, all ticked (decision 1), named as the
  script writes them (decision 2); Create applies the ticked ones at once
  and can mark the new props left unticked "not a prop"; Cancel writes
  nothing. Import → Into this film opens the same review over the open
  film's bible, its new items made without scenes (the imported script's
  numbers are not the film's). The bible panel's From script → Review
  all… is the same review, new items unticked. Last, the **import report**
  (flow/3, `importfilm.report` in `ImportReportDlg`): scenes and numbers,
  `IMPORT:` notes left to check (Go to the first), items made per map,
  wardrobe gaps, scenes with no set; Save… writes it as text.

## Stage 7 — export

- `MyCtrl.OnExportScript` (`trelby/trelbyctrl.py:1675`) first calls
  `getExportable` (`trelby/trelbyctrl.py:858`): optionally runs `findError`
  and asks whether to continue, drops Note elements on a copy when
  `pdfRemoveNotes`, re-paginates. The format is the file dialog's filter
  index:
  - **PDF** → `generatePDF` (`trelby/screenplay.py:520`) →
    `generatePML` (`trelby/screenplay.py:524`): title pages, a film's
    included front matter pages (overview, pitch, argument; `MyCtrl.makePDF`
    sets `sp.frontPages` to `frontmatter.addPages`, front-matter/print/1;
    they are not counted as the script's pages), then
    `generatePMLPage` per page (headers, `CONTINUED:`, `(MORE)`,
    `(cont'd)`, scene numbers (the permanent ones, or `(12.A)` for a scene
    a save has not numbered yet; fountain-native/scenes/4), note
    outlines, TOC entries, line numbers);
    Act break lines are left out and the text after them moves up, with
    the pagination unchanged (`trelby/screenplay.py:656-672`,
    story-structure/acts/1),
    then custom PDF fonts → `pdf.generate` (`trelby/pdf.py:25`), which draws
    the PML with ReportLab;
  - **RTF** → `generateRTF` (`trelby/screenplay.py:416`), one style per
    element type;
  - **Final Draft XML** → `generateFDX` (`trelby/screenplay.py:367`);
  - **HTML** → `generateHtml` (`trelby/screenplay.py:250`), notes optional;
  - **Fountain** → `fountain.generate`, the same writer as Save
    (`trelby/trelbyctrl.py:1709-1715`); what it cannot write so it reads
    back the same is listed as on Save (`showLost`);
  - **formatted text** → `generateText` (`trelby/screenplay.py:216`), page
    markers optional.
- **Print** writes the same PDF to a temporary file and opens the configured
  PDF viewer, else the first one found (`xdg-open`, else `evince`, which the
  Docker image has; `trelby/util.py:1180`); on Windows, else the program
  Windows opens PDFs with (`os.startfile`, `trelby/util.py:1231`) (`trelby/trelbyctrl.py:1734`, `trelby/gutil.py:82`). Export
  and Print make the PDF through `MyCtrl.makePDF`
  (`trelby/trelbyctrl.py:1738`): a custom PDF font that cannot be used is
  shown in a message box and nothing is written.
- **Watermark** writes one PDF per line of the watermark list, with that
  text and an optional common mark printed in light gray at 45° behind each
  page (`trelby/watermarkdlg.py:12`).
- **Compare scripts** diffs two open scripts' formatted text and shows the
  diff as a colored PDF (`trelby/trelbyctrl.py:1195`,
  `trelby/screenplay.py:2248`).

## Stage 8 — reports

- Each report re-paginates and builds a PDF that is opened in the viewer
  (`trelby/trelbyctrl.py:1175-1193`, `trelby/reports.py`):
  - **script report** — line counts per type, interior/exterior share,
    longest/average scene and action length, speaking characters
    (`trelby/scriptreport.py:10`);
  - **scene report** — per scene: number, heading, length and, optionally,
    who speaks how many lines (`trelby/scenereport.py:10`);
  - **location report** — scenes grouped by the script's locations
    (`trelby/locationreport.py:11`);
  - **character report** — per speaking character: speeches, lines, words,
    pages and scenes (`trelby/characterreport.py:12`);
  - **dialogue chart** — per page, who speaks how much
    (`trelby/dialoguechart.py:14`).

## Other tools (menus)

Find & replace (`trelby/finddlg.py`), spell checker (`trelby/spellcheck.py`,
`trelby/spellcheckdlg.py`; in English from `dict_en.dat` or in pt-BR from
Hunspell's VERO dictionary through `pyenchant`, chosen by the global
setting `spellLanguage`, File → Settings → Misc, spellcheck/pt-br/1; a
missing dictionary is a message, not a crash), character name database (`trelby/namesdlg.py`),
character map (`trelby/charmapdlg.py`), title pages (`trelby/titlesdlg.py`),
headers (`trelby/headersdlg.py`), locations (`trelby/locationsdlg.py`),
auto-completion lists (`trelby/autocompletiondlg.py`), global and script
settings (`trelby/cfgdlg.py` + `trelby/configpages/`), keyboard command list
(`trelby/commandsdlg.py`).
