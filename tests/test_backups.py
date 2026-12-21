import tests.u as u  # first: trelby.util cannot be the first trelby module loaded

import datetime
import zipfile

import pytest

import trelby.backups as backups
import trelby.config as config
import trelby.film as film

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
    assert config.ConfigGlobal().backupsKept == 20
