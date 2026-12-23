"""The Panel tab: a shot's parameters shown, changed and drawn again first (storyboarder-ui panel/2)."""
import pytest
from PySide6.QtCore import Qt
from qt_ajuda import qt  # noqa: F401

import filme_neutro
from mocap_contracts import db
from storyboarder import app as sb
from test_ao_vivo import as_writer


class FakeQueue:
    def __init__(self):
        self.wanted = []

    def want(self, s, first=False):
        self.wanted.append((s["id"], first))

    def close(self):
        pass

    def pending(self):
        return []


@pytest.fixture
def window(qt, tmp_path):
    root = filme_neutro.make(tmp_path / "f", three=True)
    w = sb.MainWindow()
    w.open_film(root)
    w.queue.close()
    w.queue = FakeQueue()
    w.root = root
    w.open_shot("annotation-w-1")
    return w


def control(w, name):
    return w.panel.controls[name]


def picture(w, sid="annotation-w-1"):
    with db.open(w.film.database, program="storyboarder") as d:
        return d.shot_pictures.read(sid)


def choose(combo, value):
    combo.setCurrentIndex(combo.findData(value))
    combo.activated.emit(combo.currentIndex())


def test_a_shot_opens_on_the_panel(window):
    w = window
    assert w.tabs.currentWidget() is w.panel and w.panel.sid == "annotation-w-1"
    assert control(w, "framing.size").currentData() == "medium"
    assert control(w, "side").currentData() == ""
    chars = control(w, "framing.characters")
    assert chars.count() == 1 and chars.item(0).text() == "ANA" and chars.item(0).checkState() == Qt.CheckState.Checked
    assert "1A" in w.panel.title.text() or "1" in w.panel.title.text()
    assert not control(w, "framing.dutch_tilt").isEnabled() and not control(w, "framing.pov_of").isEnabled()


def test_a_change_is_written_and_drawn_first(window):
    w = window
    choose(control(w, "framing.size"), "long")
    assert picture(w).framing_size == "long"
    assert w.queue.wanted[-1] == ("annotation-w-1", True)
    assert control(w, "framing.size").currentData() == "long"
    assert w.board.marks["annotation-w-1"][0] == "out of date"
    assert next(s for s in w.shots if s["id"] == "annotation-w-1")["tamanho"] == "long"


def test_a_number_typed(window):
    w = window
    box = control(w, "lens.focal_length")
    box.setText("85")
    box.editingFinished.emit()
    assert picture(w).lens_focal_length == "85"
    assert next(s for s in w.shots if s["id"] == "annotation-w-1")["lente"] == 85.0


def test_a_bad_number_is_said_and_nothing_written(window):
    w = window
    box = control(w, "lens.focal_length")
    box.setText("wide")
    box.editingFinished.emit()
    assert not picture(w).HasField("lens_focal_length")
    assert "Lens" in w.panel.message.text() and w.queue.wanted == []


def test_who_is_in_it(window):
    w = window
    props = control(w, "framing.props")
    props.item(0).setCheckState(Qt.CheckState.Unchecked)
    assert list(picture(w).framing_props) == []
    chars = control(w, "framing.characters")
    chars.item(0).setCheckState(Qt.CheckState.Unchecked)
    assert list(picture(w).people) == [] and w.panel.variations.rowCount() == 0


def test_side_and_subject(window):
    w = window
    choose(control(w, "side"), "three_quarter")
    choose(control(w, "subject"), "prop-w-1")
    p = picture(w)
    assert p.side and p.subject == "prop-w-1"
    choose(control(w, "side"), "")
    assert not picture(w).HasField("side")


def test_angle_dutch_enables_the_tilt(window):
    w = window
    choose(control(w, "framing.angle"), "dutch")
    assert control(w, "framing.dutch_tilt").isEnabled()


def test_previous_and_next_in_board_order(window):
    w = window
    w.panel.step.emit(1)
    assert w.panel.sid == "annotation-w-2"
    w.panel.step.emit(1)
    w.panel.step.emit(1)  # the last stays
    assert w.panel.sid == "annotation-w-3"
    w.panel.step.emit(-1)
    assert w.panel.sid == "annotation-w-2"


def test_the_writers_change_shows(window):
    w = window
    as_writer(w.root, "size", "annotation-w-1", "extreme long")
    w.check_live()
    assert control(w, "framing.size").currentData() == "extreme long"
    assert ("annotation-w-1", True) in w.queue.wanted


def test_the_queues_news_reach_the_panel(window):
    w = window
    w.panel.mark("annotation-w-1", "drawing")
    assert w.panel.mark_label.text() == "drawing…"
    w.panel.drawn("annotation-w-1", ["sem luz"])
    assert w.panel.mark_label.text() == "" and "sem luz" in w.panel.warnings.text()
    w.panel.mark("annotation-w-2", "drawing")  # another shot: nothing here
    assert w.panel.mark_label.text() == ""


def test_a_removed_shot_leaves_the_panel(window):
    w = window
    as_writer(w.root, "remove", "annotation-w-1")
    w.check_live()
    assert w.panel.sid is None and not w.panel.split.isVisibleTo(w.panel)


def test_the_queue_puts_the_panels_shot_first(qt, tmp_path):
    from storyboarder.drawqueue import DrawQueue
    q = DrawQueue.__new__(DrawQueue)
    import threading
    q.cond, q.waiting = threading.Condition(), {}
    for sid in ("a", "b", "c"):
        q.want({"id": sid})
    q.want({"id": "c", "v": 2}, first=True)
    assert list(q.waiting) == ["c", "a", "b"] and q.waiting["c"]["v"] == 2


def test_an_empty_field_says_what_the_drawing_uses(window):
    w = window
    angle = control(w, "framing.angle")
    assert angle.currentIndex() == 0 and angle.itemText(0) == "— in use: eye level"
    assert control(w, "lens.focal_length").placeholderText() == "in use: 35"
    side = control(w, "side")
    assert side.itemText(side.findData("three_quarter")) == "three quarter"
