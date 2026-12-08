# Handoff: corpo-molas task 1 (twist bones), the wrist/ankle lock, fix 000101, and what is left (2026-12-08)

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
  - wrist and ankle locked at a few degrees (`LOCKS`, 10° by eye), the rest going into forearm and shin, the shares
    (0.5) unchanged;
  - DQ and no DQ, Cibele and Carla, all in one review file (`comparar_torcao.py` + `juntar_revisao.py`);
  - wait for him before merging into `dev`.
- **Fix 000101** (`fixes/000101/hand-contact-twist-groups`, pushed, not in `dev` yet): `hand_contact.py` read the
  twist groups `DEF-*.001` as body, so every hand was pushed ~80 mm in nearly every frame (Rafael saw Carla go through
  her body). Merged into `1-ossos-de-torcao`. Id 000100 was taken on the remote by another session
  (`fixes/000100/controles-animador-initiative`).
- **The 12-07 review** (`review\2026-12-07\corpo_molas\`) has wrong dances (the hand_contact bug); its LEIA.txt says
  so at the top.

## Git

- **Branches:** `1-ossos-de-torcao` holds the lock commit and this handoff (pushed). The chain `tasks`,
  `limites-torcao`, `epics`, `corpo-molas` and `features` was merged and pushed with the 12-07 version only. Merge
  again, `--no-ff`, after the 12-08 results are checked.
- **Worktrees:** `~/workspace/mocap-studio-torcao` (`1-ossos-de-torcao`) and `~/workspace/mocap-studio-fix100` (the
  fix). The main clone `~/workspace/mocap-studio` is used by another session (roupas-parametricas, controles-animador)
  with `dev` checked out. That session committed part of task 1 (rig_body.py, bake_rig.py, caminhada_cmu.py and their
  CLAUDE.md lines) inside its `5c5a7ff plan(roupas-parametricas)`, already on `origin/dev`; it was not rewritten.
- **`dev`:** pending, only when Rafael says the other session is done. Merge `fixes/000101/...` into `dev` (then the
  follow-up that removes the fix's bug mention if any), then `features` into `dev`, `--no-ff`, and push.

## The 12-08 runs (started 2026-12-08 ~20:20 in the background, about 2 h)

Output `G:\mocap-studio-downloads\review\2026-12-08\corpo_molas\`: `danca_<cibele|carla>_<sem|com>_dq\` (monta.sh,
default capture; 00_verificacao_rig with rig_report.json and close-ups), `caminhada_<body>_<sem|com>_dq.blend`
(CMU 16_16), `poses_teste.blend`, `corpo_molas_tudo.blend` (scenes `poses_teste`, `danca`, `caminhada`), logs beside
each. The script (it was in a scratchpad), run from the worktree:

```sh
#!/bin/sh
set -e
cd /home/rafael/workspace/mocap-studio-torcao
H=human-model; PC=$H/investigations/pose-capture; RD=$H/investigations/rig-danca
R=/mnt/g/mocap-studio-downloads/review/2026-12-08/corpo_molas
mkdir -p $R
CIB=/mnt/g/mocap-studio-downloads/review/2026-12-07/corpo_molas/cibele_sem_rig.blend
CAR=/mnt/g/mocap-studio-downloads/review/2026-11-15/corpo_novo/2nd_test_female.blend
BVH=/mnt/g/mocap-studio-downloads/models/cmu_mocap/16_16.bvh
bat() { n=$(basename "$1" .blend); d=$(dirname "$1"); printf '@echo off\r\nstart "" "G:\\mocap-studio-downloads\\apps\\blender\\5.2.2\\blender-5.2.2-windows-x64\\blender.exe" "%%~dp0%s.blend"\r\n' "$n" > "$d/abrir_$n.bat"; }
for body in cibele carla; do
  [ $body = cibele ] && B=$CIB || B=$CAR
  for dq in sem com; do
    O=$R/danca_${body}_${dq}_dq; mkdir -p $O/00_verificacao_rig
    F=""; [ $dq = com ] && F=--dq
    echo "== $O $(date +%T)"
    python3 $H/blender_run.py --blend $B $PC/rig_body.py $O/00_corpo_com_rig.blend $O/00_verificacao_rig $F > $O/00_rig_body.log 2>&1
    sh $RD/monta.sh $B $O > $O/monta.log 2>&1
    W=$R/caminhada_${body}_${dq}_dq.blend
    C=""; [ $body = carla ] && C="--corpo $CAR"
    python3 $H/blender_run.py $RD/caminhada_cmu.py $BVH $W $C $F > ${W%.blend}.log 2>&1; bat $W
  done
done
K=$R/poses_teste.blend
python3 $H/blender_run.py $PC/comparar_torcao.py $K cibele $R/danca_cibele_sem_dq/00_corpo_com_rig.blend carla $R/danca_carla_sem_dq/00_corpo_com_rig.blend > $R/poses_teste.log 2>&1
T=$R/corpo_molas_tudo.blend
python3 $H/blender_run.py --blend $K $PC/juntar_revisao.py $T \
  --cena danca cibele_sem_DQ $R/danca_cibele_sem_dq/03_seios_mola.blend cibele_com_DQ $R/danca_cibele_com_dq/03_seios_mola.blend carla_sem_DQ $R/danca_carla_sem_dq/03_seios_mola.blend carla_com_DQ $R/danca_carla_com_dq/03_seios_mola.blend \
  --cena caminhada cibele_sem_DQ $R/caminhada_cibele_sem_dq.blend cibele_com_DQ $R/caminhada_cibele_com_dq.blend carla_sem_DQ $R/caminhada_carla_sem_dq.blend carla_com_DQ $R/caminhada_carla_com_dq.blend > $R/corpo_molas_tudo.log 2>&1
bat $T; bat $K
echo FIM $(date +%T)
```

If a run is missing (its log has a Traceback, or `FIM` never printed), rerun only what is missing under a new name.

## To do when the runs end

1. **Hands:** in each `danca_*\02_movimento_controles.json`, `hands_against_body.rounds` must look like 15/11's v3: a
   few frames past the 5 mm yield at the end, not ~340 frames at 80 mm.
2. **Where the twist went in the motions:** run this on each `danca_*\03_seios_mola.blend` and each `caminhada_*.blend`
   (`python3 human-model/blender_run.py --blend FILE SCRIPT`). It prints the largest twist of each twist bone, and
   should be extended to forearm/hand and shin/foot to show the lock holding:

```python
import bpy, math, json
rig = bpy.data.objects.get("HM_rig") or bpy.data.objects["rig"]
s = bpy.context.scene
names = [b.name for b in rig.data.bones if b.name.startswith("DEF-") and b.name.endswith(".001")]
mx = dict.fromkeys(names, 0.0)
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f)
    for n in names:
        pb = rig.pose.bones[n]
        q = rig.convert_space(pose_bone=pb, matrix=pb.matrix, from_space="POSE", to_space="LOCAL").to_quaternion()
        mx[n] = max(mx[n], abs((2 * math.degrees(math.atan2(q.y, q.w)) + 180) % 360 - 180))
