"""Start the writer on Windows for the proof (installer/windows-app/1).

    pythonw windows\\proof.py [film-root]

The writer's source is not changed: what Docker supplies today, or what
Windows does differently, is adjusted from here. Each adjustment is an item
of the proof's list, for windows-app/2 to put in its place. Settings go to
their own folder beside the repository's copy (..\\profile), so neither the
Docker writer's nor an installed Trelby's are touched.
"""

import ctypes
import os
import sys
import traceback
from pathlib import Path

src = Path(__file__).resolve().parent.parent
home = src.parent
profile = home / "profile"

for p in ("third_party/mocap-contracts/gen/python", "third_party/mocap-contracts", "."):
    sys.path.insert(0, str(src / p))

# pt-BR: VERO's files, copied from the Docker image by env.sh
os.environ["ENCHANT_CONFIG_DIR"] = str(home / "enchant")

# the first folder of the file dialogs, as docker/run.sh passes it
if os.path.isdir("G:\\"):
    os.environ.setdefault("MOCAP_WRITER_WORK_DIR", "G:\\")

# real pixels on the main screen, instead of a stretched, blurred window; on
# a second screen with another scale Windows resizes the picture, so text is
# measured and drawn at one scale everywhere
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-2))

import wx  # noqa: E402

import trelby.trelby as app  # noqa: E402
import trelby.config as config  # noqa: E402
import trelby.misc as misc  # noqa: E402
import trelby.opts as opts  # noqa: E402
import trelby.util as util  # noqa: E402


def isDark(confPath):
    try:
        return "Theme:1" in confPath.read_text(encoding="utf-8").splitlines()
    except OSError:
        return True


# sizes given in pixels for a 100 % screen, at this screen's scale
def scaleSizes(k):
    def px(n):
        return round(n * k)

    misc.TAB_BAR_HEIGHT = px(misc.TAB_BAR_HEIGHT)

    for name in ("X_ELEDIVIDER", "X_ZOOMDIVIDER", "ZOOM_WIDTH", "WIDTH"):
        setattr(misc.MyStatus, name, px(getattr(misc.MyStatus, name)))


# the settings a new profile starts with: the dark theme, and the screen
# font at 10 points and its row height for this screen
def firstSettings(conf, dpi):
    conf.parent.mkdir(parents=True, exist_ok=True)
    h = round(10 * dpi / 72)
    lines = ["Theme:1", "SplashTime:0", "FontYDelta:%d" % round(h * 1.25)]

    for name, weight, italic in (
        ("Normal", 400, 0), ("Bold", 700, 0), ("Italic", 400, 255), ("BoldItalic", 700, 255),
    ):
        lines.append("Font%s:0;-%d;0;0;0;%d;%d;0;0;0;3;2;1;49;Courier New" % (name, h, weight, italic))

    conf.write_text("\n".join(lines) + "\n", encoding="utf-8")


class ProofApp(app.MyApp):
    def OnInit(self):
        dpi = ctypes.windll.user32.GetDpiForSystem()
        conf = profile / "Trelby" / "conf" / "default.conf"

        if not conf.exists():
            firstSettings(conf, dpi)

        self.SetAppearance(
            wx.App.Appearance.Dark if isDark(conf) else wx.App.Appearance.Light
        )
        scaleSizes(dpi / 96)

        utilInit = util.init

        # text is measured on the screen: a memory DC measures at 96 dpi on
        # Windows, while the page is drawn at the screen's
        def init(*args):
            utilInit(*args)
            util.permDc = wx.ScreenDC()

        util.init = init

        return super().OnInit()


# all of misc.init's settings folder comes from this one variable
util.getWindowsUnicodeEnvVar = lambda name: str(profile)

# the program Windows opens PDFs with
util.showPDF = lambda filename, cfgGl, frame: os.startfile(filename)


def main():
    films = sys.argv[1:]
    sys.argv = sys.argv[:1]
    opts.init()
    a = ProofApp(0)

    if films:
        frame = a.GetTopWindow()
        wx.CallAfter(frame.openFilm, films[0])

    return a


if __name__ == "__main__":
    profile.mkdir(parents=True, exist_ok=True)

    # pythonw has no console
    if sys.stderr is None:
        sys.stdout = sys.stderr = open(profile / "log.txt", "a", encoding="utf-8", buffering=1)

    try:
        main().MainLoop()
    except Exception:
        traceback.print_exc()
        raise
