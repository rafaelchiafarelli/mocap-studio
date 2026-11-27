"""Pose to pose (Rafael, 2026-11-15): the controls keep only their key poses, where their motion turns back, and Blender's
curves carry the motion between them; then HM_rig is baked again and the hands kept off the body.

    python3 human-model/blender_run.py --blend 02_movimento_controles.blend human-model/investigations/rig-danca/pose_to_pose.py \
        CAPTURE.npz OUT.blend REPORT.json [--loc-mm 15] [--rot-deg 4]

Each control of drive_controls.py on its own (a hand turns back when a foot doesn't): every channel of its keys (location x,
y, z; rotation w, x, y, z) is read over the dance, and a frame is a key pose when a channel turns back by more than the
threshold since its last turn (a zigzag: a turn smaller than `--loc-mm` or `--rot-deg` is noise and doesn't count). The
control keeps a key on every frame any of its channels turns, plus the dance's first and last frame and, for the feet, the
frames a foot lands or lifts (foot_contacts.py's `contact`), so held feet don't slide between poses. Every other key of the
dance is deleted; the kept ones get Bezier curves with auto-clamped handles, which don't overshoot a key pose. The pre-roll
keys stay. Then bake_rig.bake and hand_contact.run, as drive_controls.py.
REPORT.json: per control, how many key poses out of the dance's frames; the hands' contact rounds.
"""
import json, math, os, sys
import bpy
import numpy as np
from bpy_extras import anim_utils

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
import bake_rig
import hand_contact

argv = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return float(v)
    return default


LOC_M = opt("--loc-mm", 15.0) / 1000
ROT_Q = 2 * math.sin(math.radians(opt("--rot-deg", 4.0)) / 2)  # a turn of that many degrees, as quaternion components move
npz, out, report_path = argv[:3]
d = np.load(npz)
CONTACT = d["contact"].astype(bool) if "contact" in d.files else None
T = len(d["points_m"])
ctl, rig, scene = bpy.data.objects["HM_controles"], bpy.data.objects["HM_rig"], bpy.context.scene
F0 = scene.frame_end - T + 1
F1 = scene.frame_end
CONTROLS = ["torso", "hips", "chest", "foot_ik.L", "foot_ik.R", "thigh_ik_target.L", "thigh_ik_target.R", "hand_ik.L",
            "hand_ik.R", "upper_arm_ik_target.L", "upper_arm_ik_target.R"]


def turns(x, threshold):
    """Frames (indices) where x turns back by more than threshold since its last turn: a zigzag."""
    out, trend, ext_i, ext_v = [], 0, 0, x[0]
    for i in range(1, len(x)):
        v = x[i]
        if trend >= 0 and v > ext_v or trend <= 0 and v < ext_v:
            ext_i, ext_v = i, v
            if trend == 0 and abs(v - x[0]) > threshold:
                trend = 1 if v > x[0] else -1
            continue
        if abs(v - ext_v) > threshold:
            if trend != 0:
                out.append(ext_i)
            trend = -1 if v < ext_v else 1
            ext_i, ext_v = i, v
    return out


ad = ctl.animation_data
bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
curves = {n: [fc for fc in bag.fcurves if fc.data_path.startswith(f'pose.bones["{n}"]')] for n in CONTROLS}
rep = {"loc_mm": LOC_M * 1000, "rot_deg": opt("--rot-deg", 4.0), "dance_frames": T, "key_poses": {}}
for n, fcs in curves.items():
    keep = {F0, F1}
    for fc in fcs:
        x = np.array([fc.evaluate(f) for f in range(F0, F1 + 1)])
        thr = ROT_Q if "rotation" in fc.data_path else LOC_M
        keep.update(F0 + i for i in turns(x, thr))
    if n.startswith("foot_ik") and CONTACT is not None:
        on = CONTACT[:, "LR".index(n[-1]), 1:].any(axis=1)
        keep.update(F0 + i for i in np.flatnonzero(on[1:] != on[:-1]))
        keep.update(F0 + i + 1 for i in np.flatnonzero(on[1:] != on[:-1]))
    for fc in fcs:
        kp = fc.keyframe_points
        for k in reversed(range(len(kp))):
            f = int(round(kp[k].co.x))
            if F0 <= f <= F1 and f not in keep:
                kp.remove(kp[k], fast=True)
        for k in kp:
            k.interpolation = "BEZIER"
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.update()
    rep["key_poses"][n] = len(keep)
    print("POSES", n, len(keep), "of", T)

rep["bake"] = bake_rig.bake(ctl, rig, scene.frame_start, scene.frame_end)
rep["hands_against_body"] = hand_contact.run(ctl, rig, bpy.data.objects["HM_body"], F0, T, bake_rig.bake)
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "bake"}, indent=1))
