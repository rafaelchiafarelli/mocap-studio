"""The two steps Rafael asked to see (2026-11-29), each a Blender file:

    BLENDER -b --python human-model/investigations/rig-danca/inflar_importar.py -- ENTRADA SAIDA TAG NAME GARMENT OUT_DIR [--png DIR]

1_costura_e_pressao.blend: the garment sewn, then inflated (inflar_zozo_rodar.py), played from point caches (.pc2),
   the lids in their own collection ("tampas", see-through), the body hidden beside it for reference.
2_mover.blend: the inflated garment (last frame) moved as one solid piece onto the body in MPFB's A pose: the
   rotation and translation that best bring its trunk and sleeves back to where the pieces were placed round the
   body (Kabsch), keyed over 48 frames; the hood comes along. Reports the garment points inside the body at the end.
With --png, quick Workbench images (for checking by eye; not a render for the film).
"""
import json, math, os, struct, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
ENT, SAI, TAG, NAME, GARMENT, OUT = argv[:6]
PNG = argv[argv.index("--png") + 1] if "--png" in argv else None
os.makedirs(OUT, exist_ok=True)
g = np.load(os.path.join(ENT, "%s_%s.npz" % (NAME, GARMENT)))
r = np.load(os.path.join(SAI, TAG + ".npz"))
body = np.load(os.path.join(ENT, "%s_corpo_pose_a.npz" % NAME))
frames = r["frames"]
n_lids = len([k for k in r.files if k.startswith("tampa_") and k.endswith("_frames")])


def write_pc2(path, fr):
    fr = np.asarray(fr, dtype=np.float32)
    with open(path, "wb") as f:
        f.write(b"POINTCACHE2\0")
        f.write(struct.pack("<iiffi", 1, fr.shape[1], 1.0, 1.0, fr.shape[0]))
        f.write(fr.tobytes())


def new_scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24
    return sc


def mat(name, rgb, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)
    if alpha < 1:
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def mesh_object(name, V, F, m, coll=None, loose=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V).tolist(), [tuple(map(int, e)) for e in loose] if loose is not None else [], np.asarray(F).tolist())
    me.update()
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    o.data.materials.append(m)
    return o


def cached(o, pc2):
    mc = o.modifiers.new("cache", "MESH_CACHE")
    mc.cache_format = "PC2"
    mc.filepath = pc2
    mc.frame_start = 1.0


def shots(sc, tag, ks, centre_of, views=(("frente", 0.0), ("lado", 90.0))):
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 720, 900
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for k in ks:
        sc.frame_set(k + 1)
        mid = centre_of(k)
        for view, az in views:
            a = math.radians(az)
            cam.location = (mid[0] + 2.6 * math.sin(a), mid[1] - 2.6 * math.cos(a), mid[2] + 0.2)
            cam.rotation_euler = (Vector(mid) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(PNG, "%s_q%03d_%s.png" % (tag, k, view))
            bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- 1: sewn, then inflated
sc = new_scene()
n = len(frames)
sc.frame_start, sc.frame_end = 1, n
write_pc2(os.path.join(OUT, "1_roupa.pc2"), frames)
cloth = mat("roupa", (0.55, 0.35, 0.6))
o = mesh_object("roupa", frames[0], r["F"], cloth, loose=r["seams"])
cached(o, "//1_roupa.pc2")
tc = bpy.data.collections.new("tampas")
sc.collection.children.link(tc)
lm = mat("tampa", (0.3, 0.6, 0.95), 0.35)
for i in range(n_lids):
    write_pc2(os.path.join(OUT, "1_tampa_%d.pc2" % i), r["tampa_%d_frames" % i])
    t = mesh_object("tampa_%d" % i, r["tampa_%d_frames" % i][0], r["tampa_%d_F" % i], lm, tc)
    cached(t, "//1_tampa_%d.pc2" % i)
b = mesh_object("cibele_pose_a", body["V"], body["F"], mat("corpo", (0.85, 0.72, 0.62)))
b.hide_set(True)
b.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "1_costura_e_pressao.blend"), relative_remap=True)
if PNG:
    os.makedirs(PNG, exist_ok=True)
    shots(sc, "1", [0, 12, 24, 48, 60, n - 1], lambda k: (frames[k].min(0) + frames[k].max(0)) / 2)

# ---------------------------------------------------------------- 2: moved onto the body
sc = new_scene()
MOVE = 48
sc.frame_start, sc.frame_end = 1, MOVE + 12
last = frames[-1].astype(np.float64)
keep = ~g["sem_pressao"]
P, Q = last[keep], g["V"][keep]          # from where it ended to where the pieces were placed round the body
pc, qc = P.mean(0), Q.mean(0)
U, S, Wt = np.linalg.svd((P - pc).T @ (Q - qc))
D = np.diag([1, 1, np.sign(np.linalg.det(Wt.T @ U.T))])
R = Wt.T @ D @ U.T
t = qc - R @ pc
moved = last @ R.T + t
cloth = mat("roupa", (0.55, 0.35, 0.6))   # the new scene emptied the file
o = mesh_object("roupa_inflada", last - pc, r["F"], cloth, loose=r["seams"])
o.rotation_mode = "QUATERNION"
o.location = Vector(pc)
o.rotation_quaternion = Quaternion()
o.keyframe_insert("location", frame=1)
o.keyframe_insert("rotation_quaternion", frame=1)
o.location = Vector(R @ pc + t)
o.rotation_quaternion = Matrix(R.tolist()).to_quaternion()
o.keyframe_insert("location", frame=MOVE)
o.keyframe_insert("rotation_quaternion", frame=MOVE)
b = mesh_object("cibele_pose_a", body["V"], body["F"], mat("corpo", (0.85, 0.72, 0.62)))
tree = BVHTree.FromPolygons([tuple(p) for p in body["V"]], [tuple(map(int, f)) for f in body["F"]])
inside, depth, where = 0, 0.0, {}
names = list(g["piece_names"])
for i, p in enumerate(moved):
    loc, nrm, _, d = tree.find_nearest(Vector(p))
    if loc is not None and (Vector(p) - loc).dot(nrm) < 0:
        inside += 1
        depth = max(depth, d)
        pn = str(names[g["piece"][i]])
        where[pn] = where.get(pn, 0) + 1
rep = {"rotacao_graus": round(math.degrees(math.acos(min(1.0, (np.trace(R) - 1) / 2))), 1),
       "deslocamento_cm": round(float(np.linalg.norm(R @ pc + t - pc)) * 100, 1),
       "pontos_da_roupa_dentro_do_corpo": inside, "por_peca": where, "mais_fundo_cm": round(depth * 100, 1),
       "pontos_da_roupa": len(moved)}
json.dump(rep, open(os.path.join(OUT, "2_mover.json"), "w"), indent=1, ensure_ascii=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "2_mover.blend"))
if PNG:
    shots(sc, "2", [0, MOVE - 1], lambda k: (body["V"].min(0) + body["V"].max(0)) / 2 if k else (last.min(0) + last.max(0)) / 2,
          views=(("frente", 0.0), ("lado", 90.0), ("costas", 180.0)))
print("RESULT", json.dumps(rep, ensure_ascii=False))
