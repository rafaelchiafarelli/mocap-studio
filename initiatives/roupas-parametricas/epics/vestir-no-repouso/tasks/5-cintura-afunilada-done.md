# 5 — the hip difference tapered to the waist

**Status: done (2026-12-08), awaiting Rafael's look.** Review: `review\2026-12-08\ficha_shorts\ficha_tecnica_v6\<cibele|carla>\`.

**Why:** Rafael (2026-12-08): Carla's pieces had a 110 cm waist on a 79.2 cm elastic, a 1.39× gather, because the hip difference was added up the whole side seam. His choice: "afunilar até a cintura".

**Contract:**
- `fichas_ard.json` `shorts_ARD031.quadril_na_cintura: "afunila"`.
- `molde_ajuste.share_hip(..., taper=True, waist_floor_cm=...)`: each side seam takes the whole difference from the hip line down. At the waist it takes only what keeps the shell's finished waist at the body's floor, linearly between (`taper_side`). The floor is the band seam ring's girth (`medir_linhas_shorts.py`) plus the skin clearance (2π × 8 mm) plus `MIN_EASE_CM`.
- The seams are trued up afterwards (`true_up_seams`): the piece that moved more has the longer side seam, so its waist corner drops until the seam keeps the source's difference.
- `ficha_shorts.py` gives the floor from `--linhas` and labels the sheet v6.
- `width_at` counts a vertex lying on the line once (half-open), since a taper puts one on the hip line.
- **Tests:** `test_ficha_shorts.py` checks that the taper puts the whole difference under the hip line, half halfway up and none at the waist, with the seams kept. It also checks that the taper stops at the floor.

**Found (a rule clash, settled by Rafael's ease rule):** tapered to nothing, Carla's shell would have a 96.2 cm waist against 97.9 cm of body at the band seam (103.0 with the clearance). That is negative ease, which his rule of 2026-12-07 forbids (≥ 1 mm). So the taper stops at the body: her waist keeps 49 % of the hip difference.

**Results:**
- **Carla (GG):** waist of the pieces 110.0 → 103.2 cm, gather 1.39× → 1.30×. Every seam and notch matches the source; the waist corners dropped 0.63 (front) and 0.70 cm (back). 1.30× is the least her body allows: the elastic sits at 79.1 cm of body and the band seam at 97.9.
- **Cibele (P):** almost unchanged: her hip difference is tiny, so the waist corners move out only 0.6 mm, and each side seam gains a point on the hip line (corrected 2026-12-08 in task 6, which compared the two sheets; this said "unchanged").
