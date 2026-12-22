# the film bible (film-bible/contract/2): the maps (sets, characters, props,
# wardrobe), each item a BibleItem (mocap-contracts) kept in the film's
# database (film-database writer-storage/2) and a folder for its files in the
# film's bible part. no wx.
#
#   database: BibleEntry (with the item's folder), BibleStoryValue,
#             BibleLookValue, BibleSceneLink; FilmWords "not-props"
#   bible/<map folder>/<slug>/photos/...        the item's files
#   bible/<map folder>/<slug>/<child slug>/...  a child item, same map
#
# an item is known by its id, never by its folder: renaming an item renames
# its folder and keeps its id. every value carries its state, source,
# department and who set it; the contract refuses a field the catalog does
# not list. each write is one group of the database, which tells it in its
# history as made by `by`; it passes the records as last read (seen), so a
# record another program changed since is not overwritten (StaleRecord).

import os
import shutil
from pathlib import Path

import mocap_contracts as mc
from mocap_contracts import bible as cb
from mocap_contracts import film as cf
from mocap_contracts import errors
from mocap_contracts import film_tables as ft

import trelby.film as film
import trelby.merge as merge
import trelby.relink as relink

MAPS = cb.MAPS

# the folders an item keeps its files in; a child item never takes one of
# these names
FILE_FOLDERS = ("photos", "references", "plans", "blend", "patterns", "drawings")


def state(name):
    return mc.ValueState.Value("VALUE_STATE_" + name.upper().replace("-", "_"))


def stateName(value):
    return mc.ValueState.Name(value).removeprefix("VALUE_STATE_").lower().replace("_", "-")


class Item:
    def __init__(self, msg, folder):
        # the BibleItem message
        self.msg = msg

        # the item's folder, relative to the film root, no trailing "/"
        self.folder = folder

    @property
    def id(self):
        return self.msg.id

    @property
    def name(self):
        return self.msg.name

    @property
    def map(self):
        return cb.map_of(self.msg.id)

    @property
    def parent(self):
        return self.msg.parent if self.msg.HasField("parent") else None

    @property
    def rel(self):
        return self.folder + "/" + cb.ITEM_FILE

    def __repr__(self):
        return "Item(%r, %r)" % (self.id, self.folder)


# the database table of a bible record
def table(db, row):
    return getattr(db, film.TABLES[row.DESCRIPTOR.name])


