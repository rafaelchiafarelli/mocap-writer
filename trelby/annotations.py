# annotations on the script (fountain-native/notes/1): notes and scene
# annotations kept as records in the film's `annotations` part, never in
# the Fountain text. the records are in the film's database (film-database
# writer-storage/3): a note is a ScriptNote, a shot a ShotMark (anchor,
# number, text) and the catalog columns of its ShotPicture; what only the
# storyboard sets on the picture (order, side, subject, light, the people's
# pose, emotion and variation) is kept as the database has it when the
# writer saves. each record is anchored by its scene number, the
# element's index in the scene (the heading is 0; none: the whole scene)
# and the quoted text with its occurrence (none: the whole element). no wx.
#
# anchors follow the text: every time the script is resolved, each anchor
# is found again, its quote first in its element, then anywhere in its
# scene, then as the closest text in its element (the quote edited); a
# quote that is gone moves the annotation to its whole element, an element
# that is gone moves it to its scene, and a scene that is gone leaves it on
# its number, which the save turns into the scene's OMITTED heading. on
# open (the script may have been edited in another tool), a quote not found
# is not moved: the annotation stays in its scene and is listed as
# unattached, to re-attach by hand. an annotation is never deleted but by
# the creator. the anchors changed are written when the script is saved.

import difflib

import mocap_contracts as mc
from mocap_contracts import annotation as ca
from mocap_contracts import film_tables as ft

import trelby.config as config
import trelby.merge as merge
import trelby.scenenumbers as scenenumbers
import trelby.screenplay as screenplay

KINDS = ca.KINDS

KIND_LABELS = {
    "note": "Note",
    "character_direction": "Character direction",
    "prop_direction": "Prop direction",
    "special_effect": "Special effect",
    "set_direction": "Set direction",
    "sound_direction": "Sound direction",
    "general_direction": "General direction",
    "transition": "Transition",
    "shot": "Shot",
}

# how close an edited quote must still be to be followed (difflib ratio)
FOLLOW_RATIO = 0.6

# what only the storyboard sets on a ShotPicture, and on each of its people
BOARD_FIELDS = ("order", "side", "subject", "light_state", "text_hash")
PERSON_FIELDS = ("pose", "emotion", "variation")


# the picture wanted by the writer (its catalog columns), merged onto the
# picture as it is now: what the writer changed since it read the picture
# (seen) wins, everything else stays as now, and what only the storyboard
# sets is never the writer's
def mergePicture(seen, wanted, now):
    out = mc.ShotPicture()
    out.CopyFrom(now if now is not None else wanted)

    if now is None:
        return out

    base = seen if seen is not None else mc.ShotPicture(shot=wanted.shot)
    board = set(BOARD_FIELDS)

    for f in mc.ShotPicture.DESCRIPTOR.fields:
        name = f.name

        if name in board or name.startswith("HARPIA_") or name == "shot":
            continue

        if f.label == f.LABEL_REPEATED:
            if list(getattr(wanted, name)) != list(getattr(base, name)):
                out.ClearField(name)
                getattr(out, name).extend(getattr(wanted, name))
        elif wanted.HasField(name) != base.HasField(name) or (
            wanted.HasField(name) and getattr(wanted, name) != getattr(base, name)
        ):
            if wanted.HasField(name):
                setattr(out, name, getattr(wanted, name))
            else:
                out.ClearField(name)

    had = {x.character: x for x in now.people}

    for x in out.people:
        for k in PERSON_FIELDS:
            x.ClearField(k)

            if x.character in had and had[x.character].HasField(k):
                setattr(x, k, getattr(had[x.character], k))

    return out


class Element:
    def __init__(self, first, last, text, offsets):
        # first and last line of the element
        self.first = first
        self.last = last

        # the element's text, lines joined as Fountain joins them
        self.text = text

        # [(line, offset of the line's first character in text)]
        self.offsets = offsets

    # [(line, startCol, endCol)] covering text[start:end]; endCol exclusive
    def spans(self, start, end):
        out = []

        for k, (line, off) in enumerate(self.offsets):
            nextOff = self.offsets[k + 1][1] if k + 1 < len(self.offsets) else len(self.text) + 1
            lo = max(start, off)
            hi = min(end, nextOff)

            if lo < hi:
                out.append((line, lo - off, hi - off))

        return out


