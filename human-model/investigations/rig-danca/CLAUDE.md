# rig-danca — the captured dance through Rigify controls with limits, hands kept off the body, and breast springs

**Role:** investigation code kept after the 2026-12-07 pruning: the rig and motion path that the corpo-molas initiative builds on (`initiatives/corpo-molas/`). Archived at tag `arquivo/modelo-humano-2026-12-07`: the pendulum hands, the skin waves, the dress as cloth and all the garment work (opensew, ARADEFE patterns, ZOZO, GarmentCode; parked by Rafael, 2026-12-07). Earlier results stay in `G:\mocap-studio-downloads\review\2026-11-15\rig_danca*\` and later dates.

**Entry points:** `sh human-model/investigations/rig-danca/monta.sh BODY.blend OUT_DIR [CAPTURE.npz]` runs every step from the repository root. Each script's docstring gives its own command line. `bake_rig.py` alone re-bakes HM_rig after the controls' keys are edited.

**Inputs → Outputs:**
- **Inputs:** an MPFB body (object `Human`), rigged by `../pose-capture/rig_body.py`; a levelled two-camera capture with foot contacts (`../pose-capture/foot_contacts.py`, default `review\2026-11-14\pose_capture\15_chao_e_contatos\contatos.npz`).
- **Outputs, in order:** `00_corpo_com_rig.blend`, `01_rig_controles.blend`, `02_movimento_controles.blend`, `03_seios_mola.blend`, `04_cenario_danca.blend`; a `.json` report per step and an `abrir_*.bat` per `.blend`.

## Files

- `monta.sh`: every step in order, and the `.bat` files.
- `rig_controls.py` (Blender): step 1, Rigify's control rig generated from HM_rig and named HM_controles:
  - arms and legs in IK, with poles and no stretch;
  - head and neck following the chest (camera B cuts the head off);
  - knee and elbow bending one way only, from 5° past straight to 140° and 145°, as IK limits counted from MPFB's bent rest pose;
  - the chest turning on the hips at most 35°, 30° and 45° about world X, Y and Z (a Limit Rotation).
- `drive_controls.py` (Blender): step 2, the capture on the controls, retargeted to the body:
  - **Torso and chest:** the torso takes the pelvis's frame and the chest the shoulders'. The hips' path is scaled by leg length (body over dancer) about the floor.
  - **Hands and feet:** IK targets from the body's own shoulder or hip along the captured direction, as straight as the captured limb (`extension`, from the unsmoothed capture).
  - **Poles:** they follow the captured bend only from 10° to 30° of bend up. Under that they fade to the knee towards the toes and the elbow behind the chest.
  - **Feet on the floor:** soles never go under the floor; feet that foot_contacts.py marks are held where they landed. The hips follow the held feet's need (mean, smoothed) and drop where a held foot is out of reach (smoothed).
  - **Quaternions:** keyed sign-continuous.
  - **Smoothing:** the controls' keys are smoothed in time over the dance (a gaussian of 1.5 frames).
  - **Pre-roll:** 15 frames at rest, then 45 easing into the dance.
  - **Bake:** HM_rig is baked by `bake_rig.bake`, then the hands are moved off the body by `hand_contact.run`.
  - **Report:** limits reached, hand and foot misses, hips' lift and drop, the hands' contact rounds.
- `bake_rig.py` (Blender): HM_rig copies the `ORG-` twins in HM_controles. Each frame is read back in the bone's own space and keyed sign-continuous, and the constraints are removed. Run alone after editing the controls.
- `hand_contact.py` (Blender, called by drive_controls.py): hands against the body (Rafael, 2026-11-15: the right hand went into the body).
  - **What is measured, each frame:** on the real skin, the hand's MPFB skin vertices against the skin faces of the trunk and legs (no arm weight over 0.2).
  - **The fix:** the skin yields 5 mm. Past that, the hand's IK control moves out along the skin's normal by the rest.
  - **Then:** the pushes are smoothed in time and HM_rig is baked again, up to 3 rounds.
- `breast_spring.py` (Blender): step 3, each breast bone's tip as a mass on a damped spring held to its place on the posed chest.
  - **What drives it:** the chest's acceleration (its path smoothed first), so it swings sideways and front to back, not only up and down.
  - **The spring:** its frequency is set per chest axis, and its offset is capped.
  - **The result:** keyed over the bones' keys.
  - **Values:** `seios.json`.
- `pose_to_pose.py` (Blender): Rafael's idea (2026-11-15), each control keeps only its key poses.
  - **Which frames:** where a channel of its keys turns back past `--loc-mm` or `--rot-deg` (a zigzag), plus the feet's landings and lifts.
  - **Between them:** Bezier curves with auto-clamped handles.
  - **Then:** HM_rig is baked again and the hands kept off the body.
  - **Runs on:** a `02_movimento_controles.blend`.
- `caminhada_cmu.py` (Blender, MPFB): Cibele (MPFB macros in `WOMAN`, rigify.human), held in MPFB's A pose, then a made start (pose blend + the walk's clock speeding up), then a CMU captured walk (BVH, `G:\mocap-studio-downloads\models\cmu_mocap\`, credit in `../../ATTRIBUTION.md`), first made for a cloth solver's pre-roll (2026-11-29); a clean captured motion to judge the rig on. Retargeting: each joint's world rotation from the BVH's zero pose (T) onto the bone turned from MPFB's rest onto that zero-pose direction; arms by direction only, shoulders and fingers at rest, the hand in line with the forearm; root scaled by leg length, hips raised where a foot would go under the floor. 2026-11-29: trial 16_16, `review\2026-11-29\caminhada_pose_a\` (145 frames at 24 fps, 3.9 m).
- `medir_fita.py` (any Blender): an MPFB body's tape measurements at rest through the editor's tape (`../../hm_editor/tape.py`), headless. Rafael's names: Cibele = `caminhada_16_16.blend`'s woman, Carla = `2nd_test_female`.
- `fita_extra.py` (no bpy, on `tape.py`'s landmarks): contorno de cava, gancho total/frente/costas, comprimento do corpo, gancho sentado (seated_rise).
- `medir_extra.py` (Blender): the editor's tape + fita_extra; gancho sentado with thighs turned 90 deg by the rig (a body without rig gets MPFB's rigify.human just to measure; needs rigify + MPFB enabled).
- `seios.json`: the breast springs' values, by eye, in Portuguese, with their history, and the skin waves' breast gain to use with them.

## Key facts / gotchas

- **MPFB's rigify.human leaves orphan vertex groups** (found 2026-11-29 by `caminhada_cmu.py`): `DEF-eye_master.*` (the eyeballs) and the twist groups `DEF-upper_arm/forearm/thigh/shin.*.001` (327-672 vertices each) name bones the rig does not have, so those weights do not deform: the eyes stayed behind when the body walked off, and arm and leg skin lagged partly at rest when a limb turned. `caminhada_cmu.py` merges each into its bone (eyes into `spine.006`). `../pose-capture/rig_body.py` merges them the same way, so on every body here the limbs' twist goes to the whole parent bone.
- **The fingers bent backwards on 2nd_test_female** (Rafael: seen many times before). The archived `hand_pendulum.py` found the palm's side from the nails nearest the middle fingertip, read from `body.data`: MPFB's base mesh, without the body's shape keys. On a body shaped far from the base the nails lay away from the rig's hands. It was fixed by reading them from the body evaluated at rest. Any new hand code must read shapes from the evaluated body, not `body.data`.
- **Frame-to-frame jumps** (Rafael, v2).
  - **What they were:** a foot let go by the floor went from where it was held to where the capture put it, up to 10 cm in one frame. The poles and the chest limit jumped too.
  - **With the keys smoothed (v3):** the feet's per-frame acceleration fell from ~100 mm to ~11 mm. The right hand still jerks up to 58 mm near frame 294.

- Rigify's generated rig keeps the metarig's rest pose in its `ORG-` bones, so HM_rig can copy them one to one. Generation works in background Blender with the bundled add-on: `rig_controls.py:36`.
- **IK limits count from the rest pose.** MPFB's A pose has the elbow bent 39° and the knee 8°. Counted from rest, a "5° past straight" limit kept the elbow from straightening under 34° (first run): `rig_controls.py`, search `rest_bend`.
- **The legs twisted: it was the poles, not MediaPipe** (Rafael saw it in v1's first frames).
  - **The cause:** the pole came from the captured knee's offset from the hip-ankle line, so with the leg nearly straight its direction turned at random. The thigh twisted on itself up to 178°, over 45° in 40 to 52 frames.
  - **With the poles faded to the toes' direction:** at most 52°, in 4 frames, near the hip's rotation range.
  - **Where:** `drive_controls.py`, search `POLE_BEND_DEG`.
- **Quaternions keyed with opposite signs** (the same turn) make Blender's interpolation, which takes the four numbers apart, swing the long way between keys, as in the 45-frame pre-roll ramp. Every key now takes the sign nearest the last: `drive_controls.py` `key`, `bake_rig.py`.
- **The hips' height comes from the legs.** Scaled by hip height (the body's, straight-legged at rest, over the dancer's median, knees bent ~15°), the body sat too high, and the held feet pulled the hips down ~60 mm in every frame. Now the capture is scaled by leg length, and the held feet set the height: `drive_controls.py`, search `cap_leg` and `lift`.
- **A held leg is kept 0.3% short of straight** (`REACH = 0.997`, ~9° of knee). drive_capture.py's 0.98 bent every held knee ~23°, more than the dancer's median 15°: `drive_controls.py`, search `REACH`.
- **Elbows straighten to ~16°, not the capture's 5°.** The dancer's arm is straight only for a frame or two, and the 2-frame smoothing averages it with the bent frames around. Smoothing the straightness instead of the points changed nothing here: `drive_controls.py`, search `extension`.
- **The chest limit catches capture errors.** It held the chest in 12 frames, up to 36° from what the capture asked (v1, `02_movimento_controles.json`).
- **Hands in the body (v2, before and after `hand_contact.py`):**
  - **Before:** the hands sank up to 59 mm (left) and 80 mm (right), in about 30 frames each.
  - **After 3 rounds:** at most 0.3 mm past the 5 mm yield, in 6 and 2 frames.
- **Breast springs, the capture's noise:** with the chest's path unsmoothed, the springs sat at the 45 mm cap (sideways p95 36–41 mm). Smoothed over 3 frames, sideways was still 31–36 mm from the dance's real sway. At 2.4 Hz with damping 0.25, it is 19–20 mm sideways (p95), 10–13 front-back and 7 vertical; max 33 mm. History in `seios.json`.

## Touchpoints

`../pose-capture/` (`rig_body.py`, `stage_video.py`, the capture), `../../hm_editor/tape.py`, `../../blender_run.py`, `initiatives/corpo-molas/`.
