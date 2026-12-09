"""Step 2 of the pose-capture investigation: gives Rafael's MPFB body (object `Human`, no rig) MPFB's Rigify metarig, in place.

    python3 human-model/blender_run.py --blend BODY.blend human-model/investigations/pose-capture/rig_body.py OUT.blend CHECK_DIR [--sem-dq]

The body is not rebuilt from a recipe: MPFB fits the rig to the mesh as it is, shape keys included, so the body stays exactly his.
The rig is named HM_rig and the body HM_body, as `blender/clean_body.py` does, so `blender/body_drive.py` can key it.
MPFB's twist groups (DEF-upper_arm/forearm/thigh/shin.<side>.001) get their twist bones (ossos_torcao.py); the eyeballs'
orphan groups are merged into the head.
Preserve Volume (dual quaternion) is on in MPFB's main Armature modifier by default (Rafael, 2026-12-08); --sem-dq turns it off.
CHECK_DIR gets rig_report.json (bones, twist bones and the vertices each moves, the elbow, wrist, knee and ankle
sections of ossos_torcao.cross_sections), stills at rest and in a test pose (arms up, one knee bent, trunk turned), and
close-ups of the left forearm or shin in each section test: today's merge against twist bones with the twist spread,
with and without Preserve Volume.
"""
import json, math, os, sys
import addon_utils, bpy
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
sys.path.insert(0, HERE)
import hmblender as hb
import ossos_torcao as ot
from mathutils import Vector

a = hb.args()
out, check = a[0], a[1]
DQ = "--sem-dq" not in a[2:]
addon_utils.enable("rigify", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

body = bpy.data.objects["Human"]
rig = HumanService.add_builtin_rig(body, "rigify.human")
rig.name, body.name = "HM_rig", "HM_body"
BODY_VERTICES = 13380  # MPFB's body; the helper geometry follows

twist = ot.add_twist_bones(rig)
merged = ot.merge_eye_weights(body, rig)
ot.set_dq(body, rig, DQ)
orphans = sorted(g.name for g in body.vertex_groups if g.name.startswith("DEF-") and g.name not in rig.data.bones)
unweighted = sum(1 for v in body.data.vertices[:BODY_VERTICES] if not any(g.weight > 0 and body.vertex_groups[g.group].name in rig.data.bones for g in v.groups))
for poly in body.data.polygons:
    poly.use_smooth = True
if not body.data.materials:
    body.data.materials.append(hb.material("HM_skin", (0.72, 0.56, 0.48), roughness=0.5))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=out)
report = {"bones": len(rig.data.bones), "merged_orphan_weights": merged, "orphan_groups_left": orphans,
          "body_vertices_without_bone_weight": unweighted,
          "twist_bones": {n: {"vertices": c, "follows": rig.pose.bones[n].constraints[ot.TWIST_CONSTRAINT].subtarget,
                              "share": ot.SHARES[n[4:].split(".")[0]][1]} for n, c in ot.twist_vertex_counts(body, twist).items()},
          "spread": {d: {"segment": g, "segment_bone": a, "twist_bone": b} for d, (g, a, b) in ot.SPREAD.items()},
          "dq": {"on": DQ, "default": True, "what": "Preserve Volume on MPFB's main Armature modifier (off with --sem-dq); "
                 "MPFB's 'Armature PV' keeps it on the fingers either way"},
          "sections": ot.cross_sections(body, rig),
          "bone_names": [b.name for b in rig.data.bones]}
json.dump(report, open(os.path.join(check, "rig_report.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in report.items() if k not in ("bone_names", "sections")}, indent=1))
print(json.dumps(report["sections"]["poses"], indent=1))

# stills for checking the skinning; not saved in OUT.blend
hb.setup_render(res=(900, 1300), samples=16)
top = max((body.matrix_world @ Vector(c)).z for c in body.bound_box)
cam = hb.camera_look("check_cam", (0.0, -4.2, top * 0.55), (0.0, 0.0, top * 0.5), lens=50)
cam2 = hb.camera_look("check_cam_side", (4.2, 0.0, top * 0.55), (0.0, 0.0, top * 0.5), lens=50)
hb.render(os.path.join(check, "rest_front.png"), cam)
hb.render(os.path.join(check, "rest_side.png"), cam2)
P = rig.pose.bones
for pb in P:
    pb.rotation_mode = "XYZ"
P["upper_arm.L"].rotation_euler = (0, 0, math.radians(-70))
P["upper_arm.R"].rotation_euler = (0, 0, math.radians(70))
P["forearm.L"].rotation_euler = (math.radians(60), 0, 0)
P["thigh.R"].rotation_euler = (math.radians(50), 0, 0)
P["shin.R"].rotation_euler = (math.radians(-80), 0, 0)
P["spine.002"].rotation_euler = (0, math.radians(25), 0)
P["spine.004"].rotation_euler = (math.radians(20), 0, 0)
bpy.context.view_layer.update()
hb.render(os.path.join(check, "pose_front.png"), cam)
hb.render(os.path.join(check, "pose_side.png"), cam2)

# close-ups of the left forearm or shin in each section test, every variant
hb.setup_render(res=(700, 700), samples=16)
for pname, distal, deg in ot.TEST_POSES:
    for dq in (False, True):
        ot.set_dq(body, rig, dq)
        for tw in (False, True):
            ot.set_twist(rig, tw)
            ot.pose_test(rig, distal, deg, spread=tw)
            far, near = ot.JOINTS_OF_TEST[distal]
            c = (Vector(ot.joint_frame(rig, far, "L")[0]) + Vector(ot.joint_frame(rig, near, "L")[0])) / 2
            closeup = hb.camera_look("check_closeup", tuple(c + Vector((0, -1, 0)) * 0.9), tuple(c), lens=50)
            hb.render(os.path.join(check, f"{pname}_{ot.variant_name(tw, dq)}.png"), closeup)
ot.set_twist(rig, True)
ot.set_dq(body, rig, DQ)
