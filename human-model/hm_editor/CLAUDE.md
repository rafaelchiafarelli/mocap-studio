# hm_editor — the tape measure

**Role:** only `tape.py` is left of the Human Model Editor add-on after the 2026-12-07 pruning (the add-on is at tag `arquivo/modelo-humano-2026-12-07`; the copy installed in the portable Blender on G: still works). The investigations measure MPFB bodies with it.

**Entry points:** `import tape` with this folder on `sys.path` (`../investigations/rig-danca/medir_fita.py`, `medir_extra.py`, `fita_extra.py`).

**Inputs → Outputs:** a body's vertex positions → pattern-making measures in cm and their paths on the body.

## Files

- `tape.py`: the pattern-making measures, their paths on the body; `DRIVERS` and the one-control solver served the archived add-on. No `bpy`.

## Key facts / gotchas

- Joint cubes are helpers, which the evaluated mesh has masked away, so the tape needs positions mixed from the shape keys (the archived add-on's `human.all_verts` did it). A body without rig also has no breast or bone vertex groups, so the level under the breast comes from fixed vertices: `tape.UNDER_BREAST`.
- The tape's levels must change smoothly with the shape, or the solver chases jumps. Looking for the breast's crease jumped by centimetres, so it was dropped: `tape._underbust`.
- The hip is the fullest seat, not the largest girth, because the rest pose's spread legs stretch a tape lower down: `tape.landmarks`.
- `ACROMION_SHARE`, `NECK_BASE_RATIO`, `NECK_RATIO` and `UNDER_BREAST_DROP` are declared, set by eye on the neutral woman's tape lines and, for the shoulder, by ANSUR II's breadth for the neutral bodies' height.
- The Portuguese labels in `tape.MEASURES` are on purpose: they're the trade's terms, as Rafael uses them.

## Touchpoints

`../investigations/rig-danca/`.