# the elements of each numbered scene of sp: {number: [Element]}, the
# heading being element 0
def sceneElements(sp):
    ls = sp.lines
    heads = scenenumbers.scenesOf(sp)
    out = {}

    for k, (head, num) in enumerate(heads):
        if not num:
            continue

        end = heads[k + 1][0] if k + 1 < len(heads) else len(ls)
        elems = []
        i = head

        while i < end:
            last = sp.getElemLastIndexFromLine(i)
            text = ""
            offsets = []

            for j in range(i, last + 1):
                offsets.append((j, len(text)))
                text += ls[j].text

                if j != last:
                    text += config.lb2str(ls[j].lb)

            elems.append(Element(i, last, text, offsets))
            i = last + 1

        out[num] = elems

    return out


# where an annotation is in the script now
class Place:
    def __init__(self, spans, line, attached=True, why=""):
        # [(line, startCol, endCol)] of its quote, or of its whole element,
        # or [] for a whole scene
        self.spans = spans

        # the line its mark goes on: the element's first line, or the
        # scene's heading
        self.line = line

        # False when it could not be placed (listed as unattached)
        self.attached = attached
        self.why = why


def _find(text, quote, occurrence):
    at = -1

    for _i in range(max(occurrence, 1)):
        at = text.find(quote, at + 1)

        if at == -1:
            return -1

    return at


def _occurrenceAt(text, quote, at):
    n = 0
    i = text.find(quote)

    while i != -1 and i <= at:
        n += 1
        i = text.find(quote, i + 1)

    return max(n, 1)


# the closest substring of text to quote, as (start, end), or None
def _closest(text, quote):
    if not quote or not text:
        return None

    sm = difflib.SequenceMatcher(None, text, quote, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]

    if not blocks:
        return None

    start = blocks[0].a - blocks[0].b
    end = blocks[-1].a + (len(quote) - blocks[-1].b)
    start, end = max(start, 0), min(end, len(text))

    if difflib.SequenceMatcher(None, text[start:end], quote).ratio() < FOLLOW_RATIO:
        return None

    return (start, end)


# the catalog columns of a shot's picture that the writer (seen -> wanted)
# and another program (seen -> now) both changed, to different values:
# [(column, mine, theirs)]
def pictureConflicts(seen, wanted, now):
    if now is None or seen is None:
        return []

    out = []

    for f in mc.ShotPicture.DESCRIPTOR.fields:
        name = f.name

        if name in BOARD_FIELDS or name.startswith("HARPIA_") or name == "shot":
            continue

        get = (lambda m: list(getattr(m, name))) if f.label == f.LABEL_REPEATED else (
            lambda m: getattr(m, name) if m.HasField(name) else None)

        if name == "people":
            get = lambda m: [x.character for x in m.people]

        a, b, c = get(seen), get(wanted), get(now)

        if b != a and c != a and c != b:
            out.append((name, b, c))

    return out


