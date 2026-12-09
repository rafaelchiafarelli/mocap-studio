# 2 — the shorts on the body

**Status: done (2026-12-08, Rafael: "não está ruim ... está ok").** Review: `review\2026-12-08\roupas-parametricas\shorts_no_corpo\v3_ficha_v5_inicio_enrolado\` (both bodies, one `.blend`); the earlier attempts kept beside it (`v0_cibele_pontos_empurrados_presos`, `v1_folga8_lateral_no_meio`, `v2_ficha_v4_faixa_solta`).

**Decisions (Rafael, 2026-12-08):**
- When the pattern's inside leg is shorter than the body asks for a level hem (Carla's GG: 8.7 cm against 13.7), **the crotch hangs lower, loose**, for now. The choice is the garment's parameter (`fichas_ard.json`, `shorts_ARD031.vestir.entreperna_curta`: `"gancho_solto"`; `"barra_sobe"` is the other way, not built yet, refused with a message).
- **Clearance off the skin: 8 mm** (`shorts_ARD031.vestir.folga_pele_mm`).
- The source's seam differences are spread evenly along the seam, notch to notch (epic decision).

**Contract:**
- **In:** sheet v5 (tasks 3 and 4: the size by the largest girth down to the hip with the clearance, Rafael 2026-12-08); task 1's output per body (`NAME_linhas_shorts.json`, plus the body mesh `NAME_corpo.npz` that `medir_linhas_shorts.py` now also writes: the skin's vertices at rest in the same frame, helpers out, faces as triangles); the sheet's pattern (`molde_shorts.json`, `ajustado`, and its notches, `conferencia_piques`).
- **The pieces, finished:** each altered piece with the seam allowance taken off every sewn edge (the hem is already the finished hem: the fold is under it), triangulated flat at about 1 cm.
- **Sewn, not floated:** the seams of `molde_ard.shorts_specs()` (except the band's) join the pieces into one mesh: the two edges of a seam are sampled with the same number of points, each stretch between notches in proportion, so any extra length of one side is spread evenly over that stretch.
- **Held on the body lines, 8 mm off the skin (along the skin's normal):**
  - the shell's six waist edges on the band seam ring, in order round the body, in proportion to their lengths;
  - ~~each side strip's centre line on its side line~~ **not held (Rafael, 2026-12-08):** with the strip held on the body's middle side line, the pattern's front (1-2 cm narrower than the body's front half) stretched about 10 % and the back hung loose; the strip finds its place from the pattern's balance;
  - the centre front and centre back seams on the centre lines, by arc length from the band seam down to the crotch point. Whatever the seam has past it is not held (the crotch hangs loose).
  - Nothing else is held: the inseams and the hems follow.
- **Shape:** as-rigid-as-possible against the flat pieces (each triangle's rest shape is its flat shape, so the sewn mesh needs no flat embedding). Built (2026-12-08), after two starts failed:
  - **the wrapped start** (Rafael: "segue com o início enrolado"): each side's flat rows (front, strip, back), at their depth under the waist edge, wrapped round that side's half of the body section where the side line reaches that depth (trunk: centre front round to centre back; once the legs part, round the leg from its inner point), in proportion to the pieces' widths in that row, the path scaled out from the section's centre where the cloth is wider. The first try turned each piece onto its held points (Kabsch): fronts and backs crossed and the strips crumpled between them (v2, 8-16 % stretch);
  - **the skin as a projection:** 200 rounds of: the free points nearer the skin than 8 mm moved out to it along the normal, one ARAP round. Holding the pushed points instead (as `vestir_geometria.py`, the first plan) held 2268 of Cibele's 3375 points and stretched the fronts 100 % (v0).
  Nothing simulated, no gravity.
- **The band:** the rib as a ring from the band seam ring to the band top ring, 8 mm off the skin, at the elastic's length (the rib's gather on the elastic is not shown).
- **Out:**
  - `vestir_shorts_repouso.py` (plain Python, libigl + scipy, `~/apps/garmentcode/venv`): per body, `NAME_shorts.npz` (vertices, triangles, piece of each triangle) and `NAME_shorts.json` with the checks: stretch and compression per piece against the flat pattern (p50, p95, max), points inside the skin or under 5 mm, how much of each centre seam hangs loose, the hem's height at the side and at the inseam.
  - `importar_shorts.py` (Blender): task 1's `linhas_do_shorts.blend` plus each body's shorts (one colour per piece, as the sheet), saved as **one** `shorts_no_corpo.blend` with its `.bat`.
  - Review: `review\2026-12-08\roupas-parametricas\shorts_no_corpo\`, Cibele and Carla.
- **Test (plain Python, in `hm.sh pytest`):** the allowance taken off a rectangle's sewn edges; two edges of different length sampled with notches meet notch to notch; the ARAP solve keeps a flat square flat when its corners are held at their own distances, and bends it without stretching onto a cylinder.

**Dependencies:** tasks 1 and 3; `~/apps/garmentcode/venv` (numpy, scipy, libigl; not in `DEPENDENCIES.md`, as the earlier `vestir_*.py` scripts); the portable Blender on G:.

**Pre-work:** none.

**Results (v3, sheet v5), stretch at the median per piece (p95), %:**

| | Cibele (P) | Carla (GG) |
|---|---|---|
| fronts | 0.7-1.2 (3.4-4.3) | 0.3-0.4 (2.8) |
| side strips | 1.8-2.0 (11-13) | 0.3 (2.2-2.4) |
| backs | 2.7-3.2 (9-11) | 1.6-1.7 (7-10) |
| centre back seam loose | 1.7 cm | 4.1 (front 3.9) |
| closest to the skin | 3.3 mm, none inside | 6.4 mm |

**Open (not this task's):** the back hem crumples near the thigh (local peaks of 40-60 % stretch); Carla's shorts are wide (12.7 cm ease at the hip) and the pieces' waist (110 cm) gathers 1.39× on her elastic (79.2), because the hip difference is added up the whole side seam; the band is drawn on the body's ring, not gathered.
