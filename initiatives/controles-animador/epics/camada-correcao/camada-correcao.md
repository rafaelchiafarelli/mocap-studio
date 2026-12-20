# camada-correcao — the capture underneath, the animator on top

**What:** today `drive_controls.py` keys the capture straight onto `HM_controles` and `bake_rig.py` bakes `HM_rig` from them, so a hand edit overwrites the capture and needs a re-bake. Here the captured keys become a locked base and the animator keys a correction layer over the same controls (offsets in Combine mode), on the MPFB rig, so a take can be fixed and the fix undone without losing the capture. The gain per region (`pose-capture/amplify_capture.py`) stays a separate, non-destructive step.

**Builds on:** `mocap-blender` baseline task `import/3-nla-layers` (same idea for empties); `rig-danca/pose_to_pose.py` (key poses from the capture).

**Tasks (outlined):**
1. capture as an NLA base strip on `HM_controles`, locked; correction track in Combine
2. IK/FK switch with snapping, so a corrected arm can go FK and back without a jump
3. bake to `HM_rig` from both layers; the bake's report shows where the correction moved the capture past corpo-molas' limits