print("TWIST", json.dumps({k: round(v, 1) for k, v in mx.items()}))
```

3. **Sections:** read `sections` and `twist_after_lock_deg` of both bodies' `rig_report.json`. This is what Carla gave
   in the trial run (left side; area / rest):

| pose | joint | merge | twist+lock | merge+DQ | twist+lock+DQ |
|---|---|---|---|---|---|
| hand +90° | wrist | 0.55 | 1.00 | 0.85 | 1.00 |
| hand +90° | elbow | 1.00 | 1.12 | 1.00 | 1.24 |
| hand -90° | wrist | 0.52 | 1.00 | 0.83 | 1.00 |
| hand -90° | elbow | 1.00 | 0.89 | 1.00 | 1.03 |
| foot +45° | ankle | 0.91 | 1.00 | 1.00 | 1.00 |
| foot +45° | knee | 1.00 | 0.98 | 1.00 | 1.00 |
| foot -45° | ankle | 0.90 | 1.00 | 0.99 | 1.00 |
| foot -45° | knee | 1.00 | 0.94 | 1.00 | 0.96 |

   With the lock, the hand ends at 10° and the forearm at 80°, the foot at 10° and the shin at 35°.
4. **Docs:** write the new numbers into `pose-capture/CLAUDE.md`, replacing the bullet "Twist bones, first measure"
   (12-07, the ruled-out test, and dance numbers taken with the hand_contact bug). Write the 12-08 `LEIA.txt` in pt-BR
   in the review folder: what each file shows, the table, the open questions below.
5. **Merge and push:** commit, run the suite (`hm.sh pytest` and
   `hm.sh --ref python human-model/investigations/pose-capture/test_two_cameras.py`), merge up to `features` with
   `--no-ff`, push. Tell Rafael the review path and wait for his verdict.

## Open questions for Rafael

- **`--dq`:** off (today's default) or on?
- **The shares (0.5):** keep them?
- **The elbow:** with the lock, the forearm turns as one block (80° at a hand turn of 90°) against the upper arm's
  twist bone (40°). The candy-wrapper moved from the wrist to just below the elbow: a visible crease in the close-up
  `mao_+90_torcao_dq.png`, area 1.24 with DQ. Anatomically, pronation is spread along the forearm (elbow 0, wrist
  full). Rafael chose the lock over that on 12-08: show him the crease and ask again.
- **The thigh and upper-arm twist bones** barely move in the dance (12-07: 0° and ~2°). Rigify's IK does not twist
  shin or forearm against thigh or upper arm, so those limbs twist at hip and shoulder, which task 2 (joint limits)
  covers.

## Not started

- Task 2 (joint limits) and task 3 (controlled hands) of this epic.
- Every spring except the breasts': muscles are epic 3, fat and springs epic 4. Rafael asked on 12-08; the answer was
  "not yet".
