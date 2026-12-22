# file-format/layout/5 and film-database writer-storage/5: the film's
# history in its database (trelby/film.py, trelby/history.py)

import json
import shutil

import tests.u as u
import trelby.bible as bible
import trelby.film as film
import trelby.review as review
import mocap_contracts as mc
from mocap_contracts import film_convert


def setup_module():
    u.init()


AGENT = "props-continuity-planner"


def newBible(root):
    return bible.Bible(film.Film.create(root, ""))


def reopen(b):
    return bible.Bible(film.Film.open(b.film.root))


def color(b, item):
    return [v.text for v in b.values(item, "look.color")]


def test_create_update_delete_are_each_told(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.rename(cup, "Blue Cup")
    b.delete(cup)
    told = [(c.table, c.key, mc.ChangeOp.Name(c.op)) for c in b.film.changes()]

    assert told == [("BibleEntry", "prop-w-1", "CHANGE_OP_CREATE"),
                    ("BibleEntry", "prop-w-1", "CHANGE_OP_UPDATE"),
                    ("BibleEntry", "prop-w-1", "CHANGE_OP_DELETE")]
    assert all(c.by == "writer" and c.program == "writer" for c in b.film.changes())


def test_an_unchanged_save_tells_nothing(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.save(cup)

    assert len(b.film.changes()) == 1


def test_bookkeeping_and_the_script_are_not_told(tmp_path):
    f = film.Film.create(tmp_path, "x\n")
    f.newId("prop")
    f.writeText("script.fountain", "y\n")
    f.saveIndex()

    assert f.changes() == [] and not list((tmp_path / "history").glob("*.jsonl"))


def test_revert_an_authors_changes(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup", by="creator")
    b.setValues(cup, "look.color", ["red"], "creator-approved", "decision", "creator")
    b.setValues(cup, "look.color", ["blue"], "proposal", "1", AGENT)
    b.create("prop", "New", by=AGENT)
    f = b.film

    f.revert(f.changes(by=AGENT), by="creator")
    c = reopen(b)

    assert color(c, c.get(cup.id)) == ["red"] and sorted(c.items) == [cup.id]
    assert [ch.by for ch in f.changes()][-2:] == ["creator", "creator"]
    assert len(f.changes(by=AGENT)) == 2


# the done-when of writer-storage/5: a value changed before the conversion
# (a line of the old history/*.jsonl) and one changed after it can each be
# reverted, and the review finds the value a proposal replaced in either
def test_changes_from_before_and_after_the_conversion_revert(tmp_path):
    b = newBible(tmp_path / "new")
    cup = b.create("prop", "Cup")
    b.setValues(cup, "look.color", ["red"], "creator-approved", "decision", "creator")
    b.film.close()

    # the same film as the older writer kept it: files, and one change logged
    old = tmp_path / "old"
    film.Film.open(tmp_path / "new").db.export(old / "export")
    shutil.copytree(old / "export", old, dirs_exist_ok=True, ignore=shutil.ignore_patterns("database"))
    shutil.rmtree(old / "export")
    index = mc.from_json(mc.Film, (tmp_path / "new" / "film.json").read_text())
    index.ClearField("storage")
    (old / "film.json").write_text(mc.to_json(index))
    (old / "script.fountain").write_text("")
    rel = cup.folder + "/item.json"
    item = mc.from_json(mc.BibleItem, (old / rel).read_text())
    blue = mc.BibleItem()
    blue.CopyFrom(item)
    blue.values[0].text = "blue"
    blue.values[0].state = bible.state("proposal")
    blue.values[0].by = AGENT
    line = mc.Change(time="2026-12-01T10:00:00.000000Z", by=AGENT, path=rel, record=cup.id,
                     op=mc.ChangeOp.Value("CHANGE_OP_UPDATE"), before=mc.to_json(item), after=mc.to_json(blue))
    (old / rel).write_text(mc.to_json(blue))
    (old / "history").mkdir(exist_ok=True)
    (old / "history" / "2026-12.jsonl").write_text(json.dumps(json.loads(mc.to_json(line))) + "\n")

    film_convert.convert(old)
    index.storage = film.DATABASE
    (old / "film.json").write_text(mc.to_json(index))
    c = bible.Bible(film.Film.open(old))
    (v,) = c.values(c.get(cup.id), "look.color")

    assert v.text == "blue"
    assert [e.text for e in review.previous(c, c.get(cup.id), v)] == ["red"]

    c.setValues(c.get(cup.id), "look.color", ["green"], "creator-approved", "decision", "creator")
    after, before = c.film.changes()[-1], [ch for ch in c.film.changes() if ch.table == "file"][-1]
    c.film.revert([after], by="creator")

    r = reopen(c)

    assert color(r, r.get(cup.id)) == ["blue"]

    c.film.revert([before], by="creator")
    d = reopen(c)

    assert color(d, d.get(cup.id)) == ["red"] and d.get(cup.id).folder == cup.folder
