"""Rafael's changes to the garment's start (2026-11-30), on vestir_t_exportar.py's output:
  - "put the back piece up, align the bottom of the back pieces": Costas raised until its hem is at the front's hem
    height (the back hem started 5 cm lower);
  - "rotate the sleeves 10 degrees from the shoulders to the hand, centred in the shoulder, down": each sleeve turned
    about the front-to-back axis through the arm's root (the centre of the arm's section at x = SHOULDER_X), the hand
    end going down.
Then checks the start the solver will see: garment points inside the body (signed distance), garment and body edges
crossing each other, garment pieces crossing each other.

    python vestir_ajuste_inicio.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--costas-sobe auto|CM] [--manga-gira 10] [--ombro-x 0.185]

Copies the body, plan and any extra files; writes the moved garment and ajuste_inicio.json.
"""
import json, math, os, shutil, sys
import igl
import numpy as np
import trimesh

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
NAME = opt("--nome", "cibele", str)   # the character (file prefix); 2026-11-30: was fixed to cibele
RAISE, TURN, SHOULDER_X = opt("--costas-sobe", "auto"), opt("--manga-gira", 10.0, float), opt("--ombro-x", 0.185, float)

g = np.load(os.path.join(ENT, NAME + "_casaco.npz"))
bd = np.load(os.path.join(ENT, NAME + "_corpo.npz"))
V, F, P = g["V"].copy(), g["F"].astype(np.int64), g["piece"]
names = list(g["piece_names"])
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
rec = {}

front, back = P == names.index("Frente"), P == names.index("Costas")
dz = (V[front, 2].min() - V[back, 2].min()) if RAISE == "auto" else float(RAISE) / 100
V[back, 2] += dz
rec["costas_subiu_cm"] = round(float(dz * 100), 1)

for side, sx in (("L", 1.0), ("R", -1.0)):
    sl = P == names.index("Manga_" + side)
    sec = B[(np.abs(B[:, 0] - sx * SHOULDER_X) < 0.015) & (B[:, 2] > 1.1)]
    pivot = np.array([sx * SHOULDER_X, sec[:, 1].mean(), sec[:, 2].mean()])
    a = math.radians(TURN)
    # about the y axis: the end at +x (L) or -x (R) goes down
    c, s = math.cos(a), math.sin(a)
    Rm = np.array([[c, 0, sx * s], [0, 1, 0], [-sx * s, 0, c]])
    V[sl] = (V[sl] - pivot) @ Rm.T + pivot
    rec["manga_%s" % side] = {"giro_graus": TURN, "pivo": pivot.round(3).tolist(),
                              "ponta_desceu_cm": round(float((g["V"][sl, 2].mean() - V[sl, 2].mean()) * 100), 1)}


# points of the raised back under the skin (2026-11-30: 4 at the shoulder blade, 0.6 cm in) pushed out to PUSH_TO
PUSH_TO = opt("--empurra-para", 0.8, float) / 100
sd0, _, cp0 = igl.signed_distance(np.ascontiguousarray(V), B, BF)[:3]
near = np.where((sd0 < PUSH_TO) & (g["V"][:, 2] != V[:, 2]) & (P == names.index("Costas")))[0]
for k in near:
    d_ = V[k] - cp0[k]
    n_ = d_ / max(np.linalg.norm(d_), 1e-9) * (1 if sd0[k] >= 0 else -1)
    V[k] = cp0[k] + n_ * PUSH_TO
rec["costas_pontos_empurrados"] = int(len(near))


