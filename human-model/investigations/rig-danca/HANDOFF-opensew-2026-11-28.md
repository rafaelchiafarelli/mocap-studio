# Handoff: opensew-2 garments on the MPFB body (2026-11-24 → 2026-11-28)

For the next session. Start here, then `CLAUDE.md` in this folder (every `opensew_*.py` is described there) and
`human-model/docs/opensew2/` (de-para of the rigs, flow, sequence, the cloth maths, all in Portuguese for Rafael).

## Where things are

| What | Where |
|---|---|
| opensew-2 spike (MPFB link) | mocap-blender branch `fixes/0000fb/opensew-mpfb-link` (pushed, `810ab0a`), checked out as a separate worktree `~/workspace/mocap-blender-opensew` so the submodule checkout stays on Rafael's control-surface branch. `spikes/opensew_mpfb/`: `setup.sh`, `run_test.sh`, `test_mpfb_opensew.py`, `patches/0001` (measure live MPFB bodies), `patches/0002` (sewing force 15 / ≥50 stitch frames on sleeved garments). opensew-2 upstream pinned at `86b4322` (= its main; no newer commits). |
| Our scripts | mocap-studio branch `rig-danca` (pushed, up to `93645b5`), `human-model/investigations/rig-danca/opensew_*.py` |
| Docs | `human-model/docs/opensew2/` (drawio + side-cars, `04_matematica_da_roupa.md`), regenerate drawio with `_scripts/gerar_drawio.py` |
| Separate test Blender (Windows, GUI) | `G:\mocap-studio-downloads\apps\blender\5.2.2-opensew\blender-5.2.2-windows-x64\blender.exe`, own `portable/` folder: MPFB 2.0.18 + system assets + `clothing_design` **copied** (not linked) from the spike's `.cache/opensew-2` = committed 0001+0002. After any change to the patched add-on, re-copy it there. Scripts run in it with `HM_BLENDER=<that exe> python3 human-model/blender_run.py ...` |
| Separate test Blender (WSL, headless) | `~/apps/blender-5.2.2-opensew/blender`, own `portable/`; `clothing_design` is a symlink to the spike's `.cache/opensew-2/clothing_design` (whatever is checked out there) |
| Review files | `G:\mocap-studio-downloads\review\2026-11-24\opensew_danca\` (dance, first garments, sleeve diagnosis), `...\2026-11-27\` (rebuilt after 0002, posing file 06b, two bodies), `...\2026-11-28\` (editable patterns, ARADEFE outfit). Every `.blend` has an `abrir_*.bat` opening it in the separate Blender. |
| Patterns Rafael supplied | `G:\mocap-studio-downloads\models\conjunto_top_shorts\` (ARADEFE ARD-031 shorts, ARD-030 cropped hooded jacket: Audaces `.plt`, `.ads`, PDFs, tech sheets). `models\shirt\*.svg` is a fashion flat (no pattern). |

Never touch Rafael's main Blender on G: (`apps\blender\5.2.2\`) nor the control-surface work (submodule pointer
`mocap-blender` is left modified on purpose in mocap-studio: it belongs to the control-surface session).

## What was learned (measured)

1. **Bones were right.** opensew's roles resolve to the right bones on Nora (Mixamo), `HM_rig` (MPFB Rigify metarig)
   and MPFB's default rig; limb axes match the bones (0 mm, 0°). Rafael's suspicion of wrong bones in our patch was
   checked and ruled out (`01_armaduras_de_para.md`).
2. **Sleeves through the arm = opensew's unlimited sewing springs.** More than half of the sleeve-cap springs start
   crossing the arm; unlimited force drags cloth through. Same on opensew's own Nora without our patch. Patch 0002
   fixes it for women; the MPFB man's left sleeve still fails (open).
3. **opensew's own tests are blind** to an arm outside a sleeve (nearest-point penetration). The spike test has
   `sleeves_round_arms` (rays out of the arm axis); use ray checks, not nearest-point counts.
4. **Neckline on the nape / tops climbing**: opensew's bodice draft has front = back length and starts the panels on
   the front/back faces, not at the shoulder's high point (which sits behind mid-body). A pattern experiment that
   reached each panel to the high point fixed the dress and the T-shirt neckline but opened holes at the sleeve cap;
   Rafael rejected it ("horroroso", the drafted state "nunca vai funcionar") and is sure the problem is opensew's
   *pattern*. The experiment's diff is on G: (`2026-11-28\editar_molde\tentativa_molde_ombro_nao_commitada.diff`),
   not in any repo. **Do not resume arrangement changes.**
5. **Professional pattern (ARADEFE) confirms it**: front neck 5 cm deeper than back, front and back armholes
   different (22.8 / 28.0 cm), dropped shoulder. Converted by `opensew_ard.py`; the shorts drape like shorts.
6. **Cloth that never settles** with the body still = the collar fighting the neck, not a swing: damping does not
   help; pinning the cloth where it fits tight at rest does (`opensew_pose.py --fixar 5`).
7. **Blender gotchas**: a frame jump with live cloth saves a stale cache in the file; Mesh Cache must come before
   opensew's Subsurf/Solidify (its `order_modifiers` reorders); a Solidify on live cloth made it sag; name tests like
   `startswith("Cos")` catch `Costas`; HIP_BACK pieces turn the opposite way from HIP_FRONT.
8. **Springs through the body are the recurring failure**: sleeves (cap→armhole), shoulders (front→back over the
   trapezius), shorts (inseam/crotch through the pelvis). Capping the sewing force (15) and arranging pieces so seams
   start close are what worked.

## State of the ARADEFE outfit (`opensew_ard.py`, `review\2026-11-28\conjunto_ard\`)

- `--tamanho P|M|G|GG` (default M), `--costurar`, `--giro-traseiro F` (default 0.3).
- Edges are named in corner order per piece (`PIECES`/`EDGES` in the script); size-M polylines `#22` dianteiro,
  `#48` traseiro, `#74` lateral, `#83` frente, `#57` costas, `#19` manga, `#155` capuz (sizes P..GG listed per piece).
- Not in the files, chosen: waistband at elastic length (`ELASTIC` = 0.92 × girth), lines used as cut lines
  (seam allowance not removed), cuffs and hood lining left out, shorts sewn at force 15 / 75 frames.
- **Open**: jacket holes and spikes at the top of the shoulder (armhole meets cap), hood crumpled at the nape and the
  front crossing showing as a rectangle; a small knot at the top of the front crotch of the shorts.

## Rafael's preferences in this work (see also the memory files)

- Portuguese; short; explain before fixing when he asks for an explanation; show results in the separate Blender with
  a `.bat`; keep every attempt with a clear name (never overwrite review files); no renders for him unless asked
  (renders for my own checking are fine).
- He wants to edit patterns himself (`opensew_molde.py` files + `review\2026-11-28\editar_molde\LEIA_como_editar_o_molde.txt`).
- He resists changes that look specific to one garment; prefers general rules and the pattern being right.
- Commit/push only when he asks (he has been asking at each step of this work).

## Likely next steps (ask him first)

1. Jacket shoulder holes: check cap↔armhole spring crossing (as for the T-shirt) and the sleeve's arrangement height for
   a dropped shoulder.
2. Hood: arrangement (spin/height) and the crossing (`neck_over`); maybe sew the hood after the body.
3. Add the cuffs (`PUNHO`) and decide on the seam allowance (ask if the .plt lines include it).
4. If he wants opensew's own presets fixed, redraft their bodices with the professional pattern's rules (front/back
   from the high point, different armholes) rather than changing the arrangement.
