# -*- coding: iso-8859-1 -*-

import copy
import os
import os.path
import time

import wx

import trelby
import trelby.autocompletiondlg as autocompletiondlg
import trelby.cfgdlg as cfgdlg
import trelby.config as config
import trelby.dialoguechart as dialoguechart
import trelby.error as error
import trelby.finddlg as finddlg
import trelby.autosave as autosave
import trelby.fountain as fountain
import trelby.frontmatter as frontmatter
import trelby.gutil as gutil
import trelby.headersdlg as headersdlg
import trelby.locationsdlg as locationsdlg
import trelby.misc as misc
import trelby.myimport as myimport
import trelby.opts as opts
import trelby.pml as pml
import trelby.clicks as clicks
import trelby.propwords as propwords
import trelby.reports as reports
import trelby.scenenumbers as scenenumbers
import trelby.scriptsettings as scriptsettings
import trelby.screenplay as screenplay
import trelby.spellcheck as spellcheck
import trelby.spellcheckcfgdlg as spellcheckcfgdlg
import trelby.spellcheckdlg as spellcheckdlg
import trelby.titlesdlg as titlesdlg
import trelby.util as util
import trelby.viewmode as viewmode
import trelby.watermarkdlg as watermarkdlg
from trelby.ids import ID_EDIT_REDO, ID_EDIT_UNDO, idToLTMap
from trelby.line import Line

# Boolean to determine if toolbar should be shown or not.
toolbarshown = True

# keycodes
KC_CTRL_A = 1
KC_CTRL_B = 2
KC_CTRL_D = 4
KC_CTRL_E = 5
KC_CTRL_F = 6
KC_CTRL_N = 14
KC_CTRL_P = 16
KC_CTRL_V = 22


