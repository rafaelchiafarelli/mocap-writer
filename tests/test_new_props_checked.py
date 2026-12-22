# real-use/snags/2: Find props offers every line checked, the new props too
# (BiblePanel.OnFindProps on a fake panel: the dialog needs a display)

import tests.u as u  # first: trelby.util cannot be the first trelby module loaded
import trelby.biblepanel as biblepanel
from tests.test_biblelinks import newBible, script


def setup_module():
    u.init()


class Panel:
    OnFindProps = biblepanel.BiblePanel.OnFindProps
    guard = biblepanel.BiblePanel.guard

    def __init__(self, bible, answer):
        self.bible, self.answer, self.asked = bible, answer, []

    def script(self):
        return script()

    def noteUnnumbered(self, sp):
        return ""

    def choose(self, title, text, choices, checked):
        self.asked.append((text, choices, checked))
        return self.answer(checked)

    def changed(self):
        pass


def test_every_line_comes_checked(tmp_path):
    b = newBible(tmp_path)
    cup = b.create("prop", "Xícara Azul")
    p = Panel(b, lambda checked: None)  # cancelled: nothing made

    p.OnFindProps()

    text, choices, checked = p.asked[0]
    assert "Uncheck what is not a prop" in text
    assert any("New prop TV" in c for c in choices) and any(cup.name in c for c in choices)
    assert checked == list(range(len(choices)))
    assert [i.name for i in b.items.values()] == ["Xícara Azul"]


def test_ok_makes_every_new_prop(tmp_path):
    b = newBible(tmp_path)
    p = Panel(b, lambda checked: checked)  # OK as offered

    p.OnFindProps()

    assert sorted(i.name for i in b.items.values()) == ["CAIXA DE FÓSFORO", "TV", "XÍCARA AZUL"]
