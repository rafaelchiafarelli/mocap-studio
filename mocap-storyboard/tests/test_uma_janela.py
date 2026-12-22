"""One storyboarder per film (storyboarder-ui shell/6): a second start brings the open window to its scene."""
import os
import subprocess
import sys
import time

from qt_ajuda import app, qt  # noqa: F401

import filme_neutro
from storyboarder import app as sb, single


def wait_for(found, seconds=3):
    end = time.monotonic() + seconds
    while not found() and time.monotonic() < end:
        app().processEvents()
        time.sleep(0.01)
    return found()


SECOND = """
import sys
from PySide6.QtCore import QCoreApplication
from storyboarder import single
app = QCoreApplication([])
print(single.hand_over(sys.argv[1], sys.argv[2] or None))
"""


def second_start(root, scene=None):
    """hand_over from another process, as a second start is; its answer."""
    p = subprocess.Popen([sys.executable, "-c", SECOND, str(root), scene or ""], stdout=subprocess.PIPE, text=True,
                         env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    wait_for(lambda: p.poll() is not None, 20)  # the window answers meanwhile
    return p.communicate()[0].strip() == "True"


def opened(root, monkeypatch):
    w = sb.MainWindow()
    assert w.open_film(root)
    w.scenes = []
    monkeypatch.setattr(w.board, "show_scene", w.scenes.append)
    return w


def test_the_name_is_the_film_folder_however_written(tmp_path):
    (tmp_path / "f").mkdir()
    assert single.name(tmp_path / "f") == single.name(f"{tmp_path}/./f/")
    assert single.name(tmp_path / "f") != single.name(tmp_path)


def test_no_window_on_the_film_takes_nothing(qt, tmp_path):
    root = filme_neutro.make(tmp_path / "f")
    assert not second_start(root, "1")


def test_a_second_start_brings_the_window_to_its_scene(qt, tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    w = opened(root, monkeypatch)
    w.tabs.setCurrentIndex(1)
    assert second_start(f"{root}/.", "2")
    assert w.scenes == ["2"]
    assert w.tabs.currentWidget() is w.board


def test_a_second_start_without_a_scene_only_comes_forward(qt, tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    w = opened(root, monkeypatch)
    forward = []
    monkeypatch.setattr(w, "raise_", lambda: forward.append(True))
    assert second_start(root)
    assert forward and w.scenes == []


def test_main_hands_over_and_opens_no_window(qt, tmp_path, monkeypatch):
    made, handed = [], []
    monkeypatch.setattr(single, "hand_over", lambda root, scene: handed.append((root, scene)) or True)
    monkeypatch.setattr(sb, "MainWindow", lambda: made.append(True))
    monkeypatch.setattr(sb.QApplication, "exec", lambda self: 1)
    assert sb.main(["C:/f", "--cena", "3"]) == 0
    assert handed == [("C:/f", "3")] and not made


def test_another_window_on_the_same_film_leaves_the_name_to_the_first(qt, tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    first = opened(root, monkeypatch)
    second = opened(root, monkeypatch)
    assert second.listener.server is None
    assert second_start(root, "1")
    assert first.scenes == ["1"] and second.scenes == []


def test_a_closed_window_frees_its_film(qt, tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    opened(root, monkeypatch).close()
    assert not second_start(root, "1")
