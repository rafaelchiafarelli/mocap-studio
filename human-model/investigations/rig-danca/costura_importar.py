"""The staged sewing's results in one Blender file for Rafael (2026-11-29): for each character and garment, the start
and every stage as its own object (only the last visible; every stage kept, as nothing is ever thrown away), the seams
as loose edges, and the stretch against the flat pattern painted on the cloth (attribute "esticamento": white up to
2 %, red from 10 %). The collider each was sewn on.

    BLENDER -b --python human-model/investigations/rig-danca/costura_importar.py -- ENTRADA_DIR SAIDA_DIR OUT.blend

ENTRADA_DIR: costura_exportar.py's files; SAIDA_DIR: costura_zozo_rodar.py's.
"""
import glob, json, os, sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
ENT, SAI, OUT = argv[:3]
SPACING = 1.6

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene


def mesh_object(name, V, F, coll, loose=None):
    me = bpy.data.meshes.new(name)
    edges = [tuple(map(int, e)) for e in loose] if loose is not None else []
    me.from_pydata(V.tolist(), edges, F.tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def paint_stretch(ob, V, F, flat):
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
    fl = np.linalg.norm(flat[e[:, 0]] - flat[e[:, 1]], axis=1)
    s = np.abs(np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) - fl) / np.maximum(fl, 1e-9)
    per = np.zeros(len(V))
    np.maximum.at(per, e[:, 0], s)
    np.maximum.at(per, e[:, 1], s)
    t = np.clip((per - 0.02) / 0.08, 0, 1)
    col = ob.data.color_attributes.new("esticamento", "FLOAT_COLOR", "POINT")
    rgba = np.column_stack([np.ones_like(t), 1 - t, 1 - t, np.ones_like(t)])
    col.data.foreach_set("color", rgba.ravel())
    return per


mat = bpy.data.materials.new("esticamento")
mat.use_nodes = True
nt = mat.node_tree
attr = nt.nodes.new("ShaderNodeAttribute")
attr.attribute_name = "esticamento"
nt.links.new(attr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
cmat = bpy.data.materials.new("colisor")
cmat.diffuse_color = (0.35, 0.8, 0.45, 1.0)
summary = []
for ci, name in enumerate(("cibele", "carla")):
    if not os.path.exists(os.path.join(ENT, "%s_colisor.npz" % name)):
        continue
    root = bpy.data.collections.new(name.capitalize())
    sc.collection.children.link(root)
    dx = np.array((ci * SPACING, 0.0, 0.0))
    b = np.load(os.path.join(ENT, "%s_colisor.npz" % name))
    col = mesh_object("%s_colisor" % name, b["V"] + dx, b["F"], root)
    col.data.materials.append(cmat)
    for g in ("casaco", "shorts"):
        src = os.path.join(ENT, "%s_%s.npz" % (name, g))
        rep = os.path.join(SAI, "%s_%s_relatorio.json" % (name, g))
        if not os.path.exists(src):
            continue
        d = np.load(src)
        F, flat = d["F"], d["flat_cm"] / 100.0
        seams = np.concatenate([d["seam_%d" % i] for i in range(len(d["seam_names"]))])
        gc = bpy.data.collections.new("%s_%s" % (name, g))
        root.children.link(gc)
        stages = [("0_inicio", d["V"])]
        report = json.load(open(rep)) if os.path.exists(rep) else []
        for r in report:
            p = os.path.join(SAI, "%s_%s_%s.npz" % (name, g, r["etapa"]))
            if os.path.exists(p):
                stages.append((r["etapa"], np.load(p)["V"]))
        for k, (st, V) in enumerate(stages):
            ob = mesh_object("%s_%s_%s" % (name, g, st), V + dx, F, gc, seams)
            ob.data.materials.append(mat)
            per = paint_stretch(ob, V, F, flat)
            ob.hide_set(k != len(stages) - 1)
            ob.hide_render = k != len(stages) - 1
        summary.append("%s %s: %d etapas importadas%s" % (name, g, len(stages) - 1,
                                                          "" if not report or "erro" not in report[-1] else " (parou: %s)" % report[-1]["erro"][:80]))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("RESULT", "; ".join(summary))
