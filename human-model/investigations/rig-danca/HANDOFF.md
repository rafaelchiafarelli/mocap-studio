# Handoff: the dance through rig controls (rig-danca)

Started 2026-11-15. The as-built is in [CLAUDE.md](CLAUDE.md). Review files are in `G:\mocap-studio-downloads\review\2026-11-15\rig_danca\`, each `.blend` with its `abrir_*.bat`.

## Why

Rafael's verdict on pose-capture (2026-11-15): the tetrahedral body was "another totally wrong path". Its big experiment showed that almost nothing works:
- the same clothes can't go on any model;
- no parameter set gave an acceptable result;
- seams at hands, feet and head, inverted tetrahedra, checkered parts and the cloth were all unsolved.

He calls this the last attempt before rethinking the project.

## What Rafael decided (2026-11-15)

1. **Controls for MPFB's armature, moved by the capture** (filtered, with gain to rescue a take). The controls keep the motion human. Physics goes on top of the rig, not in tetrahedra.
2. **One whole pass on the dance**, not one part at a time ("vamos tentar com tudo").
3. **Folds and sway approximated** (corrective shapes, springs), not simulated skin.
4. **The kind of physics is still open.** It is to be investigated together. This pass uses the skin waves that already exist (`tools/skin_waves.py`).
5. **Gain rescues takes.** It applies per region and leaves the capture untouched (`amplify_capture.py`). Neutral by default.
6. **Clothes:**
   - They are on the model before the animation (learned in pose-capture).
   - **The long Sundress** (SundressBundle, WojackOWL, CC-BY) was chosen over jeans and top.
   - A skirt needs cloth simulation, so the skirt is Blender cloth and the bodice follows the rig.
7. **No folds on clothes for now.** Ready-made corrective shapes don't exist outside closed ecosystems (Daz). Rafael doesn't want to make them.
8. **The body:** the one used so far (`02_corpo_com_rig.blend`, Rafael's MPFB woman).
9. **Respect what pose-capture learned:**
   - cloth must collide with the arms and hands, not only the trunk;
   - no non-anatomical motion;
   - the floor is level;
   - nothing tied to this one case.

## Steps (see `monta.sh`)

| Step | Script | Output |
|---|---|---|
| 1 | `rig_controls.py` | `01_rig_controles.blend`: Rigify's control rig, IK arms and legs with poles, knee and elbow limits, chest limit |
| 2 | `drive_controls.py` (+ `bake_rig.py`) | `02_movimento_controles.blend`: the capture on the controls, retargeted; HM_rig baked from them |
| 3 | pose-capture's `hand_pendulum.py` | `03_maos_pendulo.blend` |
| 4 | `blender/skin_dump.py`, `tools/skin_waves.py`, `blender/wave_bake.py` | `04_ondas/`, `04_ondas_pele.blend` |
| 5 | `dress_dance.py` | `05_vestido_repouso.blend` (fit only), `05_vestido_danca.blend` (skirt simulated) |
| 6 | pose-capture's `stage_video.py --no-frames` | `06_cenario_danca.blend` |

## Open

- Rafael's verdict on `06_cenario_danca.blend`.
- Which physics on top of the rig (see decision 4).
- Clothes on other bodies (MPFB's fitting doesn't hold for far bodies: pose-capture's experiment 1).
- Folds on the clothes (decision 7).
