"""The hood put back on the jacket's start (Rafael 2026-11-30: "um teste rápido tentando associar de volta o capuz
nessa blusa"; the crossover kept as in the ARADEFE pattern: "transpasse como no molde").

The pattern's hood is a crossover: each half's neck edge runs from the centre back past the centre front by its
`neck_over` flap (12.1 cm), sewn onto the OTHER side's front neckline. So the front neckline carries two layers.
Here Capuz_L is the outer layer all across the front (its flap over Capuz_R's front on the right, and Capuz_R's flap
under Capuz_L's front on the left).

vestir_t_exportar.py placed the halves flat at the sides of the head and lifted them (2026-11-29: "o pescoço está
completamente errado"). Here, on the output of vestir_ajuste_inicio.py (the jacket's other pieces untouched):
  1. each half is rolled, without stretch, on an elliptic cylinder round the head (vertical axis), from the centre
     back round its own side to the front, its neck edge just above the jacket's neckline; the over flaps run past the
     centre front, Capuz_L's further out by LAYER;
  2. a basting of the hood alone (position based, the jacket held): every hood edge back to its flat length, the crown
     seam pulled together over the head (to SEAM_TARGET), each neck point pulled to its jacket partner (+ LAYER out for
     Capuz_L in front), points kept CLEAR outside the skin, and in front Capuz_L kept LAYER outside Capuz_R;
  3. the start checked as vestir_ajuste_inicio.py does (points inside, cloth-body and piece-piece crossings) and the
     hood's stretch against the flat pattern reported.

    python vestir_capuz_inicio.py ENTRADA_DIR SAIDA_DIR [--iter 3000] [--camada 1.0] [--folga 1.5] [--sem-pescoco] [--peso-topo 1]

Copies the body, plan and other files; writes the moved garment and capuz_inicio.json.
"""
import json, math, os, shutil, sys
import igl
import numpy as np
import trimesh

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
NAME = opt("--nome", "cibele", str)   # the character (file prefix); 2026-11-30: was fixed to cibele
ITERS = opt("--iter", 3000, int)
LAYER = opt("--camada", 1.0, float) / 100          # Capuz_L outside Capuz_R in front
CLEAR = opt("--folga", 1.5, float) / 100           # off the skin
SEAM_TARGET = 0.008                                 # the two sides of a seam after basting (the solver sews the rest)
NECK_UP = 0.008                                     # the hood's neck edge this far above the jacket's neckline
EDGE_PASSES = 10
CROWN_W = opt("--peso-topo", 1.0, float)        # the crown pull, times the ramp

g = np.load(os.path.join(ENT, NAME + "_casaco.npz"))
bd = np.load(os.path.join(ENT, NAME + "_corpo.npz"))
V, F, P = g["V"].copy(), g["F"].astype(np.int64), g["piece"]
FL = g["flat_cm"] / 100
names = list(g["piece_names"])
sn = [str(s) for s in g["seam_names"]]
seam = lambda n: g["seam_%d" % sn.index(n)]
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
rec = {}

hood = {s: np.where(P == names.index("Capuz_" + s))[0] for s in ("L", "R")}
H = np.concatenate([hood["L"], hood["R"]])
is_L = np.zeros(len(V), bool)
is_L[hood["L"]] = True

# ---- 1. rolled on an elliptic cylinder round the head ----
head = B[(B[:, 2] > 1.45)]
cx, cy = 0.0, float((head[:, 1].min() + head[:, 1].max()) / 2)
ax_, by_ = float(np.abs(head[:, 0]).max()) + CLEAR, float((head[:, 1].max() - head[:, 1].min()) / 2) + CLEAR
neck_pts = np.concatenate([V[seam(n)[:, 1]] for n in sn if n.startswith("Capuz") and ".neck_" in n])
z0 = float(np.median(neck_pts[:, 2])) + NECK_UP
th = np.linspace(0, math.pi * 2, 4001)
ell = np.stack([cx + ax_ * np.sin(th), cy + by_ * np.cos(th)], 1)          # th 0 = centre back (+y), pi/2 = +x
cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ell, axis=0), axis=1))])
rec["cilindro"] = {"semi_eixos_cm": [round(ax_ * 100, 1), round(by_ * 100, 1)], "volta_cm": round(cum[-1] * 100, 1),
                   "z_borda_m": round(z0, 3)}
