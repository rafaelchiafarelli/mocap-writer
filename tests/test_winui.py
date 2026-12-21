import os
import sys

import tests.u as u
import trelby.config as config
import trelby.misc as misc
import trelby.spellcheck as spellcheck
import trelby.util as util
import trelby.winui as winui

# what the program needs from Windows (installer/windows-app/2), on fakes:
# the same tests run in Docker


def testScaleSizes(monkeypatch):
    for cls in (misc.MyStatus, misc.MyTabCtrl):
        for name in dir(cls):
            if name.isupper() and isinstance(vars(cls).get(name), int):
                monkeypatch.setattr(cls, name, getattr(cls, name))

    monkeypatch.setattr(misc, "TAB_BAR_HEIGHT", 24)
    misc.scaleSizes(1.5)

    assert misc.TAB_BAR_HEIGHT == 36
    assert misc.MyStatus.WIDTH == 564
    assert misc.MyTabCtrl.TAB_WIDTH == 225


def testScreenFontFollowsTheScreen(monkeypatch):
    u.init()
    monkeypatch.setattr(misc, "isUnix", False)
    monkeypatch.setattr(misc, "isWindows", True)
    monkeypatch.setattr(winui, "screenScale", lambda: 1.5)

    cfg = config.ConfigGlobal()
    cfg.setDefaults()

    assert cfg.fontNormal == "0;-20;0;0;0;400;0;0;0;0;3;2;1;49;Courier New"
    assert ";700;255;" in cfg.fontBoldItalic
    assert cfg.fontYdelta == 25
    # the program Windows opens PDFs with, not a guess
    assert cfg.pdfViewerPath == ""


def testPdfOpensInWindowsProgram(monkeypatch, tmp_path):
    u.init()
    opened = []
    monkeypatch.setattr(misc, "isUnix", False)
    monkeypatch.setattr(misc, "isWindows", True)
    monkeypatch.setattr(util.os, "startfile", opened.append, raising=False)
    monkeypatch.setattr(util.subprocess, "Popen", opened.append)

    cfg = config.ConfigGlobal()
    util.showPDF("a b.pdf", cfg, None)

    viewer = tmp_path / "viewer.exe"
    viewer.write_bytes(b"")
    cfg.pdfViewerPath = str(viewer)
    cfg.pdfViewerArgs = "-x"
    util.showPDF("a b.pdf", cfg, None)

    assert opened == ["a b.pdf", [str(viewer), "-x", "a b.pdf"]]


def testLogWithoutAConsole(monkeypatch, tmp_path):
    log = tmp_path / "log.txt"
    out = sys.stdout

    winui.logToFile(str(tmp_path))
    assert not log.exists() and sys.stdout is out

    for old, kept in (("before\n", True), ("x" * (winui.MAX_LOG + 1), False)):
        log.write_text(old, encoding="utf-8")
        monkeypatch.setattr(sys, "stdout", None)
        monkeypatch.setattr(sys, "stderr", None)
        winui.logToFile(str(tmp_path))
        print("ação", file=sys.stderr)
        sys.stderr.close()

        assert log.read_text(encoding="utf-8") == (old if kept else "") + "ação\n"


def testBuild(monkeypatch, tmp_path):
    u.init()
    monkeypatch.setattr(misc, "progPath", str(tmp_path))
    assert misc.build() == ""

    (tmp_path / "version.txt").write_text("2026.12.20\nabc1234\n", encoding="utf-8")
    assert misc.build() == "2026.12.20 (abc1234)"


def testDictionariesBesideTheProgram(monkeypatch, tmp_path):
    u.init()
    import enchant

    folder = tmp_path / "instalação" / "dictionaries"
    folder.mkdir(parents=True)
    seen = []
    known = [True]

    class Dict:
        def __init__(self, tag):
            seen.append((tag, os.getcwd(), os.environ["ENCHANT_CONFIG_DIR"]))

        def check(self, word):
            return known[0]

    monkeypatch.setattr(enchant, "Dict", Dict)
    monkeypatch.setattr(misc, "progPath", str(folder.parent))
    monkeypatch.setattr(spellcheck, "hunspell", {})
    monkeypatch.setenv("ENCHANT_CONFIG_DIR", "")
    old = os.getcwd()

    assert spellcheck.loadLanguage("pt-BR") is None
    assert seen == [("pt_BR", str(folder), ".")]
    assert os.getcwd() == old

    # one Hunspell could not read is empty: said, not used
    known[0] = False
    monkeypatch.setattr(spellcheck, "hunspell", {})
    assert "pt-BR" in spellcheck.loadLanguage("pt-BR")
    assert not spellcheck.hunspell
