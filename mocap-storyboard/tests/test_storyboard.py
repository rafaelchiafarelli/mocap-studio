"""What is drawn again and what isn't, with Blender and the tracer replaced by stand-ins."""
import json
import os
import sys
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
if not hasattr(mc, "film_tables"):
    pytest.skip("needs a mocap-contracts with the film's tables", allow_module_level=True)

import storyboard as engine  # noqa: E402


def shot(**changes):
    return {"id": "annotation-w-1", "nome": "1 S1", "arquivo": "1_S1", "cena": "1", "trecho": "", "descricao": "", "avisos": ["do plano"],
            "movimento": "static", "tamanho": "medium", "objetos": [{"peca": {"arquivo": "pecas/x.blend"}}]} | changes


@pytest.fixture(params=["file", "table"])
def board(tmp_path, monkeypatch, request):
    """run(shot) -> what was done; the state is read anew each time, as in another run."""
    b = tmp_path / "storyboard"
    for d in ("cenas", "quadros", "pecas"):
        (b / d).mkdir(parents=True)
    (b / "pecas" / "x.blend").write_text("piece")
    made = iter(range(10**6))

    def blender(*args, script, tail):
        if script == "monta_quadro.py":
            Path(tail[2]).write_text(f"scene {next(made)}")
            Path(tail[0]).with_suffix(".avisos.json").write_text('["da cena"]')

    def trace(cmd, **_):
        Path(cmd[3]).write_text("svg")

    monkeypatch.setattr(engine, "blender", blender)
    monkeypatch.setattr(engine, "path_for_blender", str)
    monkeypatch.setattr(engine, "BLENDER", "blender")
    monkeypatch.setattr(engine.subprocess, "run", trace)
    monkeypatch.setitem(sys.modules, "resvg_py", types.SimpleNamespace(svg_to_bytes=lambda svg_path: b"png"))
    state = (lambda: engine.StateFile(b)) if request.param == "file" else lambda: engine.StateTable(tmp_path / "workflow.sqlite")
    board = types.SimpleNamespace(root=b, state=state, warnings=[])

    def run(s, everything=False):
        board.warnings, done = engine.draw(s, b, state(), everything)
        return done
    board.run = run
    return board


def test_only_what_changed_is_done_again(board):
    assert board.run(shot()) == ["montado", "desenhado"]
    assert board.warnings == ["do plano", "da cena"]
    assert board.run(shot()) == [] and board.warnings == ["do plano", "da cena"]
    assert board.run(shot(descricao="outra", trecho="texto", nome="1 S9", avisos=[])) == []  # words, not picture
    assert board.run(shot(descricao="a nave treme")) == ["desenhado"]
    assert board.run(shot(descricao="a nave treme", tamanho="long")) == ["montado", "desenhado"]
    (board.root / "pecas" / "x.blend").write_text("another piece")
    assert board.run(shot(descricao="a nave treme", tamanho="long")) == ["montado", "desenhado"]
    (board.root / "quadros" / "1_S1.svg").unlink()
    assert board.run(shot(descricao="a nave treme", tamanho="long")) == ["desenhado"]
    assert board.run(shot(descricao="a nave treme", tamanho="long"), everything=True) == ["montado", "desenhado"]


def test_the_same_number_written_two_ways(board):
    board.run(shot(lente=31, luzes=[{"em": [0, 1, 0.5]}]))
    assert board.run(shot(lente=31.0, luzes=[{"em": [0.0, 1.0, 0.5]}])) == []
    assert board.run(shot(lente=32, luzes=[{"em": [0, 1, 0.5]}])) == ["montado", "desenhado"]


def test_a_scene_with_no_record_is_kept(board):
    blend = board.root / "cenas" / "1_S1.blend"
    blend.write_text("whose?")
    assert board.run(shot()) == ["desenhado"] and "não tem registro" in board.warnings[1]
    assert blend.read_text() == "whose?"


def test_a_scene_edited_by_hand_is_kept(board):
    board.run(shot())
    blend = board.root / "cenas" / "1_S1.blend"
    blend.write_text("by hand")
    assert board.run(shot()) == ["desenhado"] and "editado à mão: mantido como está" in board.warnings[1]
    assert board.run(shot()) == [] and "mudou" not in " ".join(board.warnings)
    assert board.run(shot(tamanho="long")) == [] and "mas o plano mudou" in board.warnings[1]
    assert board.run(shot(tamanho="long"), everything=True) == ["desenhado"]
    assert "mas o plano mudou" in board.warnings[1] and blend.read_text() == "by hand"
    d = board.state().read("annotation-w-1")
    assert d.edited_by_hand == mc.Flag.Value("FLAG_ON") and d.blend == "storyboard/cenas/1_S1.blend"
    blend.unlink()  # thrown away: made again from the shot
    assert board.run(shot(tamanho="long")) == ["montado", "desenhado"] and "à mão" not in " ".join(board.warnings)


def stop_after_recording(m):
    """The next run stops after recording the new scene and before the scene takes its name."""
    for kind in (engine.StateFile, engine.StateTable):
        def stop(self, drawing, keep=kind.keep):
            keep(self, drawing)
            raise KeyboardInterrupt
        m.setattr(kind, "keep", stop)


def test_a_run_cut_short_does_not_look_like_a_hand_edit(board, monkeypatch):
    board.run(shot())
    blend = board.root / "cenas" / "1_S1.blend"
    first = blend.read_text()
    with monkeypatch.context() as m:
        stop_after_recording(m)
        with pytest.raises(KeyboardInterrupt):
            board.run(shot(tamanho="long"))
    assert blend.read_text() == first
    assert board.run(shot(tamanho="long")) == ["desenhado"] and "à mão" not in " ".join(board.warnings)
    assert blend.read_text() != first and not list(blend.parent.glob("*.montando.blend"))
    assert board.run(shot(tamanho="long")) == []


def test_a_scene_edited_after_a_run_cut_short_is_kept(board, monkeypatch):
    board.run(shot())
    blend = board.root / "cenas" / "1_S1.blend"
    with monkeypatch.context() as m:
        stop_after_recording(m)
        with pytest.raises(KeyboardInterrupt):
            board.run(shot(tamanho="long"))
    blend.write_text("by hand")
    board.run(shot(tamanho="long"))
    assert blend.read_text() == "by hand" and "editado à mão" in " ".join(board.warnings)


def test_estado_json_is_readable(board):
    board.run(shot())
    f = board.root / "estado.json"
    if f.exists():
        assert json.loads(f.read_text(encoding="utf-8"))["annotation-w-1"]["warnings"] == ["da cena"]


def test_what_is_out_of_date_is_known_without_drawing(board):
    state = board.state()
    assert engine.stale(shot(), board.root, state) == ["no drawing"]
    board.run(shot())
    assert engine.stale(shot(), board.root, board.state()) == []
    assert engine.stale(shot(tamanho="long"), board.root, board.state()) == ["shot"]
    (board.root / "quadros" / "1_S1.png").unlink()
    assert engine.stale(shot(), board.root, board.state()) == ["1_S1.png"]


def test_a_scene_edited_by_hand_is_out_of_date_only_for_its_lines(board):
    board.run(shot())
    (board.root / "cenas" / "1_S1.blend").write_text("by hand")
    assert engine.stale(shot(tamanho="long"), board.root, board.state()) == ["scene"]
    board.run(shot(tamanho="long"))
    assert engine.stale(shot(tamanho="long"), board.root, board.state()) == []
