"""vestir_zozo_rodar.py's result in a Blender file for Rafael (2026-11-29): the body (the collider as the solver saw it:
thin in T, growing, T to A, the walk) and the garment, each played from a point cache (.pc2 next to the .blend,
Mesh Cache modifier), the timeline 1..N at 24 fps; the start of the garment (rolled pieces) hidden beside them.
With --png DIR also quick Workbench images at each phase's end (for checking by eye; not a render for the film).

    BLENDER -b --python human-model/investigations/rig-danca/vestir_importar.py -- ENTRADA_DIR SAIDA_DIR TAG NAME GARMENT OUT.blend [--png DIR]
"""
import json, math, os, struct, sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ENT, SAI, TAG, NAME, GARMENT, OUT = argv[:6]
PNG = argv[argv.index("--png") + 1] if "--png" in argv else None


def write_pc2(path, frames):
    frames = np.asarray(frames, dtype=np.float32)
    with open(path, "wb") as f:
        f.write(b"POINTCACHE2\0")
        f.write(struct.pack("<iiffi", 1, frames.shape[1], 1.0, 1.0, frames.shape[0]))
        f.write(frames.tobytes())


def mesh_object(name, V, F, rgb, loose=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V).tolist(), [tuple(map(int, e)) for e in loose] if loose is not None else [], np.asarray(F).tolist())
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    o.data.materials.append(m)
    return o


def cached(o, pc2):
    mc = o.modifiers.new("cache", "MESH_CACHE")
    mc.cache_format = "PC2"
    mc.filepath = pc2
    mc.frame_start = 1.0
    return mc


bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
plan = json.load(open(os.path.join(ENT, "%s_%s_plano.json" % (NAME, GARMENT))))
sc.render.fps = plan["fps"]
body = np.load(os.path.join(ENT, "%s_corpo.npz" % NAME))
res = np.load(os.path.join(SAI, TAG + ".npz"))
n = len(res["frames"])
sc.frame_start, sc.frame_end = 1, n
out_dir = os.path.dirname(os.path.abspath(OUT))
base = os.path.splitext(os.path.basename(OUT))[0]
write_pc2(os.path.join(out_dir, base + "_corpo.pc2"), body["frames"][:n])
write_pc2(os.path.join(out_dir, base + "_roupa.pc2"), res["frames"])
b = mesh_object("corpo", body["frames"][0], body["F"], (0.85, 0.72, 0.62))
cached(b, "//" + base + "_corpo.pc2")
r = mesh_object("roupa", res["frames"][0], res["F"], (0.55, 0.35, 0.6), res["seams"])
cached(r, "//" + base + "_roupa.pc2")
# smooth look (Rafael 2026-11-30, "how do I smooth it?"): Shade Smooth on body and cloth, and a Subdivision Surface
# after the Mesh Cache (the cache must stay first) and before the thickness
for ob_ in (b, r):
    for poly in ob_.data.polygons:
        poly.use_smooth = True
sub = r.modifiers.new("suavizar", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
for mo in (r.modifiers.new("espessura", "SOLIDIFY"),):
    mo.thickness = 0.002
# the PUNHO cuffs and the fences, when the run had them (vestir_punho.py / vestir_cercas.py, 2026-11-30)
for kind, npz_name, npy_name, color in (("punho", "%s_%s_punhos.npz", "_punhos.npy", (0.85, 0.2, 0.2)),
                                        ("cerca", "%s_%s_cercas.npz", "_cercas.npy", (0.1, 0.75, 0.1))):
    src, kept_ = os.path.join(ENT, npz_name % (NAME, GARMENT)), os.path.join(SAI, TAG + npy_name)
    if not (os.path.exists(src) and os.path.exists(kept_)):
        continue
    z, K = np.load(src), np.load(kept_)
    if kind == "punho":
        parts = [("punho_" + s_, z["punho_%s_F" % s_], len(z["punho_%s_V" % s_])) for s_ in ("L", "R") if "punho_%s_V" % s_ in z.files]
    else:
        parts = [("cerca_" + str(nm), z["cerca_%d_F" % i], len(z["cerca_%d_V" % i])) for i, nm in enumerate(z["names"])]
    a0 = 0
    for pname, pF, pn in parts:
        write_pc2(os.path.join(out_dir, "%s_%s.pc2" % (base, pname)), K[:n, a0:a0 + pn])
        po = mesh_object(pname, K[0, a0:a0 + pn], pF, color)
        cached(po, "//%s_%s.pc2" % (base, pname))
        a0 += pn
s = mesh_object("roupa_inicio_enrolada", res["V0"], res["F"], (0.55, 0.35, 0.6))
s.location.x = 1.5
s.hide_set(True)
s.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)

if PNG:
    os.makedirs(PNG, exist_ok=True)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 720, 900
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    ends = {}
    for k, ph in enumerate(plan["fase_por_quadro"][:n]):
        ends[ph] = k
    shots = sorted(set(list(ends.values()) + [0, 12]))
    for k in shots:
        sc.frame_set(k + 1)
        bpy.context.view_layer.update()
        P = np.array(res["frames"][k])
        mid = (P.min(0) + P.max(0)) / 2
        for view, az in (("frente", 0.0), ("lado", 90.0), ("costas", 180.0)):
            a = math.radians(az)
            d = 2.6
            cam.location = (mid[0] + d * math.sin(a), mid[1] - d * math.cos(a), mid[2] + 0.2)
            cam.rotation_euler = (Vector(mid) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
            ph = plan["fase_por_quadro"][k]
            sc.render.filepath = os.path.join(PNG, "%s_q%03d_%s_%s.png" % (TAG, k, ph, view))
            bpy.ops.render.render(write_still=True)
print("RESULT", OUT, n, "quadros")