neck_y = {}
for s, sx in (("L", 1.0), ("R", -1.0)):
    idx = hood[s]
    # centre-back corner = the crown's lowest point; the face is towards decreasing / increasing flat x
    crown_rows = seam("Capuz_L.crown + Capuz_R.crown")[:, 0 if s == "L" else 1]
    cb = crown_rows[np.argmin(FL[crown_rows, 1])]
    fx, fy = FL[cb]
    face_dir = -1.0 if FL[idx, 0].mean() < fx else 1.0
    arc = (FL[idx, 0] - fx) * face_dir                    # metres from the centre back along the neck
    r_out = LAYER if s == "L" else 0.0
    t = np.interp(arc, cum, th)
    V[idx, 0] = cx + sx * (ax_ + r_out) * np.sin(t)
    V[idx, 1] = cy + (by_ + r_out) * np.cos(t)
    V[idx, 2] = z0 + (FL[idx, 1] - fy)
    neck_y[s] = fy

# ---- 2. basting of the hood alone ----
Fh = F[np.all(np.isin(F, H), axis=1)]
E = np.unique(np.sort(np.concatenate([Fh[:, [0, 1]], Fh[:, [1, 2]], Fh[:, [2, 0]]]), 1), axis=0)
L0 = np.linalg.norm(FL[E[:, 0]] - FL[E[:, 1]], axis=1)
crown = seam("Capuz_L.crown + Capuz_R.crown")
neck = [(n, seam(n)) for n in sn if n.startswith("Capuz") and ".neck_" in n]
# the front: the neck seams sewn onto Frente; L's points there (and above them, the flap) go out by LAYER
front_L = np.zeros(len(V), bool)
for n, r in neck:
    if n.startswith("Capuz_L") and "Frente" in n:
        front_L[r[:, 0]] = True


def radial(p):
    d = p[:, :2] - np.array([cx, cy])
    return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)


cnt = np.bincount(np.concatenate([E[:, 0], E[:, 1]]), minlength=len(V)).astype(float)[:, None]
Rv = np.where(~is_L[hood["R"]])[0]
from scipy.spatial import cKDTree
for it in range(ITERS):
    w = min(1.0, 2.0 * it / ITERS) * 0.25 if it < ITERS * 0.85 else 0.0     # the last 15 % edges and skin only
    if w:
        # crown: both sides to their meeting point, SEAM_TARGET apart
        a, b = crown[:, 0], crown[:, 1]
        d = V[b] - V[a]
        L = np.linalg.norm(d, axis=1, keepdims=True)
        mv = (1 - SEAM_TARGET / np.maximum(L, 1e-9)) * d * 0.5 * min(1.0, w * CROWN_W)
        mv[L[:, 0] < SEAM_TARGET] = 0
        V[a] += mv
        V[b] -= mv
        # neck: each hood point to its jacket partner, raised NECK_UP, L in front LAYER further out (off with
        # --sem-pescoco: at the start the jacket's neckline is two flat curves 33 cm apart, front and back, until
        # the solver closes the shoulders; pulled to them the hood twisted and crossed Frente)
        for n, r in ([] if "--sem-pescoco" in argv else neck):
            h, j = r[:, 0], r[:, 1]
            tgt = V[j] + np.array([0, 0, NECK_UP])
            if n.startswith("Capuz_L") and "Frente" in n:
                tgt[:, :2] += radial(V[j]) * LAYER
            V[h] += (tgt - V[h]) * w
    for _ in range(EDGE_PASSES):
        d = V[E[:, 1]] - V[E[:, 0]]
        L = np.linalg.norm(d, axis=1, keepdims=True)
        corr = (L - L0[:, None]) / np.maximum(L, 1e-9) * d * 0.5
        acc = np.zeros_like(V)
        np.add.at(acc, E[:, 0], corr)
        np.add.at(acc, E[:, 1], -corr)
        V[H] += acc[H] / np.maximum(cnt[H], 1) * 1.0
    if it % 5 == 0 or it == ITERS - 1:
        sd, _, cp = igl.signed_distance(np.ascontiguousarray(V[H]), B, BF)[:3]
        low = sd < CLEAR
        if low.any():
            dv = V[H][low] - cp[low]
            nv = dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-9) * np.where(sd[low] >= 0, 1, -1)[:, None]
            V[H[low]] = cp[low] + nv * CLEAR
        # the front layers: each L point over the R cloth kept LAYER further out than its nearest R point
        tree = cKDTree(V[hood["R"]][:, :])
        dist, k = tree.query(V[hood["L"]])
        Rp = V[hood["R"]][k]
        rl = np.linalg.norm(V[hood["L"], :2] - [cx, cy], axis=1)
        rr = np.linalg.norm(Rp[:, :2] - [cx, cy], axis=1)
        bad = (dist < 0.03) & (V[hood["L"], 1] < cy) & (rl < rr + LAYER * 0.8)
        if bad.any():
            li = hood["L"][bad]
            V[li, :2] += radial(V[li]) * (rr[bad] + LAYER - rl[bad])[:, None]