class Annotations:
    def __init__(self, film):
        self.film = film

        # id -> mc.Annotation
        self.records = {}

        # id -> its records as last read or written (seen)
        self.seen = {}

        # the ids whose record changed since the last write
        self.dirty = set()

        # ask(what, conflicts) -> "mine" or "theirs": set by the window
        # (writer-storage/6)
        self.ask = None

        # id -> (the text of its element, the number of elements in its
        # scene) when last placed, to follow the element when others are
        # inserted before it
        self.elemTexts = {}

        self.load()

    def base(self):
        p = self.film.part("annotations")

        return p.path.rstrip("/") if p else None

    # where a record was kept in files, to name it in a problem
    def rel(self, rid):
        return (self.base() or "annotations") + "/" + ca.file_name(rid)

    def load(self):
        self.records = {}
        self.seen = {}
        db = self.film.db

        if db is None:
            return

        recs = db.records()
        pictures = {p.shot: p for p in recs["ShotPicture"]}

        for row in [*recs["ScriptNote"], *recs["ShotMark"]]:
            picture = pictures.get(row.id) if row.DESCRIPTOR.name == "ShotMark" else None

            try:
                a = ft.join_annotation(row, picture)
                mc.to_json(a)
            except (mc.ContractError, KeyError, ValueError) as e:
                self.film.problem(_("Annotation"), self.rel(row.id), str(e))

                continue

            self.records[a.id] = a
            self.seen[a.id] = [row] + ([picture] if picture is not None else [])

    def kind(self, a):
        return ca.kind_word(a.kind)

    # a new annotation of kind on the anchor (scene, element, quote); a
    # shot gets the next number of its scene. the id and the number are
    # taken in the record's group: a refused record gives them back.
    def add(self, kind, scene, element=None, quote=None, occurrence=None, text="", by="creator"):
        space = self.film.spaceOf(self.film.owner)

        with self.film.database().group(by=by):
            a = mc.Annotation(
                id=self.film.db.new_id("annotation", space),
                kind=ca.kind_value(kind),
                by=by,
            )
            a.anchor.scene = scene

            if element is not None:
                a.anchor.element = element

            if quote:
                a.anchor.quote = quote
                a.anchor.occurrence = occurrence or 1

            if text:
                a.text = text

            if kind == "shot":
                a.shot = self.nextShot(scene)

            self.save(a, by)

        self.records[a.id] = a

        return a

    # the next shot number of scene, from the film's counter, so a number
    # never comes back
    def nextShot(self, scene):
        return self.film.database().new_shot_number(scene)

    def save(self, a, by=None):
        self.write([a], by)

    # write the annotations as, in one group; a shot's picture is merged
    # onto the database's (mergePicture)
    def write(self, anns, by):
        for a in anns:
            mc.to_json(a)

        db = self.film.database()
        old, new = [], []

        with db.group(by=by or self.film.owner):
            for a in anns:
                rows = ft.split_annotation(a)
                seen = self.seen.get(a.id, [])

                if rows[0].DESCRIPTOR.name == "ShotMark":
                    seenPic = next((r for r in seen if r.DESCRIPTOR.name == "ShotPicture"), None)
                    now = db.shot_pictures.read(a.id)
                    both = pictureConflicts(seenPic, rows[1], now)
                    rows[1] = mergePicture(seenPic, rows[1], now)

                    if both:
                        rows[1] = self.decide(a, rows[1], now, both)
                    seen = [r for r in seen if r.DESCRIPTOR.name != "ShotPicture"]
                    seen += [now] if now is not None else []

                old += seen
                new += rows

            self.film.replaceRows(old, new, by)

        for a in anns:
            self.seen[a.id] = [r for r in new if getattr(r, "id", None) == a.id or getattr(r, "shot", None) == a.id]
            self.dirty.discard(a.id)

    # both programs changed the same columns of a's picture: ask the
    # creator (self.ask) whose to keep; without one, merge.Conflict
    def decide(self, a, picture, now, both):
        what = self.describe(a).splitlines()[0]
        choice = self.ask(what, [(c, m, t) for c, m, t in both]) if self.ask else None

        if choice is None:
            raise merge.Conflict(what, both)

        if choice == "theirs":
            for column, _m, _t in both:
                f = mc.ShotPicture.DESCRIPTOR.fields_by_name[column]
                picture.ClearField(column)

                if f.label == f.LABEL_REPEATED:
                    getattr(picture, column).extend(getattr(now, column))
                elif now.HasField(column):
                    setattr(picture, column, getattr(now, column))

        return picture

    # read again what another program changed (writer-storage/6): returns
    # the ids that changed, came or went. an annotation whose anchor moved
    # and is not written yet keeps the anchor here.
    def refresh(self):
        oldSeen, oldRecords = self.seen, self.records
        problems = list(self.film.problems)
        self.load()
        self.film.problems[:] = problems

        for rid in self.dirty:
            if rid in oldRecords and rid in self.records:
                self.records[rid].anchor.CopyFrom(oldRecords[rid].anchor)

        sortKey = lambda r: (r.DESCRIPTOR.name, r.SerializeToString())

        return {
            rid for rid in oldSeen.keys() | self.seen.keys()
            if sorted(oldSeen.get(rid, []), key=sortKey) != sorted(self.seen.get(rid, []), key=sortKey)
        }

    def delete(self, rid, by="creator"):
        self.film.replaceRows(self.seen.get(rid, []), [], by)
        self.seen.pop(rid, None)
        del self.records[rid]
        self.dirty.discard(rid)

    # write the anchors that moved since the last write
    def flush(self, by="writer"):
        moved = [self.records[rid] for rid in sorted(self.dirty) if rid in self.records]

        if moved:
            self.write(moved, by)

        self.dirty = set()

    # place every annotation in sp: {id: Place}. editing=False is the first
    # placement after the script was opened: a quote not found is then
    # listed as unattached instead of being moved to its element.
    def resolve(self, sp, editing=True):
        scenes = sceneElements(sp)
        heads = {n: l for l, n in scenenumbers.scenesOf(sp) if n}
        out = {}

        for rid, a in self.records.items():
            out[rid] = self.place(a, scenes, heads, editing)

        return out

    def place(self, a, scenes, heads, editing):
        anc = a.anchor
        elems = scenes.get(anc.scene)

        if elems is None:
            return Place([], None, False, _("scene %s is not in the script") % anc.scene)

        head = heads[anc.scene]

        if not anc.HasField("element"):
            return Place([], head)

        e = self.followElement(a, elems)

        if e is None:
            # the element is gone: the annotation moves to its scene
            if editing:
                anc.ClearField("element")
                anc.ClearField("quote")
                anc.ClearField("occurrence")
                self.dirty.add(a.id)

            return Place([], head, editing, "" if editing else _("its element is gone"))

        el = elems[e]

        if not anc.HasField("quote"):
            self.elemTexts[a.id] = (el.text, len(elems))

            return Place(el.spans(0, len(el.text)), el.first)

        q, occ = anc.quote, anc.occurrence or 1
        at = _find(el.text, q, occ)

        if at == -1:
            # the quote moved to another element of the scene
            for k, other in enumerate(elems):
                at = _find(other.text, q, 1)

                if at != -1:
                    e, el = k, other
                    anc.element = k
                    anc.occurrence = _occurrenceAt(other.text, q, at)
                    self.dirty.add(a.id)

                    break

        if at == -1 and editing:
            # the quote was edited: follow the closest text
            se = _closest(el.text, q)

            if se is not None:
                at = se[0]
                anc.quote = el.text[se[0] : se[1]]
                anc.occurrence = _occurrenceAt(el.text, anc.quote, at)
                q = anc.quote
                self.dirty.add(a.id)

        if at == -1:
            if not editing:
                return Place([], head, False, _("its text %r is not in the scene") % q)

            # the quote is gone: the annotation moves to its whole element
            anc.ClearField("quote")
            anc.ClearField("occurrence")
            self.dirty.add(a.id)
            self.elemTexts[a.id] = (el.text, len(elems))

            return Place(el.spans(0, len(el.text)), el.first)

        if anc.element != e:
            anc.element = e
            self.dirty.add(a.id)

        self.elemTexts[a.id] = (el.text, len(elems))

        return Place(el.spans(at, at + len(q)), el.first)

    # the index of a's element in elems now, or None if it is gone: the
    # same index while its text is unchanged or still holds the quote, else
    # the element of the scene closest to its last known text
    def followElement(self, a, elems):
        anc = a.anchor
        e = anc.element
        known = self.elemTexts.get(a.id)
        q = anc.quote if anc.HasField("quote") else None

        if e < len(elems) and (
            known is None
            or elems[e].text == known[0]
            or (q and q in elems[e].text)
            # no element came or went in the scene: the same index is the
            # same element, its text edited
            or len(elems) == known[1]
        ):
            return e

        if known is None:
            return None

        last = known[0]

        best, bestRatio = None, 0.5

        for k, el in enumerate(elems):
            r = difflib.SequenceMatcher(None, el.text, last).ratio()

            if r > bestRatio:
                best, bestRatio = k, r

        if best is not None and best != e:
            anc.element = best
            self.dirty.add(a.id)

        return best

    # the annotations at (line, col) of the script: those whose span holds
    # it, then those of its element, then of its scene
    def at(self, places, line, col=None):
        out = []

        for rid, p in places.items():
            if any(l == line and (col is None or c1 <= col < c2) for l, c1, c2 in p.spans):
                out.append(rid)

        return out

    # put the annotation at a new anchor (re-attaching it by hand)
    def move(self, rid, scene, element=None, quote=None, occurrence=None, by="creator"):
        a = self.records[rid]
        a.anchor.Clear()
        a.anchor.scene = scene

        if element is not None:
            a.anchor.element = element

        if quote:
            a.anchor.quote = quote
            a.anchor.occurrence = occurrence or 1

        self.elemTexts.pop(rid, None)
        self.save(a, by)

    # scenes renamed by a move or Renumber all (fountain-native/scenes/5):
    # the anchors and the scenes' shot counters, in one group
    def renameScenes(self, moves, by="writer"):
        changed = [a for a in self.records.values() if a.anchor.scene in moves]

        for a in changed:
            a.anchor.scene = moves[a.anchor.scene]

        db = self.film.database()

        with db.group(by=by):
            if changed:
                self.write(changed, by)

            old = [c for c in db.counters.list() if c.id.startswith("shot:")]
            next_ = {}

            for c in old:
                scene = c.id.removeprefix("shot:")
                key = ft.shot_counter(moves.get(scene, scene))
                next_[key] = max(c.next, next_.get(key, 1))

            new = [mc.FilmCounter(id=k, next=n) for k, n in next_.items()]
            db.counters.replace(old, new)

        return changed

    # a short text for a tooltip or a list
    def describe(self, a):
        kind = _(KIND_LABELS[self.kind(a)])
        head = kind

        if a.HasField("shot"):
            head += " " + ca.shot_name(a.anchor.scene, a.shot)

        parts = [head]

        if a.HasField("text") and a.text:
            parts.append(a.text)

        fields = ca.fields(self.kind(a))

        for v in a.values:
            f = fields.get(v.field)
            value = v.number + " " + v.unit if v.HasField("number") else v.text
            parts.append("%s: %s" % (f.label if f else v.field, value))

        return "\n".join(parts)


# the anchor for a selection or the cursor in sp: (scene, element, quote,
# occurrence), or None when the cursor is before the first numbered scene.
# a selection inside one element anchors its text; anything else, the
# cursor's whole element.
def anchorAt(sp):
    scenes = sceneElements(sp)
    line = sp.line
    num = None

    for l, n in scenenumbers.scenesOf(sp):
        if l > line:
            break

        num = n

    if not num or num not in scenes:
        return None

    elems = scenes[num]
    k = next((i for i, el in enumerate(elems) if el.first <= line <= el.last), None)

    if k is None:
        return None

    el = elems[k]
    marked = sp.getMarkedLines()

    if marked and el.first <= marked[0] and marked[1] <= el.last:
        start = end = None

        for i in range(marked[0], marked[1] + 1):
            c1, c2 = sp.getMarkedColumns(i, marked)
            off = dict(el.offsets)[i]

            if start is None:
                start = off + c1

            end = off + c2 + 1

        quote = el.text[start:end]

        if quote.strip():
            return (num, k, quote, _occurrenceAt(el.text, quote, start))

    return (num, k, None, None)
