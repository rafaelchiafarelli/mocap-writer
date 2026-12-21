import tests.u as u  # first: trelby.util cannot be the first trelby module loaded

import datetime
import subprocess
import sys
import zipfile

import mocap_contracts as mc
import pytest
from mocap_contracts import db

import trelby.backups as backups
import trelby.config as config
import trelby.film as film
import trelby.trelbyframe as trelbyframe

# safe-writing/backups/1: one zip of the whole film root, text only, in the
# film's backups folder, the newest kept.

u.init()


def _film(tmp_path):
    f = film.Film.create(tmp_path / "film", "INT. SALA #1#\n\nAna entra.\n")
    (f.root / "bible" / "sets" / "sala").mkdir(parents=True)
    (f.root / "bible" / "sets" / "sala" / "item.json").write_text("{}\n")
    (f.root / "bible" / "sets" / "sala" / "photo.PNG").write_bytes(b"\x89PNG")
    (f.root / "bible" / "sets" / "sala" / "sala.blend").write_bytes(b"BLENDER")
    (f.root / "source").mkdir()
    (f.root / "source" / "original.pdf").write_bytes(b"%PDF-1.7")
    (f.root / "analysis").mkdir()
    (f.root / "analysis" / "brief.md").write_text("# Brief\n")
    (f.root / "analysis" / "huge.txt").write_bytes(b"x" * backups.MAX_BYTES)
    (f.root / ".git").mkdir()
    (f.root / ".git" / "HEAD").write_text("ref: refs/heads/main\n")

    return f


def _names(z):
    with zipfile.ZipFile(z) as zf:
        assert zf.testzip() is None

        return zf.namelist()


def _at(sec):
    return datetime.datetime(2026, 12, 20, 14, 0, sec)


def test_snapshot_holds_text_only(tmp_path):
    f = _film(tmp_path)

    z = backups.snapshot(f, "open", now=_at(0))

    assert z.name == "20261220T140000-open.zip"
    assert z.parent == f.root / "backups"
    assert f.part("backups") is None  # a folder, not a part of film.json
    names = _names(z)
    assert "script.fountain" in names and "film.json" in names
    assert "bible/sets/sala/item.json" in names and "analysis/brief.md" in names
    # nothing binary, big, or git's; never its own folder
    for n in ("photo.PNG", "sala.blend", "original.pdf", "huge.txt", "HEAD"):
        assert not any(x.endswith(n) for x in names), n
    assert not any(x.startswith("backups/") for x in names)

    with zipfile.ZipFile(z) as zf:
        assert zf.read("script.fountain").decode() == "INT. SALA #1#\n\nAna entra.\n"

    # no temp file left, and a film opened again has no problem with it
    assert [p.name for p in (f.root / "backups").iterdir()] == [z.name]
    assert film.Film.open(f.root).problems == []


def test_second_copy_never_holds_the_first(tmp_path):
    f = _film(tmp_path)

    backups.snapshot(f, "open", now=_at(0))
    z2 = backups.snapshot(f, "save", now=_at(5))

    assert not any(n.startswith("backups/") for n in _names(z2))


def test_same_second_and_order(tmp_path):
    f = _film(tmp_path)

    a = backups.snapshot(f, "save", now=_at(0))
    b = backups.snapshot(f, "save", now=_at(0))

    assert b.name == "20261220T140001-save.zip"
    assert backups.copies(f) == [b, a]


def test_prune_keeps_the_newest(tmp_path):
    f = _film(tmp_path)
    zs = [backups.snapshot(f, "save", now=_at(i)) for i in range(5)]
    (f.root / "backups" / "mine.zip").write_bytes(b"not one of ours")

    gone = backups.prune(f, 3)

    assert sorted(p.name for p in gone) == [zs[0].name, zs[1].name]
    assert backups.copies(f) == [zs[4], zs[3], zs[2]]
    assert (f.root / "backups" / "mine.zip").exists()


def test_restore_by_hand(tmp_path):
    f = _film(tmp_path)
    z = backups.snapshot(f, "open", now=_at(0))
    (f.root / "script.fountain").write_text("INT. NADA\n")
    (f.root / "bible" / "sets" / "sala" / "item.json").unlink()

    with zipfile.ZipFile(z) as zf:
        zf.extractall(f.root)

    assert (f.root / "script.fountain").read_text().startswith("INT. SALA #1#")
    assert (f.root / "bible" / "sets" / "sala" / "item.json").exists()


def test_only_the_writer(tmp_path):
    f = _film(tmp_path)
    agent = film.Film.open(f.root, owner="script-analyst")

    with pytest.raises(film.OwnerError):
        backups.snapshot(agent, "open")

    assert not (f.root / "backups").exists()


def test_no_copies_before_the_first(tmp_path):
    f = _film(tmp_path)

    assert backups.copies(f) == []
    assert backups.prune(f, 1) == []


def test_default_kept():
    assert config.ConfigGlobal().backupsKept == 200


# --- safe-writing/backups/2: when a copy is taken ---


def test_take_skips_when_nothing_changed(tmp_path):
    f = _film(tmp_path)

    assert backups.take(f, "open", 20, now=_at(0)) is not None
    assert backups.take(f, "save", 20, now=_at(1)) is None

    # a picture is not in a copy: still nothing to copy
    (f.root / "bible" / "sets" / "sala" / "photo2.png").write_bytes(b"x")
    assert backups.take(f, "save", 20, now=_at(2)) is None

    (f.root / "script.fountain").write_text("INT. SALA #1#\n\nAna sai.\n")
    z = backups.take(f, "save", 20, now=_at(3))
    assert backups.copies(f)[0] == z and len(backups.copies(f)) == 2


