"""Tape measurements of an MPFB body at rest, to compare with the ARADEFE patterns' finished sizes (medir_molde.py)
(Rafael 2026-11-29: was size M ever right for the MPFB woman? Measure the current woman and 2nd_test_female).

    BLENDER -b BODY.blend --python human-model/investigations/rig-danca/medir_corpo.py -- OUT.json [OBJECT]

Any Blender (no add-on needed). OBJECT defaults to the mesh with MPFB's "Hide helpers" mask. The body is evaluated
with every armature at its rest pose (MPFB's A pose) and the mask off, so vertex indices are the base mesh's; the skin is
MPFB's "body" group, and the landmarks are the centroids of MPFB's joint-* helper groups (the same on any MPFB body,
rigged or not).

A girth is what a tape gives: the convex hull's perimeter of the skin's cross-section (the tape bridges the hollow
between the breasts). Arms are left out of the torso and legs by nearest skeleton segment (shoulder-elbow-hand vs
neck-spine-pelvis-legs). Measured (cm):
- altura; ombros (between the shoulder joints); braço (shoulder to elbow to wrist joint);
- busto: largest torso girth from 8 to 25 cm below the shoulder joints; cintura: smallest between the bust and 12 cm
  above the crotch; quadril: largest between the crotch and 5 cm below the waist;
- gancho: crotch depth, waist height minus crotch height (the crotch is the lowest skin point on the midline);
- coxa: largest left-thigh girth within 8 cm below the crotch; braço_biceps: upper arm girth across its middle,
  perpendicular to it;
- contorno_abaixo_da_cintura: torso girth every 5 cm below the waist (the shorts' waist sits on the natural waist in
  opensew_ard.py), for medir_molde.py's girth(d);
- contorno_na_barra_do_casaco: torso girth where a hem hangs N cm below the high shoulder point, N per size.
"""
import json, math, sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
JACKET_LENGTHS = {"P": 45.6, "M": 47.6, "G": 49.6, "GG": 51.6}   # medir_molde.py, front HPS to hem

if len(argv) > 1:
    body = bpy.data.objects[argv[1]]
else:
    body = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "MASK" and m.name == "Hide helpers"
                                                                   for m in o.modifiers)][0]
for o in bpy.data.objects:
    if o.type == "ARMATURE":
        o.data.pose_position = "REST"
for m in body.modifiers:
    if m.type == "MASK":
        m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me = ev.to_mesh()
if len(me.vertices) != len(body.data.vertices):
    raise RuntimeError("evaluated vertex count differs from the base mesh")
W = np.array(body.matrix_world)
co = np.array([v.co for v in me.vertices])
co = co @ W[:3, :3].T + W[:3, 3]
tris = np.array([t.vertices[:] for t in me.loop_triangles])
ev.to_mesh_clear()


def group(name):
    gi = body.vertex_groups[name].index
    return np.array([v.index for v in body.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)])


def joint(name):
    return co[group("joint-" + name)].mean(axis=0)


skin = np.zeros(len(co), bool)
skin[group("body")] = True
J = {n: joint(n) for n in ("neck", "spine-1", "spine-2", "spine-3", "spine-4", "pelvis", "l-clavicle", "r-clavicle",
                           "l-shoulder", "r-shoulder", "l-elbow", "r-elbow", "l-hand", "r-hand", "l-upper-leg",
                           "r-upper-leg", "l-knee", "r-knee", "l-ankle", "r-ankle", "head")}
ARM = [("l-shoulder", "l-elbow"), ("l-elbow", "l-hand"), ("r-shoulder", "r-elbow"), ("r-elbow", "r-hand")]
TRUNK = [("head", "neck"), ("neck", "spine-1"), ("spine-1", "spine-2"), ("spine-2", "spine-3"), ("spine-3", "spine-4"),
         ("spine-4", "pelvis"), ("neck", "l-clavicle"), ("neck", "r-clavicle"), ("l-clavicle", "l-shoulder"),
         ("r-clavicle", "r-shoulder"), ("pelvis", "l-upper-leg"), ("pelvis", "r-upper-leg"), ("l-upper-leg", "l-knee"),
         ("r-upper-leg", "r-knee"), ("l-knee", "l-ankle"), ("r-knee", "r-ankle")]


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


d_arm = np.min([seg_dist(co, J[a], J[b]) for a, b in ARM], axis=0)
d_trunk = np.min([seg_dist(co, J[a], J[b]) for a, b in TRUNK], axis=0)
is_arm = d_arm < d_trunk
trunk_tris = tris[np.all(skin[tris] & ~is_arm[tris], axis=1)]
arm_tris = tris[np.all(skin[tris] & is_arm[tris], axis=1)]


