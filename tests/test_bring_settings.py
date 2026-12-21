import sys
from pathlib import Path

import tests.u as u
import trelby.config as config

sys.path.insert(0, str(Path(__file__).parent.parent / "windows"))

import bring_settings as bs  # noqa: E402

# the Docker writer's settings for the installed one (installer/setup/2)

STATE = """PositionX:10
Width:1500
Files:3
Files/1:/mnt/g/Filme ção/script.fountain
Files/2:/home/someone/a.fountain
Files/3:/mnt/c/b.fountain
"""


def dockerSettings(folder):
    u.init()
    cfg = config.ConfigGlobal()
    cfg.setDefaults()
    cfg.fontNormal = "Monospace 12"
    cfg.scriptDir = "/app"
    cfg.zoom = 250
    cfg.theme = 1
    cfg.autosaveMinutes = 3
    (folder / "autosave").mkdir(parents=True)
    (folder / "default.conf").write_text(cfg.save(), encoding="utf-8")
    (folder / "state").write_text(STATE, encoding="utf-8")
    (folder / "spell_checker_dictionary").write_text("coração\n", encoding="utf-8")


def testBring(tmp_path):
    src, dst = tmp_path / "docker", tmp_path / "windows"
    dockerSettings(src)
    before = {f.name: f.read_bytes() for f in src.glob("*") if f.is_file()}

    assert bs.whyNot(src, dst) is None
    bs.bring(src, dst, 1.5)

    text = (dst / "default.conf").read_text(encoding="utf-8")
    assert "Monospace" not in text and "FontYDelta" not in text

    cfg = config.ConfigGlobal()
    cfg.load(text)
    assert (cfg.theme, cfg.autosaveMinutes, cfg.zoom) == (1, 3, 200)
    assert cfg.scriptDir == "G:\\"

    state = (dst / "state").read_text(encoding="utf-8")
    assert "Files:2\nFiles/1:G:\\Filme ção\\script.fountain\nFiles/2:C:\\b.fountain\n" in state
    assert "Width:1500" in state

    assert (dst / "spell_checker_dictionary").read_text(encoding="utf-8") == "coração\n"
    assert before == {f.name: f.read_bytes() for f in src.glob("*") if f.is_file()}


def testStops(tmp_path):
    src, dst = tmp_path / "docker", tmp_path / "windows"
    assert "no settings" in bs.whyNot(src, dst)

    dockerSettings(src)
    (src / "autosave" / "a-123.fountain").write_text("INT. X\n", encoding="utf-8")
    assert "recovery copies" in bs.whyNot(src, dst)

    dst.mkdir()
    (dst / "default.conf").write_text("Theme:0\n", encoding="utf-8")
    assert "already has settings" in bs.whyNot(src, dst)
