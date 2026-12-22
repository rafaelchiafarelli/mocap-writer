"""Check the built program folder from inside it (installer/windows-app/3).

    check.exe <empty folder>

Makes a neutral film (its records in its database), opens it in the real
window, types, saves, opens it again, and uses
what is read from the program's files: dictionary, manual, icons, PDF. The
settings go to the same folder. Exit code 0 only when all of it works.
"""

import os
import sys
import traceback
from pathlib import Path

work = Path(sys.argv[1]).resolve()
os.environ["APPDATA"] = str(work / "settings")
sys.argv = sys.argv[:1]

import wx  # noqa: E402

import tools.make_fixture_film as fixture  # noqa: E402
import trelby.film as filmmod  # noqa: E402
import trelby.manual as manual  # noqa: E402
import trelby.misc as misc  # noqa: E402
import trelby.opts as opts  # noqa: E402
import trelby.spellcheck as spellcheck  # noqa: E402
import trelby.trelby as program  # noqa: E402
import trelby.util as util  # noqa: E402
import trelby.winui as winui  # noqa: E402

boxes = []
wx.MessageBox = lambda msg, *args, **kw: boxes.append(msg) or wx.OK


def check(what, ok):
    print("ok  " if ok else "FAIL", what, flush=True)

    if not ok:
        raise SystemExit(what)


def run(frame):
    film = work / "filme de teste ção"
    film.mkdir()
    fixture.main(film)

    frame.openFilm(str(film))
    ctrl = frame.panel.ctrl
    check("film open", frame.film is not None and not frame.film.problems)
    check("bible in the database", len(frame.film.db.bible_entries.list()) == 8)

    ctrl.sp.gotoPos(1, 0)
    for c in "ção ":
        ctrl.OnKeyChar(util.MyKeyEvent(ord(c)))
    check("typed", ctrl.sp.isModified())
    check("saved", ctrl.saveFile(ctrl.fileName) is not False)
    text = (film / "script.fountain").read_text(encoding="utf-8")
    check("text in the file", "ção " in text.lower())
    check("backup", len(list((film / "backups").glob("*.zip"))) >= 1)
    again = filmmod.Film.open(film)
    check("reopened", len(again.db.bible_entries.list()) == 8
          and again.document("script-settings") is not None
          and len(again.db.shot_marks.list()) == 1)
    again.close()

    check("pt-BR", spellcheck.loadLanguage("pt-BR") is None)
    check("suggests xícara", "xícara" in spellcheck.suggest("pt-BR", "xicara", []))
    page = manual.build(misc.getFullPath("trelby/manual.html"), misc.getFullPath("doc"))
    check("manual", "Trelby Manual" in page)
    check("icon", misc.getBitmap("trelby/resources/icon256.png").IsOk())
    check("PDF", ctrl.sp.generatePDF(True).startswith(b"%PDF"))
    fi = ctrl.getCfgGui().fonts[0]
    dc = wx.ClientDC(ctrl)
    dc.SetFont(fi.font)
    drawn = dc.GetTextExtent("O" * 20)[0] - dc.GetTextExtent("O" * 10)[0]
    check("text as wide as measured", drawn == 10 * fi.fx)
    check("settings", (work / "settings" / "mocap-writer" / "default.conf").exists())
    check("version " + misc.build(), misc.build() != "")
    check("no message shown: %s" % boxes, not boxes)


def main():
    opts.init()
    winui.setDpiAware()
    app = program.MyApp(0)
    code = 1

    def go():
        nonlocal code

        try:
            run(app.GetTopWindow())
            code = 0
        except SystemExit:
            pass
        except Exception:
            traceback.print_exc()

        sys.stdout.flush()
        os._exit(code)

    wx.CallAfter(go)
    app.MainLoop()


main()
