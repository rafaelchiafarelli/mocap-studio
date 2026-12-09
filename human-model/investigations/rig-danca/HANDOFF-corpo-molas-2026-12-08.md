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

## The 12-08 runs (done)

Output `G:\mocap-studio-downloads\review\2026-12-08\corpo_molas\`, with `LEIA.txt` in pt-BR. Open
`corpo_molas_tudo.blend` first: scenes `poses_teste`, `danca` and `caminhada`, Cibele and Carla, with and without DQ.
Rafael stopped the first script, since the dress took 25 min per dance (bug 28). `danca_cibele_sem_dq` has the dress;
`danca_cibele_com_dq` has steps 00-03 and `04_vestido_repouso`; the Carla runs have steps 00-03 only. The results are
in `pose-capture/CLAUDE.md` ("Twist bones with the lock, measured"). Hands: 1-6 frames left at the 5 mm yield in every
dance, as on 11-15.

**Done:** the chain is merged up to `features` and pushed. **Left:** `dev` (see Git) and Rafael's verdict on the
questions below.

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
