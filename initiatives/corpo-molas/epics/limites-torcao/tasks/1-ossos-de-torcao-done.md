# 1 — the skin on twist bones

**Contract:**
- **In:** an MPFB body (`Human`) as `investigations/pose-capture/rig_body.py` takes it.
- **Change:** `rig_body.py` stops merging the twist groups `DEF-upper_arm/forearm/thigh/shin.<side>.001`. `HM_rig` gets those bones (each limb segment split in two, the distal half named as MPFB's group), which take a share of the distal bone's twist about the segment's length (forearm 0.5 of the hand's, upper arm 0.5 of the forearm's, likewise for thigh and shin; the shares in one declared table). The eyes' merge into `spine.006` stays.
- **Baking:** `investigations/rig-danca/bake_rig.py` keeps the twist bones following (their constraints stay, or they are baked too; whichever keeps `bake_rig.bake`'s output a plain keyed rig).
- **Armature modifier:** Preserve Volume (dual quaternion) on, as an option `--dq` with its default declared in the report.
- **Out:** `00_corpo_com_rig.blend` as before, with `rig_report.json` gaining the twist bones and the vertex count each one moves.
- **Check (script, in the report):** forearm turned 90° each way and thigh turned 45°: the wrist's and knee's cross-section area against rest (today's merge against twist bones, with and without `--dq`). Stills of the same poses.

**Dependencies:** none beyond what `rig_body.py` uses (MPFB in the portable Blender on G:, Rigify bundled).

**Pre-work:** none; both bodies exist on G:.

**Status:** done 2026-12-07, awaiting Rafael's verdict (`G:\mocap-studio-downloads\review\2026-12-07\corpo_molas\`). Rafael's choices on 2026-12-07: twist bones are children over the segment's distal half, since the segment keeps its full length for Rigify; `caminhada_cmu.py` shares the bones through `pose-capture/ossos_torcao.py`; the test turns the segment with the distal bone held still; `--dq` is off by default, and both variants are shown side by side (`comparar_torcao.py`).
