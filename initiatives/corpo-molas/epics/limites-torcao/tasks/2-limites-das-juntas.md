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
