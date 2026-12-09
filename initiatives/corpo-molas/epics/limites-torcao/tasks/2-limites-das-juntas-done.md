# 2 — anatomical limits on every joint

**Contract:**
- **In:** `limites.json` (new, in `investigations/rig-danca/` or the initiative's code folder): per joint, the range of each motion in degrees, with its source, the smaller range where sources disagree (as `pose-capture/maos.json` does). Joints: spine segments, neck, head, clavicle, shoulder, elbow, forearm rotation, wrist, finger MCP, PIP, DIP (DIP coupled to about 2/3 of PIP), thumb CMC, MCP, IP, hip, knee, ankle, toes. Hands start from `maos.json`'s `limites`.
- **Ball joints** (shoulder, hip): swing in a cone (elliptical, per direction) plus twist about the bone, not Euler limits.
- **Where limits act:**
  - in `drive_controls.py`, every key is projected to the nearest allowed pose before it is keyed, so no frame holds an impossible pose (a Blender constraint only limits what is shown);
  - on `HM_controles`, Limit Rotation constraints with the same numbers, for hand animation.
- **Out:** the `01_`/`02_` files as before; the report lists per joint how many frames hit a limit and by how much the capture asked past it.
- **Check:** a synthetic test (plain Python, no Blender) of the projection: poses inside stay unchanged, poses outside land on the boundary, quaternion sign is irrelevant.

**Dependencies:** task 1 (the twist bones decide where forearm rotation lives).

**Pre-work:** the limit sources gathered into `limites.json` in this task's first commit (part of planning; no code).

**Status: done (2026-12-08), awaiting Rafael's verdict with the epic.** Built as the contract asks, with these choices made while building:
- `limites.json` and `limites.py` live in `human-model/investigations/rig-danca/`. Shoulder, hip, wrist and ankle are projected as a swing ellipse plus a twist (the wrist's twist is the forearm's pronation and supination, since the twist bones spread the hand's turn along the forearm). Elbow and knee keep their IK limits (knee 135, was 140). The chest keeps its Limit Rotation, now with 35° forward and 25° back. Neck and head are not driven by the capture: they get constraints only.
- **In the capture:** `drive_controls.py` turns the controls about the joint, so the IK stays exact. The smoothed keys are projected again, and after the hands' rounds the wrists once more. `caminhada_cmu.py` (an FK retarget) turns the bone with everything below it.
- **For animating by hand:** Limit Rotation boxes on the FK controls, neck and head, on the nearest local axes. This approximates the cone and is documented as such.
- **Fingers:** their limits are in `limites.json` and are applied by task 3's controls.
- Rafael's verdict on task 1 applied first (2026-12-08): Preserve Volume on by default (`--sem-dq`), the spread kept, the hands' skin yield 1 mm.

**Results** (default capture and CMU 16_16, Preserve Volume on, `review\2026-12-08\corpo_molas_limites_teste\`; frames turned back, how far the capture asked past):

| joint | Cibele dance | Carla dance | Cibele walk | Carla walk |
|---|---|---|---|---|
| right shoulder | 7, twist 16.9° | 7, twist 17.2° | 0 | 0 |
| hips | 4 + 3, twist ≤ 6.6°, swing ≤ 1.5° | same | 0 | 0 |
| left wrist | 3, swing 5.5° | 3, 5.5° | 0 | 0 |
| right wrist | 20, swing 17°, twist 25.7° | 20, 17.4°, 25.7° | 0 | 0 |
| ankles | 9 + 8, swing ≤ 5.2°, twist ≤ 13.7° | 7 + 8 | 58 + 23, dorsiflexion asked up to 30° (limit 20) | 53 + 18 |

- **Left past 1° in the keyed dance:** none.
- **Held feet moved by a hip limit:** none.
- **Hands after the contact rounds at 1 mm:** 1-6 frames at the yield.
