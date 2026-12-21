"""The Docker writer's settings for the installed one (installer/setup/2).

    python3 bring_settings.py <from> <to> <screen scale>

Run through bring-settings.sh. The source is only read.
"""

import re
import sys
from pathlib import Path

# the width of a character of Docker's default screen font, Monospace 12
DOCKER_CHAR = 9.63

# GTK's fonts and the row height that goes with them, a viewer of the image
LEFT_OUT = re.compile(r"(Font(Normal|Bold|Italic|BoldItalic|YDelta)|PDF/Viewer\w+):")


# /mnt/g/a/b -> G:\a\b, or None for a path only WSL has
def windowsPath(path):
    m = re.fullmatch(r"/mnt/([a-z])(/.*)?", path)

    return m and m[1].upper() + ":" + (m[2] or "/").replace("/", "\\")


# the zoom that shows characters as large as before
def zoomFor(zoom, scale):
    char = 0.6 * round(10 * 96 / 72 * scale)

    return max(50, min(300, round(zoom * DOCKER_CHAR / char / 10) * 10))


def convertSettings(text, scale):
    sameFont = "FontNormal:Monospace 12" in text.splitlines()
    out = []

    for line in text.splitlines():
        key, _, val = line.partition(":")

        if LEFT_OUT.match(line):
            continue

        if key == "Zoom" and sameFont:
            val = str(zoomFor(int(val), scale))
        elif key == "DefaultScriptDirectory":
            val = windowsPath(val) or "G:\\"

        out.append(key + ":" + val)

    return "\n".join(out) + "\n"


def convertState(text):
    out, files = [], []

    for line in text.splitlines():
        key, _, val = line.partition(":")

        if key.startswith("Files/"):
            if windowsPath(val):
                files.append(windowsPath(val))
        elif key != "Files":
            out.append(line)

    out.append("Files:%d" % len(files))
    out += ["Files/%d:%s" % (i, f) for i, f in enumerate(files, 1)]

    return "\n".join(out) + "\n"


# why it cannot be done now, or None
def whyNot(src, dst):
    if not (src / "default.conf").exists():
        return "no settings of the Docker writer in %s" % src

    if (dst / "default.conf").exists() or (dst / "state").exists():
        return "the installed writer already has settings in %s" % dst

    if list((src / "autosave").glob("*.fountain")):
        return (
            "the Docker writer has recovery copies of scripts not saved: open "
            "it first and recover or discard them"
        )

    return None


def bring(src, dst, scale):
    dst.mkdir(parents=True, exist_ok=True)

    for name, convert in (
        ("default.conf", lambda t: convertSettings(t, scale)),
        ("state", convertState),
        ("spell_checker_dictionary", lambda t: t),
    ):
        if (src / name).exists():
            text = (src / name).read_text(encoding="utf-8")
            (dst / name).write_text(convert(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    why = whyNot(src, dst)

    if why:
        sys.exit("nothing done: " + why)

    bring(src, dst, float(sys.argv[3]))
    print("settings brought to %s" % dst)
