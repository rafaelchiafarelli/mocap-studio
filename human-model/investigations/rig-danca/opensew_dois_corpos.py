"""Two MPFB women in one Blender file, side by side, dressed by opensew-2 (Rafael, 2026-11-27: test the dress too, two MPFB
in the same Blender): on the left T-shirt over trousers, on the right the dress. At rest, sewn and frozen (no solver left).

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        human-model/investigations/rig-danca/opensew_dois_corpos.py OUT.blend REPORT.json

Each body is the opensew spike's woman (opensew_corpo.py's macros) with MPFB's Rigify metarig, built and dressed at the
origin (opensew measures and arranges one avatar at a time), then moved aside with its rig and garments (left -0.6 m,
right +0.6 m) before the next. REPORT: per garment, the neckline's centre height at the body's front and back, the hem and
the top, drafted and sewn; the neck base for reference.
"""
import json, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, report_path = argv[:2]
WITH_DRAFT = "--com-montada" in argv   # a third body, far left: the T-shirt as drafted, not sewn
bpy.ops.wm.read_homefile(use_empty=True)
for mod in ("rigify", "bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=mod)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from clothing_design import avatar, build, sim

WOMAN = {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.55,
         "height": 0.52, "cupsize": 0.55, "firmness": 0.6,
         "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
COLOURS = {"T-Shirt": (0.85, 0.2, 0.15, 1), "Trousers": (0.15, 0.25, 0.55, 1), "Dress": (0.2, 0.55, 0.3, 1)}
SETS = [("camiseta_calca", ("TROUSERS", "TSHIRT"), -0.6, True), ("vestido", ("DRESS",), 0.6, True)]
if WITH_DRAFT:
    SETS.insert(0, ("camiseta_montada", ("TSHIRT",), -1.8, False))
ctx = bpy.context
rep = {}


def neckline(g, neck_z):
    e = g.evaluated_get(ctx.evaluated_depsgraph_get())
    me = e.to_mesh()
    P = [g.matrix_world @ v.co for v in me.vertices]
    e.to_mesh_clear()
    cx = sum(p.x for p in P) / len(P)

    def centre(sign):
        col = [p for p in P if abs(p.x - cx) < 0.02 and p.y * sign > 0 and p.z > neck_z - 0.3]
        return round(max(p.z for p in col), 3) if col else None
    return {"decote_frente": centre(-1), "decote_costas": centre(1),
            "barra": round(min(p.z for p in P), 3), "topo": round(max(p.z for p in P), 3)}


for name, presets, dx, sew in SETS:
    scene = ctx.scene
    body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                     feet_on_ground=True, scale=0.1, macro_detail_dict=WOMAN)
    rig = HumanService.add_builtin_rig(body, "rigify.human")
    body.name, rig.name = "corpo_" + name, "rig_" + name
    scene.frame_set(1)
    for o in ctx.selected_objects:
        o.select_set(False)
    body.select_set(True)
    ctx.view_layer.objects.active = body
    bpy.ops.cd.set_avatar()
    m = avatar.measure(ctx, body, force=True)
    neck_z = m["landmarks"]["neck"]
    before = set(bpy.data.objects)
    garments = []
    for p in presets:
        bpy.ops.cd.add_garment(preset=p, fit=0.10)
        garments.append(build.garment_object(ctx, create=False))
    drafted = {g.cd.garment: neckline(g, neck_z) for g in garments}
    for g in garments if sew else []:
        scene.cd.garment_name = g.cd.garment
        scene.frame_set(1)
        bpy.ops.cd.sew()
        sim.freeze_garment(ctx, g)
    if not sew:   # drafted only: no solver, no collision, it must not move
        for g in garments:
            for mod in [mm for mm in g.modifiers if mm.type in ("CLOTH", "COLLISION")]:
                g.modifiers.remove(mod)
    rep[name] = {"pescoco": round(neck_z, 3),
                 "pecas": {g.cd.garment: {"montada": drafted[g.cd.garment], "costurada": neckline(g, neck_z)} for g in garments}}
    for g in garments:
        mat = bpy.data.materials.new("cor_" + g.cd.garment)
        mat.diffuse_color = COLOURS.get(g.cd.garment, (0.7, 0.7, 0.7, 1))
        g.data.materials.clear()
        g.data.materials.append(mat)
        g.name = f"{name}_{g.cd.garment}"
    # move this set aside: the body (its rig moves it), the rig, the garments
    for o in [rig] + garments:
        o.location += Vector((dx, 0.0, 0.0))
    for o in set(bpy.data.objects) - before:   # opensew's flat pattern pieces of this set, out of the way
        if o.cd.is_pattern:
            o.hide_set(True)
            o.hide_render = True
    scene.cd.avatar = None
    print("FEITO", name, json.dumps(rep[name]))

ctx.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1, ensure_ascii=False)
print("REPORT", json.dumps(rep, ensure_ascii=False))
