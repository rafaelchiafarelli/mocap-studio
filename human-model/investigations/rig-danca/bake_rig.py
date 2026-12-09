"""HM_rig (the metarig that deforms the skin) baked from HM_controles (Rigify's control rig), frame by frame.

    python3 human-model/blender_run.py --blend FILE.blend human-model/investigations/rig-danca/bake_rig.py OUT.blend

Run it again after editing the controls' keys. Each HM_rig bone copies its `ORG-` twin in HM_controles (both rigs share
the rest pose: Rigify's ORG bones are the metarig's), every frame is read back in the bone's own space, the constraints are
removed and the result keyed: rotation for every bone, location for the bones that move. Old keys on HM_rig are replaced.
The twist bones (../pose-capture/ossos_torcao.py) are not baked: they keep their constraint, which reads only HM_rig's
own keyed bones, so the output stays a plain keyed rig with no link to HM_controles. Each frame's hand and foot twist
past ossos_torcao.LOCKS is moved into the forearm and shin (ossos_torcao.lock_twist) before keying.
drive_controls.py calls bake() itself.
"""
import os, sys
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pose-capture"))
import ossos_torcao as ot

TWIST_CONSTRAINT = ot.TWIST_CONSTRAINT


def bake(ctl, rig, first, last):
    scene = bpy.context.scene
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion, pb.location, pb.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    names = [pb.name for pb in rig.pose.bones if "ORG-" + pb.name in ctl.pose.bones and TWIST_CONSTRAINT not in pb.constraints]
    for n in names:
        c = rig.pose.bones[n].constraints.new("COPY_TRANSFORMS")
        c.name, c.target, c.subtarget = "bake_controles", ctl, "ORG-" + n
    frames = {}
    for f in range(first, last + 1):
        scene.frame_set(f)
        frames[f] = {n: rig.convert_space(pose_bone=rig.pose.bones[n], matrix=rig.pose.bones[n].matrix, from_space="POSE",
                                          to_space="LOCAL").copy() for n in names}
    for n in names:
        pb = rig.pose.bones[n]
        pb.constraints.remove(pb.constraints["bake_controles"])
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    for mats in frames.values():
        ot.lock_twist(rest, mats)
    moving = {n for n in names if any(frames[f][n].to_translation().length > 1e-6 for f in frames)}
    prev = {}
    for f, mats in sorted(frames.items()):
        for n, m in mats.items():
            pb = rig.pose.bones[n]
            loc, q, _ = m.decompose()
            if n in prev and prev[n].dot(q) < 0:
                q = -q  # the same turn, keyed with the sign nearest the last: Blender interpolates the four numbers apart
            prev[n] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if n in moving:
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
    scene.frame_set(first)
    return {"bones_baked": len(names), "bones_with_location": sorted(moving), "frames": [first, last]}


if __name__ == "__main__" and "--" in sys.argv:
    out = sys.argv[sys.argv.index("--") + 1]
    s = bpy.context.scene
    print(bake(bpy.data.objects["HM_controles"], bpy.data.objects["HM_rig"], s.frame_start, s.frame_end))
    bpy.ops.wm.save_as_mainfile(filepath=out)
