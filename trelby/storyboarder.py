"""Script -> Open in the storyboarder (mocap-studio storyboarder-ui, shell/6).

The storyboarder is installed from mocap-studio's mocap-storyboard by its
windows/install.sh, which writes storyboarder.bat in
%LOCALAPPDATA%\\mocap-storyboard-dev. The writer only starts that .bat with
the film's root and the cursor's scene and does not wait for it; the
storyboarder brings forward a window already showing the film.
"""
import os
import subprocess
import sys
from pathlib import Path

import trelby.biblelinks as biblelinks

INSTALL = "mocap-storyboard-dev"
BAT = "storyboarder.bat"


def bat():
    """Where the installed storyboarder's .bat is, or None off Windows."""
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / INSTALL / BAT if local else None


def sceneAt(sp):
    """The number of the scene the cursor is in, or None before the first."""
    return biblelinks.sceneAt(sp, sp.line)


def command(root, scene=None):
    cmd = [str(bat()), str(root)]
    if scene:
        cmd += ["--cena", str(scene)]
    return cmd


def missing():
    """Why the storyboarder cannot be started, or None if it can."""
    b = bat()
    if b is None or not b.is_file():
        return (
            "The storyboarder is not installed on this computer (no %s).\n\n"
            "It is installed from mocap-studio's mocap-storyboard by "
            "windows/install.sh." % (b or "%LOCALAPPDATA%\\" + INSTALL + "\\" + BAT)
        )
    return None


def start(root, scene=None):
    """Starts the storyboarder on the film at root, at scene, without waiting.
    Returns None, or why it could not."""
    why = missing()
    if why:
        return why
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    try:
        subprocess.Popen(
            command(root, scene),
            creationflags=flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except OSError as e:
        return "The storyboarder could not be started: %s" % e
    return None
