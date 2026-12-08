"""teste_zozo_pequeno.py's results in one Blender file for Rafael (2026-11-29), each test its own collection side by
side: the start hidden, the result shown, the collider in green. With --png DIR also a quick Workbench image per test
(for checking by eye before reporting; not a render for the film).

    BLENDER -b --python human-model/investigations/rig-danca/teste_zozo_importar.py -- SAIDA_DIR OUT.blend [--png DIR]

The tests are in the solver's Y-up coordinates; they are turned to Blender's Z up here.
"""
import glob, math, os, sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SAI, OUT = argv[:2]
PNG = argv[argv.index("--png") + 1] if "--png" in argv else None
to_z = lambda V: np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


M = {"pano": mat("pano", (0.85, 0.55, 0.6)), "cos": mat("cos", (0.3, 0.4, 0.85)), "corpo": mat("corpo", (0.35, 0.8, 0.45))}


def obj(name, V, F, coll, m, hide=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(to_z(V).tolist(), [], F.tolist())
    me.update()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.data.materials.append(m)
    o.hide_set(hide)
    o.hide_render = hide
    return o


tests = sorted(glob.glob(os.path.join(SAI, "*.npz")))
for k, p in enumerate(tests):
    tag = os.path.basename(p)[:-4]
    d = np.load(p)
    c = bpy.data.collections.new(tag)
    sc.collection.children.link(c)
    off = np.array((0.0, 0.0, 0.0))
    made = []
    if "V0" in d:
        made += [obj(tag + "_inicio", d["V0"], d["F"], c, M["pano"], True), obj(tag, d["V"], d["F"], c, M["pano"])]
    else:
        made += [obj(tag + "_shorts_inicio", d["Vt0"], d["Ft"], c, M["pano"], True), obj(tag + "_shorts", d["Vt"], d["Ft"], c, M["pano"]),
                 obj(tag + "_cos_inicio", d["Vb0"], d["Fb"], c, M["cos"], True), obj(tag + "_cos", d["Vb"], d["Fb"], c, M["cos"]),
                 obj(tag + "_cintura", d["Vw"], d["Fw"], c, M["corpo"])]
    # side by side, 0.6 m apart; a test that flew away stays where it went (its distance is in its .json)
    for o in made:
        o.location.x += 0.6 * k
bpy.ops.wm.save_as_mainfile(filepath=OUT)

if PNG:
    os.makedirs(PNG, exist_ok=True)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 640, 640
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for k, p in enumerate(tests):
        tag = os.path.basename(p)[:-4]
        shown = [o for o in bpy.data.collections[tag].objects if not o.hide_render]
        for c in bpy.data.collections:
            c.hide_render = c.name != tag
        pts = np.array([o.matrix_world @ v.co for o in shown for v in o.data.vertices])
        lo, hi = np.percentile(pts, 2, axis=0), np.percentile(pts, 98, axis=0)
        mid, size = (lo + hi) / 2, float(np.max(hi - lo))
        for view, (az, el) in (("frente", (0.0, 15.0)), ("cima", (0.0, 70.0))):
            a, e = math.radians(az), math.radians(el)
            d = size * 2.2 + 0.3
            cam.location = (mid[0] + d * math.sin(a) * math.cos(e), mid[1] - d * math.cos(a) * math.cos(e), mid[2] + d * math.sin(e))
            direction = mid - np.array(cam.location)
            from mathutils import Vector
            cam.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(PNG, "%s_%s.png" % (tag, view))
            bpy.ops.render.render(write_still=True)
print("RESULT", len(tests), "testes", OUT)
