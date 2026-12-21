import tests.u as u  # first: trelby.util cannot be the first trelby module loaded

import json
import os

import trelby.autosave as autosave
import trelby.config as config
import trelby.film as film
import trelby.misc as misc
import trelby.trelbyctrl as trelbyctrl
import trelby.trelbyframe as trelbyframe

u.init()  # misc.confPath and progPath, as the program sets them

# safe-writing/autosave/1: a recovery copy of each changed script, never the
# real Save (no numbering, no records), cleared by Save, a discard and a
# clean exit.


def test_name_per_script(tmp_path):
    a = tmp_path / "a" / "script.fountain"
    b = tmp_path / "b" / "script.fountain"

    assert autosave.name(str(a)) != autosave.name(str(b))
    assert autosave.name(str(a)).startswith("script.fountain-")
    assert autosave.name(str(a)) == autosave.name(str(a))


def test_untitled_keys_differ():
    k1, k2 = autosave.newUntitledKey(), autosave.newUntitledKey()

    assert k1 != k2
    assert autosave.name(None, k1) == "untitled-" + k1


def test_write_and_info(tmp_path):
    conf = tmp_path / "conf"
    script = tmp_path / "s.fountain"
    script.write_text("INT. A #1#\n\nx\n", encoding="utf-8")

    path = autosave.write(conf, str(script), "INT. A #1#\n\nxy\n")

    assert path == autosave.recoveryPath(conf, str(script))
    assert path.read_text(encoding="utf-8") == "INT. A #1#\n\nxy\n"

    info = json.loads(autosave.infoPath(conf, str(script)).read_text())
    assert info["script"] == os.path.realpath(script)
    assert info["untitled"] is None
    assert info["savedHash"] == autosave.fileHash(str(script))

    # no temp file is left behind
    assert sorted(p.name for p in autosave.folder(conf).iterdir()) == sorted(
        [path.name, autosave.infoPath(conf, str(script)).name]
    )


def test_untitled_copy(tmp_path):
    path = autosave.write(tmp_path, None, "x\n", "k1")

    info = json.loads(autosave.infoPath(tmp_path, None, "k1").read_text())
    assert path.name == "untitled-k1.fountain"
    assert info["script"] is None and info["untitled"] == "k1"
    assert info["savedHash"] is None


def test_clear(tmp_path):
    autosave.write(tmp_path, None, "x\n", "k1")
    autosave.clear(tmp_path, None, "k1")
    autosave.clear(tmp_path, None, "k1")  # nothing left: no error

    assert list(autosave.folder(tmp_path).iterdir()) == []


# --- the editor side, on fake tabs (as tests/test_saveall.py) ---


class FakeCtrl:
    def __init__(self, sp, fileName=None, key=None, modified=True):
        self.sp = sp
        self.fileName = fileName
        self.fileNameDisplay = os.path.basename(fileName or "untitled")
        self.untitledKey = key
        self.sp.markChanged(modified)


class FakeFrame:
    def __init__(self, ctrls):
        self.ctrls = ctrls
        self.autosaveNote = ""
        self.titles = []

    def getCtrls(self):
        return self.ctrls

    def setTitle(self, text):
        self.titles.append(self.autosaveNote)


def test_autosave_all(tmp_path, monkeypatch):
    monkeypatch.setattr(misc, "confPath", str(tmp_path))

    # a scene typed after the numbered ones: Save would number it, the
    # copy keeps it as typed and the script stays unnumbered
    sp = u.loadString("INT. A #1#\n\nx\n\nINT. B\n\ny\n")
    changed = FakeCtrl(sp, str(tmp_path / "s.fountain"))
    clean = FakeCtrl(u.loadString("INT. C\n\nz\n"), None, "k9", modified=False)
    autosave.write(tmp_path, None, "old\n", "k9")
    frame = FakeFrame([changed, clean])

    assert trelbyframe.MyFrame.autosaveAll(frame) == []

    text = autosave.recoveryPath(tmp_path, changed.fileName).read_text()
    assert "INT. B\n" in text and "#2#" not in text
    assert [ln.num for ln in sp.lines if ln.text == "INT. B"] == [""]
    assert sp.isModified()
    assert not autosave.recoveryPath(tmp_path, None, "k9").exists()
    assert frame.autosaveNote.startswith("autosaved ")


def test_autosave_failure_is_reported(tmp_path, monkeypatch):
    blocker = tmp_path / "conf"
    blocker.write_text("a file where the folder should be")
    monkeypatch.setattr(misc, "confPath", str(blocker))

    frame = FakeFrame([FakeCtrl(u.loadString("INT. A\n\nx\n"), None, "k1")])

    errors = trelbyframe.MyFrame.autosaveAll(frame)

    assert len(errors) == 1
    assert frame.autosaveNote.startswith("autosave failed: untitled")


