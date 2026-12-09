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

**Revision 2026-12-08 (Rafael):** "não existe torção de ante-braço sem torção das mãos", likewise legs and feet. The wrist and ankle are locked: the hand and foot turn at most a few degrees about the forearm's and shin's length, and the rest goes into the forearm or shin, with the shares unchanged (his choice over spreading the twist along the forearm). The check now turns the hand ±90° and the foot ±45° and measures elbow, wrist, knee and ankle. The twist bones read the distal turn about the segment's axis, not the foot's own length. Review: one file with Cibele and Carla, with and without DQ, dance, walk and test poses (`G:\mocap-studio-downloads\review\2026-12-08\corpo_molas\`). Fix 000101 (hand_contact.py read the twist groups as body) is merged in.

**Revision 2026-12-08, later (Rafael):** "espalha a torção ao longo do antebraço e ao longo da perna... ninguém torce o pé daquela forma". The lock moved the whole twist to just under the elbow, so it is replaced. The hand's turn about the forearm is spread linearly from the elbow: the forearm bone takes 0.25, its twist bone 0.75 and the hand 1. The shin and foot are spread the same way, and the thigh takes part through its twist bone only. Review: `G:\mocap-studio-downloads\review\2026-12-08\corpo_molas_torcao_espalhada\`.
