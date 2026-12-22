"""The drawing queue (storyboarder-ui shell/3), with the engine's drawing replaced by a stand-in."""
import threading
import time

import pytest
from qt_ajuda import app, qt  # noqa: F401

import storyboard as engine
from storyboarder import drawqueue


def wait(cond, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        app().processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return False


@pytest.fixture
def q(qt, monkeypatch, tmp_path):
    drawn_by_engine, gate = [], threading.Event()
    gate.set()
    up_to_date = set()

    def draw(shot, board, state, everything):
        gate.wait(5)
        if shot.get("falha"):
            raise RuntimeError("Blender broke")
        drawn_by_engine.append((shot["id"], shot["tamanho"]))
        up_to_date.add((shot["id"], shot["tamanho"]))
        return list(shot["avisos"]) + ["da cena"], ["desenhado"]

    monkeypatch.setattr(engine, "draw", draw)
    monkeypatch.setattr(engine, "stale", lambda shot, board, state: [] if (shot["id"], shot["tamanho"]) in up_to_date else ["shot"])
    monkeypatch.setattr(engine, "Vivo", lambda: type("V", (), {"close": lambda self: None})())
    queue = drawqueue.DrawQueue(tmp_path, None)
    seen = []
    queue.drawing.connect(lambda sid: seen.append(("drawing", sid)))
    queue.drawn.connect(lambda sid, w: seen.append(("drawn", sid, w)))
    queue.failed.connect(lambda sid, why: seen.append(("failed", sid, why)))
    queue.engine_log, queue.gate, queue.seen = drawn_by_engine, gate, seen
    yield queue
    gate.set()
    queue.close()


def shot(sid, size="medium", **more):
    return {"id": sid, "nome": sid, "tamanho": size, "avisos": []} | more


def test_shots_are_drawn_in_the_order_wanted(q):
    for s in ("a", "b", "c"):
        q.want(shot(s))
    assert wait(lambda: len(q.seen) == 6)
    assert [x[:2] for x in q.seen] == [("drawing", "a"), ("drawn", "a"), ("drawing", "b"), ("drawn", "b"), ("drawing", "c"), ("drawn", "c")]
    assert q.seen[1][2] == ["da cena"]


def test_a_newer_change_replaces_the_one_still_waiting(q):
    q.gate.clear()  # the first shot is being drawn, the others wait
    q.want(shot("a"))
    assert wait(lambda: q.pending() == ["a"])
    q.want(shot("b", "close-up"))
    q.want(shot("b", "long"))
    q.want(shot("b", "insert"))
    assert q.pending() == ["a", "b"]
    q.gate.set()
    assert wait(lambda: not q.pending() and len(q.engine_log) == 2)
    assert q.engine_log == [("a", "medium"), ("b", "insert")]


def test_wanting_never_waits_for_the_drawing(q):
    q.gate.clear()
    q.want(shot("a"))
    start = time.perf_counter()
    for i in range(50):
        q.want(shot(f"x{i}"))
    assert time.perf_counter() - start < 0.5
    q.gate.set()


def test_a_failure_is_said_and_the_next_shot_is_drawn(q):
    q.want(shot("a", falha=True))
    q.want(shot("b"))
    assert wait(lambda: any(x[:2] == ("drawn", "b") for x in q.seen))
    assert ("failed", "a", "Blender broke") in q.seen


def test_nothing_is_drawn_again_when_nothing_changed(q):
    q.want(shot("a"))
    assert wait(lambda: any(x[0] == "drawn" for x in q.seen))  # its signal arrived
    q.seen.clear()
    q.want(shot("a"))
    assert wait(lambda: q.seen)
    assert q.seen == [("drawn", "a", [])] and len(q.engine_log) == 1


def test_close_stops_it(q):
    q.close()
    assert not q.thread.is_alive()
