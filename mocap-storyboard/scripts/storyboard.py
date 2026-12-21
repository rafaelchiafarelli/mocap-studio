"""The film's storyboard from the shots marked in the writer. No AI, no tokens.

python3 storyboard.py <film root> [--cena 1 ...] [--tudo]

For each shot annotation: storyboard/cenas/<scene>_S<n>.blend, then
storyboard/quadros/<scene>_S<n>.svg and .png, and storyboard/storyboard.html
with all of them in story order. Only what changed is redone (--tudo: all).
A .blend edited by hand is never rebuilt: it is only drawn again.
Never writes outside <film root>/storyboard/.
"""
import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parents[1] / "mocap-contracts"))
sys.path[:0] = [str(HERE), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
BLENDER = os.environ.get("BLENDER", "/mnt/g/mocap-studio-downloads/apps/blender/5.2.2/blender-5.2.2-windows-x64/blender.exe")
import planos  # noqa: E402  (needs the contracts on the path)


def path_for_blender(p):
    if not BLENDER.endswith(".exe"):
        return str(p)
    return subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True, check=True).stdout.strip()


def blender(*args, script, tail):
    cmd = [BLENDER, "-b", *args, "--factory-startup", "--python-exit-code", "1", "--python", path_for_blender(HERE / script), "--", *tail]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd=HERE if not BLENDER.endswith(".exe") else "/mnt/c")
    if r.returncode:
        raise RuntimeError("\n".join((r.stdout + r.stderr).splitlines()[-12:]))


def digest(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else str(p).encode())
    return h.hexdigest()


def pieces_of(shot, board):
    found = re.findall(r'"arquivo": "([^"]+\.blend)"', json.dumps(shot, ensure_ascii=False))
    return [board / f for f in sorted(set(found)) if (board / f).exists()]


def draw(shot, board, old, everything, keep):
    """Returns (record, warnings, what was done)."""
    name = shot["arquivo"]
    blend, svg = board / "cenas" / f"{name}.blend", board / "quadros" / f"{name}.svg"
    warn, done = list(shot["avisos"]), []
    spec = digest(json.dumps(shot, sort_keys=True), HERE / "monta_quadro.py")
    by_hand = blend.exists() and digest(blend) != old.get("blend")
    with tempfile.TemporaryDirectory(prefix="quadro_") as tmp:
        tmp = Path(tmp)
        if by_hand:
            warn.append("o .blend foi editado à mão: mantido como está" +
                        (", mas o plano mudou no writer" if old.get("plano") != spec else ""))
            warn += old.get("avisos_da_cena", [])
            scene_warn = old.get("avisos_da_cena", [])
            spec = old.get("plano")
        elif everything or not blend.exists() or old.get("plano") != spec:
            f, new = tmp / "plano.json", blend.with_name(name + ".montando.blend")
            f.write_text(json.dumps(shot, ensure_ascii=False), encoding="utf-8")
            blender(script="monta_quadro.py", tail=[path_for_blender(f), path_for_blender(board), path_for_blender(blend.parent) + ("\\" if BLENDER.endswith(".exe") else "/") + new.name])
            scene_warn = json.loads((tmp / "plano.avisos.json").read_text(encoding="utf-8"))
            warn += scene_warn
            done.append("montado")
            # recorded before it takes its name: a run cut short must not make it look edited by hand
            old = {"plano": spec, "blend": digest(new), "avisos_da_cena": scene_warn}
            keep(name, old)
            new.replace(blend)
        else:
            scene_warn = old.get("avisos_da_cena", [])
            warn += scene_warn
        tremor = bool(re.search(r"\btrem|\bshak", planos.plain(shot["descricao"])))
        drawing = digest(blend, *pieces_of(shot, board), HERE / "traco_blender.py", HERE / "traco_svg.py", shot["movimento"], tremor)
        if everything or not svg.exists() or old.get("traco") != drawing:
            blender(path_for_blender(blend), script="traco_blender.py", tail=[path_for_blender(tmp)])
            cmd = [sys.executable, str(HERE / "traco_svg.py"), str(tmp), str(svg), "--camera", shot["movimento"]]
            subprocess.run(cmd + (["--tremor", "personagens"] if tremor else []), check=True, capture_output=True, text=True)
            import resvg_py
            svg.with_suffix(".png").write_bytes(bytes(resvg_py.svg_to_bytes(svg_path=str(svg))))
            done.append("desenhado")
    # a hand-edited scene keeps its old digest, so it stays recognised as one
    return {"plano": spec, "blend": old.get("blend") if by_hand else digest(blend), "traco": drawing, "avisos_da_cena": scene_warn}, warn, done


