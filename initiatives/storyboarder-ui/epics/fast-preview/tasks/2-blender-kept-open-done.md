# 2 — Blender kept open

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 1

**Out:** `scripts/blender_vivo.py`, run inside `blender -b --factory-startup`: reads one JSON request per line on stdin (`{"build": shot.json, "board": folder, "out": .blend}` or `{"draw": .blend, "out": folder}`), answers one JSON line on stdout (`ok`, warnings, or the error), and stays open for the next. `monta_quadro.py` and `traco_blender.py` become functions the worker calls, and still run alone as today. `storyboard.py` gets an engine object that uses one worker for a whole run when asked (`--vivo`), else runs as today.

**Done when:** the same SVG and PNG, byte for byte, from the worker and from today's way, for every shot of the neutral film and of the engine's tests; a worker that crashes is started again and the request repeated once; the second panel's time measured with `medir.py`.

**Notes (2026-12-22):**
- Changed with Rafael's go-ahead: the light pass is denoised on the GPU (`traco_blender.py`), so "byte for byte" became "the same drawing within a tolerance". The GPU denoiser never gives the same pixels twice: two drawings of the neutral shot made the old way differ in 0.01% of their pixels, and the kept-open way differs from the old way by as much (`medir.py --comparar`: 0.005%, none by more than 64 of 255; tolerance 0.1%).
- The scripts were not rewritten as functions: `blender_vivo.py` runs each of them as it runs alone (`runpy`, its `sys.argv`, the `.blend` opened first), so they still run alone and stay one code.
- The passes file is no longer compressed (0.5 s); the ink runs in the engine's process with `--vivo` (`traco_svg.main(argv)`, its randomness started over each time).
- `medir.py --vivo`, neutral film, medians: build 1.28 s, lines and passes 1.78 s, ink 1.13 s, PNG 0.17 s, **panel 4.38 s** (8.28 s before); the first panel, opening Blender, 4.74 s. Left for task 3: the mannequin (0.93 s of the build) and building at all on a camera change.
- Tests: `tests/test_vivo.py` (a stand-in Blender: one process for many requests, one that dies is started again and asked once more, an error is raised and Blender stays, close); Linux 57, Windows 56 + 1 skipped.
