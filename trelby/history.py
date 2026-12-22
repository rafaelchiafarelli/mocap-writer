# the film's history read back into records (film-database
# writer-storage/5), no wx: a change in the database's history is either a
# record's (table: its message, before and after as its JSON) or, from
# before the database, a file's (table "file", key its path, before and
# after the file's text). rows(film, c) gives the records that change
# touches as they are now and as they were before it, so Film.revert can
# put them back.

from pathlib import PurePosixPath

import mocap_contracts as mc
from mocap_contracts import bible as cb
from mocap_contracts import film_tables as ft

import trelby.annotations as annotations
import trelby.film as film_


# a change of a record of table, or of a file from before the database
def isFile(c):
    return c.table == ft.FILE


# (the records now, the records before c) of what c changed. a file that
# was no record (the id counters, the scene index) gives ([], []): nothing
# to put back.
def rows(film, c):
    if not isFile(c):
        if c.table not in film_.TABLES:
            # another program's table: not the writer's to put back
            return [], []

        table = film.table(getattr(mc, c.table)())
        now = table.read(c.key)
        before = mc.from_json(getattr(mc, c.table), c.before) if c.HasField("before") else None

        return [now] if now is not None else [], [before] if before is not None else []

    kind = fileKind(film, c.key)

    if kind is None:
        return [], []

    text = c.before if c.HasField("before") else None
    record = c.before if text is not None else c.after
    rid = _recordOf(kind, record)
    now = currentRows(film, kind, rid)
    wanted = [] if text is None else fileRows(film, kind, c.key, text, now)

    return now, wanted


# what a file of the film was, by its path: "item", "annotation",
# "not-props", a document's name, or None
def fileKind(film, rel):
    path = PurePosixPath(rel)

    if path.name == cb.ITEM_FILE:
        return "item"

    if path.name == cb.NOT_PROPS_FILE:
        return "not-props"

    if path.name.startswith("annotation-") and path.suffix == ".json":
        return "annotation"

    for name in ft.DOCUMENTS:
        part = film.part("settings" if name == "script-settings" else name)

        if part is not None and part.path == rel:
            return name

    return None


def _recordOf(kind, text):
    if kind == "item":
        return mc.from_json(mc.BibleItem, text).id

    if kind == "annotation":
        return mc.from_json(mc.Annotation, text).id

    return kind


# the records of the record rid of kind in the database now
def currentRows(film, kind, rid):
    db = film.database()

    if kind == "item":
        entry = db.bible_entries.read(rid)
        out = [entry] if entry is not None else []

        for t in (db.bible_story, db.bible_looks, db.bible_links):
            out += [r for r in t.list() if r.item == rid]

        return out

    if kind == "annotation":
        out = [r for r in (db.notes.read(rid), db.shot_marks.read(rid), db.shot_pictures.read(rid)) if r is not None]

        return out

    if kind == "not-props":
        row = db.words.read(ft.NOT_PROPS)
    else:
        row = db.documents.read(kind)

    return [row] if row is not None else []


# the records of a file's text: a bible item keeps its folder of now (it may
# have moved since), else the folder the file was in; a shot's picture keeps
# what the storyboard set on it now
def fileRows(film, kind, rel, text, now):
    if kind == "item":
        item = mc.from_json(mc.BibleItem, text)
        entry = next((r for r in now if r.DESCRIPTOR.name == "BibleEntry"), None)
        folder = entry.folder if entry is not None and entry.HasField("folder") else str(PurePosixPath(rel).parent)

        return ft.split_item(item, folder)

    if kind == "annotation":
        out = ft.split_annotation(mc.from_json(mc.Annotation, text))

        if len(out) == 2:
            picture = next((r for r in now if r.DESCRIPTOR.name == "ShotPicture"), None)
            out[1] = annotations.mergePicture(picture, out[1], picture)

        return out

    if kind == "not-props":
        return [mc.FilmWords(id=ft.NOT_PROPS, words=mc.from_json(mc.NotProps, text).words)]

    return [mc.FilmDocument(id=kind, json=text)]
