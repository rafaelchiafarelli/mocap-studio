"""Where a panel's time goes (storyboarder-ui fast-preview/1).

python medir.py <film root> [--vezes 5]
python medir.py --neutro <empty folder> [--vezes 5]

Draws the film's first shot again and again (as --tudo does: built and drawn)
and prints, per run, the seconds of each step: building the scene
(monta_quadro.py in its own Blender), Line Art and passes (traco_blender.py in
another Blender), ink (traco_svg.py), PNG (resvg) and the rest (reading the
shot, records, files). Blender's own start, with nothing to do, is measured
alone the same number of times, so each Blender step can be split into start
and work. --neutro makes a neutral film there first (filme_neutro.py).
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

    engine.blender, engine.subprocess.run, resvg_py.svg_to_bytes = blender, run, png
    try:
        t = time.perf_counter()
        engine.draw(shot, board, state, True)
        total = time.perf_counter() - t
    finally:
        engine.blender, engine.subprocess.run, resvg_py.svg_to_bytes = real_blender, real_run, real_png
    times[STEPS[5]] = total - sum(times[s] for s in STEPS[1:5])
    return total, times


def main():
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Where a panel's time goes")
    a.add_argument("filme")
    a.add_argument("--neutro", action="store_true", help="make a neutral film in this empty folder first")
    a.add_argument("--vezes", type=int, default=5)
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
    shot = shots[0]
    print(f"shot {shot['nome']}, {a.vezes} runs, Blender {engine.BLENDER}")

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
    starts_in_panel = 2 * start
    print(f"\nTwo Blender starts per panel: {starts_in_panel:.2f} s of {total:.2f} s "
          f"({100 * starts_in_panel / total:.0f}%); the work itself: {total - starts_in_panel:.2f} s.")


if __name__ == "__main__":
    main()
