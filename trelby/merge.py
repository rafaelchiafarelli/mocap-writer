# two saves of one record (film-database writer-storage/6), no wx: what the
# writer changed is saved onto the records as they are now. records are
# matched by their table and key; a record only the writer changed takes
# the writer's, one only the other program changed keeps theirs, and one
# both changed to different things is a conflict the creator decides.

from mocap_contracts import db as cdb


# both programs changed the same records; conflicts is [(mine, theirs)],
# either None when that side removed it
class Conflict(Exception):
    def __init__(self, what, conflicts):
        super().__init__(
            _("%s was changed in another program too, in the same values.") % what
        )
        self.what = what
        self.conflicts = conflicts


def key(row):
    name = row.DESCRIPTOR.name

    return (name, getattr(row, cdb.KEYS[name]))


# merge the writer's wanted records onto now, given seen (as the writer
# read them): (the records to save, [(mine, theirs)] that both changed)
def mergeRows(seen, wanted, now):
    s = {key(r): r for r in seen}
    w = {key(r): r for r in wanted}
    n = {key(r): r for r in now}
    out, conflicts = [], []

    for k in sorted(s.keys() | w.keys() | n.keys()):
        a, b, c = s.get(k), w.get(k), n.get(k)

        if b == a:
            pick = c
        elif c == a or c == b:
            pick = b
        else:
            conflicts.append((b, c))
            pick = None

        if pick is not None:
            out.append(pick)

    return out, conflicts


# the records to save with each conflict decided: choice "mine" or "theirs"
def resolve(out, conflicts, choice):
    out = list(out)

    for mine, theirs in conflicts:
        pick = mine if choice == "mine" else theirs

        if pick is not None:
            out.append(pick)

    return out


# a record as the creator reads it in the question
def describe(row):
    if row is None:
        return _("(removed)")

    name = row.DESCRIPTOR.name

    if name in ("BibleStoryValue", "BibleLookValue"):
        v = row.value
        text = v.text if v.HasField("text") else "%s %s" % (v.number, v.unit)

        return "%s: %s" % (v.field, text)

    if name == "BibleSceneLink":
        return _("scene %s") % row.link.scene

    if name == "BibleEntry":
        return row.name

    return str(getattr(row, cdb.KEYS[name]))
