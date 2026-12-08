"""Diagnosis (Rafael, 2026-11-26: the T-shirt starts wrong, crossing the whole arm at the shoulders and arms): where
opensew-2 puts the sleeves relative to the MPFB arm, before and after sewing.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py --blend 03_maos_pendulo.blend \
        human-model/investigations/rig-danca/opensew_manga.py REPORT.json [OUT_PREFIX]

At rest (dance off), HM_body as opensew's avatar, TSHIRT drafted (ease 0.10), then:
- opensew's arm axis (measure()['limbs'] arm/farm p0, p1, radius) against HM_rig's own bones (head, tail);
- along the real arm bone, from the shoulder joint to SLEEVE_CHECK_M down it, 8 rays out of the bone, perpendicular to it:
  a point is "inside the sleeve" when the T-shirt is hit in at least 7 of 8 directions within 25 cm; the skin's distance
  in the same rays says whether the cloth is outside the skin there;
- the same after `cd.sew`.
OUT_PREFIX: saves OUT_PREFIX_montada.blend (drafted) and OUT_PREFIX_costurada.blend to look at.
"""
import json, math, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
report_path = argv[0]
prefix = argv[1] if len(argv) > 1 else None
for mod in ("bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=mod)
from clothing_design import avatar, build

ctx, scene = bpy.context, bpy.context.scene
rig, body = bpy.data.objects["HM_rig"], bpy.data.objects["HM_body"]
SLEEVE_CHECK_M = 0.20
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
scene.frame_set(1)
for o in ctx.selected_objects:
    o.select_set(False)
body.select_set(True)
ctx.view_layer.objects.active = body
bpy.ops.cd.set_avatar()
m = avatar.measure(ctx, body, force=True)
rep = {"figure": m.get("figure_auto"), "axes": {}}

BONES = {"arm_l": "upper_arm.L", "farm_l": "forearm.L", "arm_r": "upper_arm.R", "farm_r": "forearm.R"}
for k, bname in BONES.items():
    lp = m["limbs"].get(k)
    b = rig.data.bones[bname]
    head, tail = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
    if not lp:
        rep["axes"][k] = "missing"
        continue
    p0, p1 = Vector(lp["p0"]), Vector(lp["p1"])
    ang = math.degrees((p1 - p0).angle(tail - head))
    rep["axes"][k] = {"opensew_p0": [round(x, 3) for x in p0], "bone_head": [round(x, 3) for x in head],
                      "p0_off_mm": round((p0 - head).length * 1000), "p1_off_mm": round((p1 - tail).length * 1000),
                      "angle_deg": round(ang, 1), "len_opensew_mm": round(lp["len"] * 1000),
                      "len_bone_mm": round((tail - head).length * 1000),
                      "radius_mm": [round(r * 1000) for r in lp.get("radii", [])][:10] if "radii" in lp else None}


def tree(ob):
    e = ob.evaluated_get(ctx.evaluated_depsgraph_get())
    me = e.to_mesh()
    t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
    return t


def sleeve_check(shirt):
    ts, tb = tree(shirt), tree(body)
    out = {}
    for side in "LR":
        b = rig.data.bones[f"upper_arm.{side}"]
        head, tail = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
        ax = (tail - head).normalized()
        u = ax.orthogonal().normalized()
        v = ax.cross(u)
        rows = []
        n = 8
        for i in range(n + 1):
            d = SLEEVE_CHECK_M * i / n
            c = head + ax * d
            hits, under = 0, 0
            for k in range(8):
                th = 2 * math.pi * k / 8
                r = (u * math.cos(th) + v * math.sin(th))
                hs = ts.ray_cast(c, r, 0.25)
                hb = tb.ray_cast(c, r, 0.25)
                if hs[0] is not None:
                    hits += 1
                    if hb[0] is not None and hs[3] < hb[3] - 0.002:
                        under += 1  # cloth nearer the bone than the skin: inside the arm
            rows.append({"mm_from_shoulder": round(d * 1000), "shirt_hit_of_8": hits, "shirt_inside_skin_of_8": under})
        enclosed = sum(1 for r in rows if r["shirt_hit_of_8"] >= 7)
        out[side] = {"enclosed_points": f"{enclosed}/{len(rows)}", "rows": rows}
    return out


bpy.ops.cd.add_garment(preset="TSHIRT", fit=0.10)
shirt = build.garment_object(ctx, create=False)
rep["montada"] = sleeve_check(shirt)
if prefix:
    bpy.ops.wm.save_as_mainfile(filepath=prefix + "_montada.blend", copy=True)
bpy.ops.cd.sew()
rep["costurada"] = sleeve_check(shirt)
if prefix:
    bpy.ops.wm.save_as_mainfile(filepath=prefix + "_costurada.blend", copy=True)
json.dump(rep, open(report_path, "w"), indent=1)
print("REPORT", json.dumps(rep))
