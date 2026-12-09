"""The twist bones side by side (Rafael, 2026-12-07/08: with and without DQ in the same file, Cibele and Carla in the same
file): for each rigged body, four copies in a row, each in ossos_torcao's section tests, keyed over the timeline.

    python3 human-model/blender_run.py human-model/investigations/pose-capture/comparar_torcao.py OUT.blend NAME BODY.blend [NAME BODY.blend ...]

BODY.blend: a rig_body.py output (HM_rig, HM_body). One row per body, front to back in the order given; from left to
right: today's merge (no twist bones, nothing spread) without and with Preserve Volume, then the twist bones with the
twist spread along forearm and shin, without and with it. A label over each copy says which. Timeline: rest, then each test pose held
HOLD frames with rest between; a marker names each pose. The copies of one body share its mesh; each has its own rig.
"""
import os, sys
import bpy
from mathutils import Quaternion
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
import ossos_torcao as ot

argv = sys.argv[sys.argv.index("--") + 1:]
out, bodies = argv[0], list(zip(argv[1::2], argv[2::2]))  # pairs: blender_run.py turns only bare paths into Windows ones
VARIANTS = [(False, False), (False, True), (True, False), (True, True)]  # (twist bones and spread, dq)
LABEL = {"fusao_lbs": "fusao de hoje, sem DQ", "fusao_dq": "fusao de hoje, com DQ",
         "torcao_lbs": "torcao espalhada, sem DQ", "torcao_dq": "torcao espalhada, com DQ"}
SPACING_M, ROW_M = 1.1, 1.5
HOLD, GAP = 10, 15

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
scene.name = "poses_teste"


def append_rigged(path):
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in ("HM_rig", "HM_body") if n in src.objects]
    rig, body = dst.objects
    for o in (rig, body):
        scene.collection.objects.link(o)
    return rig, body


def label(text, x, y, z):
    txt = bpy.data.curves.new("rotulo", "FONT")
    txt.body, txt.size, txt.align_x = text, 0.07, "CENTER"
    lab = bpy.data.objects.new("rotulo_" + text, txt)
    lab.location, lab.rotation_euler = (x, y, z), (1.5708, 0.0, 0.0)
    scene.collection.objects.link(lab)


copies = []
for row, (who, path) in enumerate(bodies):
    rig0, body0 = append_rigged(path)
    for i, (tw, dq) in enumerate(VARIANTS):
        name = f"{who}_{ot.variant_name(tw, dq)}"
        rig = rig0.copy()
        rig.data = rig0.data.copy()
        rig.name = rig.data.name = "rig_" + name
        body = body0.copy()
        body.name = "corpo_" + name
        scene.collection.objects.link(rig)
        scene.collection.objects.link(body)
        body.parent = rig
        for m in body.modifiers:
            if m.type == "ARMATURE":
                m.object = rig
        for pb in rig.pose.bones:
            for c in pb.constraints:
                if getattr(c, "target", None) == rig0:
                    c.target = rig
        rig.location = (rig0.location.x + (i - 1.5) * SPACING_M, rig0.location.y + row * ROW_M, rig0.location.z)
        ot.set_dq(body, rig, dq)
        ot.set_twist(rig, tw)
        label(f"{who}: {LABEL[ot.variant_name(tw, dq)]}", rig.location.x, rig.location.y, rig0.location.z + 2.0)
        copies.append((rig, tw))
    for o in (body0, rig0):
        bpy.data.objects.remove(o, do_unlink=True)

keyed = [f"{b}.{s}" for b in ("forearm", "hand", "shin", "foot") for s in "LR"]
frame = 1
timeline = [(frame, None)]
for pname, distal, deg in ot.TEST_POSES:
    frame += GAP
    timeline += [(frame, (distal, deg)), (frame + HOLD, (distal, deg))]
    scene.timeline_markers.new(pname, frame=frame)
    frame += HOLD + GAP
    timeline.append((frame, None))
for rig, tw in copies:
    for f, pose in timeline:
        if pose:
            q = ot.pose_test(rig, pose[0], pose[1], spread=tw)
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
