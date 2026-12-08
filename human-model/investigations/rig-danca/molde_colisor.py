"""The ZOZO collider of each character (Rafael 2026-11-29): a copy of the MPFB body without MPFB's helper geometry.
ZOZO reads a Static collider with its modifier stack cut at the first topology-changing modifier, so MPFB's
"Hide helpers" mask is dropped there and the helper skirt, tights, hair, joint cubes, eyes, teeth and tongue would
collide with the cloth. Here they are deleted from the copy; the rig, the shape keys and the weights stay, the mask
goes. Also checks what ZOZO refuses at Transfer: loose vertices on the collider, and garment pieces starting inside
it (or closer than CLEAR_MM).

    BLENDER -b IN.blend --python human-model/investigations/rig-danca/molde_colisor.py -- OUT.blend Cibele Carla

IN.blend: molde_em_volta.py's file. The original bodies stay, hidden; each collider "<name>_colisor" goes into a
collection of the same name.
"""
import json, sys
import bpy, bmesh
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, NAMES = argv[0], argv[1:]
CLEAR_MM = 5.0
HELPER_PREFIXES = ("helper-", "joint-", "HelperGeometry", "JointCubes")


def helper_vertices(ob):
    idx = {g.index for g in ob.vertex_groups if g.name.startswith(HELPER_PREFIXES)}
    body = ob.vertex_groups.get("body")
    out = []
    for v in ob.data.vertices:
        in_helper = any(e.group in idx and e.weight > 0 for e in v.groups)
        in_body = body is not None and any(e.group == body.index and e.weight > 0 for e in v.groups)
        if in_helper and not in_body:
            out.append(v.index)
    return out


report = {}
mat = bpy.data.materials.new("colisor")
mat.diffuse_color = (0.35, 0.8, 0.45, 1.0)
for name in NAMES:
    src = bpy.data.objects[name]
    col = bpy.data.collections.new(name + "_colisor")
    src.users_collection[0].children.link(col)
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = ob.data.name = name + "_colisor"
    col.objects.link(ob)
    n0 = len(ob.data.vertices)
    drop = set(helper_vertices(ob))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    for m in list(ob.modifiers):
        if m.type == "MASK":
            ob.modifiers.remove(m)
    for g in list(ob.vertex_groups):
        if g.name.startswith(HELPER_PREFIXES):
            ob.vertex_groups.remove(g)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    src.hide_set(True)
    src.hide_render = True
    # garment pieces against the collider, at rest
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    M = ob.matrix_world
    tree = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    n_eval = len(me.vertices)
    ev.to_mesh_clear()
    near = {}
    for g in bpy.data.objects:
        if g.type != "MESH" or not g.name.startswith(name + "_") or not g.name.endswith("_em_volta"):
            continue
        worst, inside, close = 1e9, 0, 0
        for v in g.data.vertices:
            p = g.matrix_world @ v.co
            loc, nrm, _, dist = tree.find_nearest(p)
            if loc is None:
                continue
            if (p - loc).dot(nrm) < 0:
                inside += 1
            elif dist * 1000 < CLEAR_MM:
                close += 1
            worst = min(worst, dist)
        near[g.name] = {"min_mm": round(worst * 1000, 1), "dentro": inside, "mais_perto_que_%dmm" % CLEAR_MM: close}
    report[name] = {"vertices_antes": n0, "auxiliares_apagados": len(drop), "soltos_apagados": len(loose),
                    "vertices_colisor": len(ob.data.vertices), "avaliado_igual": n_eval == len(ob.data.vertices),
                    "modificadores": [(m.name, m.type) for m in ob.modifiers], "pecas_contra_o_colisor": near}

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("RESULT", json.dumps(report, ensure_ascii=False))
