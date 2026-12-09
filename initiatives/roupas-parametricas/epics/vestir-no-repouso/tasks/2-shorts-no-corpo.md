# 2 — the shorts on the body

**Decisions (Rafael, 2026-12-08):**
- When the pattern's inside leg is shorter than the body asks for a level hem (Carla's GG: 8.7 cm against 13.7), **the crotch hangs lower, loose**, for now. The choice is the garment's parameter (`fichas_ard.json`, `shorts_ARD031.vestir.entreperna_curta`: `"gancho_solto"`; `"barra_sobe"` is the other way, not built yet, refused with a message).
- **Clearance off the skin: 8 mm** (`shorts_ARD031.vestir.folga_pele_mm`).
- The source's seam differences are spread evenly along the seam, notch to notch (epic decision).

**Contract:**
- **In:** sheet v4 (task 3: the size by the largest girth with the clearance, Rafael 2026-12-08); task 1's output per body (`NAME_linhas_shorts.json`, plus the body mesh `NAME_corpo.npz` that `medir_linhas_shorts.py` now also writes: the skin's vertices at rest in the same frame, helpers out, faces as triangles); the sheet v3 pattern (`molde_shorts.json`, `ajustado`, and its notches, `conferencia_piques`).
- **The pieces, finished:** each altered piece with the seam allowance taken off every sewn edge (the hem is already the finished hem: the fold is under it), triangulated flat at about 1 cm.
- **Sewn, not floated:** the seams of `molde_ard.shorts_specs()` (except the band's) join the pieces into one mesh: the two edges of a seam are sampled with the same number of points, each stretch between notches in proportion, so any extra length of one side is spread evenly over that stretch.
- **Held on the body lines, 8 mm off the skin (along the skin's normal):**
  - the shell's six waist edges on the band seam ring, in order round the body, in proportion to their lengths;
  - ~~each side strip's centre line on its side line~~ **not held (Rafael, 2026-12-08):** with the strip held on the body's middle side line, the pattern's front (1-2 cm narrower than the body's front half) stretched about 10 % and the back hung loose; the strip finds its place from the pattern's balance;
  - the centre front and centre back seams on the centre lines, by arc length from the band seam down to the crotch point. Whatever the seam has past it is not held (the crotch hangs loose).
  - Nothing else is held: the inseams and the hems follow.
- **Shape:** as-rigid-as-possible against the flat pieces (each triangle's rest shape is its flat shape, so the sewn mesh needs no flat embedding), started from each piece turned and moved onto its held points. Points closer than 8 mm to the skin are pushed out to 8 mm along the normal and held, then solved again (up to 4 rounds), as `vestir_geometria.py`. Nothing simulated, no gravity.
- **The band:** the rib as a ring from the band seam ring to the band top ring, 8 mm off the skin, at the elastic's length (the rib's gather on the elastic is not shown).
- **Out:**
  - `vestir_shorts_repouso.py` (plain Python, libigl + scipy, `~/apps/garmentcode/venv`): per body, `NAME_shorts.npz` (vertices, triangles, piece of each triangle) and `NAME_shorts.json` with the checks: stretch and compression per piece against the flat pattern (p50, p95, max), points inside the skin or under 5 mm, how much of each centre seam hangs loose, the hem's height at the side and at the inseam.
  - `importar_shorts.py` (Blender): task 1's `linhas_do_shorts.blend` plus each body's shorts (one colour per piece, as the sheet), saved as **one** `shorts_no_corpo.blend` with its `.bat`.
  - Review: `review\2026-12-08\roupas-parametricas\shorts_no_corpo\`, Cibele and Carla.
- **Test (plain Python, in `hm.sh pytest`):** the allowance taken off a rectangle's sewn edges; two edges of different length sampled with notches meet notch to notch; the ARAP solve keeps a flat square flat when its corners are held at their own distances, and bends it without stretching onto a cylinder.

**Dependencies:** tasks 1 and 3; `~/apps/garmentcode/venv` (numpy, scipy, libigl; not in `DEPENDENCIES.md`, as the earlier `vestir_*.py` scripts); the portable Blender on G:.

**Pre-work:** none.
