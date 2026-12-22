# 2 — Blender kept open

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 1

**Out:** `scripts/blender_vivo.py`, run inside `blender -b --factory-startup`: reads one JSON request per line on stdin (`{"build": shot.json, "board": folder, "out": .blend}` or `{"draw": .blend, "out": folder}`), answers one JSON line on stdout (`ok`, warnings, or the error), and stays open for the next. `monta_quadro.py` and `traco_blender.py` become functions the worker calls, and still run alone as today. `storyboard.py` gets an engine object that uses one worker for a whole run when asked (`--vivo`), else runs as today.

**Done when:** the same SVG and PNG, byte for byte, from the worker and from today's way, for every shot of the neutral film and of the engine's tests; a worker that crashes is started again and the request repeated once; the second panel's time measured with `medir.py`.
