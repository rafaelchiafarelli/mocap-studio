# 3 — the shorts' size by the largest girth, with the clearance

**Status: done (2026-12-08).** Sheets: `review\2026-12-08\ficha_shorts\ficha_tecnica_v4\<cibele|carla>\`; the girth from `review\2026-12-08\roupas-parametricas\linhas_do_shorts_v2_maior_volta\`.

**Why (2026-12-08):** dressed at rest 8 mm off the skin (task 2, `review\2026-12-08\roupas-parametricas\shorts_no_corpo\v1_folga8_lateral_no_meio\`), sheet v3's shorts stretched 4 to 10 % at the median. Sheet v3 picks the size by the fullest glute girth and adds no room for the clearance: 8 mm all round asks about 5 cm more girth, and at Cibele's hip the pattern had none left. **Rafael: the size by the largest girth, with the clearance.** Needed before task 2 can finish: task 2 dresses this sheet.

**Contract:**
- **The measure:** the largest trunk girth (the tape's hull) from the band seam ring down to where the legs part, every 5 mm, as `medir_linhas_shorts.py` traces the side lines; written to `NAME_linhas_shorts.json` as `maior_volta_cm` with its depth under the band seam.
- **The rule** (`fichas_ard.json`, `shorts_ARD031.medida_que_escolhe_o_tamanho`: `"maior_volta_com_folga"`, read by `ficha_shorts.py`; the key was there but nothing read it): the size measure is that girth plus the clearance round it, 2π × `vestir.folga_pele_mm`. It picks the base size (nearest ABNT base body hip) and gives the hip difference that `share_hip` spreads over every piece (dH = measure − base hip), in place of the glute girth. The glute girth stays in the check table.
- **`ficha_shorts.py`:** new input `--linhas NAME_linhas_shorts.json`; refuses to run without it when the rule asks for it. The check table gains a row: the size measure against the pattern's girth at the same depth.
- **Out:** sheet v4 per body, `review\2026-12-08\ficha_shorts\ficha_tecnica_v4\<cibele|carla>\` (HTML, PNG, `molde_shorts.json`), v3 kept.
- **Test (plain Python, in `hm.sh pytest`):** the size measure from a girth and a clearance; a missing `--linhas` refused under this rule.

**Dependencies:** task 1 (`medir_linhas_shorts.py`).

**Pre-work:** none.

**Results:**

| | Cibele | Carla |
|---|---|---|
| largest girth (under the band seam) | 95.0 cm (17 cm: just over the crotch, the legs apart in pose A) | 120.0 (16 cm) |
| + clearance 2π × 8 mm | 100.0 | 125.0 |
| size | M (v3: P) | GG, hip difference +17.4 (v3: +8.9) |
| pattern at the glutes, ease | 107.2, +16.3 (v3: 96.7, +5.8) | 132.9, +16.4 (v3: 124.0, +7.5) |

**Found:** the largest girth sits just over the crotch, where the legs apart in pose A widen the trunk's hull, 4 cm over the glute girth on Cibele and 3.5 on Carla. With the clearance on top, the shorts now have about 16 cm of ease at the glutes.
