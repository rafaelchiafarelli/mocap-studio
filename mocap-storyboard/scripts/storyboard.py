"""The film's storyboard from its shots. No AI, no tokens.

python storyboard.py <film root> [--cena 1 ...] [--tudo] [--vivo]

For each shot: storyboard/cenas/<scene>_S<n>.blend, then
storyboard/quadros/<scene>_S<n>.svg and .png, and storyboard/storyboard.html
with all of them in story order. Only what changed is redone (--tudo: all).
A .blend edited by hand is never rebuilt: it is only drawn again.
Never writes outside <film root>/storyboard/, but for the drawings' records in
the film's database; a film with no database yet has them in estado.json.
Runs on Windows; from WSL only while the film has no database.
--vivo: one Blender kept open for the whole run (blender_vivo.py) and the ink
in this process, instead of new ones for each panel (storyboarder-ui
fast-preview/2); the drawings are the same.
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
WINDOWS = os.name == "nt"
BLENDER = os.environ.get("BLENDER", ("G:/" if WINDOWS else "/mnt/g/") + "mocap-studio-downloads/apps/blender/5.2.2/blender-5.2.2-windows-x64/blender.exe")
import mocap_contracts as mc  # noqa: E402  (needs the contracts on the path)
from mocap_contracts import db  # noqa: E402
from mocap_contracts.storyboard import outdated  # noqa: E402

import planos  # noqa: E402


def path_for_blender(p):
    if WINDOWS or not BLENDER.endswith(".exe"):
        return str(p)
    return subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True, check=True).stdout.strip()


class Vivo:
    """One Blender kept open (blender_vivo.py), one request at a time. A Blender
    that died is started again and the request sent once more."""

    ANSWER = "\x1eANSWER "

    def __init__(self):
        self.lock, self.proc = threading.Lock(), None

    def command(self):
        return [BLENDER, "-b", "--factory-startup", "--python", path_for_blender(HERE / "blender_vivo.py")]

    def start(self):
        self.proc = subprocess.Popen(self.command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, encoding="utf-8", errors="replace", bufsize=1,
                                     cwd="/mnt/c" if not WINDOWS and BLENDER.endswith(".exe") else HERE)
        self.lines = []
        if self.reply() is None:
            raise RuntimeError("o Blender não abriu: " + "".join(self.lines[-12:]))

    def reply(self):
        """The next answer, or None if Blender closed; what it printed besides is kept for errors."""
        for line in self.proc.stdout:
            if line.startswith(self.ANSWER):
                return json.loads(line[len(self.ANSWER):])
            self.lines = (self.lines + [line])[-40:]
        return None

    def run(self, script, tail, blend=None):
        request = json.dumps({"script": script, "args": tail, "blend": blend}) + "\n"  # ASCII: the pipe may not be UTF-8
        with self.lock:
            for attempt in (1, 2):
                if self.proc is None or self.proc.poll() is not None:
                    self.start()
                try:
                    self.proc.stdin.write(request)
                    self.proc.stdin.flush()
                    got = self.reply()
                except OSError:
                    got = None
                if got is not None:
                    break
                self.proc = None  # it died: once more, in a new one
            if got is None:
                raise RuntimeError("o Blender fechou duas vezes: " + "".join(self.lines[-12:]))
            if not got["ok"]:
                raise RuntimeError(got["error"])
            self.kept = got.get("kept", False)

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.stdin.write("\n")
            self.proc.stdin.flush()
            self.proc.wait(30)


VIVO = None  # a Vivo when the run asked for it (--vivo)
INK = threading.Lock()


def blender(*args, script, tail):
    if VIVO:
        return VIVO.run(script, tail, args[0] if args else None)
    cmd = [BLENDER, "-b", *args, "--factory-startup", "--python-exit-code", "1", "--python", path_for_blender(HERE / script), "--", *tail]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd="/mnt/c" if not WINDOWS and BLENDER.endswith(".exe") else HERE)
    if r.returncode:
        raise RuntimeError("\n".join((r.stdout + r.stderr).splitlines()[-12:]))


def digest(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else str(p).encode())
    return h.hexdigest()


def same_numbers(x):
    """31 and 31.0 are one value: pecas.json has the first, the database the second."""
    if isinstance(x, dict):
        return {k: same_numbers(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [same_numbers(v) for v in x]
    return float(x) if isinstance(x, int) and not isinstance(x, bool) else x


def pieces_of(shot, board):
    found = re.findall(r'"arquivo": "([^"]+\.blend)"', json.dumps(shot, ensure_ascii=False))
    return [board / f for f in sorted(set(found)) if (board / f).exists()]


class StateFile:
    """The drawings' records of a film with no database: storyboard/estado.json."""

    def __init__(self, board):
        self.path, self.lock = board / "estado.json", threading.Lock()
        found = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.known = {k: mc.from_json(mc.Drawing, json.dumps(v)) for k, v in found.items()}

    def read(self, shot):
        return self.known.get(shot)

    def keep(self, drawing):
        with self.lock:
            self.known[drawing.shot] = drawing
            new = self.path.with_suffix(".novo")
            new.write_text(json.dumps({k: json.loads(mc.to_json(v)) for k, v in self.known.items()}, indent=1, ensure_ascii=False), encoding="utf-8")
            new.replace(self.path)