class Bible:
    def __init__(self, film):
        self.film = film

        # id -> Item
        self.items = {}

        # words marked "not a prop" for the whole film
        self.notProps = []

        # ask(what, conflicts) -> "mine", "theirs" or None (keep nothing,
        # raise merge.Conflict): set by the window to ask the creator when
        # another program changed the same values (writer-storage/6)
        self.ask = None

        self.load()

    # the bible part's folder relative to the film root, no trailing "/"
    def base(self):
        p = self.film.part("bible")

        return p.path.rstrip("/") if p else None

    def mapFolder(self, map_):
        return self.base() + "/" + cb.MAP_FOLDERS[map_]

    # read every item; an invalid or misplaced one is a film problem, never
    # a crash
    def load(self):
        self.items = {}
        self.notProps = []

        # id -> the item's records as last read or written (seen)
        self.seen = {}
        self.seenWords = None

        if self.base() is None:
            return

        db = self.film.db

        if db is None:
            self.film.problem(
                _("Bible"),
                cf.FILM_FILE,
                _("this film keeps its records in files: convert it "
                  "(python -m mocap_contracts.film_convert <film> --do)"),
            )

            return

        recs = db.records()
        rows = {}

        for name in ("BibleStoryValue", "BibleLookValue", "BibleSceneLink"):
            for r in recs[name]:
                rows.setdefault(r.item, []).append(r)

        entries = {e.id: e for e in recs["BibleEntry"]}
        kids = {}

        for e in entries.values():
            kids.setdefault(e.parent if e.HasField("parent") else None, []).append(e)

        # parents before their children, from the top of each map
        todo = sorted(kids.get(None, []), key=lambda e: e.id)

        while todo:
            e = todo.pop(0)

            if self.loadEntry(e, rows.get(e.id, [])):
                todo.extend(sorted(kids.get(e.id, []), key=lambda e: e.id))

        for e in sorted(entries.values(), key=lambda e: e.id):
            if e.id in self.items or not e.HasField("parent"):
                continue

            parent = entries.get(e.parent)

            if parent is None:
                why = _("its parent %s is not in the bible") % e.parent
            elif cb.map_of(parent.id) != cb.map_of(e.id):
                why = _("its parent %s is of another map") % e.parent
            else:
                why = _("its parent %s could not be read") % e.parent

            self.film.problem(_("Bible item"), e.folder or e.id, why)

        for rid in sorted(rows.keys() - entries.keys()):
            self.film.problem(
                _("Bible item"), rid, _("it has values or scenes but is not in the bible")
            )

        for w in recs["FilmWords"]:
            if w.id == ft.NOT_PROPS:
                self.notProps = list(w.words)
                self.seenWords = w

        for item in self.items.values():
            self.checkFolder(item)
            self.checkFiles(item)

    # the item of entry e with its rows, if its records make a valid
    # BibleItem; True if it was read
    def loadEntry(self, e, rows):
        where = e.folder or e.id

        try:
            links = [r for r in rows if r.DESCRIPTOR.name == "BibleSceneLink"]
            values = [r for r in rows if r.DESCRIPTOR.name != "BibleSceneLink"]
            msg = ft.join_item(e, values, links)
            mc.to_json(msg)
        except (mc.ContractError, KeyError, ValueError) as ex:
            self.film.problem(_("Bible item"), where, str(ex))

            return False

        parent = self.items.get(msg.parent) if msg.HasField("parent") else None

        if parent is not None and parent.map != cb.map_of(msg.id):
            self.film.problem(
                _("Bible item"), where, _("its parent %s is of another map") % msg.parent
            )

            return False

        if e.HasField("folder"):
            folder = e.folder
        else:
            # an entry made without one: a free folder where it belongs,
            # kept on its next save
            base = parent.folder if parent else self.mapFolder(cb.map_of(msg.id))
            folder = base + "/" + self.freeSlug(base, msg.name)

        self.items[msg.id] = Item(msg, folder)
        self.seen[msg.id] = [e, *rows]

        return True

    # an item's folder that is not there is a problem the creator can point
    # at the folder it went to
    def checkFolder(self, item):
        parent = self.items.get(item.parent)

        if (self.film.root / item.folder).is_dir() or (
            parent is not None
            and item.folder.startswith(parent.folder + "/")
            and not (self.film.root / parent.folder).is_dir()
        ):
            return

        def apply(newRel):
            if newRel.rstrip("/") == item.folder:
                return

            self.setFolder(item, newRel.rstrip("/"))

        self.film.problem(
            _("Folder of %s") % item.name,
            item.folder,
            _("the folder is missing"),
            relink.Ref(_("Folder of %s") % item.name, item.folder, "folder", apply),
        )

    # a file value that points at nothing is a problem the creator can
    # search for (file-format/layout/3)
    def checkFiles(self, item):
        for i, v in enumerate(item.msg.values):
            if self.field(item.map, v.field).type != "file":
                continue

            rel = item.folder + "/" + v.text

            if not (self.film.root / rel).is_file():
                self.film.problem(
                    _("File of %s") % item.name,
                    rel,
                    _("the file is missing"),
                    self.fileRef(item, i, rel),
                )

    def fileRef(self, item, i, rel):
        kind = "image" if isImage(item.msg.values[i].text) else "file"

        def apply(newRel):
            if not newRel.startswith(item.folder + "/"):
                raise ValueError(
                    _("The file must be inside the item's folder %s.") % item.folder
                )

            item.msg.values[i].text = newRel[len(item.folder) + 1 :]
            self.save(item)

        return relink.Ref(_("File of %s") % item.name, rel, kind, apply)

    def field(self, map_, name):
        return cb.fields(map_)[name]

    # the items of map_ with the given parent (None: the top level), by name
    def children(self, map_, parentId=None):
        out = [
            it
            for it in self.items.values()
            if it.map == map_ and it.parent == parentId
        ]

        return sorted(out, key=lambda it: (it.name.lower(), it.id))

    def get(self, rid):
        return self.items.get(rid)

    # a free folder name for name inside folder (rel): not taken by another
    # item (on disk or in its records), and inside an item not one of its
    # file folders
    def freeSlug(self, folder, name, keep=None):
        base = cb.slug(name)
        slug = base
        n = 2
        inItem = folder not in [self.mapFolder(m) for m in MAPS]
        held = {it.folder for it in self.items.values()}

        while True:
            rel = folder + "/" + slug
            taken = (inItem and slug in FILE_FOLDERS) or (
                ((self.film.root / rel).exists() or rel in held) and rel != keep
            )

            if not taken:
                return slug

            slug = "%s-%d" % (base, n)
            n += 1

    # a new item of map_ named name, under parent (an Item of the same map)
    # or at the top level; its id comes from the film's counters, given back
    # if the item is not saved
    def create(self, map_, name, parent=None, by=None):
        if parent is not None and parent.map != map_:
            raise ValueError(_("A child item must be of its parent's map."))

        space = self.film.spaceOf(self.film.owner)

        if space is None:
            raise film.OwnerError(_("%s has no id space in this film.") % self.film.owner)

        folder = parent.folder if parent else self.mapFolder(map_)
        slug = self.freeSlug(folder, name)

        with self.database().group(by=self.who(by)):
            msg = mc.BibleItem(id=self.film.db.new_id(map_, space), name=name)

            if parent is not None:
                msg.parent = parent.id

            item = Item(msg, folder + "/" + slug)
            self.save(item, by)

        (self.film.root / item.folder).mkdir(parents=True, exist_ok=True)
        self.items[item.id] = item

        return item

    # write the item's records; the contract refuses an invalid item before
    # anything is written
    def save(self, item, by=None):
        mc.to_json(item.msg)
        self.write({item.id: ft.split_item(item.msg, item.folder)}, by)

    # turn the records of each id in wanted into its records there ([]:
    # none), in one group; seen follows once it is saved
    def write(self, wanted, by):
        old = [r for rid in wanted for r in self.seen.get(rid, [])]

        try:
            self.film.replaceRows(old, [r for rows in wanted.values() for r in rows], self.who(by))
        except errors.StaleRecord:
            # another program saved some of these records since they were
            # read (writer-storage/6): what this one changed goes onto them
            wanted = self.mergeOnto(wanted, by)

        for rid, rows in wanted.items():
            if rows:
                self.seen[rid] = rows
            else:
                self.seen.pop(rid, None)

    # save wanted onto the records as they are now (merge.mergeRows), asking
    # (self.ask) when both changed the same records; returns the records
    # saved, by id, and puts them into the items
    def mergeOnto(self, wanted, by):
        for _try in range(5):
            now = {rid: self.currentRows(rid) for rid in wanted}
            saved, oldAll, newAll = {}, [], []

            for rid, rows in wanted.items():
                out, conflicts = merge.mergeRows(self.seen.get(rid, []), rows, now[rid])

                if conflicts:
                    it = self.items.get(rid)
                    choice = self.ask(it.name if it else rid, conflicts) if self.ask else None

                    if choice is None:
                        raise merge.Conflict(it.name if it else rid, conflicts)

                    out = merge.resolve(out, conflicts, choice)

                saved[rid] = out
                oldAll += now[rid]
                newAll += out

            try:
                self.film.replaceRows(oldAll, newAll, self.who(by))
            except errors.StaleRecord:
                continue

            for rid, rows in saved.items():
                self.putRows(rid, rows)

            return saved

        raise errors.StaleRecord(_("The records kept changing in another program; try again."), None)

    # the records of item rid in the database now
    def currentRows(self, rid):
        db = self.database()
        entry = db.bible_entries.read(rid)
        out = [entry] if entry is not None else []

        for t in (db.bible_story, db.bible_looks, db.bible_links):
            out += [r for r in t.list() if r.item == rid]

        return out

    # an item becomes what its records rows say (none: it is gone)
    def putRows(self, rid, rows):
        entry = next((r for r in rows if r.DESCRIPTOR.name == "BibleEntry"), None)
        it = self.items.get(rid)

        if entry is None or it is None:
            return

        others = [r for r in rows if r.DESCRIPTOR.name != "BibleEntry"]
        links = [r for r in others if r.DESCRIPTOR.name == "BibleSceneLink"]
        values = [r for r in others if r.DESCRIPTOR.name != "BibleSceneLink"]
        it.msg.CopyFrom(ft.join_item(entry, values, links))

        if entry.HasField("folder"):
            it.folder = entry.folder

    # read again what another program changed (writer-storage/6): items
    # keep their Item, so the panel and the form hold the same objects.
    # returns the ids that changed, came or went, and "not-props" if the
    # words changed; the film's problems are not listed again.
    def refresh(self):
        oldSeen, oldItems, oldWords = self.seen, self.items, self.seenWords
        problems = list(self.film.problems)
        self.load()
        self.film.problems[:] = problems
        changed = {
            rid for rid in oldSeen.keys() | self.seen.keys()
            if sorted(oldSeen.get(rid, []), key=merge.key) != sorted(self.seen.get(rid, []), key=merge.key)
        }

        for rid, it in list(self.items.items()):
            if rid in oldItems:
                old = oldItems[rid]
                old.msg = it.msg
                old.folder = it.folder
                self.items[rid] = old

        if oldWords != self.seenWords:
            changed.add(ft.NOT_PROPS)

        return changed

    def database(self):
        return self.film.database()

    def who(self, by):
        return by or self.film.owner

    # rename an item and its folder; its id does not change
    def rename(self, item, name, by=None):
        old = item.folder
        parentFolder = old.rsplit("/", 1)[0]
        new = parentFolder + "/" + self.freeSlug(parentFolder, name, keep=old)
        before = item.msg.name
        item.msg.name = name

        try:
            if new != old:
                self.moveFolder(item, new, by)
            else:
                self.save(item, by)
        except BaseException:
            item.msg.name = before

            raise

    # move an item (and its children) under newParent (None: the top level)
    def move(self, item, newParent, by=None):
        before = item.msg.SerializeToString()

        if newParent is not None:
            if newParent.map != item.map:
                raise ValueError(_("A child item must be of its parent's map."))

            if newParent is item or newParent.folder.startswith(item.folder + "/"):
                raise ValueError(_("An item can't be moved into itself."))

            item.msg.parent = newParent.id
            folder = newParent.folder
        else:
            item.msg.ClearField("parent")
            folder = self.mapFolder(item.map)

        try:
            self.moveFolder(item, folder + "/" + self.freeSlug(folder, item.name), by)
        except BaseException:
            item.msg.ParseFromString(before)

            raise

    # move item's folder to new (rel): the folder on disk, then the records
    # of the item and of every item inside it, in one group. if the records
    # can't be saved, the folder goes back.
    def moveFolder(self, item, new, by):
        old = item.folder
        cf.check_path(new + "/" + cb.ITEM_FILE)
        mc.to_json(item.msg)
        moved = [
            it for it in self.items.values()
            if it.folder == old or it.folder.startswith(old + "/")
        ]
        there = (self.film.root / old).is_dir()

        if there:
            (self.film.root / new).parent.mkdir(parents=True, exist_ok=True)
            os.rename(self.film.root / old, self.film.root / new)

        try:
            for it in moved:
                it.folder = new + it.folder[len(old) :]

            self.write({it.id: ft.split_item(it.msg, it.folder) for it in moved}, by)
        except BaseException:
            for it in moved:
                it.folder = old + it.folder[len(new) :]

            if there:
                os.rename(self.film.root / new, self.film.root / old)

            raise

        if not there:
            (self.film.root / new).mkdir(parents=True, exist_ok=True)

    # the item's folder is now rel (relinked): its records and those of the
    # items inside it say so; nothing moves on disk
    def setFolder(self, item, rel):
        old = item.folder
        moved = [
            it for it in self.items.values()
            if it.folder == old or it.folder.startswith(old + "/")
        ]

        for it in moved:
            it.folder = rel + it.folder[len(old) :]

        try:
            self.write({it.id: ft.split_item(it.msg, it.folder) for it in moved}, None)
        except BaseException:
            for it in moved:
                it.folder = old + it.folder[len(rel) :]

            raise

    # delete an item with its files and its children
    def delete(self, item, by=None):
        gone = [item]

        for it in gone:
            gone.extend(self.children(it.map, it.id))

        self.write({it.id: [] for it in gone}, by)
        shutil.rmtree(self.film.root / item.folder, ignore_errors=True)

        for it in gone:
            del self.items[it.id]

    # copy the file at src into the item's sub folder; returns its path
    # relative to the item's folder, for a file value
    def addFile(self, item, src, sub="photos"):
        src = Path(src)
        folder = item.folder + "/" + sub
        name = src.name
        stem, ext = os.path.splitext(name)
        n = 2

        while (self.film.root / folder / name).exists():
            name = "%s-%d%s" % (stem, n, ext)
            n += 1

        rel = folder + "/" + name
        self.film.checkWrite(rel)
        cf.check_path(rel)
        (self.film.root / folder).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, self.film.root / rel)

        return sub + "/" + name

    # the values of field (in scene, for a per-scene field)
    def values(self, item, field, scene=None):
        return [
            v
            for v in item.msg.values
            if v.field == field and (v.scene if v.HasField("scene") else None) == scene
        ]

    # set field's value(s) in scene: values is a list of text (or of
    # (number, unit) for a number field); an empty list clears the field.
    # state, source and by are the same for each; the department is the
    # catalog's for the field unless given.
    def setValues(
        self, item, field, values, state_, source, by, scene=None, department=None,
        revisit=None, note=None, save=True,
    ):
        f = self.field(item.map, field)
        keep = [
            v
            for v in item.msg.values
            if not (v.field == field and (v.scene if v.HasField("scene") else None) == scene)
        ]
        new = []

        for value in values:
            v = mc.BibleValue(
                field=field,
                state=state(state_),
                source=source,
                department=department or f.department,
                by=by,
            )

            if scene is not None:
                v.scene = scene

            if f.type == "number":
                v.number, v.unit = value
            else:
                v.text = value

            if revisit:
                v.revisit = revisit

            if note:
                v.note = note

            new.append(v)

        old = list(item.msg.values)
        del item.msg.values[:]
        item.msg.values.extend(keep + new)

        try:
            mc.to_json(item.msg)
        except mc.ContractError:
            del item.msg.values[:]
            item.msg.values.extend(old)

            raise

        if save:
            self.save(item, by)

    # approve a proposal: its state only changes, to creator-approved
    def approve(self, item, value, by="creator"):
        value.state = state("creator-approved")
        self.save(item, by)

    # link the item to a scene (for wardrobe, with the character who wears
    # it there); no-op if it is linked already
    def link(self, item, scene, character=None, by=None):
        for l in item.msg.links:
            if l.scene == scene and (l.item if l.HasField("item") else None) == character:
                return

        link = item.msg.links.add(scene=scene)

        if character is not None:
            link.item = character

        try:
            self.save(item, by)
        except mc.ContractError:
            del item.msg.links[-1]

            raise

    def unlink(self, item, scene, character=None, by=None):
        for i, l in enumerate(item.msg.links):
            if l.scene == scene and (l.item if l.HasField("item") else None) == character:
                del item.msg.links[i]
                self.save(item, by)

                return

    # the scene numbers the item is in: its links and its per-scene values
    def scenes(self, item):
        nums = {l.scene for l in item.msg.links}
        nums |= {v.scene for v in item.msg.values if v.HasField("scene")}

        return nums

    # rename scenes in every record that names them (fountain-native/
    # scenes/5): moves is {old number: new number}, applied all at once so
    # 1 -> 2 and 2 -> 3 never meet, and saved in one group. returns the
    # items changed.
    def renameScenes(self, moves, by="writer"):
        changed = []

        for it in self.items.values():
            touched = False

            for l in it.msg.links:
                if l.scene in moves:
                    l.scene = moves[l.scene]
                    touched = True

            for v in it.msg.values:
                if v.HasField("scene") and v.scene in moves:
                    v.scene = moves[v.scene]
                    touched = True

            if touched:
                changed.append(it)

        for it in changed:
            mc.to_json(it.msg)

        if changed:
            self.write({it.id: ft.split_item(it.msg, it.folder) for it in changed}, by)

        return changed

    def saveNotProps(self, by=None):
        new = mc.FilmWords(id=ft.NOT_PROPS, words=self.notProps)
        mc.to_json(mc.NotProps(words=self.notProps))
        db = self.database()
        old = [self.seenWords] if self.seenWords is not None else []

        with db.group(by=self.who(by)):
            db.words.replace(old, [new])

        self.seenWords = new


def isImage(text):
    return Path(text).suffix.lower() in relink.KINDS["image"]