def test_clear_autosave_after_save_as(tmp_path, monkeypatch):
    monkeypatch.setattr(misc, "confPath", str(tmp_path))
    old, new = str(tmp_path / "old.fountain"), str(tmp_path / "new.fountain")

    for args in ((old,), (new,), (None, "k1")):
        autosave.write(tmp_path, args[0], "x\n", *args[1:])

    ctrl = FakeCtrl(u.loadString("x\n"), new, "k1", modified=False)
    trelbyctrl.MyCtrl.clearAutosave(ctrl, old)

    assert list(autosave.folder(tmp_path).iterdir()) == []


def test_default_interval():
    assert config.ConfigGlobal().autosaveMinutes == 5


# --- safe-writing/autosave/2: offering the copy back ---


def test_pending(tmp_path):
    script = tmp_path / "s.fountain"
    script.write_text("INT. A #1#\n\nx\n", encoding="utf-8")

    assert autosave.pending(tmp_path, str(script)) is None  # no copy

    autosave.write(tmp_path, str(script), "INT. A #1#\n\nx\n")
    assert autosave.pending(tmp_path, str(script)) is None  # same text

    autosave.write(tmp_path, str(script), "INT. A #1#\n\nxy\n")
    p = autosave.pending(tmp_path, str(script))
    assert p.text == "INT. A #1#\n\nxy\n" and not p.stale
    assert p.when() != "?"

    # saved elsewhere after the copy was taken
    script.write_text("INT. A #1#\n\nz\n", encoding="utf-8")
    assert autosave.pending(tmp_path, str(script)).stale


def test_untitled_pending(tmp_path):
    autosave.write(tmp_path, None, "b\n", "k2", now=_at(10))
    autosave.write(tmp_path, None, "a\n", "k1", now=_at(9))
    autosave.write(tmp_path, str(tmp_path / "s.fountain"), "c\n")

    found = autosave.untitledPending(tmp_path)

    assert [(p.untitledKey, p.text) for p in found] == [("k1", "a\n"), ("k2", "b\n")]


def _at(hour):
    import datetime

    return datetime.datetime(2026, 12, 20, hour, 0)


class AskCtrl:
    def __init__(self):
        self.gd = None


def test_ask_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(misc, "confPath", str(tmp_path))
    script = tmp_path / "s.fountain"
    script.write_text("x\n", encoding="utf-8")
    asked = []

    autosave.write(tmp_path, str(script), "xy\n")
    text = trelbyctrl.MyCtrl.askRecovery(
        AskCtrl(), str(script), ask=lambda m: asked.append(m) or True
    )
    assert text == "xy\n" and "s.fountain" in asked[0]
    assert "changed after" not in asked[0]
    # recovered: the copy stays until the next autosave or save
    assert autosave.recoveryPath(tmp_path, str(script)).exists()

    script.write_text("other\n", encoding="utf-8")
    trelbyctrl.MyCtrl.askRecovery(
        AskCtrl(), str(script), ask=lambda m: asked.append(m) or False
    )
    assert "changed after" in asked[1]
    assert not autosave.recoveryPath(tmp_path, str(script)).exists()

    # nothing pending: no question
    assert trelbyctrl.MyCtrl.askRecovery(AskCtrl(), str(script), ask=None) is None


def test_untitled_recovery_declined(tmp_path, monkeypatch):
    monkeypatch.setattr(misc, "confPath", str(tmp_path))
    autosave.write(tmp_path, None, "a\n", "k1")

    n = trelbyframe.MyFrame.offerUntitledRecovery(object(), ask=lambda m: False)

    assert n == 0
    assert autosave.untitledPending(tmp_path) == []


# a film's script: its settings are applied after the recovery, and must not
# make the recovered text look saved (found by the initiative's gate)
def test_film_settings_keep_recovered_text_changed(tmp_path):
    f = film.Film.create(tmp_path / "film", "INT. A #1#\n\nx\n")

    for recovered in (True, False):
        ctrl = FakeCtrl(u.loadString("INT. A #1#\n\nxy\n"), str(f.partPath("script")))
        ctrl.recovered = recovered
        ctrl.updateScreen = lambda: None

        class Frame:
            class panel:
                pass

        Frame.panel.ctrl = ctrl
        trelbyframe.MyFrame.loadFilmSettings(Frame(), f)

        assert ctrl.sp.isModified() == recovered
