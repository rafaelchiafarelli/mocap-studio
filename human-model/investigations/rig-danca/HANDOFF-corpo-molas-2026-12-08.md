# Handoff: corpo-molas task 1 (twist bones), the twist spread, fix 000101, and what is left (2026-12-08)

For the next session. Rafael reads Portuguese: answer him in pt-BR. Everything he looks at goes in
`G:\mocap-studio-downloads\review\<date>\`, each run under its own name, never overwritten, every `.blend` with its
`abrir_*.bat`, no renders or videos unless he asks. Run Blender only through `human-model/blender_run.py`, the
portable 5.2.2 on G: with MPFB; paths given to it must be under `/mnt/g`, and it turns only arguments that start with
`/` into Windows paths.

## Where it stands

- **Task 1** (`initiatives/corpo-molas/epics/limites-torcao/tasks/1-ossos-de-torcao-done.md`, with its 12-08
  revision): twist bones in `human-model/investigations/pose-capture/ossos_torcao.py`, used by `rig_body.py`,
  `../rig-danca/bake_rig.py` and `../rig-danca/caminhada_cmu.py`. The as-built is in `pose-capture/CLAUDE.md` and
  `rig-danca/CLAUDE.md`.
- **Rafael's decisions** (2026-12-07/08):
  - twist bones as children over the segment's distal half;
  - the CMU walk shares the code;
  - the test pose with the distal bone held is ruled out ("não existe torção de ante-braço sem torção das mãos");
  - the twist spread along forearm and shin (`SPREAD`: segment bone 0.25, its twist bone 0.75, hand or foot 1), which
    replaced the same day's wrist/ankle lock (it creased the elbow);
  - DQ and no DQ, Cibele and Carla, all in one review file (`comparar_torcao.py` + `juntar_revisao.py`);
  - wait for him before merging into `dev`.
- **Fix 000101** (`fixes/000101/hand-contact-twist-groups`, pushed, not in `dev` yet): `hand_contact.py` read the
  twist groups `DEF-*.001` as body, so every hand was pushed ~80 mm in nearly every frame (Rafael saw Carla go through
  her body). Merged into `1-ossos-de-torcao`. Id 000100 was taken on the remote by another session
  (`fixes/000100/controles-animador-initiative`).
- **The 12-07 review** (`review\2026-12-07\corpo_molas\`) has wrong dances (the hand_contact bug); its LEIA.txt says
  so at the top.

## Git

- **Branches:** `1-ossos-de-torcao` holds the spread and this handoff (pushed). The chain `tasks`,
  `limites-torcao`, `epics`, `corpo-molas` and `features` was merged and pushed with the 12-07 version only. Merge
  again, `--no-ff`, after the 12-08 results are checked.
- **Worktrees:** `~/workspace/mocap-studio-torcao` (`1-ossos-de-torcao`) and `~/workspace/mocap-studio-fix100` (the
  fix). The main clone `~/workspace/mocap-studio` is used by another session (roupas-parametricas, controles-animador)
  with `dev` checked out. That session committed part of task 1 (rig_body.py, bake_rig.py, caminhada_cmu.py and their
  CLAUDE.md lines) inside its `5c5a7ff plan(roupas-parametricas)`, already on `origin/dev`; it was not rewritten.
- **`dev`:** pending, only when Rafael says the other session is done. Merge `fixes/000101/...` into `dev` (then the
  follow-up that removes the fix's bug mention if any), then `features` into `dev`, `--no-ff`, and push.

## The 12-08 runs

- **`review\2026-12-08\corpo_molas_torcao_espalhada\` (the current one):** the twist spread, Cibele and Carla, with and
  without DQ, steps 00-03 (no dress, bug 28), CMU walks, `poses_teste.blend` and `corpo_molas_tudo.blend` (scenes
  `poses_teste`, `danca` and `caminhada`). Measures in `pose-capture/CLAUDE.md`, "Twist bones with the spread, measured".
- **`review\2026-12-08\corpo_molas\`:** the same with the lock it replaced (the elbow creased).
- **Hands** in every dance: 1-6 frames left at the 5 mm yield, as on 11-15.

**State when this was written (2026-12-08 21:40):** the spread is committed and pushed on `1-ossos-de-torcao`. The run
into `corpo_molas_torcao_espalhada\` was still going, so the chain was merged up to `features` with the lock version
only. If the session that started the run is gone, do the following:

1. Check that `corpo_molas_tudo.blend` exists and that no `*.log` there has a Traceback. If something is missing, rerun
   only that part under a new name. This is the script, run from the worktree (it was in a scratchpad):

```sh
#!/bin/sh
# the rest of the 12-08 runs without the dress (Rafael, option A), with the twist spread: monta.sh's steps 00-03, the walks, one review file
set -e
cd /home/rafael/workspace/mocap-studio-torcao
H=human-model; PC=$H/investigations/pose-capture; RD=$H/investigations/rig-danca
R=/mnt/g/mocap-studio-downloads/review/2026-12-08/corpo_molas_torcao_espalhada
CAR=/mnt/g/mocap-studio-downloads/review/2026-11-15/corpo_novo/2nd_test_female.blend
CAP=/mnt/g/mocap-studio-downloads/review/2026-11-14/pose_capture/15_chao_e_contatos/contatos.npz
BVH=/mnt/g/mocap-studio-downloads/models/cmu_mocap/16_16.bvh
bat() { n=$(basename "$1" .blend); d=$(dirname "$1"); printf '@echo off\r\nstart "" "G:\\mocap-studio-downloads\\apps\\blender\\5.2.2\\blender-5.2.2-windows-x64\\blender.exe" "%%~dp0%s.blend"\r\n' "$n" > "$d/abrir_$n.bat"; }
mkdir -p $R
CIB=/mnt/g/mocap-studio-downloads/review/2026-12-07/corpo_molas/cibele_sem_rig.blend
for body in cibele carla; do [ $body = cibele ] && BB=$CIB || BB=$CAR
for dq in sem com; do
  O=$R/danca_${body}_${dq}_dq; mkdir -p $O/00_verificacao_rig
  F=""; [ $dq = com ] && F=--dq
  echo "== $O $(date +%T)"
  python3 $H/blender_run.py --blend $BB $PC/rig_body.py $O/00_corpo_com_rig.blend $O/00_verificacao_rig $F > $O/00_rig_body.log 2>&1
  python3 $H/blender_run.py --blend $O/00_corpo_com_rig.blend $RD/rig_controls.py $O/01_rig_controles.blend $O/01_rig_controles.json > $O/01.log 2>&1
  python3 $H/blender_run.py --blend $O/01_rig_controles.blend $RD/drive_controls.py $CAP $O/02_movimento_controles.blend $O/02_movimento_controles.json > $O/02.log 2>&1
  python3 $H/blender_run.py --blend $O/02_movimento_controles.blend $RD/breast_spring.py $O/03_seios_mola.blend $O/03_seios_mola.json $RD/seios.json > $O/03.log 2>&1
