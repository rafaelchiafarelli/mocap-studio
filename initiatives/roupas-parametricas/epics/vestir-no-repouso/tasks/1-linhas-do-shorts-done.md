# 1 — the shorts' lines, traced on the body

**Status: done (2026-12-08).** Review: `review\2026-12-08\roupas-parametricas\linhas_do_shorts\` (`abrir_linhas_do_shorts.bat`).

**Why:** the assembly sheet's rule (`montagem_shorts_ARD031.md`, parts 1 and 3): the garment never looks for its place; each sewn edge is put on the body line the sheet names. These are those lines, for ARD-031, checked by eye before anything is placed on them.

**Contract:**
- **In:** the MPFB bodies (`.blend`, object with the "Hide helpers" modifier), in pose A at rest, shape keys mixed as `medir_linha_cos.py` does; the garment's `fichas_ard.json` entry; the sheet v3's waistband depth (`--cos-abaixo`, 5 cm for ARD-031) and its finished side length (`molde_shorts.json`, `ajustado`, front side edge minus the seam allowance, before the hem fold).
- **Lines, each body measured in its own frame (the tape assumes the body at x = 0):**
  - **cós (top):** the horizontal ring `--cos-abaixo` cm under the tape's waist (as `ficha_shorts.py` measures from it).
  - **costura do cós:** the ring where the shell meets the band, at the depth `ficha_shorts.py` uses for the shell's top (`ficha_shorts.py:224`: band height minus the margin under the top).
  - **centro da frente / centro das costas:** the skin cut by the plane through the body's midline, front and back halves, from the band seam ring to the crotch point (`tape.landmarks` `crotch`).
  - **ponto do gancho:** where the two centres meet.
  - **laterais E e D:** at each level every 1 cm, from the band seam ring down to the hem ring, the point of the section that splits it into equal front and back halves (Rafael 1a: the middle). Above the crotch, the trunk's section, halves measured from the centre front and centre back. Under it, the leg's section, split from its innermost point (the one nearest the midline plane).
  - **entrepernas E e D:** from the crotch point down each leg, the innermost point of each leg section.
  - **barra E e D:** the leg's section at the finished side length under the band seam ring, measured along the side line.
- **Out:**
  - `linhas_corpo.py` (plain Python, numpy): splitting a section into equal halves from a given point; the innermost point of a leg section; a polyline's length.
  - `corpos_juntos.py` (Blender helper): appends other bodies' `.blend` into the open one, each offset along x so that none overlaps, and returns each body's offset. Reused by every later review `.blend`.
  - `medir_linhas_shorts.py` (Blender): run on the first body, appends the rest, writes `NAME_linhas_shorts.json` per body (each line as points in metres, in the body's own frame, plus its length in cm) and **one** `linhas_do_shorts.blend` with all bodies and their lines as coloured curves (one colour per line, the side lines in one colour), rig in rest position, plus `abrir_linhas_do_shorts.bat`.
  - Review: `review\2026-12-08\roupas-parametricas\linhas_do_shorts\`, Cibele and Carla.
- **Test (plain Python, in `hm.sh pytest`):** on synthetic sections, an ellipse split from its front point gives its two side points at the ends of the major axis; a circle split from any point gives the opposite point; the innermost point of a leg circle off the midline is the one facing it.

**Dependencies:** `hm_editor/tape.py`, `fita_extra.py`, `ficha_shorts.py`'s depths; sheet v3's `molde_shorts.json` per body (`review\2026-12-07\ficha_shorts\ficha_tecnica_v3\<cibele|carla>\`); the portable Blender on G:.

**Pre-work:** none.

**As built (2026-12-08), where it differs from the contract above:**
- The crotch point is the lowest point of `fita_extra.gancho`'s path (the tape bridging the cleft, as the sheet measured), not the tape's `crotch` level; the two agree on Cibele (74.6 cm) and differ by 0.2 cm on Carla.
- Sections every 5 mm, not 1 cm. The side line is smoothed over 2 cm each side before it is cut at the side's length (the trunk-to-leg step, 1-2 cm on Carla). Trunk or legs is decided by the section itself (a loop crossing the midline), not by the tape's crotch level.
- The band seam ring is 4 cm under the band top (band height 5 minus the 1 cm margin), as `molde_ajuste.py:316`.

**Results:**

| | Cibele (P) | Carla (GG) |
|---|---|---|
| band top / band seam, from the floor | 98.8 / 94.8 cm, rings 69.2 / 75.4 | 114.7 / 110.7 cm, rings 79.1 / 97.9 |
| centre front / centre back (band seam to crotch) | 22.8 / 32.5 | 22.4 / 35.6 |
| side (= finished side of the pattern) | 29.1 | 33.7 |
| crotch point over the hem ring | 7.9 (pattern inseam 7.2) | 13.7 (pattern inseam 8.7) |
| hem ring | 49.8 | 61.0 |

**Found:** for a level hem, Carla's GG is 5 cm short on the inside leg. Task 2 must decide whether the hem rises toward the inside or the crotch hangs lower.