# --mao-forma (2026-11-30): past the wrist each sleeve row is wrapped round the hand's union hull (seen along the arm)
# instead of a circle, at its own round (isometric: a strip round any convex curve of its length), blending from the
# cone's circle over BLEND before the wrist. The end then starts in the hand's shape and the pins only slide it to the
# wrist (reshaping it in the solver, 3 cm past the fingertips, failed CCD at 0.58 s).
if "--mao-forma" in argv:
    from scipy.spatial import ConvexHull
    WRIST, BLEND, MIN_OFF = opt("--pulso-x", 0.60, float), opt("--transicao", 15.0, float) / 100, 0.0025   # 5 cm blend: p99 26 % along the sleeve
    FL = g["flat_cm"] / 100
    sn = [str(s_) for s_ in g["seam_names"]]
    rec["mao_forma"] = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sl = np.where(P == names.index("Manga_" + side))[0]
        under = g["seam_%d" % sn.index("Manga_%s.under_front + Manga_%s.under_back" % (side, side))]
        H = B[(sx * B[:, 0] > WRIST) & (B[:, 2] > 1.1)][:, 1:]
        hull = H[ConvexHull(H).vertices]
        P_h = float(np.linalg.norm(np.roll(hull, -1, 0) - hull, axis=1).sum())
        ch = hull.mean(0)
        ang = np.linspace(0, 2 * math.pi, 1441)[:-1]
        dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
        sup = np.array([((hull - ch) @ u).max() for u in dirs])
        moved, opened = 0, 0
        # each point's arc from its row's middle and the row's width, from the flat pattern (2026-11-30: fitted from
        # the rolled, partly open rows the centre was skewed and the sleeve came out 134 % stretched at p99)
        uf, ub = FL[under[:, 0]], FL[under[:, 1]]
        of, ob_ = np.argsort(uf[:, 1]), np.argsort(ub[:, 1])
        xs = np.abs(V[sl, 0])
        for v in sl[xs > WRIST - BLEND]:
            x = abs(V[v, 0])
            yv = FL[v, 1]
            xf, xb = np.interp(yv, uf[of, 1], uf[of, 0]), np.interp(yv, ub[ob_, 1], ub[ob_, 0])
            w = abs(xb - xf)
            s_arc = (FL[v, 0] - (xf + xb) / 2) * (1 if xb > xf else -1)
            per = w + 0.015                                              # the row's round: its width + the seam's gap
            off = (per - P_h) / (2 * math.pi)
            if off < MIN_OFF:
                off = MIN_OFF
                opened += 1
            curve = ch + dirs * (sup + off)[:, None]
            # the arc starts straight above the hand's centre (dirs angle 90 deg; the hand's back is flat, so its
            # highest point jumped sideways row to row: max 45 %) and runs towards +y (decreasing angle), as the cone
            k_up = int(np.argmin(np.abs(ang - math.pi / 2)))
            Cc = curve[(k_up - np.arange(len(curve))) % len(curve)]
            Cc = np.vstack([Cc, Cc[:1]])
            cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Cc, axis=0), axis=1))])
            sa = s_arc % cum[-1]
            hp = np.array([np.interp(sa, cum, Cc[:, 0]), np.interp(sa, cum, Cc[:, 1])])
            b = min(max((x - (WRIST - BLEND)) / BLEND, 0.0), 1.0)
            V[v, 1:] = (1 - b) * V[v, 1:] + b * hp
            moved += 1
        rec["mao_forma"][side] = {"casco_da_mao_cm": round(P_h * 100, 1), "pontos_movidos": moved, "pontos_com_folga_minima": opened}
    # stretch against the flat pattern of the sleeves after the re-wrap
    for side in ("L", "R"):
        sl_m = P == names.index("Manga_" + side)
        Fs = F[np.all(sl_m[F], axis=1)]
        E_ = np.unique(np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1), axis=0)
        st = np.linalg.norm(V[E_[:, 0]] - V[E_[:, 1]], axis=1) / np.linalg.norm(FL[E_[:, 0]] - FL[E_[:, 1]], axis=1) - 1
        rec["mao_forma"][side]["esticamento_pct"] = {"p50": round(float(np.percentile(st, 50) * 100), 2), "p99": round(float(np.percentile(st, 99) * 100), 2),
                                                     "max": round(float(st.max() * 100), 2), "min": round(float(st.min() * 100), 2)}


def edges_of(F_):
    return np.unique(np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1), axis=0)


def crossings(Va, Fa, Vb, Fb):
    """Edges of A through triangles of B, plus edges of B through triangles of A."""
    n = 0
    for (V1, F1), (V2, F2) in (((Va, Fa), (Vb, Fb)), ((Vb, Fb), (Va, Fa))):
        if not len(F1) or not len(F2):
            continue
        m = trimesh.Trimesh(V2, F2, process=False)
        E = edges_of(F1)
        o = V1[E[:, 0]]
        d = V1[E[:, 1]] - o
        L = np.linalg.norm(d, axis=1)
        ti, ri, loc = m.ray.intersects_id(o, d / L[:, None], multiple_hits=True, return_locations=True)
        if len(ri):
            n += int((np.linalg.norm(loc - o[ri], axis=1) <= L[ri]).sum())
    return n


sd = igl.signed_distance(np.ascontiguousarray(V), B, BF)[0]
rec["pele"] = {"pontos_dentro": int((sd < 0).sum()), "abaixo_de_3mm": int((sd < 0.003).sum()), "min_cm": round(float(sd.min() * 100), 2)}
inside = np.where(sd < 0)[0]
if len(inside):
    rec["pele"]["dentro_por_peca"] = {names[p]: int((P[inside] == p).sum()) for p in np.unique(P[inside])}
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
data["V_antes_ajuste"] = g["V"]
np.savez(os.path.join(OUT, NAME + "_casaco.npz"), **data)
json.dump(rec, open(os.path.join(OUT, "ajuste_inicio.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(rec, indent=1, ensure_ascii=False))
