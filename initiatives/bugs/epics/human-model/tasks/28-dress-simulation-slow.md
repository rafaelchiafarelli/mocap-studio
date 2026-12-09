# The dress takes ~25 minutes of every rig-danca run, and monta.sh cannot skip it

- **Symptom:** `human-model/investigations/rig-danca/monta.sh` spends 22–30 min on step 04's dress simulation, against about 1 min for steps 00–03 (rig, controls, dance, breast springs). That is about 95% of a run, and four runs (two bodies, with and without DQ) take about 2 h. Measured by file times, from `04_vestido_repouso` (or `03_seios_mola`) to `04_vestido_danca`:
  - 23, 30, 28 and 27 min for `review\2026-11-15\rig_danca_v3`, `_v4`, `_v5` and `_v5_pose_a_pose`;
  - 22 min for `review\2026-12-07\corpo_molas\danca_carla_torcao_sem_dq`;
  - 25 min for `review\2026-12-08\corpo_molas\danca_cibele_sem_dq`.

  All of these used `Sun_Dress_Short` (5,158 vertices) over 401 frames.
- **Where:** `human-model/investigations/rig-danca/dress_dance.py`, cloth settings (`st.quality = 10`, `collision_quality = 4`, self-collision on); `monta.sh` line 29 always runs the simulation.
- **Reproduce:** `sh human-model/investigations/rig-danca/monta.sh BODY.blend OUT_DIR` and compare the file times of the `04_` files.
- **Impact:** judging skin or motion waits ~25 min per body and variant for a dress the judgment does not use. On 2026-12-08 Rafael stopped a run and the rest ran steps 00–03 by hand. `rig-danca/CLAUDE.md`'s "v1's full run: about 40 s" was the long Sundress (3,250 vertices) and does not hold for the short one, the default since 2026-11-15.
- **Status:** Open. Likely fix: a `monta.sh` option to stop after step 03, then measure what quality, collision quality and self-collision cost.
