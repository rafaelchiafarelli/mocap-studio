# 4 — the largest girth measured only down to the hip

**Status: done (2026-12-08).** Sheets: `review\2026-12-08\ficha_shorts\ficha_tecnica_v5\<cibele|carla>\`; the lines and the girth from `review\2026-12-08\roupas-parametricas\linhas_do_shorts_v4_ate_quadril\`.

**Why (2026-12-08):** task 3 searched for the largest girth from the band seam down to where the legs part. Just over the crotch, in pose A, the trunk's hull takes in both thighs: 4 cm over the glute girth on Cibele. **Rafael: "mede só até o quadril".**

**Contract:**
- **The measure** (`medir_linhas_shorts.py`): the largest trunk girth from the band seam ring down to the tape's hip, the seat's fullest girth, every 5 mm, the hip level included. It stops with an error if the legs part above the hip. `NAME_linhas_shorts.json` gains `maior_volta_ate: "quadril"`.
- **The rule** stays `maior_volta_com_folga` (task 3). Its text in `fichas_ard.json` names the hip as the lower end.
- **`ficha_shorts.py`:** with lines measured to the hip, the size label says "até o quadril" and the header says v5. Lines measured as in v4 still give v4.
- **Out:** sheet v5 per body (HTML, PNG, `molde_shorts.json`); lines redrawn with the v5 patterns' side length; v4 kept.
- **Test:** the suite as it is (`hm.sh pytest`, 22 passed). The change is in the Blender loop and a label.

**Dependencies:** task 3.

**Pre-work:** none.

**Results:**

| | Cibele | Carla |
|---|---|---|
| largest girth down to the hip (depth under the band seam) | 90.9 cm (11 cm) | 116.5 (9 cm) |
| + clearance 2π × 8 mm | 95.9 | 121.5 |
| size | P, hip difference −0.3 (v4: M) | GG, +13.9 (v4: +17.4) |
| pattern at the glutes, ease | 102.0, +11.1 (v4: 107.2, +16.3) | 129.2, +12.7 (v4: 132.9, +16.4) |
| finished side | 29.1 | 33.7 |

**Found:** on both bodies the largest girth down to the hip is the tape's hip girth itself. The rule is now the glute girth plus the clearance.
