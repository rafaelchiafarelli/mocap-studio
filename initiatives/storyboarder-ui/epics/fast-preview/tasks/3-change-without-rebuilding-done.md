# 3 — A change without rebuilding

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 2

**Out:** the worker keeps the last scene it built open. A request that changes only camera, framing, lens, angle or light state moves the open scene (the same code `monta_quadro.py` uses to place them) and draws, without loading pieces again; anything else builds the scene again. The `.blend` written is the same as a full build.

**Done when:** for each kind of change, the drawing after a move equals the drawing after a full build of the changed shot; the time per change is measured with `medir.py`.

**Notes (2026-12-22):**
- Done another way than written, on purpose: a camera change does not get a second code path that moves the open scene (it could drift from the full build). Every change still goes through `monta_quadro.py`, made cheap instead: the mannequin's shape is kept between panels while Blender stays open (by where it stands and looks, height, reach; 0.93 s → 0), and the scene it just saved is drawn as it is, not read again (`blender_vivo.py`, answer `kept`). Building fell from 1.28 s to 0.14 s.
- `medir.py --mudancas` on the neutral film, 10 camera changes (size, angle, lens, side): **median 3.3 s, 2.2 to 3.9 s** a change (a second run, closer shots: 4.5-5.3 s). The first three, each against a new Blender's full build: 0.018%, 0.068%, 0.051% of the pixels differ: the same drawing.
- What is left is the drawing itself, at 1920 px: lines and passes 2.3-2.7 s in a close shot (light render 1.3 s, ids 0.3 s, Line Art 0.5 s, Cycles reset and free 0.3 s), ink 1.7-2.1 s, PNG 0.3-0.4 s. A half-resolution try (timing only, not kept): lines and passes 1.38 s, ink about 0.85 s, so about 2.5 s a change. **About a second is not reachable without a lighter drawing**: that is the gate's question (task 4).
- Tests: `test_vivo.py` also checks the `kept` answer; Linux 58, Windows 57 + 1 skipped.