class StateTable:
    """The drawings' records in the film's database. Opened for each use: the panels are made in several threads."""

    def __init__(self, path):
        self.path = path

    def read(self, shot):
        with db.open(self.path, program="storyboarder") as d:
            return d.drawings.read(shot)

    def keep(self, drawing):
        with db.open(self.path, program="storyboarder") as d, d.group():
            seen = d.drawings.read(drawing.shot)
            d.drawings.update(drawing, seen=seen) if seen else d.drawings.create(drawing)


def builds(name):
    """Whether an input of a drawing changes the scene itself, not only its lines."""
    return name in ("shot", "builder") or name.startswith("piece:")


def tremor_of(shot):
    return bool(re.search(r"\btrem|\bshak", planos.plain(shot["descricao"])))


def inputs(shot, board):
    """What a shot's drawing is made from, as name -> hash, but for the scene's own file."""
    in_film = lambda p: p.relative_to(board.parent).as_posix()
    seen_in_it = {k: v for k, v in shot.items() if k not in ("nome", "trecho", "descricao", "avisos")}
    now = {"shot": digest(json.dumps(same_numbers(seen_in_it), sort_keys=True)), "builder": digest(HERE / "monta_quadro.py"),
           "lines": digest(HERE / "traco_blender.py", HERE / "traco_svg.py"), "motion": digest(shot["movimento"], tremor_of(shot))}
    return now | {f"piece:{in_film(p)}": digest(p) for p in pieces_of(shot, board)}


def stale(shot, board, state):
    """What would make draw() do something for this shot, without drawing: empty if
    nothing (storyboarder-ui shell/3). The same rules as draw(): a scene edited by
    hand keeps what it was built from."""
    name = shot["arquivo"]
    blend, svg = board / "cenas" / f"{name}.blend", board / "quadros" / f"{name}.svg"
    old = state.read(shot["id"])
    if old is None:
        return ["no drawing"]
    missing = [p.name for p in (blend, svg, svg.with_suffix(".png")) if not p.exists()]
    if missing:
        return missing
    now = inputs(shot, board)
    now["scene"] = digest(blend)
    if now["scene"] != old.blend_hash:  # edited by hand
        for k in ("shot", "builder"):
            now.pop(k)
            if k in old.inputs:
                now[k] = old.inputs[k]
    return outdated(old, now)


