"""Step 1 of rig-danca: Rigify's control rig generated from the body's MPFB metarig, with anatomical limits.

    python3 human-model/blender_run.py --blend 02_corpo_com_rig.blend human-model/investigations/rig-danca/rig_controls.py OUT.blend REPORT.json

The body file is pose-capture's step 2: Rafael's MPFB body (HM_body, his shape keys) deformed by MPFB's Rigify metarig (HM_rig).
HM_rig keeps deforming the skin; the generated rig, HM_controles, is what the capture moves (drive_controls.py), and HM_rig is
baked from it. Settings on the controls:
- arms and legs in IK (IK_FK 0), with a pole (pole_vector) and no stretch (IK_Stretch 0): bones keep their lengths;
- head and neck follow the chest (head_follow, neck_follow 1): camera B cuts the head off, so the capture's head is not used;
- knee and elbow bend one way only, about the bone's own X axis, from LIMIT_HYPER_DEG past straight to LIMIT_FLEX_DEG
  (IK limits on the IK chain's lower bone; Rigify already locks its Y and Z);
- the chest turns on the hips at most CHEST_LIMIT_DEG about each world axis (a Limit Rotation on the chest control).
Limits are by eye, from textbook ranges (knee flexion ~140, elbow ~145; thoracolumbar flexion ~40, side bend ~30, rotation ~45).
"""
import json, math, sys
import addon_utils
import bpy
from mathutils import Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
out, report_path = argv[0], argv[1]

LIMIT_FLEX_DEG = {"shin": 140.0, "forearm": 145.0}
LIMIT_HYPER_DEG = 5.0
CHEST_LIMIT_DEG = {"x": 35.0, "y": 30.0, "z": 45.0}  # about world X (forward/back bend), Y (side bend), Z (turn)

addon_utils.enable("rigify", default_set=True)
meta, body = bpy.data.objects["HM_rig"], bpy.data.objects["HM_body"]
for o in bpy.context.selected_objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = meta
meta.select_set(True)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.pose.rigify_generate()
ctl = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o is not meta)
ctl.name = ctl.data.name = "HM_controles"
P, B = ctl.pose.bones, ctl.data.bones
report = {"bones": len(B), "limits": {}}

for s in "LR":
    for limb in ("thigh", "upper_arm"):
        pb = P[f"{limb}_parent.{s}"]
        pb["IK_FK"], pb["IK_Stretch"], pb["pole_vector"] = 0.0, 0.0, True
P["torso"]["head_follow"], P["torso"]["neck_follow"] = 1.0, 1.0

# knee and elbow: which way a positive turn about the bone's X axis moves its tail decides the sign of the limit
for s in "LR":
    for lower, flex_dir in (("shin", 1.0), ("forearm", -1.0)):  # the ankle goes back (+Y), the hand forward (-Y)
        name = f"MCH-{lower}_ik.{s}"
        bone = B[name]
        x = bone.matrix_local.col[0].to_3d().normalized()
        v = bone.tail_local - bone.head_local
        moved = v.copy()
        moved.rotate(Quaternion(x, math.radians(10)))
        sign = 1.0 if (moved.y - v.y) * flex_dir > 0 else -1.0
        # IK limits count from the rest pose, and MPFB's A pose is already bent (elbow ~39, knee ~8 degrees): measured
        # from the straight limb, a limit counted from rest kept the elbow from straightening under 34 (first run)
        up, lw = B[f"ORG-{ {'shin': 'thigh', 'forearm': 'upper_arm'}[lower] }.{s}"], B[f"ORG-{lower}.{s}"]
        rest_bend = math.degrees((up.tail_local - up.head_local).angle(lw.tail_local - lw.head_local))
        lo, hi = -(rest_bend + LIMIT_HYPER_DEG), LIMIT_FLEX_DEG[lower] - rest_bend
        lo, hi = (lo, hi) if sign > 0 else (-hi, -lo)
        pb = P[name]
        pb.use_ik_limit_x = True
        pb.ik_min_x, pb.ik_max_x = math.radians(lo), math.radians(hi)
        report["limits"][name] = {"from_rest_deg": [round(lo, 1), round(hi, 1)], "rest_bend_deg": round(rest_bend, 1)}

# chest on the hips: its local axes matched to the world's at rest
chest = P["chest"]
m = B["chest"].matrix_local.to_3x3()
lim = chest.constraints.new("LIMIT_ROTATION")
lim.name = "limite_anatomico"
lim.owner_space = "LOCAL"
lim.use_transform_limit = True
for i, axis in enumerate("xyz"):
    col = m.col[i]
    world_axis = "xyz"[max(range(3), key=lambda k: abs(col[k]))]
    a = math.radians(CHEST_LIMIT_DEG[world_axis])
    setattr(lim, f"use_limit_{axis}", True)
    setattr(lim, f"min_{axis}", -a)
    setattr(lim, f"max_{axis}", a)
    report["limits"][f"chest local {axis} (world {world_axis})"] = CHEST_LIMIT_DEG[world_axis]

meta.hide_set(True)
meta.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(report, open(report_path, "w"), indent=1)
print(json.dumps(report, indent=1))
