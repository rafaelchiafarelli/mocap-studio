# 2 — ARD-031 shorts, sheet v3

**Contract:**
- **In:** the ARD-031 pattern zip (`G:\mocap-studio-downloads\models\conjunto_top_shorts\OneDrive_2026-11-28.zip`), the body's measures (`review\2026-11-29\moldes_ajustados\medidas_cibele.json`, from `medir_extra.py`) and the body measured from lowered waistband lines (`review\2026-12-07\ficha_shorts\medidas\cibele_linha_cos.json`, from `medir_linha_cos.py`). Same command line as v2 (`ficha_shorts.py`, see its docstring).
- **Change 1, the size difference over all pieces:** `molde_ajuste.py` `alter_shorts` step 2 (today: the side strips take the whole hip difference) gives each piece a share of the hip difference proportional to its width at the hip line: front, side strip and back, both sides. The hip line comes from task 1 (the body's line, `fichas_ard.json` `shorts_ARD031.linha_do_quadril`), placed on the pattern with the same vertical reference `ficha_shorts.fit_rise` uses for the waistband line (for Cibele at `--cos-abaixo 5`: 12.7 − 5 = 7.7 cm under the waistband line). `fichas_ard.json` `shorts_ARD031.quadril` is rewritten to describe the new rule. The rule applies wherever `alter_shorts` runs: `ficha_shorts.run` and `molde_ajuste.run` (whose `_MOLDE.json` `molde_cena.py` draws).
- **Change 2, the waistband fit as a fixed step:** the waistband computed in `ficha_shorts.run` (elastic = the body's girth on the waistband line + 1 mm; rib band = the shell's finished waist; gathers from more band fabric, never a smaller waist) becomes a named step of the alteration, and `fichas_ard.json` `shorts_ARD031.cos` describes it (today it still says 0.92 of the waist, as `molde_ajuste.add_band` does for `molde_tamanho.py`, which this task leaves unchanged). The rise under the waist stays a parameter (`--cos-abaixo`, default 5).
- **Change 3, the ease check:** the sheet's check table flags every ease under 1 cm (body measure against the altered pattern's) unless the garment is marked tight: a `justa` flag in the garment's entry of `fichas_ard.json` (`false` for ARD-031). Any ease under 1 mm is an error, tight or not.
- **Seams stay matched:** after the alteration, every seam keeps the source pattern's difference between its two edges within 1 mm, and the notches meet as in the source within 1 mm. The check table shows both. (Changed while implementing: the source itself has a 0.6 cm difference on the back side seam and, as read, 0.3 cm between the notches in M, G and GG, so "same length" could not hold.)
- **Bodies:** Cibele and Carla, both (Rafael: "precisamos ver os dois casos"). Carla's lowered-line measures are made with `medir_linha_cos.py` as Cibele's were.
- **Out:** `review\<date>\ficha_shorts\ficha_tecnica_v3\<personagem>\` (the sheet's HTML, its PNG by headless Chrome, `molde_shorts.json`). v2 stays as it is.
- **Test (plain Python, in `hm.sh pytest`):** synthetic pieces (no ARADEFE data in the repository): a hip difference spread over three pieces by their widths, the shares summing to the difference, seams still matched; the ease check flags 0.5 cm unless `justa`, and refuses 0.05 cm.

**Dependencies:** task 1 (the hip line); otherwise v2's (plain Python, numpy; the pattern zip and measures on G:). Headless Chrome on Windows for the PNG.

**Pre-work:** task 1 done.

**Open for Rafael:** whether the new size rule also replaces the old one for the jacket (`alter_jacket`), which this task leaves unchanged.

**Decided (Rafael, 2026-12-07):** the base size and the hip difference keep the tape's fullest glute girth (Cibele 90.9 cm), as ABNT measures it. The hip line only sets the height where each piece's width is read for the split.
