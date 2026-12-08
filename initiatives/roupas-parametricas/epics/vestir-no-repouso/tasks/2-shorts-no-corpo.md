# 2 — the shorts on the body (outlined)

To be scoped with Rafael after task 1's lines are checked. The outline:

- The sheet v3 pieces (`molde_shorts.json`, `ajustado`, with the hem fold), triangulated flat.
- Each sewn edge laid on its task-1 line by arc length: centre front and back seams on the centres, the strip's seams on each side of the side line (half the strip's finished width at each level), inseams on the inseam lines, the shell's waist on the band seam ring. Notch to notch, any extra length of the source (ARD-031: 0.3 cm each end in M, G, GG; 0.6 cm at the hem in P) spread evenly.
- The inside of each piece follows by as-rigid-as-possible deformation with the edges held (libigl, as `vestir_geometria.py`), pushed out of the skin to a clearance and solved again; nothing simulated.
- The band (rib over the 4 cm elastic) as a ring on the top line, the rib gathered evenly.
- Checks: stretch per piece against the flat pattern, seams closed, cloth inside the skin.
- Out: one `.blend` with both bodies dressed.

**Open for scoping:** the clearance off the skin; how the band's gather is shown; whether the libigl environment (`~/apps/garmentcode/venv`, outside `DEPENDENCIES.md`) is kept or moved into the image.
