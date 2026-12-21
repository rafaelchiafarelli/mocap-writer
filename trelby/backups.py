# Backup copies of a film (safe-writing/backups/1), no wx: one zip of the
# whole film root, text only, in the film's backups/ folder, the newest
# BackupsKept (200) kept. The folder is not a part in film.json: the parts'
# names are fixed by mocap-contracts (film.harpia), and a folder outside
# the parts is allowed, as a film's analysis/ is. A copy is what is on disk: the script as last
# saved (the unsaved text is autosave's), the bible, annotations, settings,
# front matter, history and ids, and any other text file in the film root.
# Pictures, .blend files and other binaries, and any file over MAX_BYTES,
# stay out. The film's database goes in at any size, as a whole copy taken
# by mocap-contracts while other programs work in it, never by reading the
# file, which could catch a save halfway. Restoring is by hand: unzip a copy over the film root
# (Rafael, 2026-12-20).

import datetime
import os
import re
import sqlite3
import tempfile
import threading
import zipfile
import zlib

from mocap_contracts import db
from mocap_contracts import film as cf

PATH = "backups"

# a file this big or bigger is never copied (pictures that escape the
# extension list, a PDF in source/, a stray video)
MAX_BYTES = 5 * 1024 * 1024

# left out by extension (lower case): pictures, Blender, video, audio,
# other 3D, archives, office and PDF files
SKIP_EXTENSIONS = frozenset(
    """
    .png .jpg .jpeg .gif .webp .bmp .tif .tiff .heic .heif .psd .kra .xcf
    .exr .hdr .ico .raw .cr2 .nef .dng
    .blend .blend1 .blend2
    .mp4 .mov .mkv .avi .webm .m4v .mpg .mpeg
    .wav .mp3 .flac .ogg .m4a .aac .aif .aiff
    .fbx .obj .glb .gltf .usd .usda .usdc .usdz .abc .stl .ply .bvh
    .zip .7z .rar .gz .tar .xz
    .pdf .doc .docx .xls .xlsx .ppt .pptx .odt
    """.split()
)

# a film's database, and what SQLite keeps beside it while one is written
DATABASE = ".sqlite"
SKIP_ENDINGS = (".sqlite-journal", ".sqlite-wal", ".sqlite-shm")

# folders never copied, wherever they are
SKIP_FOLDERS = frozenset([".git", "__pycache__"])

# one copy at a time: a save's copy runs in a thread (MyFrame.backupFilm)
_lock = threading.Lock()

_NAME = re.compile(r"^\d{8}T\d{6}-[a-z-]+\.zip$")


# the film's backups folder, made when missing. only the program that owns
# film.json (the writer) makes copies: OwnerError for another one
def folderOf(film):
    film.checkWrite(cf.FILM_FILE)
    path = film.root / PATH
    path.mkdir(exist_ok=True)

    return path


def isDatabase(name):
    return name.lower().endswith(DATABASE)


# the bytes of the database at path, at one moment. a damaged one goes in as
# it is: the rest of the film must have its copy all the same. raises
# DatabaseBusy when another program keeps it longer than db.copy waits.
def databaseBytes(path):
    with tempfile.TemporaryDirectory() as folder:
        whole = os.path.join(folder, "copy")

        try:
            db.copy(path, whole)
        except sqlite3.DatabaseError:
            whole = path

        with open(whole, "rb") as fp:
            return fp.read()


# whether two databases, as bytes, hold the same records. their bytes differ
# even so: opening one writes in it.
def sameRecords(a, b):
    if a == b:
        return True

    try:
        with db.snapshot(a) as one, db.snapshot(b) as other:
            return one.digest() == other.digest()
    except Exception:
        return False


# whether a file (relative path parts, size) goes into a copy
def wanted(parts, size):
    if any(p in SKIP_FOLDERS for p in parts[:-1]):
        return False

    name = parts[-1]

    if name.startswith(".tmp-") or name.lower().endswith(SKIP_ENDINGS):
        return False

    if isDatabase(name):
        return True

    if os.path.splitext(name)[1].lower() in SKIP_EXTENSIONS:
        return False

    return size < MAX_BYTES


# the files of the film root a copy holds, as relative POSIX paths, sorted;
# the backups folder itself is never one of them
def filesOf(film, backupsDir):
    root = film.root
    skipDir = os.path.realpath(backupsDir)
    ret = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in SKIP_FOLDERS
            and os.path.realpath(os.path.join(dirpath, d)) != skipDir
        )

        for fn in filenames:
            full = os.path.join(dirpath, fn)

            if os.path.islink(full):
                continue

            rel = os.path.relpath(full, root).replace(os.sep, "/")

            try:
                size = os.path.getsize(full)
            except OSError:
                continue

            if wanted(rel.split("/"), size):
                ret.append(rel)

    return sorted(ret)


# take one copy of the film: <yyyymmddThhmmss>-<reason>.zip in its backups
# folder, written to a temp name and renamed, so a crash leaves no half
# copy. reason is a word such as "open" or "save". returns the zip's path.
# raises OSError (and film.OwnerError) when it cannot be written.
def snapshot(film, reason, now=None):
    folder = folderOf(film)
    now = now or datetime.datetime.now()
    reason = re.sub(r"[^a-z-]", "-", reason.lower()) or "copy"

    # two copies in one second: the later one takes the next second, so
    # the names always sort by time
    while True:
        dest = folder / ("%s-%s.zip" % (now.strftime("%Y%m%dT%H%M%S"), reason))

        if not any(folder.glob(now.strftime("%Y%m%dT%H%M%S") + "-*.zip")):
            break

        now += datetime.timedelta(seconds=1)

    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".zip")
    os.close(fd)

    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in filesOf(film, folder):
                if isDatabase(rel):
                    data = databaseBytes(film.root / rel)
                    z.writestr(rel, data, zipfile.ZIP_DEFLATED)
                else:
                    z.write(film.root / rel, rel)

        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass

        raise

    return dest


# the film's copies, newest first ([] when it has no backups folder yet)
def copies(film):
    folder = film.root / PATH

    if not folder.is_dir():
        return []

    return sorted(
        (p for p in folder.iterdir() if p.is_file() and _NAME.match(p.name)),
        key=lambda p: p.name,
        reverse=True,
    )


# delete all but the newest keep copies; returns the ones deleted
def prune(film, keep):
    gone = copies(film)[max(keep, 0) :]

    for p in gone:
        p.unlink()

    return gone


# whether the newest copy already holds exactly the files a copy would hold
# now, by name and CRC, and a database by its records
def isCopied(film):
    newest = copies(film)[:1]

    if not newest:
        return False

    try:
        with zipfile.ZipFile(newest[0]) as z:
            held = {i.filename: i.CRC for i in z.infolist()}
            databases = {n: z.read(n) for n in held if isDatabase(n)}
    except (OSError, zipfile.BadZipFile):
        return False

    files = filesOf(film, film.root / PATH)

    if set(files) != set(held):
        return False

    return all(
        zlib.crc32((film.root / r).read_bytes()) == held[r]
        for r in files
        if r not in databases
    ) and all(
        sameRecords(data, databaseBytes(film.root / r)) for r, data in databases.items()
    )


# what the editor calls (safe-writing/backups/2): a copy, then prune.
# nothing when keep is 0 (backups off) or nothing changed since the newest
# copy, so saving again and again does not push the older copies out.
# returns the zip's path or None.
def take(film, reason, keep, now=None):
    if keep <= 0:
        return None

    with _lock:
        if isCopied(film):
            return None

        path = snapshot(film, reason, now)
        prune(film, keep)

        return path
