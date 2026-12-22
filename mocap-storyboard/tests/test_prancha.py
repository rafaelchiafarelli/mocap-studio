"""The Board tab (storyboarder-ui shell/4), off screen, on a neutral film with three shots in two scenes."""
import pytest
from qt_ajuda import qt  # noqa: F401

import filme_neutro
import mocap_contracts as mc
import planos
from mocap_contracts import db
from storyboarder import app as sb, film as films


@pytest.fixture
def window(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(sb.QMessageBox, "information", lambda *a: None)
    root = filme_neutro.make(tmp_path / "f", three=True)
    w = sb.MainWindow()
    w.open_film(root)
    w.queue.close()  # no drawing in these tests
    return w


def cards(w, scene):
    row = w.board.rows[scene]
    return [row.item(i).text().split("\n")[0] for i in range(row.count())]


def test_scenes_in_story_order_with_their_cards(window):
    w = window
    assert list(w.board.rows) == ["1", "2"]
    assert cards(w, "1") == ["1 S1", "1 S2"] and cards(w, "2") == ["2 S1"]
    assert [t.text() for t in w.board.titles.values()] == ["Scene 1 — INT. OFICINA", "Scene 2 — EXT. RUA"]
    first = w.board.rows["1"].item(0).text().split("\n")
    assert first[1] == "medium · eye level · 35 mm"


def test_marks_follow_the_queue(window):
    b = window.board
    b.mark("annotation-w-2", "drawing")
    assert "drawing…" in b.items["annotation-w-2"].text()
    b.mark("annotation-w-2", "failed", "Blender broke")
    assert "not drawn: Blender broke" in b.items["annotation-w-2"].text()
    b.drawn("annotation-w-2", ["da cena"])
    assert "⚠ da cena" in b.items["annotation-w-2"].text() and "not drawn" not in b.items["annotation-w-2"].text()


def test_a_drag_writes_the_order_and_the_engine_follows(window):
    w = window
    w.board.rows["1"].reordered.emit("1", ["annotation-w-2", "annotation-w-1"])
    assert cards(w, "1") == ["1 S2", "1 S1"]
    with db.snapshot(w.film.database) as d:
        assert [d.shot_pictures.read(f"annotation-w-{n}").order for n in (2, 1)] == [1, 2]
    assert [s["nome"] for s in planos.shots(planos.open_film(w.film.root))][:2] == ["1 S2", "1 S1"]


def test_a_drag_against_a_change_of_the_writer_reads_the_board_again(window, monkeypatch):
    w = window
    monkeypatch.setattr(films, "reorder", lambda film, ids: (_ for _ in ()).throw(films_stale()))
    w.board.rows["1"].reordered.emit("1", ["annotation-w-2", "annotation-w-1"])
    assert cards(w, "1") == ["1 S1", "1 S2"]


def films_stale():
    from mocap_contracts.errors import StaleRecord
    return StaleRecord("changed")


def test_double_click_opens_the_panel(window):
    w = window
    w.board.open_shot.emit("annotation-w-3")
    assert w.tabs.currentWidget() is w.panel and w.panel.sid == "annotation-w-3" and "2 S1" in w.panel.title.text()


def test_the_scene_asked_by_the_writer_is_shown(qt, tmp_path):
    root = filme_neutro.make(tmp_path / "f", three=True)
    w = sb.MainWindow()
    shown = []
    w.board.show_scene = shown.append
    w.open_film(root, "2")
    assert shown == ["2"]


def test_a_scene_with_no_shot_says_how_to_mark_one(qt, tmp_path):
    root = filme_neutro.make(tmp_path / "f", three=True)
    with db.open(root / "workflow.sqlite", program="writer") as d, d.group():
        d.shot_marks.delete("annotation-w-3", seen=d.shot_marks.read("annotation-w-3"))
    w = sb.MainWindow()
    w.open_film(root)
    assert "2" not in w.board.rows and "2" in w.board.titles


def test_zoom_changes_the_cards(window):
    b = window.board
    b.zoom.setValue(400)
    assert b.rows["1"].iconSize().width() == 400


def test_dropping_a_card_puts_it_where_it_fell(window, monkeypatch):
    row = window.board.rows["1"]
    got = []
    row.reordered.connect(lambda scene, ids: got.append((scene, ids)))
    row.setCurrentRow(1)  # 1 S2 dragged onto 1 S1
    monkeypatch.setattr(row, "indexAt", lambda point: row.indexFromItem(row.item(0)))

    class Drop:
        def position(self):
            from PySide6.QtCore import QPointF
            return QPointF(1, 1)

        def setDropAction(self, a):
            self.action = a

        def accept(self):
            self.accepted = True

    e = Drop()
    row.dropEvent(e)
    assert got == [("1", ["annotation-w-2", "annotation-w-1"])] and e.accepted