# ---- 3. checks ----
st = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) / L0 - 1
rec["capuz_esticamento_pct"] = {q: round(float(v * 100), 1) for q, v in
                                (("p50", np.percentile(st, 50)), ("p99", np.percentile(st, 99)), ("max", st.max()), ("min", st.min()))}
rec["costuras_capuz_abertas_cm"] = {n: round(float(np.linalg.norm(V[r[:, 0]] - V[r[:, 1]], axis=1).max() * 100), 1)
                                     for n, r in [("Capuz_L.crown + Capuz_R.crown", crown)] + neck}


def edges_of(F_):
    return np.unique(np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1), axis=0)


def crossings(Va, Fa, Vb, Fb):
    n = 0
    for (V1, F1), (V2, F2) in (((Va, Fa), (Vb, Fb)), ((Vb, Fb), (Va, Fa))):
        if not len(F1) or not len(F2):
            continue
        m = trimesh.Trimesh(V2, F2, process=False)
        E_ = edges_of(F1)
        o = V1[E_[:, 0]]
        d = V1[E_[:, 1]] - o
        L = np.linalg.norm(d, axis=1)
        ti, ri, loc = m.ray.intersects_id(o, d / L[:, None], multiple_hits=True, return_locations=True)
        if len(ri):
            n += int((np.linalg.norm(loc - o[ri], axis=1) <= L[ri]).sum())
    return n


sd = igl.signed_distance(np.ascontiguousarray(V), B, BF)[0]
rec["pele"] = {"pontos_dentro": int((sd < 0).sum()), "abaixo_de_3mm": int((sd < 0.003).sum()), "min_cm": round(float(sd.min() * 100), 2)}
rec["arestas_roupa_corpo"] = crossings(V, F, B, BF)
pair = {}
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        Fi, Fj = F[np.all(P[F] == i, axis=1)], F[np.all(P[F] == j, axis=1)]
        n_ = crossings(V, Fi, V, Fj)
        if n_:
            pair["%s x %s" % (names[i], names[j])] = n_
rec["pecas_que_se_cruzam"] = pair

os.makedirs(OUT, exist_ok=True)
for fn in os.listdir(ENT):
    if fn != NAME + "_casaco.npz" and os.path.isfile(os.path.join(ENT, fn)):
        shutil.copy(os.path.join(ENT, fn), os.path.join(OUT, fn))
data = {k: g[k] for k in g.files}
data["V"] = V
data["V_antes_capuz"] = g["V"]
np.savez(os.path.join(OUT, NAME + "_casaco.npz"), **data)
json.dump(rec, open(os.path.join(OUT, "capuz_inicio.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(rec, indent=1, ensure_ascii=False))