def test_take_keeps_the_limit(tmp_path):
    f = _film(tmp_path)

    for i in range(6):
        (f.root / "script.fountain").write_text("INT. SALA #1#\n\n%d\n" % i)
        backups.take(f, "save", 3, now=_at(i))

    assert len(backups.copies(f)) == 3


def test_take_off(tmp_path):
    f = _film(tmp_path)

    assert backups.take(f, "open", 0) is None
    assert not (f.root / "backups").exists()


class FakeFrame:
    titleText = "script.fountain"
    backupDone = trelbyframe.MyFrame.backupDone

    class gd:
        class cfgGl:
            backupsKept = 20

    def __init__(self):
        self.backupNote = ""
        self.titles = []

    def setTitle(self, text):
        self.titles.append(self.backupNote)


def test_backup_film_notes(tmp_path):
    f = _film(tmp_path)
    frame = FakeFrame()

    trelbyframe.MyFrame.backupFilm(frame, f, "open", wait=True)
    assert frame.backupNote.startswith("backup ")
    assert len(backups.copies(f)) == 1

    # a folder that cannot be made: said in the title, never raised
    g = _film(tmp_path / "other")
    (g.root / "backups").write_text("a file where the folder should be")
    trelbyframe.MyFrame.backupFilm(frame, g, "open", wait=True)
    assert frame.backupNote.startswith("backup failed: ")
    assert len(frame.titles) == 2


# film-database safety/1: the film's database in the copy, whole


def _request(n, what):
    return mc.Request(
        id="request-w-%d" % n,
        to="creator",
        what=what,
        source="script.fountain",
        time="2026-01-01T00:00:00Z",
        status=mc.RequestStatus.Value("REQUEST_STATUS_OPEN"),
        scenes=["1"],
        **{"from": "props"},
    )


def _heldDatabase(z):
    with zipfile.ZipFile(z) as zf:
        return zf.read("workflow.sqlite")


# groups of three records until told to stop, run in another process
_WRITER = """
import sys, time
import tests.u
from mocap_contracts import db
from tests.test_backups import _request
n = 0
with db.open(sys.argv[1]) as d:
    while True:
        n += 3
        with d.group():
            for i in range(3):
                d.requests.create(_request(n + i, str(n)))
        print(n, flush=True)
        time.sleep(0.01)
"""


def test_database_written_meanwhile_is_whole(tmp_path):
    f = _film(tmp_path)
    p = subprocess.Popen(
        [sys.executable, "-c", _WRITER, str(f.root / "workflow.sqlite")],
        stdout=subprocess.PIPE,
        text=True,
    )
    sizes = []

    try:
        p.stdout.readline()

        for i in range(8):
            with db.snapshot(_heldDatabase(backups.snapshot(f, "save", now=_at(i)))) as d:
                whats = [r.what for r in d.requests.list()]

            assert whats and all(whats.count(w) == 3 for w in set(whats))
            sizes.append(len(whats))
            p.stdout.readline()
    finally:
        p.kill()
        p.wait()

    assert sizes[0] < sizes[-1], "nobody was writing: this proves nothing"


def test_database_in_the_copy_whatever_its_size(tmp_path, monkeypatch):
    f = _film(tmp_path)

    with db.open(f.root / "workflow.sqlite") as d:
        d.requests.create(_request(1, "one"))

    (f.root / "workflow.sqlite-journal.txt").write_text("a text of the film\n")
    monkeypatch.setattr(backups, "MAX_BYTES", 1000)
    z = backups.snapshot(f, "save", now=_at(0))

    assert "workflow.sqlite" in _names(z)
    assert "workflow.sqlite-journal.txt" in _names(z)
    assert not backups.wanted(["workflow.sqlite-journal"], 10)

    # restored by hand, it opens as the film's
    with zipfile.ZipFile(z) as zf:
        zf.extract("workflow.sqlite", tmp_path / "restored")

    with db.open(tmp_path / "restored" / "workflow.sqlite") as d:
        assert d.requests.list() == [_request(1, "one")]


def test_database_opened_but_not_changed_makes_no_copy(tmp_path):
    f = _film(tmp_path)
    path = f.root / "workflow.sqlite"
    db.open(path).close()
    before = path.read_bytes()

    assert backups.take(f, "open", 5, now=_at(0))
    db.open(path).close()
    assert path.read_bytes() != before  # opening writes in the file
    assert backups.take(f, "save", 5, now=_at(1)) is None

    with db.open(path) as d:
        d.requests.create(_request(1, "one"))

    assert backups.take(f, "save", 5, now=_at(2))
    assert backups.take(f, "save", 5, now=_at(3)) is None


def test_damaged_database_does_not_stop_the_copy(tmp_path):
    f = _film(tmp_path)
    (f.root / "workflow.sqlite").write_bytes(b"not a database, and long enough" * 50)
    z = backups.take(f, "open", 5, now=_at(0))

    assert "script.fountain" in _names(z)
    assert _heldDatabase(z) == b"not a database, and long enough" * 50
    assert backups.take(f, "save", 5, now=_at(1)) is None
