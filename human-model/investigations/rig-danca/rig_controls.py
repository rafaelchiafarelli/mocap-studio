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
Since corpo-molas task 2 the numbers come from limites.json (elbow 145, knee 135; chest on the hips 35 forward, 25 back, 30 to
the side, 45 turning), and the FK controls get Limit Rotation constraints for animating by hand: upper arm and thigh (the
swing box around MPFB's rest, which already stands 40-odd degrees into abduction, so each range is counted from what the rest
already uses), hand and foot (from rest), neck and head (half the neck's range each). These are boxes of Euler angles on the
control's own axes, the anatomical axis matched to the nearest local one: an approximation of limites.py's cone, which the
captured motion goes through (drive_controls.py).
"""
import json, math, os, sys
import addon_utils
import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1])))
import limites as LM

argv = sys.argv[sys.argv.index("--") + 1:]
out, report_path = argv[0], argv[1]

LIM = LM.load()
LIMIT_FLEX_DEG = {"shin": float(LIM["joelho"]["flexao"]), "forearm": float(LIM["cotovelo"]["flexao"])}
LIMIT_HYPER_DEG = float(LIM["joelho"]["hiperextensao"])
TR, NK = LIM["tronco"], LIM["pescoco"]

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



def limit_local(pb, ranges, name="limite_anatomico"):
    """A Limit Rotation in the bone's local space: each (axis in the body's axes, low, high) is a range of turning about
    +axis, in degrees from rest, put on the local axis nearest to it (its sign flips the range)."""
    m = pb.bone.matrix_local.to_3x3()
    lim = pb.constraints.new("LIMIT_ROTATION")
    lim.name, lim.owner_space, lim.use_transform_limit = name, "LOCAL", True
    used = {}
    for axis, lo, hi in ranges:
        axis = Vector(axis).normalized()
        dots = [m.col[i].dot(axis) for i in range(3)]
        i = max(range(3), key=lambda k: abs(dots[k]))
        a, b = (lo, hi) if dots[i] > 0 else (-hi, -lo)
        c = "xyz"[i]
        setattr(lim, f"use_limit_{c}", True)
        setattr(lim, f"min_{c}", math.radians(a))
        setattr(lim, f"max_{c}", math.radians(b))
        used[c] = [round(a, 1), round(b, 1)]
    return used


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)  # the body's left, back, up; turning about +X bends forward
report["limits"]["chest"] = limit_local(P["chest"], [(X, -TR["extensao"], TR["flexao"]), (Y, -TR["inclinacao"], TR["inclinacao"]),
                                                     (Z, -TR["rotacao"], TR["rotacao"])])
for n in ("neck", "head"):
    if n in P:
        h = 0.5
        report["limits"][n] = limit_local(P[n], [(X, -NK["extensao"] * h, NK["flexao"] * h),
                                                 (Y, -NK["inclinacao"] * h, NK["inclinacao"] * h),
                                                 (Z, -NK["rotacao"] * h, NK["rotacao"] * h)])

# FK limbs: the joints of limites.py, read at rest (shoulder and hip stand partly abducted there)
rest_np = {b.name: np.array(b.matrix_local) for b in B}
SPEC = LM.rig_spec(rest_np, LIM, prefix="ORG-")
FK = {"ombro": "upper_arm_fk", "quadril": "thigh_fk", "punho": "hand_fk", "tornozelo": "foot_fk"}
NAMES = {"ombro": ("flexao", "extensao", "abducao", "aducao", "rotacao_externa", "rotacao_interna"),
         "quadril": ("flexao", "extensao", "abducao", "aducao", "rotacao_externa", "rotacao_interna"),
         "punho": ("flexao", "extensao", "radial", "ulnar", "supinacao", "pronacao"),
         "tornozelo": ("dorsiflexao", "plantiflexao", "inversao", "eversao", "rotacao_externa", "rotacao_interna")}
for s in "LR":
    for j, ctl_name in FK.items():
        sp = SPEC[s][j]
        jt = sp["joint"]
        (ru, rv), rt = jt.measure(LM.joint_rotation(sp, rest_np)[0])
        v = [LIM[j][k] for k in NAMES[j]]
        tw_lo, tw_hi = (-v[5], v[4]) if jt.twist_sign > 0 else (-v[4], v[5])
        report["limits"][f"{ctl_name}.{s}"] = limit_local(P[f"{ctl_name}.{s}"], [
            (jt.axes[0], -v[1] - ru, v[0] - ru), (jt.axes[1], -v[3] - rv, v[2] - rv), (jt.a, tw_lo - rt, tw_hi - rt)])
        report["limits"][f"{ctl_name}.{s}"]["rest_reads_deg"] = [round(ru, 1), round(rv, 1), round(rt, 1)]

meta.hide_set(True)
meta.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(report, open(report_path, "w"), indent=1)
print(json.dumps(report, indent=1))
