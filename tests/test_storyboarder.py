# Script -> Open in the storyboarder (mocap-studio storyboarder-ui shell/6):
# the installed storyboarder's .bat, the film's root and the cursor's scene,
# started without waiting (trelby/storyboarder.py)

import tests.u as u  # first: trelby.util cannot be the first trelby module loaded
import trelby.storyboarder as storyboarder


def setup_module():
    u.init()


def installed(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    b = tmp_path / "mocap-storyboard-dev" / "storyboarder.bat"
    b.parent.mkdir()
    b.write_text("@echo off\r\n")
    return b


def test_the_command_names_the_film_and_the_scene(tmp_path, monkeypatch):
    b = installed(tmp_path, monkeypatch)

    assert storyboarder.command("C:/f", "12") == [str(b), "C:/f", "--cena", "12"]
    assert storyboarder.command("C:/f") == [str(b), "C:/f"]


def test_the_cursors_scene(tmp_path):
    sp = u.loadString("INT. A - DAY #1#\n\nA walks.\n\nINT. B - DAY #2#\n\nB walks.\n")

    sp.line = len(sp.lines) - 1
    assert storyboarder.sceneAt(sp) == "2"
    sp.line = 0
    assert storyboarder.sceneAt(sp) == "1"


def test_it_starts_without_waiting(tmp_path, monkeypatch):
    installed(tmp_path, monkeypatch)
    started = []

    class Popen:
        def __init__(self, cmd, **kw):
            started.append((cmd, kw))

    monkeypatch.setattr(storyboarder.subprocess, "Popen", Popen)

    assert storyboarder.start(tmp_path / "f", "3") is None
    assert started[0][0][1:] == [str(tmp_path / "f"), "--cena", "3"]
    assert started[0][1]["stdin"] is storyboarder.subprocess.DEVNULL


def test_not_installed_says_where_it_comes_from(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(storyboarder.subprocess, "Popen", lambda *a, **k: 1 / 0)

    why = storyboarder.start(tmp_path / "f", "3")

    assert "not installed" in why and "windows/install.sh" in why
    assert "storyboarder.bat" in why


def test_off_windows_it_is_not_installed(monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)

    assert storyboarder.bat() is None and "not installed" in storyboarder.missing()


def test_a_bat_that_cannot_start_is_said(tmp_path, monkeypatch):
    installed(tmp_path, monkeypatch)

    def refuse(*a, **k):
        raise OSError("refused")

    monkeypatch.setattr(storyboarder.subprocess, "Popen", refuse)

    assert "could not be started: refused" in storyboarder.start(tmp_path, None)
