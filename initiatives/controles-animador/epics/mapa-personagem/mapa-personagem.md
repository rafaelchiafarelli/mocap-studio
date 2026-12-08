# mapa-personagem — the character map, made with the rig

**What:** when `rig_body.py` and `rig_controls.py` build a character, they also write its map: regions (head, face, trunk, each arm, each hand, each leg), the shapes of each region, each shape's controllers (≤ 4) and each controller's range, read from Blender. Shape kinds as decided for the VAVE6412 (`mocap-blender` control-surface design 2026-11-28 §5): a *pose shape* (one value blends a whole pose; L / R / both / mirrored) or a *group shape* (≤ 4 fine controllers).

**Reads:** `mocap-blender` control-surface `multi-device` task 8 (and 9, 11 through it).

**Tasks (outlined):**
1. the format, in `mocap-contracts` (if Rafael confirms it crosses repositories there)
2. the map of today's rig: Rigify's IK/FK controls, poles, the hand controls of corpo-molas task 3 when they exist
3. regenerated with the rig, so a rebuilt character keeps its map; the artist's new controllers and live exceptions kept apart (`mocap-blender` task 11)
