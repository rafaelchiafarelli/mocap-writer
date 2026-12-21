# Recovery copies of scripts with unsaved changes (safe-writing/autosave/1),
# no wx. Every few minutes the editor writes the Fountain text of each
# changed tab here; Save, a discard and a clean exit clear it. The real
# Save is never run by the timer: it numbers scenes and can stop to ask.
#
# A copy is two files in <confDir>/autosave/: <name>.fountain (the text)
# and <name>.json (the script's real path or the untitled tab's key, the
# time, and the sha256 of the file on disk when the copy was taken).
# A copy still there when a script is opened (or, untitled, at start) was
# left by a run that did not close normally: pending / untitledPending
# find it, the editor offers it back (safe-writing/autosave/2).

import datetime
import hashlib
import itertools
import json
import os
import re
import tempfile
from pathlib import Path

FOLDER = "autosave"

_untitled = itertools.count(1)


# the autosave folder under the program's config dir
def folder(confDir):
    return Path(confDir) / FOLDER


# a key for an untitled tab, unique across runs (time + process + counter),
# so the copies a crashed run left are never overwritten by the next one
def newUntitledKey():
    return "%s-%d-%d" % (
        datetime.datetime.now().strftime("%Y%m%dT%H%M%S"),
        os.getpid(),
        next(_untitled),
    )


# the copy's base name: the script's file name and a hash of its real path
# (two scripts with the same name in different folders never share one), or
# untitled-<key>
def name(scriptPath, untitledKey=None):
    if scriptPath:
        real = os.path.realpath(scriptPath)
        h = hashlib.sha256(real.encode("utf-8")).hexdigest()[:12]
        base = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(real))[:60]

        return "%s-%s" % (base, h)

    return "untitled-%s" % (untitledKey or "0")


def recoveryPath(confDir, scriptPath, untitledKey=None):
    return folder(confDir) / (name(scriptPath, untitledKey) + ".fountain")


def infoPath(confDir, scriptPath, untitledKey=None):
    return folder(confDir) / (name(scriptPath, untitledKey) + ".json")


# sha256 of a file's bytes, or None when there is no such file
def fileHash(path):
    if not path:
        return None

    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


# write text to path through a temp file in the same folder, so a crash
# leaves the old copy or the new one, never half of one
def _writeAtomic(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=path.suffix)

    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)

        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass

        raise


# write the recovery copy of one script: its Fountain text and the info
# beside it. raises OSError when the folder cannot be written. returns the
# copy's path.
def write(confDir, scriptPath, text, untitledKey=None, now=None):
    folder(confDir).mkdir(parents=True, exist_ok=True)
    now = now or datetime.datetime.now()

    info = {
        "script": os.path.realpath(scriptPath) if scriptPath else None,
        "untitled": None if scriptPath else (untitledKey or "0"),
        "time": now.isoformat(timespec="seconds"),
        "savedHash": fileHash(scriptPath),
    }

    path = recoveryPath(confDir, scriptPath, untitledKey)
    _writeAtomic(path, text.encode("utf-8"))
    _writeAtomic(
        infoPath(confDir, scriptPath, untitledKey),
        json.dumps(info, indent=1).encode("utf-8"),
    )

    return path


# remove one script's recovery copy, if there is one
def clear(confDir, scriptPath, untitledKey=None):
    for p in (
        recoveryPath(confDir, scriptPath, untitledKey),
        infoPath(confDir, scriptPath, untitledKey),
    ):
        try:
            p.unlink()
        except FileNotFoundError:
            pass


# a recovery copy left by a run that did not close normally: its text, the
# time it was taken (ISO, local), and stale when the file on disk changed
# since then (saved elsewhere or by another program)
class Pending:
    def __init__(self, text, time, stale, untitledKey=None):
        self.text = text
        self.time = time
        self.stale = stale
        self.untitledKey = untitledKey

    # the time for a message: "2026-12-20 14:35", or "?" if unknown
    def when(self):
        try:
            return datetime.datetime.fromisoformat(self.time).strftime(
                "%Y-%m-%d %H:%M"
            )
        except (TypeError, ValueError):
            return "?"


def _readInfo(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# the copy of scriptPath to offer back, or None: no copy, an unreadable
# one, or one whose text is the file's (nothing would be recovered)
# (safe-writing/autosave/2)
def pending(confDir, scriptPath):
    try:
        text = recoveryPath(confDir, scriptPath).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None

    try:
        disk = Path(scriptPath).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        disk = None

    if text == disk:
        return None

    info = _readInfo(infoPath(confDir, scriptPath))

    return Pending(text, info.get("time"), info.get("savedHash") != fileHash(scriptPath))


# the copies of untitled tabs left behind, oldest first: [Pending] with
# their keys (safe-writing/autosave/2)
def untitledPending(confDir):
    ret = []

    for info in sorted(folder(confDir).glob("untitled-*.json")):
        key = info.stem[len("untitled-") :]

        try:
            text = recoveryPath(confDir, None, key).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        ret.append(Pending(text, _readInfo(info).get("time"), False, key))

    return sorted(ret, key=lambda p: p.time or "")
