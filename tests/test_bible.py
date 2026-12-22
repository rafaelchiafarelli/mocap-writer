# film-bible/contract/2: the bible in the film's database, its folders on
# disk (trelby/bible.py, film-database writer-storage/2)

import json
import os
import shutil
from pathlib import Path

import subprocess
import sys

import pytest

import tests.u as u
import trelby.bible as bible
import trelby.film as film
import trelby.merge as merge
import mocap_contracts as mc
from mocap_contracts import db as cdb
from mocap_contracts import film_tables as ft

CONTRACTS = Path(__file__).resolve().parents[1] / "third_party" / "mocap-contracts" / "fixtures" / "bible-v1"


def setup_module():
    u.init()


def newBible(root):
    return bible.Bible(film.Film.create(root, ""))


def reopen(b):
    return bible.Bible(film.Film.open(b.film.root))


# write records straight into the film's database, as another program
def put(root, *rows, program=None):
    with cdb.open(Path(root) / mc.film.WORKFLOW_FILE, program=program) as db:
        with db.group():
            for r in rows:
                bible.table(db, r).create(r) if r.DESCRIPTOR.name != "FilmWords" else db.words.create(r)


# one value per map, of each kind the catalog has
VALUES = {
    "set": [("space.int_ext", ["interior"]), ("size.width", [("4.5", "m")]),
            ("continuity.changes", ["broken window"], "2")],
    "character": [("identity.age", [("34", "year")]), ("inner_life.traits", ["calm", "proud"]),
                  ("per_scene.emotional_state", ["tense"], "1")],
    "prop": [("look.color", ["blue"]), ("touch.weight", [("0.3", "kg")]), ("state.state", ["full"], "1.A")],
    "wardrobe": [("piece.garment", ["coat"]), ("hair_makeup.hair", ["wet"], "1")],
}


@pytest.mark.parametrize("map_", bible.MAPS)
def test_write_read_round_trip_per_map(tmp_path, map_):
    b = newBible(tmp_path)
    it = b.create(map_, "Xícara Azul")

    for field, values, *scene in VALUES[map_]:
        b.setValues(it, field, values, "script-stated", "1", "writer", scene=scene[0] if scene else None)

    b.link(it, "1")
    c = reopen(b)
    got = c.get(it.id)

    assert got.msg == it.msg
    assert got.folder == "bible/%s/xicara-azul" % mc.bible.MAP_FOLDERS[map_]
    assert it.id == "%s-w-1" % map_


def test_child_items(tmp_path):
    b = newBible(tmp_path)
    room = b.create("set", "Dining Room")
    table = b.create("set", "Table", parent=room)
    c = reopen(b)

    assert [i.id for i in c.children("set")] == [room.id]
    assert [i.id for i in c.children("set", room.id)] == [table.id]
    assert c.get(table.id).folder == "bible/sets/dining-room/table"

    with pytest.raises(ValueError):
        b.create("prop", "Cup", parent=room)


