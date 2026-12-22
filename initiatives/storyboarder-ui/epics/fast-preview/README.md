# fast-preview — a change shows in about a second

**Goal:** the panel screen shows the drawing again about a second after a parameter changes. Today a panel takes about 5 s, most of it starting Blender twice (`mocap-storyboard/scripts/storyboard.py`, `draw`: `monta_quadro.py`, then `traco_blender.py`, each in a new `blender -b`).

**Repository:** `mocap-studio`, `mocap-storyboard/`. Native Windows Python and the Blender of `DEPENDENCIES.md` (5.2.2, on `G:`). No screen yet: the proof is measured by a script; the screen is `shell`/`panel`.

**What stays:** the drawing is the same, byte for byte, as `storyboard.bat` makes it; the engine's rules (a `.blend` edited by hand is never rebuilt, only what changed is redone, the drawings' records in the film's database) still hold; `storyboard.bat` keeps working.

**Blender as a helper, not an app:** the storyboarder starts its own Blender and feeds it work through the Blender process's stdin and stdout, as today it feeds it command-line arguments. It is the same program's helper, like a subprocess today, not a second application, so there is no Harpia message (flagged for Rafael, 2026-12-22).

## Tasks, in order

1. **where-the-time-goes**: measure each step of one panel on a neutral film.
2. **blender-kept-open**: one Blender, started once, builds and draws panel after panel.
3. **change-without-rebuilding**: a change of camera, framing or light moves the open scene instead of building it again.
4. **gate**: Rafael changes parameters of a panel of a neutral film and sees the drawing follow.

**Gate:** on this PC, with Blender already open, a camera or framing change of one panel gives its new drawing in about a second (median of 10), equal to what `storyboard.bat` draws for the same shot.
