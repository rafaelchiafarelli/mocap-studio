"""A shot's scene opened in Blender and its saves drawn again (storyboarder-ui open-in-blender/1)."""
import os

import pytest
from qt_ajuda import qt  # noqa: F401

import mocap_contracts as mc
import storyboard as engine
from storyboarder import handwork
from test_painel import window  # noqa: F401  (a neutral film on the panel, a stand-in queue)


def scene(w, sid="annotation-w-1"):
    s = next(x for x in w.shots if x["id"] == sid)
    path = handwork.scene_file(w.film.root / "storyboard", s)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def test_the_command(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "BLENDER", "C:/b/blender.exe")
    assert handwork.command(tmp_path / "1_S1.blend") == ["C:/b/blender.exe", str(tmp_path / "1_S1.blend")]


def test_open_in_blender(window, monkeypatch):
    w, started = window, []
    monkeypatch.setattr(handwork, "start_blender", started.append)
    w.panel.blender_button.click()
    assert started == [] and "Not drawn yet" in w.panel.message.text()
    scene(w).write_bytes(b"blend")
    w.panel.blender_button.click()
    assert started == [scene(w)] and "save there" in w.panel.message.text()


def test_a_save_in_blender_is_drawn_again_first(window):
    w = window
    path = scene(w)
    path.write_bytes(b"built")
    scene(w, "annotation-w-2").write_bytes(b"built")
    w.check_live()  # first look: only recorded
    assert w.queue.wanted == []
    path.write_bytes(b"saved by hand, longer")
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 10**9))
    w.check_live()
    assert w.queue.wanted == [("annotation-w-1", True)] and w.board.marks["annotation-w-1"][0] == "out of date"
    w.check_live()  # nothing new
    assert len(w.queue.wanted) == 1


def test_a_drawing_counts_its_scene_as_seen(window):
    w = window
    path = scene(w)
    path.write_bytes(b"built")
    w.check_live()
    path.write_bytes(b"built again by the engine")
    w.after_drawing("annotation-w-1", [])
    w.check_live()
    assert w.queue.wanted == []


def test_edited_by_hand_is_said(window, monkeypatch):
    w = window
    drawings = {"annotation-w-1": mc.Drawing(shot="annotation-w-1", edited_by_hand=mc.Flag.Value("FLAG_ON"))}
    monkeypatch.setattr(engine.StateTable, "read", lambda self, sid: drawings.get(sid))
    w.after_drawing("annotation-w-1", [])
    assert "annotation-w-1" in w.board.by_hand
    assert w.panel.hand.isVisibleTo(w.panel) and "edited by hand" in w.board.items["annotation-w-1"].text()
    drawings["annotation-w-1"].edited_by_hand = mc.Flag.Value("FLAG_OFF")
    w.after_drawing("annotation-w-1", [])
    assert not w.panel.hand.isVisibleTo(w.panel) and "edited by hand" not in w.board.items["annotation-w-1"].text()


@pytest.mark.parametrize("flag,said", [("FLAG_ON", True), ("FLAG_OFF", False)])
def test_by_hand_reads_the_drawing(flag, said):
    state = type("S", (), {"read": lambda self, sid: mc.Drawing(shot=sid, edited_by_hand=mc.Flag.Value(flag))})()
    assert handwork.by_hand(state, "x") is said
    assert handwork.by_hand(type("S", (), {"read": lambda self, sid: None})(), "x") is False