done; done
for d in $R/danca_*; do for f in $d/*.blend; do bat $f; done; done
for body in cibele carla; do for dq in sem com; do
  F=""; [ $dq = com ] && F=--dq
  C=""; [ $body = carla ] && C="--corpo $CAR"
  W=$R/caminhada_${body}_${dq}_dq.blend
  echo "== $W $(date +%T)"
  [ -f $W ] || python3 $H/blender_run.py $RD/caminhada_cmu.py $BVH $W $C $F > ${W%.blend}.log 2>&1; bat $W
done; done
K=$R/poses_teste.blend
python3 $H/blender_run.py $PC/comparar_torcao.py $K cibele $R/danca_cibele_sem_dq/00_corpo_com_rig.blend carla $R/danca_carla_sem_dq/00_corpo_com_rig.blend > $R/poses_teste.log 2>&1
T=$R/corpo_molas_tudo.blend
python3 $H/blender_run.py --blend $K $PC/juntar_revisao.py $T \
  --cena danca cibele_sem_DQ $R/danca_cibele_sem_dq/03_seios_mola.blend cibele_com_DQ $R/danca_cibele_com_dq/03_seios_mola.blend carla_sem_DQ $R/danca_carla_sem_dq/03_seios_mola.blend carla_com_DQ $R/danca_carla_com_dq/03_seios_mola.blend \
  --cena caminhada cibele_sem_DQ $R/caminhada_cibele_sem_dq.blend cibele_com_DQ $R/caminhada_cibele_com_dq.blend carla_sem_DQ $R/caminhada_carla_sem_dq.blend carla_com_DQ $R/caminhada_carla_com_dq.blend > $R/corpo_molas_tudo.log 2>&1
bat $T; bat $K
echo FIM $(date +%T)
```

2. **Hands:** in each `danca_*\02_movimento_controles.json`, `hands_against_body.rounds` should end at a few frames
   at the 5 mm yield.
3. **Sections:** read `sections` and `twist_after_spread_deg` in both bodies' `rig_report.json`. Write the 12-08 spread
   `LEIA.txt` in pt-BR (the lock version's `corpo_molas\LEIA.txt` is the model): what each file shows, the table, and
   the open questions. Add a note at the top of `corpo_molas\LEIA.txt` that it is replaced by the spread.
4. Put the numbers into `pose-capture/CLAUDE.md` ("Twist bones with the spread, measured"). Run the suite, commit,
   merge up to `features` with `--no-ff`, push. Tell Rafael the path and wait for his verdict.

**Left after that:** `dev` (see Git) and Rafael's verdict.

## Open questions for Rafael

- **`--dq`:** off (today's default) or on?
- **The spread (0.25 / 0.75):** keep it?
- **The thigh and upper-arm twist bones** barely move in the captured dance: Rigify's IK does not twist shin or forearm
  against thigh or upper arm, so those limbs twist at hip and shoulder, which task 2 (joint limits) covers.

## Not started

- Task 2 (joint limits) and task 3 (controlled hands) of this epic.
- Every spring except the breasts': muscles are epic 3, fat and springs epic 4. Rafael asked on 12-08; the answer was
  "not yet".