def section(tri_set, origin, normal):
    """Points where the triangles cross the plane (origin, normal)."""
    s = (co - origin) @ normal
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        ia, ib = tri_set[:, a], tri_set[:, b]
        sa, sb = s[ia], s[ib]
        m = (sa * sb) < 0
        t = sa[m] / (sa[m] - sb[m])
        pts.append(co[ia[m]] + t[:, None] * (co[ib[m]] - co[ia[m]]))
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def hull_perimeter(p2):
    p = sorted(set(map(tuple, np.round(p2, 6))))
    if len(p) < 3:
        return 0.0

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    h = lo[:-1] + hi[:-1]
    return sum(math.dist(h[i], h[(i + 1) % len(h)]) for i in range(len(h)))


UP = np.array([0.0, 0.0, 1.0])


def girth(z, side=None):
    pts = section(trunk_tris, np.array([0, 0, z]), UP)
    if side == "L":
        pts = pts[pts[:, 0] > 0]
    return hull_perimeter(pts[:, :2]) * 100


def scan(z0, z1, f, step=0.005):
    zs = np.arange(min(z0, z1), max(z0, z1), step)
    vals = [f(z) for z in zs]
    return zs, np.array(vals)


zs_skin = co[skin, 2]
height = zs_skin.max() - zs_skin.min()
floor = zs_skin.min()
mid = skin & (np.abs(co[:, 0]) < 0.01) & (co[:, 2] > J["l-knee"][2]) & (co[:, 2] < J["spine-3"][2])
crotch_z = co[mid, 2].min()
sh_z = (J["l-shoulder"][2] + J["r-shoulder"][2]) / 2
zs, g = scan(sh_z - 0.25, sh_z - 0.08, girth)
bust_z, bust = zs[g.argmax()], g.max()
zs, g = scan(crotch_z + 0.12, bust_z - 0.05, girth)
waist_z, waist = zs[g.argmin()], g.min()
zs, g = scan(crotch_z + 0.01, waist_z - 0.05, girth)
hip_z, hip = zs[g.argmax()], g.max()
zs, g = scan(crotch_z - 0.08, crotch_z - 0.01, lambda z: girth(z, "L"))
thigh = g.max()
a, b = J["l-shoulder"], J["l-elbow"]
n = (b - a) / np.linalg.norm(b - a)
mp = (a + b) / 2
pts = section(arm_tris, mp, n)
pts = pts[np.linalg.norm(pts - mp, axis=1) < 0.08]
u = np.cross(n, UP); u /= np.linalg.norm(u)
v = np.cross(n, u)
biceps = hull_perimeter(np.stack([(pts - mp) @ u, (pts - mp) @ v], axis=1)) * 100
# high shoulder point: the highest trunk skin between 5.5 and 8 cm from the midline, below the head joint
hps_m = skin & ~is_arm & (np.abs(co[:, 0]) > 0.055) & (np.abs(co[:, 0]) < 0.08) & (co[:, 2] < J["neck"][2] + 0.02)
hps_z = co[hps_m, 2].max()

r = lambda x: round(float(x), 1)
out = {
    "corpo": body.name, "arquivo": bpy.data.filepath,
    "altura": r(height * 100),
    "ombros_entre_articulacoes": r(np.linalg.norm(J["l-shoulder"] - J["r-shoulder"]) * 100),
    "braco_ombro_punho": r((np.linalg.norm(J["l-shoulder"] - J["l-elbow"]) + np.linalg.norm(J["l-elbow"] - J["l-hand"])) * 100),
    "busto": r(bust), "cintura": r(waist), "quadril": r(hip),
    "gancho_cintura_ao_gancho": r((waist_z - crotch_z) * 100),
    "quadril_cm_abaixo_da_cintura": r((waist_z - hip_z) * 100),
    "coxa": r(thigh), "braco_biceps": r(biceps),
    "alturas_do_chao": {"ombro": r((sh_z - floor) * 100), "busto": r((bust_z - floor) * 100),
                        "cintura": r((waist_z - floor) * 100), "quadril": r((hip_z - floor) * 100),
                        "gancho": r((crotch_z - floor) * 100), "ponto_alto_do_ombro": r((hps_z - floor) * 100)},
    "contorno_abaixo_da_cintura": {str(d): r(girth(waist_z - d / 100)) for d in (5, 10, 15, 20, 25)
                                   if waist_z - d / 100 > crotch_z},
    "contorno_na_barra_do_casaco": {s: r(girth(hps_z - L / 100)) for s, L in JACKET_LENGTHS.items()},
}
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps(out, ensure_ascii=False))
