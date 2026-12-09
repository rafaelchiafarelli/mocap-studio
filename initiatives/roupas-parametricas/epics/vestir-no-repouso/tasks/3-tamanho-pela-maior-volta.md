# 3 — the shorts' size by the largest girth, with the clearance

**Why (2026-12-08):** dressed at rest 8 mm off the skin (task 2, `review\2026-12-08\roupas-parametricas\shorts_no_corpo\v1_folga8_lateral_no_meio\`), sheet v3's shorts stretched 4 to 10 % at the median. Sheet v3 picks the size by the fullest glute girth and adds no room for the clearance: 8 mm all round asks about 5 cm more girth, and at Cibele's hip the pattern had none left. **Rafael: the size by the largest girth, with the clearance.** Needed before task 2 can finish: task 2 dresses this sheet.

**Contract:**
- **The measure:** the largest trunk girth (the tape's hull) from the band seam ring down to where the legs part, every 5 mm, as `medir_linhas_shorts.py` traces the side lines; written to `NAME_linhas_shorts.json` as `maior_volta_cm` with its depth under the band seam.
- **The rule** (`fichas_ard.json`, `shorts_ARD031.medida_que_escolhe_o_tamanho`: `"maior_volta_com_folga"`, read by `ficha_shorts.py`; the key was there but nothing read it): the size measure is that girth plus the clearance round it, 2π × `vestir.folga_pele_mm`. It picks the base size (nearest ABNT base body hip) and gives the hip difference that `share_hip` spreads over every piece (dH = measure − base hip), in place of the glute girth. The glute girth stays in the check table.
- **`ficha_shorts.py`:** new input `--linhas NAME_linhas_shorts.json`; refuses to run without it when the rule asks for it. The check table gains a row: the size measure against the pattern's girth at the same depth.
- **Out:** sheet v4 per body, `review\2026-12-08\ficha_shorts\ficha_tecnica_v4\<cibele|carla>\` (HTML, PNG, `molde_shorts.json`), v3 kept.
- **Test (plain Python, in `hm.sh pytest`):** the size measure from a girth and a clearance; a missing `--linhas` refused under this rule.

**Dependencies:** task 1 (`medir_linhas_shorts.py`).

**Pre-work:** none.
