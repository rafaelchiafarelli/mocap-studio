# rig-danca — the captured dance through Rigify controls, with hands, breast springs, skin waves and a dress as cloth

**Role:** investigation, not product code. The opensew-2 garment work (2026-11-24 to 28) hands off in [HANDOFF-opensew-2026-11-28.md](HANDOFF-opensew-2026-11-28.md). Its continuation (sewing without opensew's springs: seam map, colours, basting, T pose, seam directions; what got worse) hands off in [HANDOFF-opensew-2026-11-29.md](HANDOFF-opensew-2026-11-29.md). Starts from [HANDOFF.md](HANDOFF.md) (Rafael, 2026-11-15: after pose-capture's tetrahedral body, controls for MPFB's armature moved by the capture, physics on top of the rig). Each step writes a numbered file to a review folder; nothing there is overwritten by another step.
- **v1:** `G:\mocap-studio-downloads\review\2026-11-15\rig_danca\`, Rafael's MPFB woman and the long Sundress, with the skin hidden under the bodice.
- **v2:** `...\rig_danca_v2\`, `2nd_test_female` and the short one.
- **v3:** `...\rig_danca_v3\`, the same with this code: the palm found on the shaped body, the keys smoothed, the garment held by how tight it fits, softer breast springs.
- **v4:** `...\rig_danca_v4\`, v3's motion with the step impacts scaled by landing speed, the dress still carried by the rig.
- **v5:** `...\rig_danca_v5\` and `...\rig_danca_v5_pose_a_pose\`, the dress carried by the skin, on v3's motion and on pose to pose.
- **opensew (2026-11-24):** `G:\mocap-studio-downloads\review\2026-11-24\opensew_danca\`, the opensew-2 spike's MPFB woman (`opensew_corpo.py`) through steps 0-3, then opensew's T-shirt and trousers (`opensew_vestir.py`): 05A bound to the rig by opensew's Finalize, 05B opensew's cloth run over the dance. Run with `HM_BLENDER` set to the separate Blender `G:\...\apps\blender\5.2.2-opensew\` (MPFB + patched clothing_design; the spike is mocap-blender branch `fixes/0000fb/opensew-mpfb-link`).
- **Pose to pose, no dress:** `...\pose_a_pose\`, v3's controls reduced to key poses at two thresholds (`pose_a_pose`, `pose_a_pose_forte`), beside v3's full capture (`07_cenario_captura_completa.blend`).

**Entry points:** `sh human-model/investigations/rig-danca/monta.sh BODY.blend OUT_DIR [PIECE] [COLOUR_GLOB] [NORMAL_GLOB] [CAPTURE.npz]` runs every step from the repository root. Each script's docstring gives its own command line. `bake_rig.py` alone re-bakes HM_rig after the controls' keys are edited.

**Inputs → Outputs:**
- **Inputs:**
  - an MPFB body: object `Human`, rigged by pose-capture's `rig_body.py`;
  - pose-capture's levelled two-camera capture with foot contacts (`15_chao_e_contatos/contatos.npz`);
  - the SundressBundle in `G:\mocap-studio-downloads\clothing\`.
- **Outputs, in order:**
  - `00_corpo_com_rig.blend`;
  - `01_rig_controles.blend`;
  - `02_movimento_controles.blend`;
  - `03_maos_pendulo.blend`;
  - `04_seios_mola.blend`;
  - `05_ondas/` and `05_ondas_pele.blend`;
  - `06_vestido_repouso.blend` and `06_vestido_danca.blend` (with `*_texturas/` and `*_tecido.pc2`);
  - `07_cenario_danca.blend`.
- **Alongside:** a `.json` report per step and an `abrir_*.bat` per `.blend`.

v1 numbered the same steps without the breast springs (04 waves, 05 dress, 06 stage).

## Files

- `HANDOFF.md`: why, Rafael's decisions, the steps, what is open.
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
- `breast_spring.py` (Blender): step 4, each breast bone's tip as a mass on a damped spring held to its place on the posed chest.
  - **What drives it:** the chest's acceleration (its path smoothed first), so it swings sideways and front to back, not only up and down.
  - **The spring:** its frequency is set per chest axis, and its offset is capped.
  - **The result:** keyed over the bones' keys.
  - **Values:** `seios.json`.
- `pose_to_pose.py` (Blender): Rafael's idea (2026-11-15), each control keeps only its key poses.
  - **Which frames:** where a channel of its keys turns back past `--loc-mm` or `--rot-deg` (a zigzag), plus the feet's landings and lifts.
  - **Between them:** Bezier curves with auto-clamped handles.
  - **Then:** HM_rig is baked again and the hands kept off the body.
  - **Runs on:** a `02_movimento_controles.blend`.
- `opensew_corpo.py` (Blender, MPFB): the opensew spike's woman (its test's macros), no rig, as `Human`.
- `opensew_vestir.py` (Blender, MPFB + clothing_design): modes `costurar` (dance off, opensew drafts and sews trousers then T-shirt at rest, frozen), `rig` (opensew's Finalize per garment) and `tecido` (opensew's cloth settings over the whole scene, kept as `.pc2` + Mesh Cache, which must be first: opensew's `order_modifiers` puts Subsurf/Solidify first). Reports garment vertices over 2 mm inside the skin, total and over each arm.
- `opensew_pose.py` (Blender, MPFB + clothing_design): `06_pose_na_mao.blend` from the costurar file: HM_rig follows HM_controles live (Copy Transforms to the `ORG-` twins, nothing baked), controls keyed at rest on frame 1 and an example pose on 40; collection `roupa_tecido` (opensew cloth, live, no Solidify; since 06b pinned by how tight it fits at rest, `--fixar 5`, goal carried by the rig) and `roupa_presa_ao_rig` (copies bound to HM_rig); saved in Pose Mode on HM_controles, drawn in front. **Why the pin, not damping** (Rafael 2026-11-27, "a camiseta não pára de se mexer"): with the body still the collar fights the neck it rode up onto (40 fastest vertices at the neck, 30 of them reversing); air damping 5-10 and spring damping x2-3 left it the same or worse; the pin took the T-shirt from 0.35 to 0.14 mm/frame and the trousers from 0.10 to 0.005. **Gotchas:** a frame jump with live cloth leaves a stale cache that is saved with the file (the garments then fell through the body on every replay); a Solidify after opensew's Subsurf made the T-shirt sag 13 cm instead of 2.
- `opensew_manga.py` (Blender, MPFB + clothing_design): diagnosis of the T-shirt's sleeves at rest, drafted and after `cd.sew`: opensew's arm axis against HM_rig's bones, and rays out of the upper-arm bone (is the sleeve all round it, is the cloth inside the skin). 2026-11-26 result (`opensew_danca\07_diagnostico_manga\`): axes exact (0 mm, 0°); drafted sleeves wrap the arm; **sewing** loses the arm 2.5-10 cm from the shoulder (left: shirt in 3-4 of 8 directions) and pushes cloth into the shoulder. opensew's own Nora (arms 60°, MPFB 42°) does the same: an opensew sewing defect, not the MPFB link.
- `opensew_dois_corpos.py` (Blender, MPFB + clothing_design): two MPFB women in one file, T-shirt over trousers and the dress, sewn at rest one avatar at a time and moved aside (2026-11-27, `review\2026-11-27\dois_corpos\`): the dress's straps slide off the shoulders, the T-shirt's front climbs to the neck.
- `opensew_molde.py` (Blender, MPFB + clothing_design): a file for Rafael to edit an opensew pattern by hand: the MPFB woman as avatar, one preset drafted and arranged, not sewn (2026-11-28, `review\2026-11-28\editar_molde\`, with the how-to). Tested: a piece edited in Edit Mode reaches the 3D garment after Arrange on Body (`cd.sync`); Sew then Unsew go back to open pieces.
- `opensew_ard.py` (Blender, MPFB + clothing_design): professional patterns (Audaces `.plt`, HPGL, 400 units/cm, read from the zips) of the ARADEFE ARD-031 shorts and ARD-030 cropped hooded jacket as opensew garments on the MPFB woman, size M (`review\2026-11-28\conjunto_ard\`). Edges named by corner order, every one checked against the PDF to 0.05 cm. **Gotchas:** the waistband at elastic length (`ELASTIC` 0.92 of the girth) or the shorts fall off; HIP_BACK pieces turn the other way and wrap to the sides (`--giro-traseiro`, default 0.3: 110 -> 34 of 174 springs crossing the body); the shorts sewn at force 15 / 75 frames (inseam and crotch springs run through the pelvis); a name test `startswith("Cos")` also caught `Costas`. `--mapa` (2026-11-28, `review\2026-11-28\conjunto_ard_mapa_costuras\`): each seam numbered (C.. jacket, S.. shorts) and coloured, pieces tinted; drafted, both edges + some springs; sewn, the welded edge and its open parts in red (seam vertex groups `MAP_*`/`MAPA_*`/`MAPB_*` tagged before sewing survive the weld). Found: S11/S12/S15/S16 get 0 springs (2.3 cm edges), each front neck half gets two seams (hood crossing), C06/C09 open most at the shoulder. `--cores`: one strong colour per piece, on the garment and on the flat pattern piece, named over it. `--corrigir` (`review\2026-11-28\conjunto_ard_corrigido_v2\`): every seam edge >= 3 mesh points (finer mesh on short-edged pieces) and `arrange_by_seams`, a local descent of each piece's height/spin from place()'s while the start length of all seams drops (springs through the body +15 cm). Shorts: every seam closes; jacket: neckline closes but the hood falls over the face and the back cap/armhole (C06/C09) stays open. A greedy per-piece wide grid (first try, `conjunto_ard_corrigido\`) opened shorts seams that had closed.
- `opensew_ard.py --alinhavar` (2026-11-28, Rafael's "caminho 1"; `review\2026-11-28\conjunto_ard_alinhavado_v3\`): sewn without opensew's springs. `baste` moves the seam pairs to their meeting point (midpoint, or the nearest point outside the colliders when inside: shoulders meet on top), the cloth edges back to the flat pattern's lengths, every vertex 5 mm outside body + garments below; 800 iterations, closed at 60% and held; then opensew's `weld_seams`, 50 settle frames, freeze. Every seam welds (v1 300 iterations: shoulders stuck; v2: stretched at the seam, 2-3.5 cm left). The pre-weld state is kept hidden as `alinhavo_antes_da_solda_*`. Open: lumpy surface, a back-shoulder spike, crumpled hood.
- `opensew_fisica.py` (Blender, MPFB + clothing_design): opensew's cloth back on a sewn (frozen) outfit, from the sewn shape on frame 1, MPFB rig posable, pin by tightness (`--fixar 5`); reports the motion per frame over 60-90. **Gotcha:** measuring through `sim.sim_cage_only` switches the cloth off, so a garment reads 0 mm moved; evaluate with the Subsurf hidden instead. **Open ("ventania"):** the jacket never settles (~0.9 mm/frame mean, single vertices jumping 40-60 mm, frames 1-240 not decaying), on the body's left between waist and hip by the left arm; not the shorts, self-collision, air damping, shrink, quality, collision quality or impulse clamp; the pin helps.
- `caminhada_cmu.py` (Blender, MPFB): the ARADEFE outfit's MPFB woman (opensew_ard.py's WOMAN, rigify.human), held in MPFB's A pose, then a made start (pose blend + the walk's clock speeding up), then a CMU captured walk (BVH, `G:\mocap-studio-downloads\models\cmu_mocap\`, credit in `../../ATTRIBUTION.md`), for a cloth solver's pre-roll (Rafael, 2026-11-29: the ZOZO ppf-contact-solver test). Retargeting: each joint's world rotation from the BVH's zero pose (T) onto the bone turned from MPFB's rest onto that zero-pose direction; arms by direction only, shoulders and fingers at rest, the hand in line with the forearm; root scaled by leg length, hips raised where a foot would go under the floor. 2026-11-29: trial 16_16, `review\2026-11-29\caminhada_pose_a\` (145 frames at 24 fps, 3.9 m).
- `seios.json`: the breast springs' values, by eye, in Portuguese, with their history, and the skin waves' breast gain to use with them.
- `dress_dance.py` (Blender): step 6, an MPFB garment on the body (`--peca`, `--cor`, `--normal`; default the long Sundress):
  - **Fit:** at rest, by its mhclo (`../pose-capture/mhclo_fit.py`), pushed 4 mm off the skin.
  - **Carried by the skin:** a Surface Deform on HM_body, bound at rest (a Triangulate is added to the body if the bind fails), so it follows the skin waves and the breast springs, not only the rig. Until v4 it was carried by the rig (weights from the body's nearest faces, an Armature modifier); in v3 the breasts came up to 15 mm through the bodice.
  - **Cloth:** the whole garment is Blender cloth (cotton-like, 0.3 kg per vertex, self-collision on), and the body collides with it, arms and hands included.
  - **Pin (`fixar`), a goal towards where the skin carries the garment, set only by how tightly it fits at rest** (any garment: sleeves, straps, a bikini follow the bone under them; a skirt hangs): 0.8 within 6 mm of the skin, 0 from 3 cm off it, a fade between.
  - **Display:** 2 mm Solidify (plain offset), then Subsurf 1.
  - **Report:** the free cloth's vertices inside the skin every 10th frame, and the held ones apart.
  - **Result kept as a point cache:** `OUT_tecido.pc2`, played by a Mesh Cache modifier in place of Armature and Cloth.
  - `--sem-simular` saves the fit only.

## Key facts / gotchas

- **MPFB's rigify.human leaves orphan vertex groups** (found 2026-11-29 by `caminhada_cmu.py`): `DEF-eye_master.*` (the eyeballs) and the twist groups `DEF-upper_arm/forearm/thigh/shin.*.001` (327-672 vertices each) name bones the rig does not have, so those weights do not deform: the eyes stayed behind when the body walked off, and arm and leg skin lagged partly at rest when a limb turned. `opensew_ard.py` builds the same body, so every arm descent there (attempts 7-12 of HANDOFF-opensew-2026-11-29) moved the upper-arm skin partly wrong; not measured. `caminhada_cmu.py` merges each into its bone (eyes into `spine.006`).
- **The fingers bent backwards on 2nd_test_female** (Rafael: seen many times before). `../pose-capture/hand_pendulum.py` found the palm's side from the nails nearest the middle fingertip, read from `body.data`: MPFB's base mesh, without the body's shape keys. On a body shaped far from the base the nails lay away from the rig's hands. They are now read from the body evaluated at rest, and checked against the fingers' rest curl. If the two disagree, the script stops instead of bending the fingers backwards; its report's `palma` shows the check. v3: nail 3.6 mm from the fingertip, curl agrees.
- **Frame-to-frame jumps** (Rafael, v2).
  - **What they were:** a foot let go by the floor went from where it was held to where the capture put it, up to 10 cm in one frame. The poles and the chest limit jumped too.
  - **With the keys smoothed (v3):** the feet's per-frame acceleration fell from ~100 mm to ~11 mm. The right hand still jerks up to 58 mm near frame 294.
- **v3's dress** (`06_vestido_danca.json`): the loose cloth went inside the skin in 3 of 41 frames, up to 6 mm. The pinned cloth did so in 38, up to 73 vertices, at most 15 mm. The deepest were on the breasts at frame 251, and the sleeves at frame 141 (9 mm).
- **v2's sleeves:** a bodice held at 0.3 let the fast upper arm run through the puffed sleeve, up to 48 mm between armpit and shoulder. Hence the pin by tightness.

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
- **The breasts' and buttocks' "bounce" in a few frames** (Rafael, v3: frames 171-176, 185-190, 204-209, 259-264, 298-302) was the skin waves' step impact. It fired a walk's full heel strike at every touchdown, even feet set down at 0.07 m/s; it started one frame after the touchdowns found at 170, 185, 203, 258 and 298. Since v4 each pulse follows the landing speed against the walk's 0.37 m/s (`impact.ref_speed=0.37` in `monta.sh`; `hmcore/foot_impact.py` `landing_scales`).
- **Skin waves:** v1's peaks (glute 40 mm, thigh 33 mm) came from the twisted legs. In v2, with the springs and `breast.gain=0.3`, every region peaks at 13 mm or less.
- **v1 hid the skin under the bodice; Rafael rejected that** (2026-11-15). It works for one dress only, and he wants cloth the skin never crosses. In v2 the bodice is cloth, a soft goal (0.3) colliding with the skin, held hard only on the straps.
  - **Why v1 hid it:** v1's bodice was held fully to the rig a few mm from the skin, and both moved with the same rig. Breasts and nipples showed through, and the dress's Subsurf pulled it in on peaks.
- **Blender's cloth cache lived only in memory.** The saved file, opened on a dance frame, showed the skirt as a sheet metres wide, or nothing. The result is now written as a `.pc2` and played by Mesh Cache, its path set relative after saving: `dress_dance.py`, search `pc2`.
- **v1's full run** (`05_vestido_danca.json`): about 40 s for the whole simulation. Over the 41 frames measured, the skirt is inside the skin in 10, at most 14 vertices and 13.6 mm deep. Its spread stays 0.44 to 0.61 m, so it never blew up.
- **The garments' fit:**
  - The long Sundress (3,250 vertices, 3,152 faces) fits Rafael's woman with 70 vertices inside the skin, up to 22.5 mm deep (pushed out).
  - The short one (5,158 vertices) fits `2nd_test_female` with 28, up to 11.1 mm.
  - The short one's textures are `SundressB_LQ_SunDress_Short_BaseColor*` and `..._NormalMap*`.

## Touchpoints

`../pose-capture/` (`rig_body.py`, `hand_pendulum.py`, `maos.json`, `mhclo_fit.py`, `stage_video.py`, the capture), `../../blender/` (`skin_dump.py`, `wave_bake.py`, `posed_mesh.py`), `../../tools/skin_waves.py`, `../../ATTRIBUTION.md`.