class MyCtrl(wx.Control):

    def __init__(self, parent, id, gd):
        style = wx.WANTS_CHARS | wx.FULL_REPAINT_ON_RESIZE | wx.NO_BORDER
        wx.Control.__init__(self, parent, id, style=style)

        self.panel = parent
        self.gd = gd

        # pixels the page is scrolled left by when it is wider than the
        # widget (bugs/editor/12)
        self.hOffset = 0

        self.Bind(wx.EVT_SIZE, self.OnSize)
        self.Bind(wx.EVT_PAINT, self.OnPaint)
        self.Bind(wx.EVT_ERASE_BACKGROUND, self.OnEraseBackground)
        self.Bind(wx.EVT_LEFT_DOWN, self.OnLeftDown)
        self.Bind(wx.EVT_LEFT_UP, self.OnLeftUp)
        self.Bind(wx.EVT_LEFT_DCLICK, self.OnLeftDClick)
        self.Bind(wx.EVT_RIGHT_DOWN, self.OnRightDown)
        self.Bind(wx.EVT_MOTION, self.OnMotion)
        self.Bind(wx.EVT_MOUSEWHEEL, self.OnMouseWheel)
        self.Bind(wx.EVT_CHAR, self.OnKeyChar)

        self.createEmptySp()
        self.updateScreen(redraw=False)

    def refreshGuiConfig(self):
        self.gd.cfgGui = config.ConfigGui(self.gd.cfgGl)

    def OnChangeType(self, event):
        cs = screenplay.CommandState()

        lt = idToLTMap[event.GetId()]

        self.sp.convertTypeTo(lt, True)
        self.sp.cmdPost(cs)

        if cs.needsVisifying:
            self.makeLineVisible(self.sp.line)

        self.updateScreen()

    def clearVars(self):
        self.mouseSelectActive = False

        # the annotations placed at the last paint, {id: Place}, for the
        # hover text (fountain-native/notes/1)
        self.annotationPlaces = {}

        # counts clicks: two select the word, three the element
        # (bugs/editor/14-16)
        self.clicks = clicks.ClickCounter()

        # find dialog stored settings
        self.findDlgFindText = ""
        self.findDlgReplaceText = ""
        self.findDlgMatchWholeWord = False
        self.findDlgMatchCase = False
        self.findDlgDirUp = False
        self.findDlgUseExtra = False
        self.findDlgElements = None

    def createEmptySp(self):
        # names this tab's recovery copy while it has no file
        # (safe-writing/autosave/1)
        self.untitledKey = autosave.newUntitledKey()
        self.clearVars()
        self.sp = screenplay.Screenplay(self.gd.cfgGl)
        self.sp.titles.addDefaults()
        self.sp.headers.addDefaults()
        self.setFile(None)
        self.refreshCache()

    # update stuff that depends on configuration / view mode etc.
    def refreshCache(self):
        self.chX = util.getTextWidth(" ", pml.COURIER, self.sp.cfg.fontSize)
        self.chY = util.getTextHeight(self.sp.cfg.fontSize)

        self.pageW = self.gd.vm.getPageWidth(self)

        # conversion factor from mm to pixels
        self.mm2p = self.pageW / self.sp.cfg.paperWidth

        # page width and height on screen, in pixels
        self.pageW = int(self.pageW)
        self.pageH = int(self.mm2p * self.sp.cfg.paperHeight)

    def getCfgGui(self):
        return self.gd.cfgGui

    # open a script: every file is read as Fountain (UTF-8); .trelby is
    # refused (fountain-native/io/3)
    def loadFile(self, fileName):
        if fileName.lower().endswith(".trelby"):
            self.loadError(
                _(".trelby files are no longer supported; scripts are Fountain.")
            )

            return

        sp = self.readFountain(fileName)
        if sp is None:
            return

        # unsaved changes left by a run that did not close normally: the
        # tab opens with them, changed, before the film's settings are
        # applied to it (safe-writing/autosave/2)
        recovered = self.askRecovery(fileName)
        if recovered is not None:
            sp = fountain.load(recovered, self.gd.cfgGl)

        self.clearVars()
        self.sp = sp
        self.setFile(fileName)
        self.refreshCache()

        # MyFrame.loadFilmSettings, which runs next for a film's script,
        # keeps a recovered tab marked changed
        self.recovered = recovered is not None

        if self.recovered:
            self.sp.markChanged(True)

        # saved cursor position might be anywhere, so we can't just
        # display the first page
        self.makeLineVisible(self.sp.line)

        # scene number problems are reported, never fixed
        # (fountain-native/scenes/2)
        msg = scenenumbers.report(self.sp)
        if msg:
            misc.showText(
                self.gd.mainFrame,
                _("Scene numbers in {}:").format(os.path.basename(fileName))
                + "\n\n"
                + msg,
                _("Scene numbers"),
            )

    # the recovery copy of fileName to open instead of the file, or None:
    # asks once when a copy is pending; Discard deletes it. ask(text) ->
    # True to recover (the question as a dialog unless given, for tests)
    # (safe-writing/autosave/2)
    def askRecovery(self, fileName, ask=None):
        p = autosave.pending(misc.confPath, fileName)
        if p is None:
            return None

        msg = _(
            "{} has unsaved changes from {}: the writer did not close "
            "normally.\n\nRecover them? The script opens with them, not "
            "saved yet. No deletes them."
        ).format(os.path.basename(fileName), p.when())

        if p.stale:
            msg += "\n\n" + _(
                "The file was changed after that copy was taken: recovering "
                "puts the copy's text in place of the file's."
            )

        if ask is None:
            ask = lambda m: wx.MessageBox(
                m, _("Recover unsaved changes"), wx.YES_NO | wx.ICON_QUESTION,
                self.gd.mainFrame,
            ) == wx.YES

        if ask(msg):
            return p.text

        try:
            autosave.clear(misc.confPath, fileName)
        except OSError:
            pass

        return None

    # a .fountain file -> Screenplay, or None after telling the user why
    # options: the Import -> Fountain options (fountain.importOptions
    # keywords), applied to the text before it is read; None for Open
    def readFountain(self, fileName, options=None):
        data = util.loadFile(fileName, self.gd.mainFrame, binary=True)
        if data is None:
            return None

        try:
            text = data.decode("UTF-8")

            if options:
                text = fountain.importOptions(text, **options)

            return fountain.load(text, self.gd.cfgGl)
        except UnicodeDecodeError:
            self.loadError(_("The file is not UTF-8 text."))

            return None

    def loadError(self, msg):
        wx.MessageBox(
            _("Error loading file:\n\n{}").format(msg),
            _("Error"),
            wx.OK,
            self.gd.mainFrame,
        )

    # save script to given filename as Fountain (".fountain" is added
    # unless the name ends in it). returns True on success.
    def saveFile(self, fileName):
        fileName = str(util.ensureEndsIn(fileName, ".fountain"))
        oldFileName = self.fileName

        if not self.numberScenes():
            return False

        of = self.openFilm()

        if of is not None:
            # a film's script: the title block comes from the front matter
            # (front-matter/title/1)
            try:
                frontmatter.syncTitle(of.film, self.sp)
            except Exception as e:
                wx.MessageBox(str(e), _("Front matter"), wx.OK, self.gd.mainFrame)

        res = fountain.generate(self.sp)

        if util.writeToFile(fileName, res.text.encode("UTF-8"), self.gd.mainFrame):
            self.sp.fountainSource = res.source
            self.setFile(fileName)
            self.sp.markChanged(False)
            # the old name's copy too: after a Save As it no longer belongs
            # to that file (safe-writing/autosave/1)
            self.clearAutosave(oldFileName)
            self.gd.mru.add(fileName)
            self.saveFilmSettings()
            self.renameFilmScenes()
            self.saveFilmAnnotations()

            # the film with its records as this save left them
            # (safe-writing/backups/2)
            if of is not None:
                self.gd.mainFrame.backupFilm(of.film, "save")

            if res.lost:
                self.showLost(res.lost)

            return True
        else:
            return False

    # the open film whose script this tab holds (an openfilms.OpenFilm), or
    # None; its own film, not the current tab's, so Save on exit writes every
    # film's records (bugs/editor/20)
    def openFilm(self):
        frame = self.gd.mainFrame

        return frame.filmOf(self) if hasattr(frame, "filmOf") else None

    # the script is an open film's script: its settings go to the film's
    # settings record too (fountain-native/settings/1)
    def saveFilmSettings(self):
        of = self.openFilm()

        if of is None:
            return

        try:
            scriptsettings.saveFor(of.film, self.sp)
        except Exception as e:
            wx.MessageBox(
                _("The script was saved, but its settings were not:") + "\n\n" + str(e),
                _("Error"),
                wx.OK,
                self.gd.mainFrame,
            )

    # scenes moved or renumbered since the last save: the film's records
    # that name them follow, written through the film so the change log has
    # them (fountain-native/scenes/5). outside a film there is nothing to
    # rewrite.
    def renameFilmScenes(self):
        moves, self.sp.sceneMoves = self.sp.sceneMoves, {}
        frame = self.gd.mainFrame
        of = self.openFilm()

        if not moves or of is None:
            return

        try:
            of.bible.renameScenes(moves)

            if of.bible is frame.bible:
                frame.biblePanel.changed()

            of.annotations.renameScenes(moves)
        except Exception as e:
            wx.MessageBox(
                _("The script was saved, but the records naming its moved scenes were not:")
                + "\n\n"
                + str(e),
                _("Error"),
                wx.OK,
                frame,
            )

    # the annotations' anchors as the saved script has them: placed again
    # and the ones that moved written (fountain-native/notes/1)
    def saveFilmAnnotations(self):
        frame = self.gd.mainFrame
        of = self.openFilm()

        if of is None:
            return

        try:
            of.annotations.resolve(self.sp)
            of.annotations.flush()
        except Exception as e:
            wx.MessageBox(
                _("The script was saved, but its annotations' places were not:") + "\n\n" + str(e),
                _("Error"),
                wx.OK,
                frame,
            )

    # the annotations to draw on this script, {line: [(c1, c2)]} and the
    # lines to mark, or None when they are not shown
    def annotationMarks(self):
        frame = self.gd.mainFrame

        of = self.openFilm()

        if not getattr(frame, "showAnnotations", False) or of is None:
            self.annotationPlaces = {}

            return None

        self.annotationPlaces = of.annotations.resolve(self.sp)
        spans = {}
        marks = set()

        for p in self.annotationPlaces.values():
            for l, c1, c2 in p.spans:
                spans.setdefault(l, []).append((c1, c2))

            if p.attached and p.line is not None:
                marks.add(p.line)

        return (spans, marks)

    # give the scenes their numbers before a save (fountain-native/scenes/3).
    # returns False if the save must wait: a duplicate number or a scene
    # with no room, and the user does not renumber all scenes.
    def numberScenes(self):
        msgs = scenenumbers.prepareSave(self.sp)

        if msgs:
            text = (
                _("The script was not saved:")
                + "\n\n"
                + "\n".join(msgs)
                + "\n\n"
                + _(
                    "Renumber all scenes 1, 2, 3... and save? Every number "
                    "given before changes."
                )
            )

            if (
                wx.MessageBox(
                    text,
                    _("Scene numbers"),
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                    self.gd.mainFrame,
                )
                != wx.YES
            ):
                return False

            scenenumbers.renumberAll(self.sp)
            scenenumbers.prepareSave(self.sp)

        self.updateScreen()

        return True

    # Script -> Renumber all scenes
    def OnRenumberScenes(self):
        self.clearAutoComp()

        if (
            wx.MessageBox(
                _(
                    "Renumber every scene 1, 2, 3... in order? Scene numbers "
                    "are permanent: every number given before changes, and "
                    "the OMITTED headings are removed. Call sheets, schedules "
                    "and notes outside the script will no longer match."
                ),
                _("Renumber all scenes"),
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                self.gd.mainFrame,
            )
            != wx.YES
        ):
            return

        scenenumbers.renumberAll(self.sp)

        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    # elements a Fountain save could not write so that they read back the
    # same (fountain.Result.lost)
    def showLost(self, lost):
        msg = _(
            "These elements cannot be written as Fountain the way they are. "
            "When the file is opened again they will read back differently "
            "(another type, or joined to the element before):"
        )
        msg += "\n\n"

        for lt, text in lost:
            msg += "%s: %s\n" % (config.lt2ti(lt).name, text.replace("\n", " / ")[:70])

        misc.showText(self.gd.mainFrame, msg, _("Warning"))

    # the Import -> Fountain options (front-matter/import/1) as
    # fountain.importOptions keywords, or None if cancelled; nothing ticked
    # but the title page, which a film's import puts in its front matter
    def askFountainOptions(self):
        items = [
            ("strip", misc.CheckBoxItem(_("Remove emphasis markup (*, **, _)"), False)),
            ("notes", misc.CheckBoxItem(_("Sections and synopses as notes"), False)),
            ("titleAsAction", misc.CheckBoxItem(_("Title page lines as action"), False)),
            ("keepTitle", misc.CheckBoxItem(
                _("Keep the title page (in a film: into its front matter)"), True)),
        ]
        dlg = misc.CheckBoxDlg(
            self.gd.mainFrame, _("Fountain import options"), [i for _k, i in items],
            _("Import options:"), False,
        )
        ok = dlg.ShowModal() == wx.ID_OK
        dlg.Destroy()

        return {k: i.selected for k, i in items} if ok else None

    # returns True when the file was imported
    def importFile(self, fileName):
        # a .fountain is read like Open (fountain-native/io/5); the tab
        # stays untitled, as after every import
        if fileName.lower().endswith(".fountain"):
            options = self.askFountainOptions()
            if options is None:
                return False

            sp = self.readFountain(fileName, options)
            if sp is None:
                return False

            self.createEmptySp()
            self.sp = sp
            self.refreshCache()
            self.sp.markChanged(True)

            return True

        ext = os.path.splitext(fileName)[1].lower()

        if ext == ".fdx":
            lines = myimport.importFDX(fileName, self.gd.mainFrame)
        elif ext == ".celtx":
            lines = myimport.importCeltx(fileName, self.gd.mainFrame)
        elif ext == ".astx":
            lines = myimport.importAstx(fileName, self.gd.mainFrame)
        elif ext == ".fadein":
            lines = myimport.importFadein(fileName, self.gd.mainFrame)
        elif ext == ".pdf":
            lines = myimport.importPdf(fileName, self.gd.mainFrame)
        else:
            lines = myimport.importTextFile(fileName, self.gd.mainFrame)

        if not lines:
            return False

        self.createEmptySp()

        self.sp.lines = lines
        self.sp.reformatAll()
        self.sp.paginate()
        self.sp.markChanged(True)

        return True

    # generate exportable text from given screenplay, or None.
    def getExportText(self, sp):
        inf = []
        inf.append(misc.CheckBoxItem(_("Include page markers")))

        dlg = misc.CheckBoxDlg(
            self.gd.mainFrame, _("Output options"), inf, _("Options:"), False
        )

        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()

            return None

        return sp.generateText(inf[0].selected)

    def getExportHtml(self, sp):
        inf = []
        inf.append(misc.CheckBoxItem(_("Include Notes")))

        dlg = misc.CheckBoxDlg(
            self.gd.mainFrame, _("Output options"), inf, _("Options:"), False
        )

        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()

            return None

        return sp.generateHtml(inf[0].selected)

    def setFile(self, fileName):
        self.fileName = fileName
        if fileName:
            self.setDisplayName(os.path.basename(fileName))
        else:
            self.setDisplayName("untitled")

        self.setTabText()
        self.gd.mainFrame.setTitle(self.fileNameDisplay)
        self.gd.mainFrame.scriptFileChanged(self)

    def setDisplayName(self, name):
        i = 1
        while 1:
            if i == 1:
                tmp = name
            else:
                tmp = name + "-%d" % i

            matched = False

            for c in self.gd.mainFrame.getCtrls():
                if c == self:
                    continue

                if c.fileNameDisplay == tmp:
                    matched = True

                    break

            if not matched:
                break

            i += 1

        self.fileNameDisplay = tmp

    def setTabText(self):
        self.gd.mainFrame.setTabText(self.panel, self.fileNameDisplay)

    # texts = self.gd.vm.getScreen(self, False)[0], or None, in which case it's
    # called in this function.
    def isLineVisible(self, line, texts=None):
        if texts == None:
            texts = self.gd.vm.getScreen(self, False)[0]

        # paranoia never hurts
        if len(texts) == 0:
            return False

        return (line >= texts[0].line) and (line <= texts[-1].line)

    def makeLineVisible(self, line, direction=config.SCROLL_CENTER):
        texts = self.gd.vm.getScreen(self, False)[0]

        if not self.isLineVisible(line, texts):
            self.gd.vm.makeLineVisible(self, line, texts, direction)
            texts = None

        self.followCursor(texts)

    # keep the cursor's column in view when the page is wider than the
    # widget (bugs/editor/12). texts = getScreen(self, False)[0], or None
    def followCursor(self, texts=None):
        width = self.GetClientSize().width
        contentW = self.gd.vm.getContentWidth(self)

        if contentW <= width:
            self.hOffset = 0

            return

        if texts is None:
            texts = self.gd.vm.getScreen(self, False)[0]

        for t in texts:
            if t.line == self.sp.line:
                self.hOffset = viewmode.followOffset(
                    self.hOffset,
                    t.x + self.sp.column * t.fi.fx,
                    t.fi.fx,
                    width,
                    contentW,
                )

                return

    def adjustScrollBar(self):
        height = self.GetClientSize().height

        # rough approximation of how many lines fit onto the screen.
        # accuracy is not that important for this, so we don't even care
        # about draft / layout mode differences.
        approx = int(((height / self.mm2p) / self.chY) / 1.3)

        self.panel.scrollBar.SetScrollbar(
            self.sp.getTopLine(), approx, len(self.sp.lines) + approx - 1, approx
        )

        # the horizontal one, while the page is wider (bugs/editor/12)
        width = self.GetClientSize().width
        contentW = self.gd.vm.getContentWidth(self)
        hsb = self.panel.hScrollBar
        wide = contentW > width
        self.hOffset = viewmode.clampOffset(self.hOffset, width, contentW)

        if wide:
            hsb.SetScrollbar(self.hOffset, width, contentW, max(1, width - viewmode.H_MARGIN))

        if hsb.IsShown() != wide:
            hsb.Show(wide)
            self.panel.Layout()

    def clearAutoComp(self):
        if self.sp.clearAutoComp():
            self.Refresh(False)

    # returns true if there are no contents at all and we're not
    # attached to any file
    def isUntouched(self):
        if (
            self.fileName
            or (len(self.sp.lines) > 1)
            or (len(self.sp.lines[0].text) > 0)
        ):
            return False
        else:
            return True

    def updateScreen(self, redraw=True, setCommon=True):
        # a finished scene heading gets its number (fountain-native/scenes/6)
        scenenumbers.numberFinished(self.sp)

        self.adjustScrollBar()

        if setCommon:
            self.updateCommon()

        if redraw:
            self.Refresh(False)

    # update GUI elements shared by all scripts, like statusbar etc
    def updateCommon(self):
        cur = self.gd.cfgGl.getType(self.sp.lines[self.sp.line].lt)

        if self.sp.tabMakesNew():
            tabNext = "%s" % self.gd.cfgGl.getType(cur.newTypeTab).ti.name
        else:
            nextLt = self.gd.cfgGl.nextTypeTab(cur.lt)
            tabNext = "%s" % self.gd.cfgGl.getType(nextLt).ti.name

        enterNext = self.gd.cfgGl.getType(cur.newTypeEnter).ti.name

        page = self.sp.line2page(self.sp.line)
        pageCnt = self.sp.line2page(len(self.sp.lines) - 1)

        self.gd.mainFrame.statusCtrl.SetValues(
            page, pageCnt, cur.ti.name, tabNext, enterNext
        )

        self.panel.actPanel.update(self.sp)

        # the bible's items in the cursor's scene (film-bible/links/1)
        biblePanel = getattr(self.gd.mainFrame, "biblePanel", None)

        if biblePanel is not None:
            biblePanel.showScene(self.sp)

        canUndo = self.sp.canUndo()
        canRedo = self.sp.canRedo()

        self.gd.mainFrame.menuBar.Enable(ID_EDIT_UNDO, canUndo)
        self.gd.mainFrame.menuBar.Enable(ID_EDIT_REDO, canRedo)

        self.gd.mainFrame.toolBar.EnableTool(ID_EDIT_UNDO, canUndo)
        self.gd.mainFrame.toolBar.EnableTool(ID_EDIT_REDO, canRedo)

    # apply per-script config
    def applyCfg(self, newCfg):
        self.sp.applyCfg(newCfg)

        self.refreshCache()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    # apply global config
    def applyGlobalCfg(self, newCfgGl, writeCfg=True):

        oldCfgGl = self.gd.cfgGl

        self.gd.cfgGl = copy.deepcopy(newCfgGl)

        # if user has ventured from the old default directory, keep it as
        # the current one, otherwise set the new default as current.
        if misc.scriptDir == oldCfgGl.scriptDir:
            misc.scriptDir = self.gd.cfgGl.scriptDir

        self.gd.cfgGl.recalc()
        self.refreshGuiConfig()
        self.gd.mainFrame.updateKbdCommands()
        self.gd.mainFrame.updateThemeMenu()

        for c in self.gd.mainFrame.getCtrls():
            c.sp.cfgGl = self.gd.cfgGl
            c.refreshCache()
            c.makeLineVisible(c.sp.line)
            c.adjustScrollBar()

            # in case the theme changed
            c.panel.actPanel.Refresh(False)

        self.updateScreen()

        # in case tab colors have been changed
        self.gd.mainFrame.tabCtrl.Refresh(False)
        self.gd.mainFrame.statusCtrl.setZoom(self.gd.cfgGl.zoom)
        self.gd.mainFrame.noFSBtn.Refresh(False)
        self.gd.mainFrame.toolBar.SetBackgroundColour(self.gd.cfgGui.tabBarBgColor)

        if writeCfg:
            util.writeToFile(
                self.gd.confFilename, self.gd.cfgGl.save(), self.gd.mainFrame
            )

        self.gd.mainFrame.checkFonts()

    # redraw every tab at the zoom now in cfgGl and save it in the global
    # settings. only the screen fonts change, so nothing is re-paginated.
    def applyZoom(self):
        self.refreshGuiConfig()

        for c in self.gd.mainFrame.getCtrls():
            c.refreshCache()
            c.makeLineVisible(c.sp.line)
            c.adjustScrollBar()

        self.updateScreen()
        self.gd.mainFrame.statusCtrl.setZoom(self.gd.cfgGl.zoom)

        util.writeToFile(self.gd.confFilename, self.gd.cfgGl.save(), self.gd.mainFrame)

    def OnZoomIn(self):
        if self.gd.cfgGl.zoomIn():
            self.applyZoom()

    def OnZoomOut(self):
        if self.gd.cfgGl.zoomOut():
            self.applyZoom()

    def OnZoomReset(self):
        if self.gd.cfgGl.zoomReset():
            self.applyZoom()

    # switch the screen to the Dark theme if 'dark', else to Light, and
    # save it like the zoom.
    def OnDarkTheme(self, dark):
        theme = config.THEME_DARK if dark else config.THEME_LIGHT

        if not self.gd.cfgGl.setTheme(theme):
            return

        self.refreshGuiConfig()

        # the tab bar and status area draw with the theme's colors too.
        self.gd.mainFrame.Refresh(False)

        util.writeToFile(self.gd.confFilename, self.gd.cfgGl.save(), self.gd.mainFrame)

    def applyHeaders(self, newHeaders):
        self.sp.headers = newHeaders
        self.sp.markChanged()
        self.OnPaginate()

    # return an exportable, paginated Screenplay object, or None if for
    # some reason that's not possible / wanted. 'action' is the name of
    # the action, e.g. "export" or "print", that'll be done to the script,
    # and is used in dialogue with the user if needed.
    def getExportable(self, action):
        if self.gd.cfgGl.checkOnExport:
            line = self.sp.findError(0)[0]

            if line != -1:
                if (
                    wx.MessageBox(
                        _(
                            "The script seems to contain errors.\nAre you sure you want to {} it?"
                        ).format(
                            action
                        ),
                        _("Confirm"),
                        wx.YES_NO | wx.NO_DEFAULT,
                        self.gd.mainFrame,
                    )
                    == wx.NO
                ):

                    return None

        sp = self.sp
        if sp.cfg.pdfRemoveNotes:
            sp = copy.deepcopy(self.sp)
            sp.removeElementTypes({screenplay.NOTE: None}, False)

        sp.paginate()

        return sp

    def OnEraseBackground(self, event):
        pass

    def OnSize(self, event):
        if misc.doDblBuf:
            size = self.GetClientSize()

            # a window not laid out yet has no size, and wx makes no empty
            # bitmap
            sb = wx.Bitmap(max(1, size.width), max(1, size.height))
            old = getattr(self.__class__, "screenBuf", None)

            if (
                (old == None)
                or (old.GetDepth() != sb.GetDepth())
                or (old.GetHeight() != sb.GetHeight())
                or (old.GetWidth() != sb.GetWidth())
            ):
                self.__class__.screenBuf = sb

        self.makeLineVisible(self.sp.line)

    def OnLeftDown(self, event, mark=False):
        # wxGTK does not focus this control on a click, so a click in the
        # script is how the writer gets the keyboard back
        self.SetFocus()

        if not self.mouseSelectActive:
            self.sp.clearMark()
            self.updateScreen()

        pos = event.GetPosition()

        # a click on a scene number: numbers are permanent, never edited
        # (fountain-native/scenes/4)
        if not mark:
            sceneLine = self.gd.vm.sceneNumberAt(self, pos.x, pos.y)

            if sceneLine is not None:
                self.sp.gotoPos(sceneLine, 0, False)
                self.updateScreen()
                self.sceneNumberWarning()

                return

        line, col = self.gd.vm.pos2linecol(self, pos.x, pos.y)

        self.mouseSelectActive = True

        if line is not None:
            self.sp.gotoPos(line, col, mark)

            if not mark:
                self.multiClick(line, col, False)

            self.updateScreen()

    def OnLeftDClick(self, event):
        self.SetFocus()
        pos = event.GetPosition()
        line, col = self.gd.vm.pos2linecol(self, pos.x, pos.y)

        if line is not None and not self.annotationsClicked(line, col):
            self.multiClick(line, col, True)
            self.updateScreen()

    # a double click on text shown as annotated opens those annotations
    # (real-use/snags/1); True if there were any
    def annotationsClicked(self, line, col):
        of = self.openFilm()

        if not self.annotationPlaces or of is None:
            return False

        ids = [rid for rid in of.annotations.at(self.annotationPlaces, line, col) if rid in of.annotations.records]

        if ids:
            self.gd.mainFrame.annotationsClicked(ids)

        return bool(ids)

    # a second click selects the word under the pointer, a third and more
    # the whole element
    def multiClick(self, line, col, isDouble):
        n = self.clicks.click(time.monotonic(), line, isDouble)

        if n == 2:
            self.sp.gotoPos(line, col)

            if not self.sp.selectWordAt(line, col):
                self.sp.selectElementAt(line)
        elif n >= 3:
            self.sp.selectElementAt(line)

    def sceneNumberWarning(self):
        if not scenenumbers.clickWarning.click():
            return

        dlg = wx.RichMessageDialog(
            self.gd.mainFrame,
            _(
                "Scene numbers are permanent: a scene keeps its number for "
                "good, so call sheets, schedules and notes that name it stay "
                "right. A new scene gets its number when the script is saved; "
                "a scene inserted between two others gets a letter (12.A). "
                "To number every scene again, use Script > Renumber all "
                "scenes."
            ),
            _("Scene numbers"),
            wx.OK | wx.ICON_INFORMATION,
        )
        dlg.ShowCheckBox(_("Do not show this again for the next 5 clicks"))
        dlg.ShowModal()

        if dlg.IsCheckBoxChecked():
            scenenumbers.clickWarning.snooze()

        dlg.Destroy()

    def OnLeftUp(self, event):
        self.mouseSelectActive = False

        # to avoid phantom selections (Windows sends some strange events
        # sometimes), check if anything worthwhile is actually selected.
        cd = self.sp.getSelectedAsCD(False)

        if not cd or ((len(cd.lines) == 1) and (len(cd.lines[0].text) < 2)):
            self.sp.clearMark()

    def OnMotion(self, event):
        if event.LeftIsDown():
            self.OnLeftDown(event, mark=True)
        elif self.annotationPlaces:
            self.annotationTip(event.GetPosition())

    # the hover text of the annotations under the pointer
    def annotationTip(self, pos):
        line, col = self.gd.vm.pos2linecol(self, pos.x, pos.y)
        of = self.openFilm()
        an = of.annotations if of else None
        ids = an.at(self.annotationPlaces, line, col) if line is not None and an else []
        tip = "\n\n".join(an.describe(an.records[rid]) for rid in ids if rid in an.records)

        if tip != getattr(self, "lastTip", ""):
            self.lastTip = tip

            if tip:
                self.SetToolTip(tip)
            else:
                self.UnsetToolTip()

    def OnRightDown(self, event):
        pos = event.GetPosition()
        line, col = self.gd.vm.pos2linecol(self, pos.x, pos.y)

        if self.sp.mark:
            m = self.gd.mainFrame.rightClickMenuWithCut
        else:
            m = self.gd.mainFrame.rightClickMenu

            if line is not None and (line != self.sp.line):
                self.sp.gotoPos(line, col, False)
                self.updateScreen()

        self.PopupMenu(m)

    def OnMouseWheel(self, event):
        if event.ControlDown():
            if event.GetWheelRotation() > 0:
                self.OnZoomIn()
            elif event.GetWheelRotation() < 0:
                self.OnZoomOut()

            return

        # sideways: a horizontal wheel, or Shift (bugs/editor/12)
        if event.GetWheelAxis() == wx.MOUSE_WHEEL_HORIZONTAL or event.ShiftDown():
            step = 3 * self.getCfgGui().fonts[pml.NORMAL].fx
            rot = event.GetWheelRotation()

            if event.GetWheelAxis() != wx.MOUSE_WHEEL_HORIZONTAL:
                rot = -rot

            self.hOffset += step if rot > 0 else -step
            self.updateScreen()

            return

        if event.GetWheelRotation() > 0:
            delta = -self.gd.cfgGl.mouseWheelLines
        else:
            delta = self.gd.cfgGl.mouseWheelLines

        self.sp.setTopLine(self.sp.getTopLine() + delta)
        self.updateScreen()

    def OnHScroll(self, event):
        self.hOffset = self.panel.hScrollBar.GetThumbPosition()
        self.updateScreen()

    def OnScroll(self, event):
        pos = self.panel.scrollBar.GetThumbPosition()
        self.sp.setTopLine(pos)
        self.sp.clearAutoComp()
        self.updateScreen()

    def OnPaginate(self):
        self.sp.paginate()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnAutoCompletionDlg(self):
        dlg = autocompletiondlg.AutoCompletionDlg(
            self.gd.mainFrame, copy.deepcopy(self.sp.autoCompletion)
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.sp.autoCompletion = dlg.autoCompletion
            self.sp.markChanged()

        dlg.Destroy()

    def OnTitlesDlg(self):
        # a film's title page is its front matter (front-matter/title/1)
        if self.openFilm() is not None:
            wx.MessageBox(
                _("In a film the title page is edited in the front matter: the first node of the bible panel."),
                _("Title pages"),
                wx.OK,
                self.gd.mainFrame,
            )
            self.gd.mainFrame.showBible(True)
            self.gd.mainFrame.biblePanel.selectFrontMatter()

            return

        dlg = titlesdlg.TitlesDlg(
            self.gd.mainFrame, copy.deepcopy(self.sp.titles), self.sp.cfg, self.gd.cfgGl
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.sp.titles = dlg.titles
            self.sp.markChanged()

        dlg.Destroy()

    def OnHeadersDlg(self):
        dlg = headersdlg.HeadersDlg(
            self.gd.mainFrame,
            copy.deepcopy(self.sp.headers),
            self.sp.cfg,
            self.gd.cfgGl,
            self.applyHeaders,
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.applyHeaders(dlg.headers)

        dlg.Destroy()

    def OnLocationsDlg(self):
        dlg = locationsdlg.LocationsDlg(self.gd.mainFrame, copy.deepcopy(self.sp))

        if dlg.ShowModal() == wx.ID_OK:
            self.sp.locations = dlg.sp.locations
            self.sp.markChanged()

        dlg.Destroy()

    def OnSpellCheckerScriptDictionaryDlg(self):
        dlg = spellcheckcfgdlg.SCDictDlg(
            self.gd.mainFrame, copy.deepcopy(self.sp.scDict), False
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.sp.scDict = dlg.scDict
            self.sp.markChanged()

        dlg.Destroy()

    def OnWatermark(self):
        dlg = watermarkdlg.WatermarkDlg(
            self.gd.mainFrame, self.sp, os.path.splitext(self.fileNameDisplay)[0]
        )
        dlg.ShowModal()
        dlg.Destroy()

    def OnReportDialogueChart(self):
        self.sp.paginate()
        dialoguechart.genDialogueChart(self.gd.mainFrame, self.sp)

    def OnReportCharacter(self):
        self.sp.paginate()
        reports.genCharacterReport(self.gd.mainFrame, self.sp)

    def OnReportLocation(self):
        self.sp.paginate()
        reports.genLocationReport(self.gd.mainFrame, self.sp)

    def OnReportScene(self):
        self.sp.paginate()
        reports.genSceneReport(self.gd.mainFrame, self.sp)

    def OnReportScript(self):
        self.sp.paginate()
        reports.genScriptReport(self.gd.mainFrame, self.sp)

    def OnCompareScripts(self):
        if self.gd.mainFrame.tabCtrl.getPageCount() < 2:
            wx.MessageBox(
                _("You need at least two scripts open to compare them."),
                _("Error"),
                wx.OK,
                self.gd.mainFrame,
            )

            return

        items = []
        for c in self.gd.mainFrame.getCtrls():
            items.append(c.fileNameDisplay)

        dlg = misc.ScriptChooserDlg(self.gd.mainFrame, items)

        sel1 = -1
        sel2 = -1
        if dlg.ShowModal() == wx.ID_OK:
            sel1 = dlg.sel1
            sel2 = dlg.sel2
            force = dlg.forceSameCfg

        dlg.Destroy()

        if sel1 == -1:
            return

        if sel1 == sel2:
            wx.MessageBox(
                _("You can't compare a script to itself."),
                _("Error"),
                wx.OK,
                self.gd.mainFrame,
            )

            return

        c1 = self.gd.mainFrame.tabCtrl.getPage(sel1).ctrl
        c2 = self.gd.mainFrame.tabCtrl.getPage(sel2).ctrl

        sp1 = c1.getExportable("compare")
        sp2 = c2.getExportable("compare")

        if not sp1 or not sp2:
            return

        if force:
            sp2 = copy.deepcopy(sp2)
            sp2.cfg = copy.deepcopy(sp1.cfg)
            sp2.reformatAll()
            sp2.paginate()

        s = sp1.compareScripts(sp2)

        if s:
            gutil.showTempPDF(s, self.gd.cfgGl, self.gd.mainFrame)
        else:
            wx.MessageBox(
                _("The scripts are identical."), _("Results"), wx.OK, self.gd.mainFrame
            )

    def canBeClosed(self):
        if self.sp.isModified():
            if (
                wx.MessageBox(
                    _(
                        "The script has been modified. Are you sure\nyou want to discard the changes?"
                    ),
                    _("Confirm"),
                    wx.YES_NO | wx.NO_DEFAULT,
                    self.gd.mainFrame,
                )
                == wx.NO
            ):
                return False

        # the changes are given up (close, revert): so is their recovery
        # copy (safe-writing/autosave/1)
        self.clearAutosave()

        return True

    # remove this tab's recovery copies: the file's, the untitled key's and,
    # given, another file name's (safe-writing/autosave/1); never raises
    def clearAutosave(self, otherFileName=None):
        names = {self.fileName, otherFileName} - {None}

        key = getattr(self, "untitledKey", None)

        try:
            if key:
                autosave.clear(misc.confPath, None, key)

            for n in names:
                autosave.clear(misc.confPath, n)
        except OSError:
            pass

    # page up (dir == -1) or page down (dir == 1) was pressed, handle it.
    # cs = CommandState.
    def pageCmd(self, cs, dir):
        if self.sp.acItems:
            cs.doAutoComp = cs.AC_KEEP
            self.sp.pageScrollAutoComp(dir)

            return

        texts, dpages = self.gd.vm.getScreen(self, False)

        # if user has scrolled with scrollbar so that cursor isn't seen,
        # just make cursor visible and don't move
        if not self.isLineVisible(self.sp.line, texts):
            self.gd.vm.makeLineVisible(self, self.sp.line, texts)
            cs.needsVisifying = False

            return

        self.sp.maybeMark(cs.mark)
        self.gd.vm.pageCmd(self, cs, dir, texts, dpages)

    def OnRevertScript(self):
        if self.fileName:
            if not self.canBeClosed():
                return

            self.loadFile(self.fileName)
            self.updateScreen()

    def OnUndo(self):
        self.sp.cmd("undo")
        self.sp.paginate()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnRedo(self):
        self.sp.cmd("redo")
        self.sp.paginate()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    # returns True if something was deleted
    def OnCut(self, doUpdate=True, doDelete=True, copyToClip=True):
        marked = self.sp.getMarkedLines()

        if not marked:
            return False

        cd = self.sp.getSelectedAsCD(doDelete)

        if copyToClip:
            self.gd.mainFrame.clipboard = cd

        if doUpdate:
            self.makeLineVisible(self.sp.line)
            self.updateScreen()

        return doDelete

    def OnCopy(self):
        self.OnCut(doDelete=False)

    def OnCopySystem(self, formatted=False):
        cd = self.sp.getSelectedAsCD(False)

        if not cd:
            return

        # the script's own settings, so a formatted copy uses its widths
        tmpSp = screenplay.Screenplay(self.gd.cfgGl)
        tmpSp.cfg = copy.deepcopy(self.sp.cfg)
        tmpSp.lines = cd.lines

        if formatted:
            # have to call paginate, otherwise generateText will not
            # process all the text
            tmpSp.paginate()
            s = tmpSp.generateText(False)
        else:
            s = util.String()

            for ln in tmpSp.lines:
                txt = ln.text

                if tmpSp.cfg.getType(ln.lt).export.isCaps:
                    txt = util.upper(txt)

                s += txt + config.lb2str(ln.lb)

            s = str(s).replace("\n", os.linesep)

        if wx.TheClipboard.Open():
            wx.TheClipboard.UsePrimarySelection(False)

            wx.TheClipboard.Clear()
            wx.TheClipboard.AddData(wx.TextDataObject(s))
            wx.TheClipboard.Flush()

            wx.TheClipboard.Close()

    def OnPaste(self, clines=None):
        if not clines:
            cd = self.gd.mainFrame.clipboard

            if not cd:
                return

            clines = cd.lines

        self.sp.paste(clines)

        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnPasteSystemCb(self):
        s = ""

        if wx.TheClipboard.Open():
            wx.TheClipboard.UsePrimarySelection(False)

            df = wx.DataFormat(wx.DF_TEXT)

            if wx.TheClipboard.IsSupported(df):
                data = wx.TextDataObject()
                wx.TheClipboard.GetData(data)
                s = util.cleanInput(data.GetText())

            wx.TheClipboard.Close()

        s = util.fixNL(s)

        if len(s) == 0:
            return

        inLines = s.split("\n")

        # shouldn't be possible, but...
        if len(inLines) == 0:
            return

        lines = []

        for s in inLines:
            if s:
                lines.append(Line(screenplay.LB_LAST, screenplay.ACTION, s))

        self.OnPaste(lines)

    def OnSelectScene(self):
        self.sp.cmd("selectScene")

        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnSelectAll(self):
        self.sp.cmd("selectAll")

        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnGotoScene(self):
        self.sp.paginate()
        self.clearAutoComp()

        scenes = self.sp.getSceneLocations()

        if not scenes:
            wx.MessageBox(
                _(
                    "No scene has a number yet: numbers are given when the "
                    "script is saved."
                ),
                _("Goto scene"),
                wx.OK,
                self.gd.mainFrame,
            )

            return

        def validateFunc(s):
            if s.strip().upper() in [x[0] for x in scenes]:
                return ""
            else:
                return _("Invalid scene number.")

        dlg = misc.TextInputDlg(
            self.gd.mainFrame,
            _("Enter scene number ({} - {}):").format(scenes[0][0], scenes[-1][0]),
            _("Goto scene"),
            validateFunc,
        )

        if dlg.ShowModal() == wx.ID_OK:
            for it in scenes:
                if it[0] == dlg.input.strip().upper():
                    self.sp.line = it[1]
                    self.sp.column = 0

                    break

        # we need to refresh the screen in all cases because pagination
        # might have changed
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnGotoPage(self):
        self.sp.paginate()
        self.clearAutoComp()

        pages = self.sp.getPageNumbers()

        def validateFunc(s):
            if s in pages:
                return ""
            else:
                return _("Invalid page number.")

        dlg = misc.TextInputDlg(
            self.gd.mainFrame,
            _("Enter page number ({} - {}):").format(pages[0], pages[-1]),
            _("Goto page"),
            validateFunc,
        )

        if dlg.ShowModal() == wx.ID_OK:
            page = int(dlg.input)
            self.sp.line = self.sp.page2lines(page)[0]
            self.sp.column = 0

        # we need to refresh the screen in all cases because pagination
        # might have changed
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnInsertNbsp(self):
        self.OnKeyChar(util.MyKeyEvent(160))

    def OnFindNextError(self):
        self.clearAutoComp()

        line, msg = self.sp.findError(self.sp.line)

        if line != -1:
            self.sp.line = line
            self.sp.column = 0

            self.makeLineVisible(self.sp.line)
            self.updateScreen()

        else:
            msg = _("No errors found.")

        wx.MessageBox(msg, _("Results"), wx.OK, self.gd.mainFrame)

    def OnFind(self):
        self.sp.clearMark()
        self.clearAutoComp()
        self.updateScreen()

        dlg = finddlg.FindDlg(self.gd.mainFrame, self)
        dlg.ShowModal()
        dlg.saveState()
        dlg.Destroy()

        self.sp.clearMark()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnSpellCheckerDlg(self):
        self.sp.clearMark()
        self.clearAutoComp()

        wasAtStart = self.sp.line == 0

        wx.BeginBusyCursor()

        lang = self.gd.cfgGl.spellLanguage
        err = spellcheck.loadLanguage(lang, self.gd.mainFrame)

        if err:
            wx.EndBusyCursor()
            wx.MessageBox(err, _("Spell checker"), wx.OK, self.gd.mainFrame)

            return

        sc = spellcheck.SpellChecker(self.sp, self.gd.scDict, lang)
        found = sc.findNext()

        wx.EndBusyCursor()

        if not found:
            s = ""

            if not wasAtStart:
                s = _(
                    "\n\n(Starting position was not at\nthe beginning of the script.)"
                )
            wx.MessageBox(
                _("Spell checker found no errors.") + s,
                _("Results"),
                wx.OK,
                self.gd.mainFrame,
            )

            return

        dlg = spellcheckdlg.SpellCheckDlg(self.gd.mainFrame, self, sc, self.gd.scDict)
        dlg.ShowModal()

        if dlg.changedGlobalDict:
            self.gd.saveScDict()

        dlg.Destroy()

        self.sp.clearMark()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnDeleteElements(self):
        # even though Screenplay.removeElementTypes does this as well, do
        # it here so that screen is cleared from the auto-comp box before
        # we open the dialog
        self.clearAutoComp()

        types = []
        for t in config.getTIs():
            types.append(misc.CheckBoxItem(t.name, False, t.lt))

        dlg = misc.CheckBoxDlg(
            self.gd.mainFrame,
            _("Delete elements"),
            types,
            _("Element types to delete:"),
            True,
        )

        ok = False
        if dlg.ShowModal() == wx.ID_OK:
            ok = True

            tdict = misc.CheckBoxItem.getClientData(types)

        dlg.Destroy()

        if not ok or (len(tdict) == 0):
            return

        self.sp.removeElementTypes(tdict, True)
        self.sp.paginate()
        self.makeLineVisible(self.sp.line)
        self.updateScreen()

    def OnSave(self):
        if self.fileName:
            self.saveFile(self.fileName)
        else:
            self.OnSaveScriptAs()

    def OnSaveScriptAs(self):
        if self.fileName:
            dDir = os.path.dirname(self.fileName)
            dFile = os.path.basename(self.fileName)
        else:
            dDir = misc.scriptDir
            dFile = ""

        dlg = wx.FileDialog(
            self.gd.mainFrame,
            _("Filename to save as"),
            defaultDir=dDir,
            defaultFile=dFile,
            wildcard="Fountain (*.fountain)|*.fountain|" + _("All files") + "|*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        if dlg.ShowModal() == wx.ID_OK:
            self.saveFile(dlg.GetPath())

        dlg.Destroy()

    def OnExportScript(self):
        sp = self.getExportable("export")
        if not sp:
            return

        dlg = wx.FileDialog(
            self.gd.mainFrame,
            _("Filename to export as"),
            misc.scriptDir,
            wildcard="PDF|*.pdf|"
            "RTF|*.rtf|"
            "Final Draft XML|*.fdx|"
            "HTML|*.html|"
            "Fountain|*.fountain|"
            "Formatted text|*.txt",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )

        if dlg.ShowModal() == wx.ID_OK:
            misc.scriptDir = dlg.GetDirectory()

            choice = dlg.GetFilterIndex()
            if choice == 0:
                data = self.makePDF(sp, True)
                suffix = ".pdf"
            elif choice == 1:
                data = sp.generateRTF()
                suffix = ".rtf"
            elif choice == 2:
                data = sp.generateFDX()
                suffix = ".fdx"
            elif choice == 3:
                data = self.getExportHtml(sp)
                suffix = ".html"
            elif choice == 4:
                res = fountain.generate(sp)
                data = res.text
                suffix = ".fountain"

                if res.lost:
                    self.showLost(res.lost)
            else:
                data = self.getExportText(sp)
                suffix = ".txt"

            fileName = util.ensureEndsIn(dlg.GetPath(), suffix)

            if data:
                util.writeToFile(fileName, data, self.gd.mainFrame)

        dlg.Destroy()

    def OnPrint(self):
        sp = self.getExportable("print")
        if not sp:
            return

        s = self.makePDF(sp, False)
        if s:
            gutil.showTempPDF(s, self.gd.cfgGl, self.gd.mainFrame)

    # the script as PDF, or None after telling the user why (a custom PDF
    # font that cannot be used, pdf.getFontForFlags)
    def makePDF(self, sp, isExport):
        of = self.openFilm()

        if of is not None:
            # a film's front matter after the title page (front-matter/print/1)
            fm = frontmatter.load(of.film)
            sp.frontPages = lambda doc: frontmatter.addPages(doc, fm, of.bible, sp)

        try:
            return sp.generatePDF(isExport)
        except error.TrelbyError as e:
            wx.MessageBox(str(e), _("Error"), wx.OK, self.gd.mainFrame)

            return None

    def OnSettings(self):
        dlg = cfgdlg.CfgDlg(
            self.gd.mainFrame, copy.deepcopy(self.gd.cfgGl), self.applyGlobalCfg, True
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.applyGlobalCfg(dlg.cfg)

        dlg.Destroy()

    def OnScriptSettings(self):
        dlg = cfgdlg.CfgDlg(
            self.gd.mainFrame, copy.deepcopy(self.sp.cfg), self.applyCfg, False
        )

        if dlg.ShowModal() == wx.ID_OK:
            self.applyCfg(dlg.cfg)

        dlg.Destroy()

    def cmdAbort(self, cs):
        self.sp.abortCmd(cs)

    def cmdChangeToAction(self, cs):
        self.sp.toActionCmd(cs)

    def cmdChangeToCharacter(self, cs):
        self.sp.toCharacterCmd(cs)

    def cmdChangeToDialogue(self, cs):
        self.sp.toDialogueCmd(cs)

    def cmdChangeToNote(self, cs):
        self.sp.toNoteCmd(cs)

    def cmdChangeToParenthetical(self, cs):
        self.sp.toParenCmd(cs)

    def cmdChangeToScene(self, cs):
        self.sp.toSceneCmd(cs)

    def cmdChangeToShot(self, cs):
        self.sp.toShotCmd(cs)

    def cmdChangeToActBreak(self, cs):
        self.sp.toActBreakCmd(cs)

    def cmdChangeToTransition(self, cs):
        self.sp.toTransitionCmd(cs)

    def cmdDelete(self, cs):
        if not self.sp.mark:
            self.sp.deleteForwardCmd(cs)
        else:
            self.OnCut(doUpdate=False, copyToClip=False)

    def cmdDeleteBackward(self, cs):
        if not self.sp.mark:
            self.sp.deleteBackwardCmd(cs)
        else:
            self.OnCut(doUpdate=False, copyToClip=False)

    def cmdForcedLineBreak(self, cs):
        self.sp.insertForcedLineBreakCmd(cs)

    def cmdMoveDown(self, cs):
        self.sp.moveDownCmd(cs)

    def cmdMoveEndOfLine(self, cs):
        self.sp.moveLineEndCmd(cs)

    def cmdMoveEndOfScript(self, cs):
        self.sp.moveEndCmd(cs)

    def cmdMoveLeft(self, cs):
        self.sp.moveLeftCmd(cs)

    def cmdMoveNextWord(self, cs):
        self.sp.moveNextWordCmd(cs)

    def cmdMovePageDown(self, cs):
        self.pageCmd(cs, 1)

    def cmdMovePageUp(self, cs):
        self.pageCmd(cs, -1)

    def cmdMovePrevWord(self, cs):
        self.sp.movePrevWordCmd(cs)

    def cmdMoveRight(self, cs):
        self.sp.moveRightCmd(cs)

    def cmdMoveSceneDown(self, cs):
        self.sp.moveSceneDownCmd(cs)

    def cmdMoveSceneUp(self, cs):
        self.sp.moveSceneUpCmd(cs)

    def cmdMoveStartOfLine(self, cs):
        self.sp.moveLineStartCmd(cs)

    def cmdMoveStartOfScript(self, cs):
        self.sp.moveStartCmd(cs)

    def cmdMoveUp(self, cs):
        self.sp.moveUpCmd(cs)

    def cmdNewElement(self, cs):
        self.sp.splitElementCmd(cs)

    def cmdSetMark(self, cs):
        self.sp.setMarkCmd(cs)

    def cmdTab(self, cs):
        self.sp.tabCmd(cs)

    def cmdTabPrev(self, cs):
        self.sp.toPrevTypeTabCmd(cs)

    def cmdSpeedTest(self, cs):
        import undo

        self.speedTestUndo = []

        def testUndoFullCopy():
            u = undo.FullCopy(self.sp)
            u.setAfter(self.sp)
            self.speedTestUndo.append(u)

        def testReformatAll():
            self.sp.reformatAll()

        def testPaginate():
            self.sp.paginate()

        def testUpdateScreen():
            self.updateScreen()
            self.Update()

        def testAddRemoveChar():
            self.OnKeyChar(util.MyKeyEvent(ord("a")))
            self.OnKeyChar(util.MyKeyEvent(wx.WXK_BACK))

        def testDeepcopy():
            copy.deepcopy(self.sp)

        # contains (name, func) tuples
        tests = []

        for name, var in locals().items():
            if callable(var):
                tests.append((name, var))

        tests.sort()
        count = 100

        print(("-" * 20))

        for name, func in tests:
            t = time.time()

            for i in range(count):
                func()

            t = time.time() - t

            print(_("{.5f} seconds per {}").format(t / count, name))

        print("-" * 20)

        # it's annoying having the program ask if you want to save after
        # running these tests, so pretend the script hasn't changed
        self.sp.markChanged(False)

    def cmdTest(self, cs):
        pass

    def OnKeyChar(self, ev):
        kc = util.eventKeyCode(ev)

        cs = screenplay.CommandState()
        cs.mark = bool(ev.ShiftDown())
        scrollDirection = config.SCROLL_CENTER

        if not ev.ControlDown() and not ev.AltDown() and util.isValidInputChar(kc):
            # WX2.6-FIXME: we should probably use GetUnicodeKey() (dunno
            # how to get around the isValidInputChar test in the preceding
            # line, need to test what GetUnicodeKey() returns on
            # non-input-character events)

            addChar = True

            # If there's something selected, either remove it, or clear selection.
            if self.sp.mark and self.gd.cfgGl.overwriteSelectionOnInsert:
                if not self.OnCut(doUpdate=False, copyToClip=False):
                    self.sp.clearMark()
                    addChar = False

            if addChar:
                cs.char = chr(kc)

                # test-mode hotkeys, written as escapes so no encoding
                # conversion can break them again (bugs/editor/10)
                if opts.isTest and (cs.char == "\xe5"):  # å
                    self.loadFile("trelby/sample.fountain")
                elif opts.isTest and (cs.char == "\xa4"):  # ¤
                    self.cmdTest(cs)
                elif opts.isTest and (cs.char == "\xbd"):  # ½
                    self.cmdSpeedTest(cs)
                else:
                    self.sp.addCharCmd(cs)

        else:
            cmd = self.gd.mainFrame.kbdCommands.get(
                util.Key(kc, ev.ControlDown(), ev.AltDown(), ev.ShiftDown()).toInt()
            )

            if cmd:
                scrollDirection = cmd.scrollDirection
                if cmd.isMenu:
                    getattr(self.gd.mainFrame, "On" + cmd.name)()
                    return
                else:
                    getattr(self, "cmd" + cmd.name)(cs)
            else:
                ev.Skip()
                return

        self.sp.cmdPost(cs)

        if self.gd.cfgGl.paginateInterval > 0:
            now = time.time()

            if (now - self.sp.lastPaginated) >= self.gd.cfgGl.paginateInterval:
                self.sp.paginate()

                cs.needsVisifying = True

        if cs.needsVisifying:
            self.makeLineVisible(self.sp.line, scrollDirection)

        self.updateScreen()

    def OnPaint(self, event):
        # ldkjfldsj = util.TimerDev("paint")

        ls = self.sp.lines

        if misc.doDblBuf:
            dc = wx.BufferedPaintDC(self, self.screenBuf)
        else:
            dc = wx.PaintDC(self)

        size = self.GetClientSize()
        marked = self.sp.getMarkedLines()
        lineh = self.gd.vm.getLineHeight(self)
        posX = -1
        cursorY = -1

        # auto-comp FontInfo
        acFi = None

        # key = font, value = ([text, ...], [(x, y), ...], [wx.Colour, ...])
        texts = []

        # lists of underline-lines to draw, one for normal text and one
        # for header texts. list objects are (x, y, width) tuples.
        ulines = []
        ulinesHdr = []

        strings, dpages = self.gd.vm.getScreen(self, True, True)

        dc.SetBrush(self.gd.cfgGui.workspaceBrush)
        dc.SetPen(self.gd.cfgGui.workspacePen)
        dc.DrawRectangle(0, 0, size.width, size.height)

        dc.SetPen(self.gd.cfgGui.tabBorderPen)
        dc.DrawLine(0, 0, 0, size.height)

        if not dpages:
            # draft mode; draw an infinite page
            lx = viewmode.contentLeft(size.width, self.pageW, self.hOffset)
            rx = lx + self.pageW

            dc.SetBrush(self.gd.cfgGui.textBgBrush)
            dc.SetPen(self.gd.cfgGui.textBgPen)
            dc.DrawRectangle(lx, 5, self.pageW, size.height - 5)

            dc.SetPen(self.gd.cfgGui.pageBorderPen)
            dc.DrawLine(lx, 5, lx, size.height)
            dc.DrawLine(rx, 5, rx, size.height)

        else:
            dc.SetBrush(self.gd.cfgGui.textBgBrush)
            dc.SetPen(self.gd.cfgGui.pageBorderPen)
            for dp in dpages:
                dc.DrawRectangle(dp.x1, dp.y1, dp.x2 - dp.x1 + 1, dp.y2 - dp.y1 + 1)

            dc.SetPen(self.gd.cfgGui.pageShadowPen)
            for dp in dpages:
                # + 2 because DrawLine doesn't draw to end point but stops
                # one pixel short...
                dc.DrawLine(dp.x1 + 1, dp.y2 + 1, dp.x2 + 1, dp.y2 + 1)
                dc.DrawLine(dp.x2 + 1, dp.y1 + 1, dp.x2 + 1, dp.y2 + 2)

        amarks = self.annotationMarks()

        for t in strings:
            i = t.line
            y = t.y
            fi = t.fi
            fx = fi.fx

            if i != -1:
                l = ls[i]

                # scene headings get a hatch behind them, on screen only,
                # so a scene's start stands out from Action
                if l.lt == screenplay.SCENE:
                    dc.SetPen(wx.TRANSPARENT_PEN)
                    dc.SetBrush(self.gd.cfgGui.sceneHatchBrush)
                    dc.DrawRectangle(
                        t.x - 5, y, self.sp.cfg.getType(l.lt).width * fx + 10, lineh
                    )

                # annotated text, tinted, and a mark in the margin where an
                # annotation starts, when annotations are shown
                if amarks:
                    dc.SetPen(self.gd.cfgGui.annotationPen)
                    dc.SetBrush(self.gd.cfgGui.annotationBrush)

                    for c1, c2 in amarks[0].get(i, []):
                        dc.DrawRectangle(t.x + c1 * fx, y, max(c2 - c1, 1) * fx, lineh)

                    if i in amarks[1]:
                        dc.SetPen(self.gd.cfgGui.textPen)
                        dc.SetBrush(self.gd.cfgGui.annotationBrush)
                        dc.DrawRectangle(t.x - 14, y + 2, 7, lineh - 4)

                if l.lt == screenplay.NOTE:
                    dc.SetPen(self.gd.cfgGui.notePen)
                    dc.SetBrush(self.gd.cfgGui.noteBrush)

                    nx = t.x - 5
                    nw = self.sp.cfg.getType(l.lt).width * fx + 10

                    dc.DrawRectangle(nx, y, nw, lineh)

                    dc.SetPen(self.gd.cfgGui.textPen)
                    util.drawLine(dc, nx - 1, y, 0, lineh)
                    util.drawLine(dc, nx + nw, y, 0, lineh)

                    if self.sp.isFirstLineOfElem(i):
                        util.drawLine(dc, nx - 1, y - 1, nw + 2, 0)

                    if self.sp.isLastLineOfElem(i):
                        util.drawLine(dc, nx - 1, y + lineh, nw + 2, 0)

                if marked and self.sp.isLineMarked(i, marked):
                    c1, c2 = self.sp.getMarkedColumns(i, marked)

                    dc.SetPen(self.gd.cfgGui.selectedPen)
                    dc.SetBrush(self.gd.cfgGui.selectedBrush)

                    dc.DrawRectangle(t.x + c1 * fx, y, (c2 - c1 + 1) * fx, lineh)

                if self.gd.mainFrame.showFormatting:
                    dc.SetPen(self.gd.cfgGui.bluePen)
                    util.drawLine(dc, t.x, y, 0, lineh)

                    extraIndent = 1 if self.sp.needsExtraParenIndent(i) else 0

                    util.drawLine(
                        dc,
                        t.x + (self.sp.cfg.getType(l.lt).width - extraIndent) * fx,
                        y,
                        0,
                        lineh,
                    )

                    dc.SetTextForeground(self.gd.cfgGui.redColor)
                    dc.SetFont(self.gd.cfgGui.fonts[pml.NORMAL].font)
                    dc.DrawText(config.lb2char(l.lb), t.x - 10, y)

                if not dpages:
                    if self.gd.cfgGl.pbi == config.PBI_REAL_AND_UNADJ:
                        if self.sp.line2pageNoAdjust(i) != self.sp.line2pageNoAdjust(
                            i + 1
                        ):
                            dc.SetPen(self.gd.cfgGui.pagebreakNoAdjustPen)
                            util.drawLine(dc, 0, y + lineh - 1, size.width, 0)

                    if self.gd.cfgGl.pbi in (
                        config.PBI_REAL,
                        config.PBI_REAL_AND_UNADJ,
                    ):
                        thisPage = self.sp.line2page(i)

                        if thisPage != self.sp.line2page(i + 1):
                            dc.SetPen(self.gd.cfgGui.pagebreakPen)
                            util.drawLine(dc, 0, y + lineh - 1, size.width, 0)

                if i == self.sp.line:
                    posX = t.x
                    cursorY = y
                    acFi = fi
                    dc.SetPen(self.gd.cfgGui.cursorPen)
                    dc.SetBrush(self.gd.cfgGui.cursorBrush)
                    dc.DrawRectangle(t.x + self.sp.column * fx, y, fx, fi.fy)

            if len(t.text) != 0:
                # tl = texts.get(fi.font)
                if fi.font not in texts:
                    # if tl == None:
                    tl = ([], [], [])
                    texts.append((fi.font, tl))

                tl[0].append(t.text)
                tl[1].append((t.x, y))
                if t.line != -1:
                    if self.gd.cfgGl.useCustomElemColors:
                        tl[2].append(self.gd.cfgGui.lt2textColor(ls[t.line].lt))
                    else:
                        tl[2].append(self.gd.cfgGui.textColor)
                else:
                    tl[2].append(self.gd.cfgGui.textHdrColor)

                if t.isUnderlined:
                    if t.line != -1:
                        uli = ulines
                    else:
                        uli = ulinesHdr

                    uli.append((t.x, y + lineh - 1, len(t.text) * fx - 1))

                # runs of capitalized words in Action lines are props:
                # underline them, on screen only; the run being typed at
                # the cursor waits until something ends it. the line's own
                # text, not t.text, which is all caps if the Action style is.
                elif (t.line != -1) and (ls[t.line].lt == screenplay.ACTION):
                    typing = self.sp.column if t.line == self.sp.line else None

                    for start, end, word in propwords.find_prop_words(
                        ls[t.line].text, typing
                    ):
                        ulines.append(
                            (t.x + start * fx, y + lineh - 1, (end - start) * fx - 1)
                        )

        if ulines:
            dc.SetPen(self.gd.cfgGui.textPen)

            for ul in ulines:
                util.drawLine(dc, ul[0], ul[1], ul[2], 0)

        if ulinesHdr:
            dc.SetPen(self.gd.cfgGui.textHdrPen)

            for ul in ulinesHdr:
                util.drawLine(dc, ul[0], ul[1], ul[2], 0)

        for tl in texts:
            self.gd.vm.drawTexts(self, dc, tl)

        if self.sp.acItems and (cursorY > 0):
            self.drawAutoComp(dc, posX, cursorY, acFi)

    def drawAutoComp(self, dc, posX, cursorY, fi):
        ac = self.sp.acItems
        asel = self.sp.acSel

        offset = 5
        selBleed = 2

        # scroll bar width
        sbw = 10

        size = self.GetClientSize()

        dc.SetFont(fi.font)

        show = min(self.sp.acMax, len(ac))
        doSbw = show < len(ac)

        startPos = (asel // show) * show
        endPos = min(startPos + show, len(ac))
        if endPos == len(ac):
            startPos = max(0, endPos - show)

        w = 0
        for i in range(len(ac)):
            tw = dc.GetTextExtent(ac[i])[0]
            w = max(w, tw)

        w += offset * 2
        h = show * fi.fy + offset * 2

        itemW = w - offset * 2 + selBleed * 2
        if doSbw:
            w += sbw + offset * 2
            sbh = h - offset * 2 + selBleed * 2

        posY = cursorY + fi.fy + 5

        # if the box doesn't fit on the screen in the normal position, put
        # it above the current line. if it doesn't fit there either,
        # that's just too bad, we don't support window sizes that small.
        if (posY + h) > size.height:
            posY = cursorY - h - 1

        dc.SetPen(self.gd.cfgGui.autoCompPen)
        dc.SetBrush(self.gd.cfgGui.autoCompBrush)
        dc.DrawRectangle(posX, posY, w, h)

        dc.SetTextForeground(self.gd.cfgGui.autoCompFgColor)

        for i in range(startPos, endPos):
            if i == asel:
                dc.SetPen(self.gd.cfgGui.autoCompRevPen)
                dc.SetBrush(self.gd.cfgGui.autoCompRevBrush)
                dc.SetTextForeground(self.gd.cfgGui.autoCompBgColor)
                dc.DrawRectangle(
                    posX + offset - selBleed,
                    posY + offset + (i - startPos) * fi.fy - selBleed,
                    itemW,
                    fi.fy + selBleed * 2,
                )
                dc.SetTextForeground(self.gd.cfgGui.autoCompBgColor)
                dc.SetPen(self.gd.cfgGui.autoCompPen)
                dc.SetBrush(self.gd.cfgGui.autoCompBrush)

            dc.DrawText(ac[i], posX + offset, posY + offset + (i - startPos) * fi.fy)

            if i == asel:
                dc.SetTextForeground(self.gd.cfgGui.autoCompFgColor)

        if doSbw:
            dc.SetPen(self.gd.cfgGui.autoCompPen)
            dc.SetBrush(self.gd.cfgGui.autoCompRevBrush)
            util.drawLine(dc, posX + w - offset * 2 - sbw, posY, 0, h)
            dc.DrawRectangle(
                posX + w - offset - sbw,
                posY + offset - selBleed + int((float(startPos) / len(ac)) * sbh),
                sbw,
                int((float(show) / len(ac)) * sbh),
            )
