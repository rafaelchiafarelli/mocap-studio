# Handoff: roupas-parametricas, epic ficha-tecnica, and a broken dev (2026-12-08)

For the next session. Rafael reads Portuguese. Everything he looks at goes in `G:\mocap-studio-downloads\review\<date>\`.

## Where to work

- **Clone:** `~/workspace/mocap-studio-roupas`, the roupas-parametricas chain only. `~/workspace/mocap-studio` carries the corpo-molas chain and another session's work: don't commit or switch branches there.
- **Chain:** `dev → features → roupas-parametricas → epics → ficha-tecnica → tasks → <task>`. `features`, `epics` and `tasks` are **local only**: origin's branches of those names belong to corpo-molas. Push only the task branches, `roupas-parametricas` and `dev`.
- **Plan:** `initiatives/roupas-parametricas/` (goal, decisions, epics). Rafael's pattern rules: `HANDOFF-ficha-shorts-2026-12-07.md`, "Rafael's pattern rules".
- **Commits:** stage named paths only, never `git commit -a`.

## Done (2026-12-07)

| Task | Result | Review files |
|---|---|---|
| `1-linha-do-quadril` | `medir_quadril.py` + `fita_extra.pit`: hip line halfway between the navel and glute sections (Rafael), configurable per garment in `fichas_ard.json`. Cibele 12.7 cm under the waist, Carla 9.8. | `review\2026-12-07\roupas-parametricas\linha_do_quadril\` (`.blend` + `.bat` + JSON per body) |
| `2-ficha-shorts-v3` | Sheet v3: size by the fullest glute girth (Rafael); hip difference shared by every piece by its width at the hip line; waistband as a fixed step; ease, seam and notch checks against the source pattern. Cibele P, Carla GG, every check passes. | `review\2026-12-07\ficha_shorts\ficha_tecnica_v3\<cibele\|carla>\` |

Both are merged into the local `tasks`. The suite is `sh human-model/hm.sh pytest` (14 tests).

## Next

1. **Rafael's verdict on both sheets and both hip-line `.blend` files.** This is the epic's gate. If he approves, merge `tasks → ficha-tecnica → epics → roupas-parametricas → features → dev`, `--no-ff`, and push `dev` and `roupas-parametricas`. Fix the dev below first.
2. **Open findings** (in `rig-danca/CLAUDE.md`, under `ficha_shorts.py`): ARD-031's strip back edge is 0.6 cm longer than the back's side. That seam's notches miss by 0.3 cm in M, G and GG. **Checked against the PDF (2026-12-08): the miss is in the source; `NOTCH_PATHS` is right.** **Closed (Rafael, 2026-12-08):** it is factory ease for a light gather; left as the source has it, and placing the garment spreads the extra along the seam (epic `vestir-no-repouso`).
3. **Epic 2 is now `vestir-no-repouso` (2026-12-08):** epic ficha-tecnica closed by Rafael and merged up to `epics`; `vestir-no-repouso` absorbs `linhas-no-corpo`, pose A, all bodies in one `.blend`. Task 1 `1-linhas-do-shorts` done the same day (`medir_linhas_shorts.py`, `review\2026-12-08\roupas-parametricas\linhas_do_shorts\`), awaiting Rafael's look; task 2 `2-shorts-no-corpo` outlined, to scope with him (open: Carla's GG is 5 cm short on the inside leg for a level hem) (`initiatives/roupas-parametricas/epics/vestir-no-repouso/`).
4. Every result for **both Cibele and Carla** (Rafael).

## dev is broken: wait for the other session

- **What happened:** commit `5c5a7ff` (a roupas-parametricas plan commit, made with `commit -a` in `~/workspace/mocap-studio`) swept in another session's uncommitted corpo-molas task 1 work. That work was pushed to `dev`: `pose-capture/rig_body.py`, `rig-danca/bake_rig.py`, `rig-danca/caminhada_cmu.py`, and both folders' `CLAUDE.md`.
- **What is missing:** its new files `pose-capture/ossos_torcao.py` and `comparar_torcao.py` were untracked and did not go. On `dev`, `rig_body.py` imports a module that is not there, so `monta.sh` fails. pytest still passes.
- **Rafael (2026-12-08): let the other session finish.** Once it has committed its task, check whether `dev` holds `ossos_torcao.py` (`git ls-tree origin/dev human-model/investigations/pose-capture/`).
  - If it doesn't, ask Rafael: revert those five files on `dev` (a `fixes/000100/...` from this clone), or wait for corpo-molas to merge up.
- **This clone's branches carry `5c5a7ff` too** (they start from that `dev`). Merging them up adds nothing new.

## Commands

```sh
R=/mnt/g/mocap-studio-downloads/review; H=human-model/investigations/rig-danca
# hip line (Blender), per body
python3 human-model/blender_run.py --blend $R/2026-11-29/caminhada_pose_a/caminhada_16_16.blend $H/medir_quadril.py 'G:\...\linha_do_quadril' cibele
# sheet v3, per body
python3 $H/ficha_shorts.py "$R/../models/conjunto_top_shorts/OneDrive_2026-11-28.zip" $R/2026-11-29/moldes_ajustados/medidas_cibele.json \
  $R/2026-12-07/ficha_shorts/medidas/cibele_linha_cos.json $R/2026-12-07/roupas-parametricas/linha_do_quadril/cibele_linha_do_quadril.json OUT_DIR
```

Carla: `2nd_test_female.blend` (`review\2026-11-15\corpo_novo\`), `medidas_carla.json`, `carla_linha_cos.json` (its crotch fails at 7 and 10 cm). For the PNG, use headless Chrome as in `HANDOFF-ficha-shorts-2026-12-07.md`, `--window-size=2000,3300`.