def test_unknown_field_refused_not_stored(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")

    with pytest.raises(KeyError):
        b.setValues(cup, "look.smell", ["x"], "script-stated", "1", "writer")

    cup.msg.values.add(field="look.smell", text="x", state=bible.state("tbd"), source="1",
                       department="props", by="writer", revisit="later")

    with pytest.raises(mc.ContractError, match="not a prop field"):
        b.save(cup)

    assert list(reopen(b).get(cup.id).msg.values) == []


def test_a_wrong_value_is_refused_and_the_item_kept(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")

    with pytest.raises(mc.ContractError):
        b.setValues(cup, "ownership.owner", ["prop-w-9"], "script-stated", "1", "writer")

    assert list(cup.msg.values) == []


def test_a_folder_renamed_by_hand_is_a_problem_that_relinks(tmp_path):
    b = newBible(tmp_path)
    room = b.create("set", "Room")
    table = b.create("set", "Table", parent=room)
    os.rename(tmp_path / room.folder, tmp_path / "bible/sets/renamed-by-hand")
    c = reopen(b)
    (p,) = c.film.problems

    assert c.get(room.id).folder == "bible/sets/room"
    assert (p.where, p.ref.kind) == ("bible/sets/room", "folder")

    p.ref.apply("bible/sets/renamed-by-hand")
    d = reopen(b)

    assert d.film.problems == []
    assert d.get(table.id).folder == "bible/sets/renamed-by-hand/table"


def test_rename_moves_the_folder_and_keeps_the_id(tmp_path):
    b = newBible(tmp_path)
    room = b.create("set", "Room")
    b.create("set", "Table", parent=room)
    b.rename(room, "Dining Room")
    c = reopen(b)

    assert c.get(room.id).folder == "bible/sets/dining-room"
    assert c.children("set", room.id)[0].folder == "bible/sets/dining-room/table"


def test_slug_clashes(tmp_path):
    b = newBible(tmp_path)
    a = b.create("prop", "Cup")
    c = b.create("prop", "cup!")
    d = b.create("set", "Photos")
    e = b.create("set", "x", parent=d)
    f = b.create("set", "Photos", parent=d)

    assert [a.folder, c.folder] == ["bible/props/cup", "bible/props/cup-2"]
    assert f.folder == "bible/sets/photos/photos-2"


def test_move_and_delete(tmp_path):
    b = newBible(tmp_path)
    room = b.create("set", "Room")
    table = b.create("set", "Table")
    b.move(table, room)

    assert reopen(b).get(table.id).parent == room.id

    with pytest.raises(ValueError):
        b.move(room, table)

    b.delete(room)
    c = reopen(b)

    assert c.items == {} and not (tmp_path / "bible/sets/room").exists()


def test_files_are_copied_into_the_item(tmp_path):
    b = newBible(tmp_path / "f")
    room = b.create("set", "Room")
    (tmp_path / "plan.png").write_bytes(b"png")
    rel = b.addFile(room, tmp_path / "plan.png", "plans")
    rel2 = b.addFile(room, tmp_path / "plan.png", "plans")
    b.setValues(room, "size.floor_plan", [rel, rel2], "creator-approved", "decision", "creator")

    assert (rel, rel2) == ("plans/plan.png", "plans/plan-2.png")
    assert reopen(b).film.problems == []


def test_a_missing_file_is_a_problem_that_relinks(tmp_path):
    b = newBible(tmp_path)
    room = b.create("set", "Room")
    (tmp_path / "plan.png").write_bytes(b"png")
    b.setValues(room, "size.floor_plan", [b.addFile(room, tmp_path / "plan.png", "plans")],
                "creator-approved", "decision", "creator")
    os.rename(tmp_path / room.folder / "plans", tmp_path / room.folder / "old")
    c = reopen(b)
    (p,) = c.film.problems

    assert p.where == "bible/sets/room/plans/plan.png" and p.ref.kind == "image"

    p.ref.apply("bible/sets/room/old/plan.png")

    assert reopen(b).film.problems == []


def test_approving_a_proposal_changes_its_state_only(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.setValues(cup, "look.color", ["red"], "proposal", "1", "props-continuity-planner")
    (v,) = b.values(cup, "look.color")
    before = mc.BibleValue()
    before.CopyFrom(v)
    b.approve(cup, v)
    (w,) = reopen(b).get(cup.id).msg.values
    before.state = bible.state("creator-approved")

    assert w == before


def test_links_and_scenes(tmp_path):
    b = newBible(tmp_path)
    coat = b.create("wardrobe", "Coat")
    ana = b.create("character", "Ana")
    b.link(coat, "1", ana.id)
    b.link(coat, "1", ana.id)
    b.setValues(coat, "hair_makeup.hair", ["wet"], "script-stated", "2", "writer", scene="2")

    assert b.scenes(coat) == {"1", "2"} and len(coat.msg.links) == 1

    with pytest.raises(mc.ContractError):
        b.link(ana, "3", coat.id)

    b.unlink(coat, "1", ana.id)

    assert len(reopen(b).get(coat.id).msg.links) == 0


def test_invalid_and_misplaced_items_are_problems(tmp_path):
    b = newBible(tmp_path)
    (tmp_path / "bible/props/cup").mkdir(parents=True)
    cup = mc.BibleEntry(id="prop-w-1", name="Cup", folder="bible/props/cup")
    orphan = mc.BibleEntry(id="set-w-2", name="Orphan", parent="set-w-9", folder="bible/sets/orphan")
    a = mc.BibleEntry(id="set-w-3", name="A", parent="set-w-4", folder="bible/sets/a")
    b_ = mc.BibleEntry(id="set-w-4", name="B", parent="set-w-3", folder="bible/sets/b")
    loose = mc.BibleSceneLink(id="prop-w-7@1", item="prop-w-7", position=1, link=mc.BibleLink(scene="1"))
    put(tmp_path, cup, orphan, a, b_, loose)
    c = reopen(b)

    assert [(p.where, p.why) for p in c.film.problems] == [
        ("bible/sets/orphan", "its parent set-w-9 is not in the bible"),
        ("bible/sets/a", "its parent set-w-4 could not be read"),
        ("bible/sets/b", "its parent set-w-3 could not be read"),
        ("prop-w-7", "it has values or scenes but is not in the bible"),
    ]
    assert sorted(c.items) == ["prop-w-1"]


def test_a_missing_database_does_not_open(tmp_path):
    film.Film.create(tmp_path, "").close()
    (tmp_path / mc.film.WORKFLOW_FILE).unlink()

    with pytest.raises(film.FilmError, match="missing"):
        film.Film.open(tmp_path)


def test_the_contracts_fixture_reads(tmp_path):
    b = newBible(tmp_path)
    shutil.rmtree(tmp_path / "bible")
    shutil.copytree(CONTRACTS, tmp_path / "bible", ignore=shutil.ignore_patterns("invalid"))
    rows = [mc.FilmWords(id=ft.NOT_PROPS, words=mc.from_json(
        mc.NotProps, (CONTRACTS / "not-props.json").read_text()).words)]

    for path in sorted((tmp_path / "bible").rglob("item.json")):
        item = mc.from_json(mc.BibleItem, path.read_text())
        rows += ft.split_item(item, path.parent.relative_to(tmp_path).as_posix())

    put(tmp_path, *rows)
    c = reopen(b)

    assert sorted(c.items) == ["character-w-1", "prop-pcp-1", "set-w-1", "set-w-3", "wardrobe-w-1"]
    assert c.notProps == ["OK", "TV"]
    assert [p.where for p in c.film.problems] == ["bible/sets/dining-room/plans/floor.png"]


def test_writes_are_told_in_the_database_history(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.setValues(cup, "look.color", ["red"], "creator-approved", "decision", "creator")
    told = [(h.table, h.key, h.by) for h in b.film.db.history.list()]

    assert told == [("BibleEntry", "prop-w-1", "writer"),
                    ("BibleLookValue", "prop-w-1:look.color", "creator")]
    assert b.film.changes() == b.film.db.history.list()


# a second process saves a look value as the storyboarder
# (writer-storage/6)
def storyboarderSets(root, rid, field, text):
    code = (
        "import sys; import mocap_contracts as mc; from mocap_contracts import db\n"
        "d = db.open(sys.argv[1], program='storyboarder')\n"
        "row = next(r for r in d.bible_looks.list() if r.item == sys.argv[2] and r.value.field == sys.argv[3])\n"
        "new = mc.BibleLookValue(); new.CopyFrom(row); new.value.text = sys.argv[4]\n"
        "with d.group(by='creator'): d.bible_looks.update(new, seen=row)\n"
    )
    subprocess.run([sys.executable, "-c", code, str(root / mc.film.WORKFLOW_FILE), rid, field, text],
                   check=True, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})


def colored(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.setValues(cup, "look.color", ["red"], "creator-approved", "decision", "creator")
    b.setValues(cup, "look.material", ["clay"], "creator-approved", "decision", "creator")
    storyboarderSets(tmp_path, cup.id, "look.color", "green")

    return b, cup


def test_a_value_the_storyboarder_changed_stays_when_the_writer_saves_another(tmp_path):
    b, cup = colored(tmp_path)
    b.setValues(cup, "look.material", ["glass"], "creator-approved", "decision", "creator")
    c = reopen(b)

    assert [v.text for v in c.get(cup.id).msg.values] == ["green", "glass"]
    assert b.refresh() == {cup.id} and [v.text for v in cup.msg.values] == ["green", "glass"]


def test_the_same_value_changed_in_both_asks_the_creator(tmp_path):
    b, cup = colored(tmp_path)

    with pytest.raises(merge.Conflict) as e:
        b.setValues(cup, "look.color", ["blue"], "creator-approved", "decision", "creator")

    (mine, theirs), = e.value.conflicts
    assert (mine.value.text, theirs.value.text) == ("blue", "green")
    assert [v.text for v in reopen(b).get(cup.id).msg.values] == ["green", "clay"]

    asked = []
    b.ask = lambda what, conflicts: asked.append(what) or "mine"
    b.setValues(cup, "look.color", ["blue"], "creator-approved", "decision", "creator")

    assert asked == ["Cup"] and [v.text for v in reopen(b).get(cup.id).msg.values] == ["clay", "blue"]
    assert [v.text for v in cup.msg.values] == ["clay", "blue"]


def test_theirs_keeps_the_storyboarders_value(tmp_path):
    b, cup = colored(tmp_path)
    b.ask = lambda what, conflicts: "theirs"
    b.setValues(cup, "look.color", ["blue"], "creator-approved", "decision", "creator")

    assert [v.text for v in reopen(b).get(cup.id).msg.values] == ["green", "clay"]


def test_refresh_reads_what_the_storyboarder_changed_into_the_same_item(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Cup")
    b.create("prop", "Plate")
    b.setValues(cup, "look.color", ["red"], "creator-approved", "decision", "creator")

    assert b.refresh() == set()

    storyboarderSets(tmp_path, cup.id, "look.color", "green")

    assert b.film.db.changed()
    assert b.refresh() == {cup.id}
    assert b.get(cup.id) is cup and [v.text for v in cup.msg.values] == ["green"]


# the done-when of writer-storage/2: a film edited in the writer exports
# back to the files the old writer wrote (one item.json per item, in its
# folder, and not-props.json)
def test_an_edited_film_exports_to_the_old_writers_files(tmp_path):
    b = newBible(tmp_path / "film")
    room = b.create("set", "Room")
    table = b.create("set", "Table", parent=room)
    coat = b.create("wardrobe", "Coat")
    ana = b.create("character", "Ana")
    cup = b.create("prop", "Cup")
    (tmp_path / "plan.png").write_bytes(b"png")
    b.setValues(room, "size.floor_plan", [b.addFile(room, tmp_path / "plan.png", "plans")],
                "creator-approved", "decision", "creator")
    b.setValues(ana, "inner_life.traits", ["calm", "proud"], "script-stated", "1", "writer")
    b.setValues(coat, "hair_makeup.hair", ["wet"], "script-stated", "2", "writer", scene="2")
    b.link(coat, "1", ana.id)
    b.rename(room, "Dining Room")
    b.move(table, None)
    b.delete(cup)
    b.notProps.append("TV")
    b.saveNotProps()
    c = reopen(b)
    problems = c.film.db.export(tmp_path / "out")
    want = {it.rel: mc.to_json(it.msg) for it in c.items.values()}
    want["bible/" + mc.bible.NOT_PROPS_FILE] = mc.to_json(mc.NotProps(words=["TV"]))
    got = {p.relative_to(tmp_path / "out").as_posix(): p.read_text()
           for p in (tmp_path / "out" / "bible").rglob("*.json")}

    assert problems == [] and got == want
    assert sorted(want) == ["bible/characters/ana/item.json", "bible/not-props.json",
                            "bible/sets/dining-room/item.json", "bible/sets/table/item.json",
                            "bible/wardrobe/coat/item.json"]


def test_not_props(tmp_path):
    b = newBible(tmp_path)
    b.notProps.append("TV")
    b.saveNotProps()

    assert reopen(b).notProps == ["TV"]
