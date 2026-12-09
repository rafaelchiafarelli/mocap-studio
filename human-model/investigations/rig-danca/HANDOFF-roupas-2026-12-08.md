# Handoff: roupas-parametricas, the shorts dressed at rest (2026-12-08, night)

For the session that joins this work with corpo-molas on `dev`. Rafael reads Portuguese. Everything he looks at goes in `G:\mocap-studio-downloads\review\<date>\`.

## State in one paragraph

Epics `ficha-tecnica` and `vestir-no-repouso` are done and approved by Rafael ("está ok", 2026-12-08). The ARD-031 shorts are cut from sheet v5 and dressed at rest, 8 mm off the skin, on Cibele and Carla in one `.blend`, without simulation. The work is on `roupas-parametricas`, which is pushed. It is **not in `dev`**. The third epic, `roupa-na-armadura` (the garment following the rig), is only outlined.

## Where things are

- **Clone:** `~/workspace/mocap-studio-roupas`. Its `features`, `epics` and `tasks` are **local only**. The branches of those names on origin belong to corpo-molas.
- **Pushed:**
  - `roupas-parametricas`, which holds `epics` with both epics;
  - every task branch: `1-linha-do-quadril`, `2-ficha-shorts-v3`, `1-linhas-do-shorts`, `3-tamanho-pela-maior-volta`, `4-maior-volta-ate-o-quadril`, `2-shorts-no-corpo`.
- **`dev` (origin) `9b064b5`:** the other session's `features` (corpo-molas: twist bones and limits, fix 000101), merged today. It does not hold the garment work. `fixes/000100/controles-animador-initiative` (a plan) is in neither `dev` nor `features`.
- **Plan:** `initiatives/roupas-parametricas/` (goal, decisions, epics, every task with results).
- **Code:** `human-model/investigations/rig-danca/`, as-built in its `CLAUDE.md`.
- **Tests:** `sh human-model/hm.sh pytest`. On `roupas-parametricas` 26 pass; on `dev` 8.

## Joining it into dev

Checked with `git merge-tree` against `origin/dev` `9b064b5`: **one conflict**, in `human-model/investigations/pose-capture/CLAUDE.md`, the "checks" line of **Entry points**. The garment side changed only that line (the test count). The dev side changed the lines around it (`comparar_torcao.py`, `juntar_revisao.py`). Resolve it this way:

1. Keep dev's lines.
2. Write the checks line as `hm.sh pytest` from the repository root (this folder's 8 tests, with rig-danca's; `test_two_cameras.py` skipped there by `conftest.py`), …
3. Auto-merged: `rig-danca/CLAUDE.md` (both sides add bullets). Check that its references still land after the merge.

Order (`--no-ff` every hop; in this clone, local `features` first catches up with dev):

```sh
cd ~/workspace/mocap-studio-roupas && git fetch origin
git switch features && git merge --ff-only origin/dev
git merge --no-ff roupas-parametricas -m "Merge roupas-parametricas into features"   # the conflict above
sh human-model/hm.sh pytest                                                         # 26 + corpo-molas' tests
git switch dev && git merge --ff-only origin/dev && git merge --no-ff features -m "Merge features into dev"
git push origin dev
```

The initiative isn't finished (`roupa-na-armadura` is open). Merging it now is Rafael's call to join the two works. Never `git commit -a` in a shared clone: stage named paths only.

## What the garment work delivers

| Task | Result | Review (`G:\mocap-studio-downloads\review\`) |
|---|---|---|
| ficha-tecnica 1 `linha-do-quadril` | hip line halfway navel-glutes (`medir_quadril.py`) | `2026-12-07\roupas-parametricas\linha_do_quadril\` |
| ficha-tecnica 2 `ficha-shorts-v3` | sheet v3 (`ficha_shorts.py`, `molde_ajuste.py`) | `2026-12-07\ficha_shorts\ficha_tecnica_v3\` |
| vestir 1 `linhas-do-shorts` | the lines the shorts sew on, both bodies (`medir_linhas_shorts.py`, `linhas_corpo.py`, `corpos_juntos.py`) | `2026-12-08\roupas-parametricas\linhas_do_shorts\` |
| vestir 3 `tamanho-pela-maior-volta` | size = largest trunk girth + 2π × 8 mm (sheet v4) | `2026-12-08\ficha_shorts\ficha_tecnica_v4\` |
| vestir 4 `maior-volta-ate-o-quadril` | that girth only down to the hip (sheet v5): Cibele P, Carla GG +13.9 | `2026-12-08\ficha_shorts\ficha_tecnica_v5\`, `...\roupas-parametricas\linhas_do_shorts_v4_ate_quadril\` |
| vestir 2 `shorts-no-corpo` | pieces finished, seams welded notch to notch, waist on the band seam ring, centre seams on the centre lines, crotch loose; wrapped start; ARAP with the skin as a projection (`costura_shorts.py`, `vestir_shorts_repouso.py`, `importar_shorts.py`). Median stretch 0.3–3 % | `2026-12-08\roupas-parametricas\shorts_no_corpo\v3_ficha_v5_inicio_enrolado\` (v0–v2 kept) |

## Open, for later (Rafael hasn't asked for these)

- **Back hem:** crumples near the thigh, with local peaks of 40–60 % stretch.
- **Carla's waist:** her pieces' waist is 110 cm against a 79.2 cm elastic, a 1.39× gather. The hip difference is added up the whole side seam. One option is to taper it to zero at the waist. The band is drawn on the body's ring, without the gather.
- **`entreperna_curta`:** only `gancho_solto` is built. `barra_sobe` is not.
- **Epic `roupa-na-armadura`:** outlined only. Scope it with Rafael.

## Commands

```sh
R=/mnt/g/mocap-studio-downloads/review; H=human-model/investigations/rig-danca
# lines + skin (Blender, both bodies in one call)
python3 human-model/blender_run.py --blend $R/2026-11-29/caminhada_pose_a/caminhada_16_16.blend $H/medir_linhas_shorts.py OUT \
  cibele MOLDE_CIBELE.json $R/2026-11-15/corpo_novo/2nd_test_female.blend carla MOLDE_CARLA.json
# sheet, per body
python3 $H/ficha_shorts.py "$R/../models/conjunto_top_shorts/OneDrive_2026-11-28.zip" $R/2026-11-29/moldes_ajustados/medidas_$n.json \
  $R/2026-12-07/ficha_shorts/medidas/${n}_linha_cos.json $R/2026-12-07/roupas-parametricas/linha_do_quadril/${n}_linha_do_quadril.json OUT \
  --linhas LINHAS/${n}_linhas_shorts.json
# dress, per body (libigl venv, outside DEPENDENCIES.md), then one .blend
~/apps/garmentcode/venv/bin/python $H/vestir_shorts_repouso.py LINHAS $n MOLDE.json OUT
python3 human-model/blender_run.py --blend LINHAS/linhas_do_shorts.blend $H/importar_shorts.py LINHAS OUT OUT cibele carla
```

Sheet PNG: Playwright's Chromium (`~/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome --headless --screenshot --window-size=2000,3300`), from a copy of the HTML outside G:.