def sheet(shots, notes, film, board):
    e = html.escape
    out = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Storyboard</title><style>'
           "body{background:#15161c;color:#dfe3ea;font:16px/1.45 system-ui,sans-serif;margin:32px auto;max-width:1400px;padding:0 20px}"
           "main{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:28px}h2{grid-column:1/-1;margin:20px 0 0}"
           "figure{margin:0}img{width:100%;display:block;border:2px solid #000}q{font-style:italic}small{color:#9aa3b2;display:block}"
           ".a{color:#f2a63b}</style><h1>Storyboard</h1><main>"]
    scene = None
    for s in shots:
        if s["cena"] != scene:
            scene = s["cena"]
            entry = film.scenes.get(scene)
            out.append(f"<h2>Cena {e(scene)} — {e(entry.int_ext + ' ' + entry.location if entry else '')}</h2>")
        v = board / "quadros" / f"{s['arquivo']}.svg"
        img = f'<img src="quadros/{e(v.name)}?{int(v.stat().st_mtime)}" alt="{e(s["nome"])}">' if v.exists() else ""
        data = " · ".join(x for x in (s["tamanho"], s["angulo"], s["movimento"] if s["movimento"] != "static" else "", s["luz"] or "") if x)
        out.append(f'<figure>{img}<figcaption><b>{e(s["nome"])}</b> <small>{e(data)}</small>'
                   + (f'<q>{e(s["trecho"])}</q> ' if s["trecho"] else "") + e(s["descricao"])
                   + "".join(f'<small class="a">⚠ {e(w)}</small>' for w in notes[s["arquivo"]]) + "</figcaption></figure>")
    (board / "storyboard.html").write_text("\n".join(out) + "</main></html>\n", encoding="utf-8")


def main():
    a = argparse.ArgumentParser(description="Storyboard a partir dos planos marcados no writer")
    a.add_argument("filme")
    a.add_argument("--cena", nargs="*")
    a.add_argument("--tudo", action="store_true")
    a = a.parse_args()
    film = planos.Film(a.filme)
    board = film.root / "storyboard"
    (board / "quadros").mkdir(parents=True, exist_ok=True)
    (board / "cenas").mkdir(exist_ok=True)
    shots = planos.shots(film)
    for p in film.problems:
        print("PROBLEMA:", p)
    if not shots:
        print("Nenhum plano marcado. No writer: selecione um trecho, Ctrl+Shift+A, tipo Shot, OK.")
        return 0
    f = board / "estado.json"
    state = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    todo = [s for s in shots if not a.cena or s["cena"] in a.cena]
    notes, bad = {s["arquivo"]: s["avisos"] for s in shots}, 0

    lock = threading.Lock()

    def keep(name, record):
        with lock:
            state[name] = record
            new = f.with_suffix(".novo")
            new.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
            new.replace(f)

    def one(s):
        try:
            record, warn, done = draw(s, board, state.get(s["arquivo"], {}), a.tudo, keep)
            keep(s["arquivo"], record)
            return record, warn, done
        except (RuntimeError, subprocess.CalledProcessError) as e:
            return None, [f"não foi desenhado: {getattr(e, 'stderr', None) or e}"], []

    with ThreadPoolExecutor(3) as pool:
        for s, (record, warn, done) in zip(todo, pool.map(one, todo)):
            notes[s["arquivo"]] = warn
            bad += not record
            print(f"{s['nome']}: {' e '.join(done) or ('ERRO' if not record else 'sem mudança')}", flush=True)
            for w in warn:
                print("   aviso:", w)
    sheet(shots, notes, film, board)
    print("Pronto:", path_for_blender(board / "storyboard.html"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
