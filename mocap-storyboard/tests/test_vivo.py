"""The Blender kept open (fast-preview/2), with a stand-in for Blender that speaks its protocol."""
import os
import sys
import textwrap
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
if not hasattr(mc, "film_tables"):
    pytest.skip("needs a mocap-contracts with the film's tables", allow_module_level=True)

import storyboard as engine  # noqa: E402

FAKE = textwrap.dedent('''
    import json, os, sys
    log, died = sys.argv[1], sys.argv[2]
    print("Blender 5.2.2 (a line of its own)", flush=True)
    print("\\x1eANSWER " + json.dumps({"ok": True, "ready": True}), flush=True)
    for line in sys.stdin:
        if not line.strip():
            break
        r = json.loads(line)
        open(log, "a").write(json.dumps(r) + "\\n")
        if r["script"] == "morre.py" and not os.path.exists(died):
            open(died, "w").close()
            os._exit(3)
        print("rendering...", flush=True)
        reply = {"ok": False, "error": "it broke"} if r["script"] == "erro.py" else {"ok": True, "kept": bool(r["blend"])}
        print("\\x1eANSWER " + json.dumps(reply), flush=True)
''')


@pytest.fixture
def vivo(tmp_path, monkeypatch):
    fake = tmp_path / "fake_blender.py"
    fake.write_text(FAKE)
    log, died = tmp_path / "log.jsonl", tmp_path / "died"
    monkeypatch.setattr(engine.Vivo, "command", lambda self: [sys.executable, str(fake), str(log), str(died)])
    v = engine.Vivo()
    yield v, log
    v.close()


def requests(log):
    import json
    return [json.loads(x) for x in log.read_text().splitlines()]


def test_one_blender_for_many_requests(vivo):
    v, log = vivo
    v.run("monta_quadro.py", ["a.json", "board", "a.blend"])
    first = v.proc.pid
    v.run("traco_blender.py", ["out"], "a.blend")
    assert v.proc.pid == first
    assert requests(log) == [{"script": "monta_quadro.py", "args": ["a.json", "board", "a.blend"], "blend": None},
                             {"script": "traco_blender.py", "args": ["out"], "blend": "a.blend"}]


def test_a_blender_that_dies_is_started_again_and_asked_once_more(vivo):
    v, log = vivo
    v.run("monta_quadro.py", ["a.json", "board", "a.blend"])
    first = v.proc.pid
    v.run("morre.py", [])
    assert v.proc.pid != first
    assert [r["script"] for r in requests(log)] == ["monta_quadro.py", "morre.py", "morre.py"]


def test_an_error_in_the_script_is_raised_and_blender_stays(vivo):
    v, _log = vivo
    v.run("monta_quadro.py", [])
    first = v.proc.pid
    with pytest.raises(RuntimeError, match="it broke"):
        v.run("erro.py", [])
    v.run("monta_quadro.py", [])
    assert v.proc.pid == first


def test_it_tells_whether_the_open_scene_was_used(vivo):
    v, _log = vivo
    v.run("monta_quadro.py", ["a.json", "board", "a.blend"])
    assert v.kept is False
    v.run("traco_blender.py", ["out"], "a.blend")
    assert v.kept is True


def test_close_ends_it(vivo):
    v, _log = vivo
    v.run("monta_quadro.py", [])
    v.close()
    assert v.proc.poll() == 0


def test_the_ink_starts_from_the_same_randomness_each_time():
    import traco_svg
    traco_svg.rng.normal(size=5)
    before = traco_svg.np.random.default_rng(4).normal(size=3)
    traco_svg.rng = traco_svg.np.random.default_rng(99)
    with pytest.raises(SystemExit):  # stops at its arguments, after starting the randomness again
        traco_svg.main(["--nao-existe"])
    assert (traco_svg.rng.normal(size=3) == before).all()
