"""What the writer saves shows on the board (storyboarder-ui shell/5): a second process writes as the writer."""
import os
import subprocess
import sys

import pytest
from qt_ajuda import qt  # noqa: F401

import filme_neutro
from storyboarder import app as sb

WRITER = """
import sys
import mocap_contracts as mc
from mocap_contracts import db
d = db.open(sys.argv[1], program="writer")
what, sid = sys.argv[2], sys.argv[3]
with d.group(by="creator"):
    if what == "size":
        seen = d.shot_pictures.read(sid); new = mc.ShotPicture(); new.CopyFrom(seen); new.framing_size = sys.argv[4]
        d.shot_pictures.update(new, seen=seen)
    elif what == "remove":
        d.shot_marks.delete(sid, seen=d.shot_marks.read(sid))
    elif what == "add":
        new = mc.ShotMark(); new.CopyFrom(d.shot_marks.read("annotation-w-1")); new.id = sid; new.number = 3
        d.shot_marks.create(new)
        pic = mc.ShotPicture(); pic.CopyFrom(d.shot_pictures.read("annotation-w-1")); pic.shot = sid; pic.ClearField("order")
        d.shot_pictures.create(pic)
    elif what == "renumber":
        seen = d.shot_marks.read(sid); new = mc.ShotMark(); new.CopyFrom(seen); new.number = int(sys.argv[4])
        d.shot_marks.update(new, seen=seen)
"""


def as_writer(root, *args):
    subprocess.run([sys.executable, "-c", WRITER, str(root / "workflow.sqlite"), *args], check=True,
                   env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})


@pytest.fixture
def window(qt, tmp_path):
    root = filme_neutro.make(tmp_path / "f", three=True)
    w = sb.MainWindow()
    w.open_film(root)
    w.queue.close()
    wanted = []
    w.queue = type("Q", (), {"want": lambda self, s, first=False: wanted.append(s["id"]), "close": lambda self: None,
                             "pending": lambda self: []})()
    w.wanted, w.root = wanted, root
    return w


def card(w, sid):
    return w.board.items[sid].text().split("\n")


def test_a_shot_changed_in_the_writer_is_drawn_again(window):
    w = window
    as_writer(w.root, "size", "annotation-w-1", "long")
    w.check_live()
    assert card(w, "annotation-w-1")[1].startswith("long") and "● out of date" in card(w, "annotation-w-1")
    assert w.wanted == ["annotation-w-1"]


def test_nothing_changed_nothing_done(window):
    w = window
    w.check_live()
    w.check_live()
    assert w.wanted == []


def test_a_new_shot_comes_and_is_drawn(window):
    w = window
    as_writer(w.root, "add", "annotation-w-9")
    w.check_live()
    assert card(w, "annotation-w-9")[0] == "1 S3" and w.wanted == ["annotation-w-9"]


def test_a_removed_shot_leaves(window):
    w = window
    as_writer(w.root, "remove", "annotation-w-2")
    w.check_live()
    assert "annotation-w-2" not in w.board.items and [s["nome"] for s in w.shots] == ["1 S1", "2 S1"]


def test_a_renumbered_shot_goes_to_its_place(window):
    w = window
    as_writer(w.root, "renumber", "annotation-w-2", "5")
    w.check_live()
    assert card(w, "annotation-w-2")[0] == "1 S5" and w.wanted == ["annotation-w-2"]


def test_the_selected_card_and_the_scroll_stay(window):
    w = window
    row = w.board.rows["2"]
    row.setCurrentItem(row.item(0))
    as_writer(w.root, "size", "annotation-w-1", "long")
    w.check_live()
    assert w.board.selected() == "annotation-w-3"


def test_the_timer_runs_while_a_film_is_open(window):
    assert window.live.isActive() and window.live.interval() == sb.LIVE_MS
    window.close()
    assert not window.live.isActive() and window.watch is None
