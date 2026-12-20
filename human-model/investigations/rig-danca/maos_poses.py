"""The hand pose library on both hands, one pose after another on the timeline, for Rafael (corpo-molas task 3).

    python3 human-model/blender_run.py --blend 01_rig_controles.blend human-model/investigations/rig-danca/maos_poses.py OUT.blend REPORT.json

Each pose of maos_poses.json is keyed on both `mao.<side>` controls, held HOLD frames with a marker named after it, and
HM_rig is baked from the controls (bake_rig.py), so the skin shows it. Checks per pose, written to REPORT.json:
- every finger joint's bend (ORG bones, from the straight finger) within limites.json, 1 degree of slack;
- in the fist, each fingertip on the palm's side of the knuckles' plane (the palm from limites.rig_spec), and the thumb's tip
  nearer the palm's middle than at rest.
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
import bake_rig
import limites as LM

out, report_path = sys.argv[sys.argv.index("--") + 1:][:2]
HOLD = 12
POSES = {k: v for k, v in json.load(open(os.path.join(HERE, "maos_poses.json"))).items() if not k.startswith("_")}
LIM = LM.load()
ctl, rig = bpy.data.objects["HM_controles"], bpy.data.objects["HM_rig"]
P, B = ctl.pose.bones, ctl.data.bones
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, HOLD * len(POSES)
scene.timeline_markers.clear()
rest_np = {b.name: np.array(b.matrix_local) for b in B}
FINGERS = ("f_index", "f_middle", "f_ring", "f_pinky")
MAX = {1: LIM["dedos"]["mcp"][1], 2: LIM["dedos"]["pip"][1], 3: LIM["dedos"]["dip"][1]}
TMAX = {1: LIM["polegar"]["cmc_atravessa"][1], 2: LIM["polegar"]["mcp"][1], 3: LIM["polegar"]["ip"][1]}


def palm(s):
    R = rest_np[f"ORG-hand.{s}"]
    a = LM._unit(R[:3, 1])
    th = rest_np[f"ORG-thumb.01.{s}"][:3, 3] - R[:3, 3]
    rad = LM._unit(th - np.dot(th, a) * a)
    return np.cross(a, rad) if s == "L" else np.cross(rad, a)


def bend(name):
    """The angle (degrees) between a bone's direction and its parent's: from the straight finger."""
    b, pa = P[name], P[name].parent
    while pa and not pa.name.startswith("ORG-"):
        pa = pa.parent
    if not pa:
        return 0.0
    return math.degrees(b.vector.angle(pa.vector))  # pose bones' vectors are in armature space


thumb_rest = {s: B[f"ORG-thumb.03.{s}"].tail_local.copy() for s in "LR"}
palm_mid_rest = {s: (B[f"ORG-palm.02.{s}"].head_local + B[f"ORG-palm.03.{s}"].head_local) / 2 for s in "LR"}
rep = {"poses": {}}
for i, (name, vals) in enumerate(POSES.items()):
    f0 = 1 + i * HOLD
    scene.timeline_markers.new(name, frame=f0)
    for s in "LR":
        for k, v in vals.items():
            P[f"mao.{s}"][k] = float(v)
            P[f"mao.{s}"].keyframe_insert(f'["{k}"]', frame=f0)
            P[f"mao.{s}"].keyframe_insert(f'["{k}"]', frame=f0 + HOLD - 1)
for i, name in enumerate(POSES):
    scene.frame_set(1 + i * HOLD + HOLD // 2)
    pr = {}
    for s in "LR":
        over = []
        for f in FINGERS:
            for j in (1, 2, 3):
                d = bend(f"ORG-{f}.0{j}.{s}")
                if d > MAX[j] + 1 or d < -1:
                    over.append(f"{f}.0{j} {d:.1f}")
        for j in (2, 3):
            d = bend(f"ORG-thumb.0{j}.{s}")  # counted from the straight thumb
            if d > TMAX[j] + 1 or d < -1:
                over.append(f"thumb.0{j} {d:.1f}")
        entry = {"past_limit": over}
        if name == "punho_fechado":
            n = Vector(palm(s))
            centre = (P[f"ORG-hand.{s}"].head + P[f"ORG-f_index.01.{s}"].head + P[f"ORG-f_pinky.01.{s}"].head) / 3
            entry["fingertip_palm_side_of_knuckles_mm"] = {f: round((P[f"ORG-{f}.03.{s}"].tail - centre).dot(n) * 1000, 1)
                                                          for f in FINGERS}
            mid = (P[f"ORG-palm.02.{s}"].head + P[f"ORG-palm.03.{s}"].head) / 2
            entry["thumb_tip_to_palm_middle_mm"] = {"rest": round((thumb_rest[s] - palm_mid_rest[s]).length * 1000, 1),
                                                    "fist": round((P[f"ORG-thumb.03.{s}"].tail - mid).length * 1000, 1)}
        pr[s] = entry
    rep["poses"][name] = pr
rep["bake"] = bake_rig.bake(ctl, rig, scene.frame_start, scene.frame_end)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1)
print(json.dumps(rep, indent=1))
