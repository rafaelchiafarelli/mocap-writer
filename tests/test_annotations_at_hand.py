# real-use/snags/1: annotations shown from the start, the choice kept, and a
# double click on annotated text opens those annotations (MyCtrl and MyFrame
# on fakes: the real window needs a display)

import tests.u as u  # first: trelby.util cannot be the first trelby module loaded
import trelby.annotations as annotations
import trelby.globaldata as globaldata
import trelby.trelbyctrl as trelbyctrl
import trelby.trelbyframe as trelbyframe


def setup_module():
    u.init()


def test_shown_by_default_and_kept():
    v = globaldata.GlobalData.stateVars()
    state = type("State", (), {})()
    v.setDefaults(state)
    assert state.showAnnotations is True

    state.showAnnotations = False
    again = type("State", (), {})()
    v.setDefaults(again)
    v.load(v.makeVals(v.save("", state)), "", again)
    assert again.showAnnotations is False


class Place:
    def __init__(self, spans):
        self.spans = spans


class FakeAnnotations:
    records = {"a": 1, "b": 2, "gone": None}
    at = annotations.Annotations.at


class FakeFilm:
    annotations = FakeAnnotations()


class FakeFrame:
    def __init__(self):
        self.clicked = []

    def annotationsClicked(self, ids):
        self.clicked.append(ids)


class FakeCtrl:
    annotationsClicked = trelbyctrl.MyCtrl.annotationsClicked

    def __init__(self, places, film=FakeFilm()):
        self.annotationPlaces = places
        self.film = film
        self.gd = type("Gd", (), {"mainFrame": FakeFrame()})()

    def openFilm(self):
        return self.film


PLACES = {"a": Place([(3, 0, 10)]), "b": Place([(3, 5, 20), (4, 0, 8)])}


def test_a_double_click_on_one_annotation():
    c = FakeCtrl(PLACES)

    assert c.annotationsClicked(3, 2)
    assert c.gd.mainFrame.clicked == [["a"]]


def test_a_double_click_where_two_overlap_lists_both():
    c = FakeCtrl(PLACES)

    assert c.annotationsClicked(3, 7)
    assert c.gd.mainFrame.clicked == [["a", "b"]]


def test_elsewhere_selects_the_word_as_before():
    c = FakeCtrl(PLACES)

    assert not c.annotationsClicked(3, 25)
    assert not c.annotationsClicked(5, 0)
    assert c.gd.mainFrame.clicked == []


def test_hidden_or_no_film_selects_the_word():
    assert not FakeCtrl({}).annotationsClicked(3, 2)
    assert not FakeCtrl(PLACES, film=None).annotationsClicked(3, 2)


def test_a_deleted_annotation_is_not_opened():
    c = FakeCtrl({"zz": Place([(1, 0, 5)])})

    assert not c.annotationsClicked(1, 2)


class FrameForClicks:
    annotationsClicked = trelbyframe.MyFrame.annotationsClicked

    def __init__(self):
        self.done = []
        self.panel = type("P", (), {"ctrl": type("C", (), {"updateScreen": lambda s: None})()})()

    def editAnnotation(self, rid):
        self.done.append(("edit", rid))

    def annotationList(self, title, ids, canAttach):
        self.done.append(("list", ids, canAttach))


def test_the_frame_edits_one_and_lists_several():
    f = FrameForClicks()

    f.annotationsClicked(["a"])
    f.annotationsClicked(["a", "b"])

    assert f.done == [("edit", "a"), ("list", ["a", "b"], False)]
