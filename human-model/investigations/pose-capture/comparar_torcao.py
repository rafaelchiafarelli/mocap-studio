"""The twist bones side by side (Rafael, 2026-12-07: "no mesmo blend para me mostrar, coloque os dois corpos para eu ver a
diferença"): four copies of a rigged body in a row, each in ossos_torcao's section tests, keyed over the timeline.

    python3 human-model/blender_run.py --blend 00_corpo_com_rig.blend human-model/investigations/pose-capture/comparar_torcao.py OUT.blend

From left to right: today's merge (twist bones off) without and with Preserve Volume, then the twist bones without
and with it. A label over each body says which. Timeline: rest, then each test pose held 10 frames with rest between;
a marker names each pose. The copies share the body's mesh; each has its own rig.
"""
import os, sys
import bpy
from mathutils import Quaternion
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
import ossos_torcao as ot

out = sys.argv[sys.argv.index("--") + 1]
rig0, body0 = bpy.data.objects["HM_rig"], bpy.data.objects["HM_body"]
VARIANTS = [(False, False), (False, True), (True, False), (True, True)]  # (twist, dq)
LABEL = {"fusao_lbs": "fusao de hoje, sem DQ", "fusao_dq": "fusao de hoje, com DQ",
         "torcao_lbs": "ossos de torcao, sem DQ", "torcao_dq": "ossos de torcao, com DQ"}
SPACING_M = 1.0
HOLD, GAP = 10, 15
scene = bpy.context.scene

copies = []
for i, (tw, dq) in enumerate(VARIANTS):
    name = ot.variant_name(tw, dq)
    rig = rig0.copy()
    rig.data = rig0.data.copy()
    rig.name = rig.data.name = f"rig_{name}"
    body = body0.copy()
    body.name = f"corpo_{name}"
    for c in rig0.users_collection:
        c.objects.link(rig)
        c.objects.link(body)
    body.parent = rig
    for m in body.modifiers:
        if m.type == "ARMATURE":
            m.object = rig
    for pb in rig.pose.bones:
        for c in pb.constraints:
            if getattr(c, "target", None) == rig0:
                c.target = rig
    rig.location.x = rig0.location.x + (i - 1.5) * SPACING_M
    ot.set_dq(body, rig, dq)
    ot.set_twist(rig, tw)
    txt = bpy.data.curves.new(f"rotulo_{name}", "FONT")
    txt.body, txt.size, txt.align_x = LABEL[name], 0.07, "CENTER"
    lab = bpy.data.objects.new(f"rotulo_{name}", txt)
    lab.location = (rig.location.x, 0.0, rig0.location.z + 2.0)
    lab.rotation_euler = (1.5708, 0.0, 0.0)
    scene.collection.objects.link(lab)
    copies.append((rig, body))
for o in (body0, rig0):
    bpy.data.objects.remove(o, do_unlink=True)

keyed = [f"{b}.{s}" for b in ("forearm", "hand", "thigh", "shin") for s in "LR"]
frame = 1
timeline = [(frame, None)]
for pname, seg, distal, deg in ot.TEST_POSES:
    frame += GAP
    timeline += [(frame, (pname, seg, distal, deg)), (frame + HOLD, (pname, seg, distal, deg))]
    scene.timeline_markers.new(pname, frame=frame)
    frame += HOLD + GAP
    timeline.append((frame, None))
for rig, _ in copies:
    for f, pose in timeline:
        if pose:
            q = ot.pose_test(rig, *pose[1:])
        else:
            ot.reset_pose(rig)
            q = {}
        for n in keyed:
            pb = rig.pose.bones[n]
            pb.rotation_quaternion = q.get(n, Quaternion())
            pb.keyframe_insert("rotation_quaternion", frame=f)
    ot.reset_pose(rig)
scene.frame_start, scene.frame_end = 1, frame
scene.frame_set(1 + GAP)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("COMPARAR", [r.name for r, _ in copies], "frames", frame, [m.name for m in scene.timeline_markers])
