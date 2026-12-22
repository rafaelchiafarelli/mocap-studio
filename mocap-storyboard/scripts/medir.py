"""Where a panel's time goes (storyboarder-ui fast-preview/1).

python medir.py <film root> [--vezes 5] [--vivo]
python medir.py --neutro <empty folder> [--vezes 5] [--vivo]
python medir.py <film root> --comparar

Draws the film's first shot again and again (as --tudo does: built and drawn)
and prints, per run, the seconds of each step: building the scene
(monta_quadro.py in its own Blender), Line Art and passes (traco_blender.py in
another Blender), ink (traco_svg.py), PNG (resvg) and the rest (reading the
shot, records, files). Blender's own start, with nothing to do, is measured
alone the same number of times, so each Blender step can be split into start
and work. --neutro makes a neutral film there first (filme_neutro.py).
--vivo: with one Blender kept open (fast-preview/2); its first panel, which
opens it, is timed apart. --comparar: every shot drawn both ways, and whether
the PNGs are the same drawing within TOLERANCE (the GPU denoiser never gives
the same pixels twice).
Writes only what the engine writes: <film>/storyboard/ and its drawing record.
"""
import argparse
import statistics
import subprocess
import sys
import time
from pathlib import Path

import storyboard as engine

import planos

STEPS = ("blender start", "build scene (monta_quadro)", "lines and passes (traco_blender)",
         "ink (traco_svg)", "PNG (resvg)", "the rest")


def blender_start():
    t = time.perf_counter()
    subprocess.run([engine.BLENDER, "-b", "--factory-startup", "--python-expr", "pass"],
                   capture_output=True, check=True)
    return time.perf_counter() - t


def one_run(shot, board, state):
    times = dict.fromkeys(STEPS[1:], 0.0)
    real_blender, real_run = engine.blender, engine.subprocess.run

    def blender(*args, script, tail):
        t = time.perf_counter()
        try:
            return real_blender(*args, script=script, tail=tail)
        finally:
            times[STEPS[1] if script == "monta_quadro.py" else STEPS[2]] += time.perf_counter() - t

    import traco_svg
    real_ink = traco_svg.main

    def ink(argv=None):
        t = time.perf_counter()
        try:
            return real_ink(argv)
        finally:
            times[STEPS[3]] += time.perf_counter() - t

    def run(cmd, **kw):
        t = time.perf_counter()
        try:
            return real_run(cmd, **kw)
        finally:
            if any(str(c).endswith("traco_svg.py") for c in cmd):
                times[STEPS[3]] += time.perf_counter() - t

    import resvg_py
    real_png = resvg_py.svg_to_bytes

    def png(**kw):
        t = time.perf_counter()
        try:
            return real_png(**kw)
        finally:
            times[STEPS[4]] += time.perf_counter() - t

    engine.blender, engine.subprocess.run, resvg_py.svg_to_bytes, traco_svg.main = blender, run, png, ink
    try:
        t = time.perf_counter()
        engine.draw(shot, board, state, True)
        total = time.perf_counter() - t
    finally:
        engine.blender, engine.subprocess.run, resvg_py.svg_to_bytes, traco_svg.main = real_blender, real_run, real_png, real_ink
    times[STEPS[5]] = total - sum(times[s] for s in STEPS[1:5])
    return total, times


def main():
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Where a panel's time goes")
    a.add_argument("filme")
    a.add_argument("--neutro", action="store_true", help="make a neutral film in this empty folder first")
    a.add_argument("--vezes", type=int, default=5)
    a.add_argument("--vivo", action="store_true", help="one Blender kept open")
    a.add_argument("--comparar", action="store_true", help="every shot both ways, compared")
    a = a.parse_args()
    if a.neutro:
        import filme_neutro
        filme_neutro.make(a.filme)
    film = planos.open_film(a.filme)
    shots = planos.shots(film)
    if not shots:
        raise SystemExit("the film has no shot")
    board = film.root / "storyboard"
    for d in ("quadros", "cenas"):
        (board / d).mkdir(parents=True, exist_ok=True)
    state = engine.StateTable(film.database) if film.database else engine.StateFile(board)
    if a.comparar:
        return compare(shots, board, state)
    shot = shots[0]
    print(f"shot {shot['nome']}, {a.vezes} runs, Blender {engine.BLENDER}" + (", kept open" if a.vivo else ""))
    if a.vivo:
        engine.VIVO = engine.Vivo()
        first, _ = one_run(shot, board, state)
        print(f"first panel, opening Blender: {first:.2f} s")

    starts = [blender_start() for _ in range(a.vezes)]
    runs = [one_run(shot, board, state) for _ in range(a.vezes)]

    start = statistics.median(starts)
    rows = {s: [r[1][s] for r in runs] for s in STEPS[1:]}
    rows = {STEPS[0]: starts} | rows
    width = max(map(len, STEPS)) + 2
    print(f"{'step':<{width}}" + "".join(f"{f'run {i + 1}':>9}" for i in range(a.vezes)) + f"{'median':>9}")
    for s, values in rows.items():
        print(f"{s:<{width}}" + "".join(f"{v:9.2f}" for v in values) + f"{statistics.median(values):9.2f}")
    total = statistics.median(r[0] for r in runs)
    print(f"{'panel, total':<{width}}" + "".join(f"{r[0]:9.2f}" for r in runs) + f"{total:9.2f}")
    if a.vivo:
        engine.VIVO.close()
        print(f"\nWith Blender kept open, a panel: {total:.2f} s.")
        return
    starts_in_panel = 2 * start
    print(f"\nTwo Blender starts per panel: {starts_in_panel:.2f} s of {total:.2f} s "
          f"({100 * starts_in_panel / total:.0f}%); the work itself: {total - starts_in_panel:.2f} s.")


# the GPU denoiser does not give the same pixels twice (fast-preview/2): two
# drawings of one shot, either way, differ in about 0.01% of their pixels
TOLERANCE = 0.1  # % of the PNG's pixels that may differ
LARGE = 64       # ... by no more than this, of 255, except for 0.01%


def differ(png1, png2):
    """(% of pixels that differ, % that differ by more than LARGE)."""
    import cv2
    import numpy as np
    a, b = (cv2.imdecode(np.frombuffer(x, np.uint8), cv2.IMREAD_COLOR).astype(int) for x in (png1, png2))
    if a.shape != b.shape:
        return 100.0, 100.0
    d = np.abs(a - b).max(2)
    return 100 * float((d > 0).mean()), 100 * float((d > LARGE).mean())


def compare(shots, board, state):
    """Each shot drawn new as today, then with one Blender kept open: the same drawing, within TOLERANCE?"""
    out, same = {}, True
    for way in ("today", "kept open"):
        engine.VIVO = engine.Vivo() if way == "kept open" else None
        for s in shots:
            engine.draw(s, board, state, True)
            q = board / "quadros" / s["arquivo"]
            out.setdefault(s["nome"], []).append(q.with_suffix(".png").read_bytes())
        if engine.VIVO:
            engine.VIVO.close()
            engine.VIVO = None
    for name, (png1, png2) in out.items():
        some, large = differ(png1, png2)
        ok = some <= TOLERANCE and large <= 0.01
        print(f"{name}: {some:.3f}% of the pixels differ, {large:.3f}% by more than {LARGE}: {'same drawing' if ok else 'DIFFERENT'}")
        same &= ok
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
