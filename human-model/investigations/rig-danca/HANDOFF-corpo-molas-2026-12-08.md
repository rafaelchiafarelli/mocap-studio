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

- **Branches:** the chain `1-ossos-de-torcao` → `tasks` → `limites-torcao` → `epics` → `corpo-molas` → `features` holds
  everything, the spread included, merged `--no-ff` and pushed (`features` at `d5a6766`). `dev` does not have it yet.
- **Worktrees:** `~/workspace/mocap-studio-torcao` (`1-ossos-de-torcao`) and `~/workspace/mocap-studio-fix100` (the
  fix). The main clone `~/workspace/mocap-studio` is used by another session (roupas-parametricas, controles-animador)
  with `dev` checked out: do not switch branches there. That session committed part of task 1 (rig_body.py,
  bake_rig.py, caminhada_cmu.py and their CLAUDE.md lines) inside its `5c5a7ff plan(roupas-parametricas)`, already on
  `origin/dev`; it was not rewritten.
- **`dev`:** pending, only when Rafael says the other session is done. Merge `fixes/000101/hand-contact-twist-groups`
  into `dev`, then `features`, both `--no-ff`, run the suite, push. Fix ids: the next free one is above 000101
  (check `git ls-remote --heads origin 'fixes/*'`, other sessions take ids too).
- **Bugs recorded:** 28, the dress takes ~25 min of every `monta.sh` run
  (`initiatives/bugs/epics/human-model/tasks/28-dress-simulation-slow.md`).

## The review (2026-12-08)

- **`review\2026-12-08\corpo_molas_torcao_espalhada\` (current):** the twist spread, Cibele and Carla, with and
  without DQ: dances (steps 00-03, no dress, because of bug 28), CMU walks, `poses_teste.blend`, and
  `corpo_molas_tudo.blend` with the scenes `poses_teste`, `danca` and `caminhada`. `LEIA.txt` in pt-BR. The measures
  are in `pose-capture/CLAUDE.md` ("Twist bones with the spread, measured").
- **`review\2026-12-08\corpo_molas\`:** the lock it replaced, which creased the elbow. Its LEIA says so.
- **`review\2026-12-07\corpo_molas\`:** wrong dances (the hand_contact bug). Its LEIA says so; its `cibele_sem_rig.blend`
  (Cibele without rig, from `opensew_corpo.py`, 0 mm from the walk's body) is the Cibele input of every run.
- **How it was made**, from the worktree, for each body (Cibele `review\2026-12-07\corpo_molas\cibele_sem_rig.blend`,
  Carla `review\2026-11-15\corpo_novo\2nd_test_female.blend`) and each of no `--dq` / `--dq`:
  - `rig_body.py BODY → OUT/00_corpo_com_rig.blend OUT/00_verificacao_rig [--dq]`;
  - `rig_controls.py`, then `drive_controls.py` with the default capture, then `breast_spring.py`, as `monta.sh` lines
    25-27;
  - `caminhada_cmu.py 16_16.bvh OUT.blend [--corpo CARLA] [--dq]`;
  - `comparar_torcao.py OUT.blend cibele A.blend carla B.blend`;
  - `juntar_revisao.py` on it, with `--cena danca ...` (the four `03_seios_mola.blend`) and `--cena caminhada ...`.
- **Checks to repeat on a new run:**
  - **Hands:** `02_movimento_controles.json` `hands_against_body.rounds` must end at a few frames at the 5 mm yield.
  - **Sections:** `rig_report.json` `sections` and `twist_after_spread_deg`.
  - **Twist in motion:** each bone's largest local twist over the timeline. `ossos_torcao.twist_deg` on
    `convert_space(..., "POSE", "LOCAL")` gives a twist bone's; `ossos_torcao.twist_about_parent` gives the hand's or
    foot's turn about forearm or shin.
- **Measured in the dance with the spread:** the right hand turns up to ~96° in all (forearm 24°, its twist bone
  ~72°). The upper arms' twist bones turn up to ~8° and the thighs' up to ~5°.

**Left:** `dev` (see Git) and Rafael's verdict on the questions below.

## Open questions for Rafael

- **`--dq`:** off (today's default) or on? With DQ the wrist keeps even more of its area.
- **The spread (0.25 / 0.75):** keep it?
- **The thigh and upper arm twist little in the captured dance:** Rigify's IK does not twist shin or forearm against
  thigh or upper arm, so those limbs twist at hip and shoulder. Task 2 (joint limits) covers that.

## Not started

- Task 2 (joint limits) and task 3 (controlled hands) of this epic.
- Every spring except the breasts': muscles are epic 3, fat and springs epic 4. Rafael asked on 12-08; the answer was
  "not yet".
