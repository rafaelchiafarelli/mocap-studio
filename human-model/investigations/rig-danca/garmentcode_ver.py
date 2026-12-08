"""GarmentCode's box mesh (pygarment, MIT; no simulation, no Warp) beside its body, for Rafael (2026-11-29).

GarmentCode places each panel flat in 3D from the body's measurements and welds every seam at the midpoint of its two
edges ("box mesh"); the flat pattern's lengths are kept apart (`*_orig_lens.pickle`). Its own simulator (a Warp fork
under NVIDIA's non-commercial license, not used) is what shrinks the welded seams back to the pattern. Here the box
mesh is painted by how much each seam-row edge is stretched against the flat pattern (white 0, red >= 100 %), and the
flat panels are shown hidden beside it.

    BLENDER -b --python human-model/investigations/rig-danca/garmentcode_ver.py -- BODY.obj BOXMESH.obj ORIG_LENS.pickle PANELS_DIR OUT.blend [--png DIR] [--corpo-cm]

Body OBJ in metres (GarmentCode's mean_all) unless --corpo-cm; box mesh and panels in cm (GarmentCode's unit).
"""
import math, os, pickle, sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
BODY, BOX, LENS, PANELS, OUT = argv[:5]
PNG = argv[argv.index("--png") + 1] if "--png" in argv else None
BODY_SCALE = 0.01 if "--corpo-cm" in argv else 1.0


def read_obj(path):
    V, F = [], []
    for line in open(path):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "f":
            F.append([int(x.split("/")[0]) - 1 for x in p[1:]])
    return np.array(V), F


def mesh_object(name, V, F, rgb, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    me.update()
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    o.data.materials.append(m)
    return o


def yup_to_zup(V):
    # GarmentCode is Y up, Z towards the viewer; Blender Z up, -Y towards the viewer
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

bv, bf = read_obj(BODY)
body = mesh_object("corpo_garmentcode", yup_to_zup(bv * BODY_SCALE), bf, (0.75, 0.62, 0.55))

V, F = read_obj(BOX)
V = yup_to_zup(V * 0.01)
lens = pickle.load(open(LENS, "rb"))
strain = np.zeros(len(V))
vals = []
for (a, b), L in lens.items():
    if L <= 0:
        continue
    s = np.linalg.norm(V[a] - V[b]) / (L * 0.01) - 1
    vals.append(s)
    strain[a] = max(strain[a], s)
    strain[b] = max(strain[b], s)
box = mesh_object("boxmesh_costuras_soldadas", V, F, (1, 1, 1))
attr = box.data.color_attributes.new("estiramento", "FLOAT_COLOR", "POINT")
t = np.clip(strain, 0, 1)
for i, c in enumerate(attr.data):
    c.color = (1.0, 1.0 - t[i], 1.0 - t[i], 1.0)
box["estiramento_costura_p50"] = float(np.percentile(vals, 50))
box["estiramento_costura_p95"] = float(np.percentile(vals, 95))

coll = bpy.data.collections.new("paineis_planos")
sc.collection.children.link(coll)
for fn in sorted(os.listdir(PANELS)):
    if fn.endswith(".obj"):
        pv, pf = read_obj(os.path.join(PANELS, fn))
        mesh_object("painel_" + fn[:-4], yup_to_zup(pv * 0.01), pf, (0.4, 0.6, 1.0), coll)
coll.hide_viewport = True
coll.hide_render = True

print("box mesh: %d vertices; seam-row edges stretched p50 %.0f %%, p95 %.0f %%"
      % (len(V), 100 * np.percentile(vals, 50), 100 * np.percentile(vals, 95)))

bpy.ops.wm.save_as_mainfile(filepath=OUT)

if PNG:
    os.makedirs(PNG, exist_ok=True)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "VERTEX"
    sc.display.shading.show_backface_culling = False
    body.data.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    for c in body.data.color_attributes["c"].data:
        c.color = (0.75, 0.62, 0.55, 1.0)
    sc.render.resolution_x, sc.render.resolution_y = 900, 1100
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.1
    for name, d in (("frente", Vector((0, -4, 0))), ("lado", Vector((4, 0, 0))), ("tres_quartos", Vector((3, -3, 0.8)))):
        target = Vector((0, 0, 1.05))
        cam.location = target + d
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PNG, "boxmesh_%s.png" % name)
        bpy.ops.render.render(write_still=True)
