"""Two garments' starts joined into one input for vestir_zozo_rodar.py (Rafael 2026-11-30: "generate with Cibele as
well, blouse and shorts"). Each comes from its own vestir_t_exportar.py run with the same body motion (the same
--polegar-dentro and --pernas-abertas) and its own start corrections; the shorts' body is kept (its collider is cut
lower, 0.30 m). The garments become one solver object of separate pieces: vertices, faces, flat coordinates, pieces,
seams and the first garment's pins (vestir_boca_planejar.py) concatenated, the second's indices offset.

Before writing, checks the join: points of either garment inside the body, and the two garments crossing each
other (cloth over cloth: the shorts' waist sits under the jacket's hem). With --afasta CM the first garment's points
closer than CM to the second are pushed outwards (away from the body's vertical axis) until they clear it.

    python vestir_juntar.py NAME DIR_A GARMENT_A DIR_B GARMENT_B OUT_DIR [--nome-saida conjunto] [--afasta 1.0]
"""
import json, os, shutil, sys
import igl
import numpy as np
import trimesh
from scipy.spatial import cKDTree

argv = sys.argv[1:]
NAME, DA, GA, DB, GB, OUT = argv[:6]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
GOUT = opt("--nome-saida", "conjunto")
CLEAR = opt("--afasta", 0.0, float) / 100

a = np.load(os.path.join(DA, "%s_%s.npz" % (NAME, GA)))
b = np.load(os.path.join(DB, "%s_%s.npz" % (NAME, GB)))
bd = np.load(os.path.join(DB, "%s_corpo.npz" % NAME))
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
nA = len(a["V"])
Va, Vb = a["V"].copy(), b["V"].copy()
rec = {}


def edges_of(F_):
    return np.unique(np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1), axis=0)


def crossings(V1, F1, V2, F2):
    n = 0
    for (X1, G1), (X2, G2) in (((V1, F1), (V2, F2)), ((V2, F2), (V1, F1))):
        m = trimesh.Trimesh(X2, G2, process=False)
        E = edges_of(G1)
        o = X1[E[:, 0]]
        d = X1[E[:, 1]] - o
        L = np.linalg.norm(d, axis=1)
        ti, ri, loc = m.ray.intersects_id(o, d / L[:, None], multiple_hits=True, return_locations=True)
        if len(ri):
            n += int((np.linalg.norm(loc - o[ri], axis=1) <= L[ri]).sum())
    return n


Fa, Fb = a["F"].astype(np.int64), b["F"].astype(np.int64)
rec["cruzamentos_antes"] = crossings(Va, Fa, Vb, Fb)
if CLEAR > 0:
    # the first garment's points near the second pushed out from the vertical axis through the body's middle
    axis_xy = np.array([0.0, float(np.median(B[:, 1]))])
    pushed = set()
    for _ in range(30):
        d, _i = cKDTree(Vb).query(Va)
        near = np.where(d < CLEAR)[0]
        if not len(near) and crossings(Va, Fa, Vb, Fb) == 0:
            break
        r = Va[near, :2] - axis_xy
        r /= np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9)
        Va[near, :2] += r * 0.003
        pushed.update(near.tolist())
    rec["pontos_afastados"] = len(pushed)
if "--por-fora" in argv:
    # the first garment outside the second, direction by direction (2026-11-30: pushing near points carried the jacket
    # through the shorts, which are wider than the jacket's hem at the hip): each first-garment point at the second's
    # heights moved out along its direction from the body's axis to at least GAP past the second's outermost point in
    # that direction (+-ANG_W) and height (+-Z_W)
    GAP, ANG_W, Z_W = opt("--por-fora", 1.0, float) / 100, np.radians(8.0), 0.02
    axis_xy = np.array([0.0, float(np.median(B[:, 1]))])
    rb = Vb[:, :2] - axis_xy
    rad_b, ang_b = np.linalg.norm(rb, axis=1), np.arctan2(rb[:, 1], rb[:, 0])
    zb_lo, zb_hi = Vb[:, 2].min() - Z_W, Vb[:, 2].max() + Z_W
    moved = 0
    for i in np.where((Va[:, 2] > zb_lo) & (Va[:, 2] < zb_hi))[0]:
        ra = Va[i, :2] - axis_xy
        r, th = np.linalg.norm(ra), np.arctan2(ra[1], ra[0])
        sel = (np.abs(Vb[:, 2] - Va[i, 2]) < Z_W) & (np.abs(np.angle(np.exp(1j * (ang_b - th)))) < ANG_W)
        if not sel.any():
            continue
        need = rad_b[sel].max() + GAP
        if r < need:
            Va[i, :2] = axis_xy + ra / max(r, 1e-9) * need
            moved += 1
    rec["pontos_por_fora"] = moved
rec["cruzamentos_depois"] = crossings(Va, Fa, Vb, Fb)
V = np.vstack([Va, Vb])
F = np.vstack([Fa, Fb + nA])
sd = igl.signed_distance(np.ascontiguousarray(V), B, BF)[0]
rec["pele"] = {"pontos_dentro": int((sd < 0).sum()), "min_cm": round(float(sd.min() * 100), 2)}
names = list(a["piece_names"]) + list(b["piece_names"])
piece = np.concatenate([a["piece"], b["piece"] + len(a["piece_names"])])
seam_names = list(a["seam_names"]) + list(b["seam_names"])
seams = {"seam_%d" % i: a["seam_%d" % i] for i in range(len(a["seam_names"]))}
seams.update({"seam_%d" % (i + len(a["seam_names"])): b["seam_%d" % i] + nA for i in range(len(b["seam_names"]))})
data = {"V": V, "F": F.astype(np.int32), "flat_cm": np.vstack([a["flat_cm"], b["flat_cm"]]), "piece": piece,
        "piece_names": np.array(names), "seam_names": np.array(seam_names), "sem_pressao": np.zeros(len(V), bool), **seams}
if "V_antes_ajuste" in a.files or "V_antes_ajuste" in b.files:
    data["V_antes_ajuste"] = np.vstack([a["V_antes_ajuste"] if "V_antes_ajuste" in a.files else a["V"],
                                        b["V_antes_ajuste"] if "V_antes_ajuste" in b.files else b["V"]])
os.makedirs(OUT, exist_ok=True)
np.savez(os.path.join(OUT, "%s_%s.npz" % (NAME, GOUT)), **data)
shutil.copy(os.path.join(DB, "%s_corpo.npz" % NAME), os.path.join(OUT, "%s_corpo.npz" % NAME))
plan = json.load(open(os.path.join(DB, "%s_%s_plano.json" % (NAME, GB))))
json.dump(plan, open(os.path.join(OUT, "%s_%s_plano.json" % (NAME, GOUT)), "w"), indent=1, ensure_ascii=False)
for src, off in ((DA, 0), (DB, nA)):
    pf = os.path.join(src, "%s_%s_alfinetes.json" % (NAME, GA if src == DA else GB))
    if os.path.exists(pf):
        pj = json.load(open(pf))
        out_p = os.path.join(OUT, "%s_%s_alfinetes.json" % (NAME, GOUT))
        if os.path.exists(out_p) and off:
            prev = json.load(open(out_p))
            for pn in pj["alfinetes"]:
                pn["indices"] = [i + off for i in pn["indices"]]
            prev["alfinetes"] += pj["alfinetes"]
            pj = prev
        json.dump(pj, open(out_p, "w"), indent=1)
json.dump(rec, open(os.path.join(OUT, "juntar.json"), "w"), indent=1)
print(json.dumps(rec, indent=1))