def draw(shot, board, state, everything):
    """Returns (warnings, what was done)."""
    name = shot["arquivo"]
    blend, svg = board / "cenas" / f"{name}.blend", board / "quadros" / f"{name}.svg"
    png = svg.with_suffix(".png")
    in_film = lambda p: p.relative_to(board.parent).as_posix()
    warn, done = list(shot["avisos"]), []
    old = state.read(shot["id"]) or mc.Drawing(shot=shot["id"])
    tremor = tremor_of(shot)
    now = inputs(shot, board)
    made = blend.with_name(name + ".montando.blend")
    if made.exists():  # a run cut short: its scene takes the name now, if the one there is still the one it saw
        if digest(made) == old.blend_hash and (not blend.exists() or digest(blend) == old.inputs.get("scene")):
            made.replace(blend)
        else:
            made.unlink()
    by_hand = blend.exists() and digest(blend) != old.blend_hash
    new = mc.Drawing(shot=shot["id"], blend=in_film(blend), svg=in_film(svg), png=in_film(png), warnings=old.warnings,
                     edited_by_hand=mc.Flag.Value("FLAG_ON" if by_hand else "FLAG_OFF"))
    if old.HasField("blend_hash"):
        new.blend_hash = old.blend_hash  # a hand-edited scene keeps it, so it stays recognised as one
    with tempfile.TemporaryDirectory(prefix="quadro_") as tmp:
        tmp = Path(tmp)
        if by_hand:
            if old.HasField("blend_hash"):
                changed = old.inputs.get("shot") != now["shot"]
                warn.append("o .blend foi editado à mão: mantido como está" + (", mas o plano mudou" if changed else ""))
            else:
                warn.append("o .blend já existia e não tem registro: mantido como está; apague-o para montar de novo")
            for k in ("shot", "builder"):  # still what the scene was built from
                now.pop(k)
                if k in old.inputs:
                    now[k] = old.inputs[k]
        elif everything or not blend.exists() or any(map(builds, outdated(old, now))):
            f = tmp / "plano.json"
            f.write_text(json.dumps(shot, ensure_ascii=False), encoding="utf-8")
            blender(script="monta_quadro.py", tail=[path_for_blender(f), path_for_blender(board), path_for_blender(blend.parent) + ("\\" if BLENDER.endswith(".exe") else "/") + made.name])
            del new.warnings[:]
            new.warnings.extend(json.loads((tmp / "plano.avisos.json").read_text(encoding="utf-8")))
            done.append("montado")
            # recorded before it takes its name: a run cut short must not make it look edited by hand
            new.blend_hash = digest(made)
            new.inputs.update({k: v for k, v in now.items() if builds(k)})
            if blend.exists():
                new.inputs["scene"] = digest(blend)
            state.keep(new)
            made.replace(blend)
        warn += new.warnings
        now["scene"] = digest(blend)
        if everything or done or not svg.exists() or not png.exists() or outdated(old, now):
            blender(path_for_blender(blend), script="traco_blender.py", tail=[path_for_blender(tmp)])
            ink = [str(tmp), str(tmp / "quadro.svg"), "--camera", shot["movimento"]] + (["--tremor", "personagens"] if tremor else [])
            if VIVO:
                import traco_svg
                with INK:
                    traco_svg.main(ink)
            else:
                subprocess.run([sys.executable, str(HERE / "traco_svg.py"), *ink], check=True, capture_output=True, text=True)
            import resvg_py
            image = bytes(resvg_py.svg_to_bytes(svg_path=str(tmp / "quadro.svg")))
            for f, content in ((svg, (tmp / "quadro.svg").read_bytes()), (png, image)):  # whole or not at all
                new_file = f.with_name(f.name + ".novo")
                new_file.write_bytes(content)
                new_file.replace(f)
            done.append("desenhado")
    new.inputs.clear()
    new.inputs.update(now)
    if new != old:
        state.keep(new)
    return warn, done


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
    for f in (sys.stdout, sys.stderr):  # a Windows console or pipe may not take every letter
        f.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Storyboard a partir dos planos marcados no writer")
    a.add_argument("filme")
    a.add_argument("--cena", nargs="*")
    a.add_argument("--tudo", action="store_true")
    a.add_argument("--vivo", action="store_true", help="one Blender kept open for the whole run")
    a = a.parse_args()
    global VIVO
    VIVO = Vivo() if a.vivo else None
    film = planos.open_film(a.filme)
    board = film.root / "storyboard"
    (board / "quadros").mkdir(parents=True, exist_ok=True)
    (board / "cenas").mkdir(exist_ok=True)
    shots = planos.shots(film)
    for p in film.problems:
        print("PROBLEMA:", p)
    if not shots:
        print("Nenhum plano marcado. No writer: selecione um trecho, Ctrl+Shift+A, tipo Shot, OK.")
        return 0
    state = StateTable(film.database) if film.database else StateFile(board)
    todo = [s for s in shots if not a.cena or s["cena"] in a.cena]
    notes, bad = {s["arquivo"]: s["avisos"] for s in shots}, 0

    def one(s):
        try:
            return *draw(s, board, state, a.tudo), False
        except (RuntimeError, subprocess.CalledProcessError) as e:
            return [f"não foi desenhado: {getattr(e, 'stderr', None) or e}"], [], True

    with ThreadPoolExecutor(3) as pool:
        for s, (warn, done, failed) in zip(todo, pool.map(one, todo)):
            notes[s["arquivo"]] = warn
            bad += failed
            print(f"{s['nome']}: {' e '.join(done) or ('ERRO' if failed else 'sem mudança')}", flush=True)
            for w in warn:
                print("   aviso:", w)
    if VIVO:
        VIVO.close()
    sheet(shots, notes, film, board)
    print("Pronto:", path_for_blender(board / "storyboard.html"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
