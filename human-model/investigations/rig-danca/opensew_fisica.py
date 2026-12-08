"""Physics back on a sewn opensew outfit (Rafael, 2026-11-28: "gere uma versão com a física habilitada, porque com ela
costurada não simula nada"). opensew_ard.py's _costurado.blend has every garment frozen (opensew's freeze_garment: the
sewn shape baked in, the cloth solver removed); this puts opensew's own cloth back on each garment, starting from the
sewn shape on frame 1.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        --blend conjunto_M_corrigido_costurado.blend human-model/investigations/rig-danca/opensew_fisica.py OUT.blend \
        [--quadros 120] [--fixar 5]

- Cloth: sim.setup_cloth per garment, opensew's layers (the jacket collides with the shorts, both with the body),
  cache 1..QUADROS. Blender simulates while frames advance from 1 (Play, or step forward); a jump back to 1 restarts.
- Body: MPFB's rig `rig` (the body follows it by its Armature); the file opens in Pose Mode on it with frame 1 keyed
  at rest. Pose it on a later frame, key it (I), go back to 1 and Play: the cloth follows the body.
- `--fixar K` (default 5, 0 = off): the cloth pinned by how tight it fits at rest, goal carried by the rig, as in
  opensew_pose.py 06b (2026-11-27: a collar fighting the neck never settled; damping did not help, this did).
- The seam map (MAPA_costuras) is drawn on the sewn shape and does not follow the cloth: hidden. The piece colours
  (--cores) stay.
"""
import json, sys
import bpy
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
FRAMES = int(argv[argv.index("--quadros") + 1]) if "--quadros" in argv else 120
PIN_K = float(argv[argv.index("--fixar") + 1]) if "--fixar" in argv else 5.0
PIN_TIGHT, PIN_LOOSE, PIN_W = 0.006, 0.03, 0.8
for mod in ("rigify", "bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=mod)
from clothing_design import sim

ctx, scn = bpy.context, bpy.context.scene
body, rig = scn.cd.avatar, bpy.data.objects["rig"]
rep = {"quadros": FRAMES, "fixar": PIN_K}
scn.frame_start, scn.frame_end = 1, FRAMES
scn.frame_set(1)

# rig at rest, keyed on frame 1 (where the garments were sewn)
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
    pb.keyframe_insert("location", frame=1)
    pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler", frame=1)
    pb.keyframe_insert("scale", frame=1)

garments = sim.garment_layers(ctx)
sim.ensure_collider(ctx, body)
for g in garments:
    sim.setup_cloth(ctx, g)
sim.setup_layers(ctx)
# collision distances the outfit was sewn with (opensew_ard.py --colisao-fina), if any
col = scn.get("hm_colisao")
if col:
    body.collision.thickness_outer = col["corpo_espessura"]
    for g in garments:
        for m in g.modifiers:
            if m.type == "CLOTH":
                m.collision_settings.distance_min = col["tecido_distancia"]
                m.collision_settings.self_distance_min = col["tecido_distancia"]
    rep["colisao"] = dict(col)

if PIN_K > 0:
    e = body.evaluated_get(ctx.evaluated_depsgraph_get())
    me = e.to_mesh()
    tree = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
for g in garments:
    if PIN_K > 0:
        ok, msg = sim.bind_to_armature(ctx, g, body)   # Armature before Cloth: the pin's goal moves with the rig
        vg = g.vertex_groups.get("fixar") or g.vertex_groups.new(name="fixar")
        held = 0
        for v in g.data.vertices:
            dist = tree.find_nearest(g.matrix_world @ v.co)[3]
            w = PIN_W if dist <= PIN_TIGHT else (
                0.0 if dist >= PIN_LOOSE else PIN_W * (PIN_LOOSE - dist) / (PIN_LOOSE - PIN_TIGHT))
            vg.add([v.index], w, "REPLACE")
            held += w > 0
        for m in g.modifiers:
            if m.type == "CLOTH":
                m.settings.vertex_group_mass, m.settings.pin_stiffness = "fixar", PIN_K
        rep[g.name + "_fixados"] = "%d de %d vertices (%s)" % (held, len(g.data.vertices), msg)
    for m in g.modifiers:
        if m.type == "CLOTH":
            m.point_cache.frame_start, m.point_cache.frame_end = 1, FRAMES
            m.settings.quality = m.settings.quality       # cache marked outdated: opens with nothing simulated
    rep[g.name] = [m.type for m in g.modifiers]

mapa = ctx.view_layer.layer_collection.children.get("MAPA_costuras")
if mapa:
    mapa.hide_viewport = True

# check: with the body still the cloth should settle, not keep moving (Rafael 2026-11-28 saw a "ventania" on frames
# 60-90). The cage's mean and largest movement per frame over 60..90, and where the fastest vertices are.
def cage(g):
    """The cloth's own vertices: evaluated with the Subsurf hidden (sim.sim_cage_only switches the cloth off too, so
    a garment measured through it never moved: the first 'ventania' check read 0 mm)."""
    ev = g.evaluated_get(ctx.evaluated_depsgraph_get())
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return co


subsurfs = [mod for g in garments for mod in g.modifiers if mod.type == "SUBSURF" and mod.show_viewport]
for mod in subsurfs:
    mod.show_viewport = False
last = {}
speed = {g.name: None for g in garments}
for f in range(1, min(FRAMES, 90) + 1):
    scn.frame_set(f)
    if f >= 60:
        for g in garments:
            co = cage(g)
            if g.name in last:
                d = [(a - b).length for a, b in zip(co, last[g.name])]
                speed[g.name] = d if speed[g.name] is None else [x + y for x, y in zip(speed[g.name], d)]
            last[g.name] = co
for g in garments:
    sp = [x / 30 * 1000 for x in speed[g.name]]
    top = sorted(range(len(sp)), key=lambda i: -sp[i])[:40]
    rep[g.name + "_mm_por_quadro_q60_90"] = {"media": round(sum(sp) / len(sp), 2), "max": round(max(sp), 1),
                                            "40_mais_rapidos_altura_m": [round(min(last[g.name][i].z for i in top), 2),
                                                                         round(max(last[g.name][i].z for i in top), 2)]}
for mod in subsurfs:
    mod.show_viewport = True
scn.frame_set(1)
for g in garments:   # drop what the check simulated: the file opens with an empty cache
    for m in g.modifiers:
        if m.type == "CLOTH":
            m.settings.quality = m.settings.quality

for o in ctx.selected_objects:
    o.select_set(False)
rig.select_set(True)
rig.show_in_front = True
ctx.view_layer.objects.active = rig
with ctx.temp_override(active_object=rig, object=rig):
    bpy.ops.object.mode_set(mode="POSE")
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(out.replace(".blend", ".json"), "w"), indent=1, ensure_ascii=False)
print("REPORT", json.dumps(rep, ensure_ascii=False))
