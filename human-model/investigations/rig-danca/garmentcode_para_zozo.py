"""A GarmentCode pattern as vestir_zozo_rodar.py's input (Rafael 2026-11-29: test GarmentCode's placement with ZOZO
sewing, not GarmentCode's non-commercial Warp fork).

Runs in a Python with pygarment's dependencies (no Warp). pygarment's BoxMesh triangulates each panel and places it
flat in 3D from the body's measurements; here every panel is kept apart (no weld), so the rest shape is the flat
pattern, and every pair of points BoxMesh would have welded becomes one ZOZO stitch. The body is a static OBJ held
for the whole timeline: phase "costura" (sewing, no gravity), then "assentar" (gravity on).

    python garmentcode_para_zozo.py GARMENTCODE_DIR SPEC.json BODY.obj ENTRADA_DIR NAME GARMENT [--res 1.0]
        [--costura 2] [--assentar 1] [--fps 24] [--corpo-cm]

Writes ENTRADA_DIR/NAME_GARMENT.npz, NAME_corpo.npz, NAME_GARMENT_plano.json, NAME_GARMENT_inicio.json (start
checks: seam gaps, points inside the body).
"""
import json, os, sys
import numpy as np

argv = sys.argv[1:]
GC, SPEC, BODY, ENT, NAME, GARMENT = argv[:6]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
RES, SEW_S, SETTLE_S, FPS = opt("--res", 1.0, float), opt("--costura", 2.0, float), opt("--assentar", 1.0, float), opt("--fps", 24, int)
BODY_SCALE = 0.01 if "--corpo-cm" in argv else 1.0
SPEC, BODY, ENT = (os.path.abspath(p) for p in (SPEC, BODY, ENT))
sys.path.insert(0, os.path.abspath(GC))
os.chdir(GC)
from pygarment.meshgen.boxmeshgen import BoxMesh

to_z = lambda V: np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])   # GarmentCode Y up (cm) -> Blender Z up


def read_obj(path):
    V, F = [], []
    for line in open(path):
        p = line.split()
        if p and p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p and p[0] == "f":
            F.append([int(x.split("/")[0]) - 1 for x in p[1:4]])
    return np.array(V), np.array(F, dtype=np.int64)


bm = BoxMesh(SPEC, RES)
bm.load()

# every panel apart: its own vertices (placed, cm) and faces
offset, Vs, Fs, flat, panel_of = {}, [], [], [], []
n = 0
for name in bm.panelNames:
    p = bm.panels[name]
    pv = np.asarray(p.panel_vertices, dtype=float)
    offset[name] = n
    Vs.append(np.asarray(p.rot_trans_panel(pv), dtype=float))
    Fs.append(np.asarray(p.panel_faces, dtype=np.int64) + n)
    flat.append(np.column_stack([pv, np.zeros(len(pv))]))
    panel_of += [name] * len(pv)
    n += len(pv)
V = to_z(np.concatenate(Vs) / 100.0)
F = np.concatenate(Fs)
flat_cm = np.concatenate(flat)

# the stitches: each welded point's (panel, local) members, paired with the first
pairs = []
for members in bm.verts_glob_loc:
    if len(members) < 2:
        continue
    a = offset[members[0][0]] + members[0][1]
    for pn, li in members[1:]:
        pairs.append((a, offset[pn] + li))
pairs = np.array(sorted(set(pairs)), dtype=np.int64)

# points of different panels GarmentCode already placed together (seam corners): ZOZO refuses touching triangles as
# crossings (2026-11-29: 75 pairs, "633 self-intersections"), so weld them; they are stitched anyway, at no stretch
from scipy.spatial import cKDTree
keep = np.arange(len(V))
for a, b in sorted(cKDTree(V).query_pairs(1e-4)):
    ra, rb = keep[a], keep[b]
    while keep[ra] != ra:
        ra = keep[ra]
    while keep[rb] != rb:
        rb = keep[rb]
    if ra != rb:
        keep[max(ra, rb)] = min(ra, rb)
for i in range(len(keep)):
    while keep[keep[i]] != keep[i]:
        keep[i] = keep[keep[i]]
used = np.unique(keep)
new = np.full(len(V), -1)
new[used] = np.arange(len(used))
remap = new[keep]
n_welded = len(V) - len(used)
V, flat_cm = V[used], flat_cm[used]
panel_of = [panel_of[i] for i in used]
F = remap[F]
pairs = remap[pairs]
pairs = np.array(sorted(set(map(tuple, pairs[pairs[:, 0] != pairs[:, 1]].tolist()))), dtype=np.int64)

by_seam = {}
for a, b in pairs:
    by_seam.setdefault("%s-%s" % tuple(sorted((panel_of[a], panel_of[b]))), []).append((a, b))
seam_names = sorted(by_seam)

# faces turned away from the body (rough: away from the body's vertical axis)
bv, bf = read_obj(BODY)
B = to_z(bv * BODY_SCALE)
axis = B.mean(0)
c = V[F].mean(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
out = c - axis
out[:, 2] = 0
flip = (nrm * out).sum(1) < 0
F[flip] = F[flip][:, ::-1]

n_sew, n_settle = int(round(SEW_S * FPS)), int(round(SETTLE_S * FPS))
phases = ["costura"] * n_sew + ["assentar"] * n_settle
os.makedirs(ENT, exist_ok=True)
np.savez(os.path.join(ENT, "%s_%s.npz" % (NAME, GARMENT)), V=V, F=F, flat_cm=flat_cm, seam_names=np.array(seam_names),
         sem_pressao=np.zeros(len(V), dtype=bool), **{"seam_%d" % i: np.array(by_seam[s]) for i, s in enumerate(seam_names)})
np.savez(os.path.join(ENT, "%s_corpo.npz" % NAME), F=bf, frames=np.repeat(B[None].astype(np.float32), len(phases), 0))
json.dump({"fps": FPS, "fase_por_quadro": phases, "origem": "garmentcode_para_zozo.py", "spec": SPEC, "res_cm": RES},
          open(os.path.join(ENT, "%s_%s_plano.json" % (NAME, GARMENT)), "w"), indent=1)

# start checks
gaps = np.linalg.norm(V[pairs[:, 0]] - V[pairs[:, 1]], axis=1) * 100
try:
    import igl
    wn = getattr(igl, "fast_winding_number_for_meshes", None) or igl.winding_number
    w = wn(B.astype(float), bf, V.astype(float))
    inside = int((w > 0.5).sum())
except Exception as e:
    inside = "sem igl: %s" % e
rec = {"vertices": len(V), "faces": len(F), "pontos_soldados_no_inicio": n_welded, "paineis": list(bm.panelNames), "pontos_costurados": len(pairs),
       "costuras": {s: {"pares": len(by_seam[s]),
                        "distancia_inicial_cm": [round(float(np.linalg.norm(V[a] - V[b]) * 100), 1) for a, b in (by_seam[s][0], by_seam[s][-1])]}
                    for s in seam_names},
       "distancia_inicial_cm": {"mediana": round(float(np.median(gaps)), 1), "p95": round(float(np.percentile(gaps, 95)), 1), "max": round(float(gaps.max()), 1)},
       "pontos_dentro_do_corpo": inside, "quadros": len(phases)}
json.dump(rec, open(os.path.join(ENT, "%s_%s_inicio.json" % (NAME, GARMENT)), "w"), indent=1, ensure_ascii=False)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2500])
