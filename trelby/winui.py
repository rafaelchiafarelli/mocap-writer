"""What the program needs from Windows itself (installer/windows-app/2).

Used only there: Docker's writer never imports ctypes.windll, and its wxGTK
gets the same things from docker/run.sh.
"""

import os
import sys

# errors go to a file when there is no console; it starts again past this size
MAX_LOG = 1024 * 1024


# before the wx.App: real pixels instead of a stretched, blurred window. the
# main screen's scale is used everywhere (system aware), so text is measured
# and drawn at one scale; Windows resizes the window on a screen with another
def setDpiAware():
    import ctypes

    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-2))


# the main screen's scale: 1.5 for 150 %
def screenScale():
    import ctypes

    return ctypes.windll.user32.GetDpiForSystem() / 96


# before the first window: menus, dialogs and controls dark or light with the
# writer's theme, whatever Windows' own is
def setAppearance(app, dark):
    import wx

    a = wx.App.Appearance
    app.SetAppearance(a.Dark if dark else a.Light)


# a program with no console has no sys.stderr: what is printed and every
# uncaught exception go to <folder>/log.txt
def logToFile(folder):
    if sys.stderr is not None:
        return

    path = os.path.join(folder, "log.txt")

    try:
        big = os.path.getsize(path) > MAX_LOG
    except OSError:
        big = False

    try:
        sys.stdout = sys.stderr = open(
            path, "w" if big else "a", encoding="utf-8", buffering=1
        )
    except OSError:
        pass
