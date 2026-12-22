# 3 — A change without rebuilding

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 2

**Out:** the worker keeps the last scene it built open. A request that changes only camera, framing, lens, angle or light state moves the open scene (the same code `monta_quadro.py` uses to place them) and draws, without loading pieces again; anything else builds the scene again. The `.blend` written is the same as a full build.

**Done when:** for each kind of change, the drawing after a move equals the drawing after a full build of the changed shot; the time per change is measured with `medir.py`.
