"""The shorts' start, adapted from the jacket's lessons (Rafael 2026-11-30, Carla's shorts), on vestir_t_exportar.py's
output (--roupa shorts --pernas-abertas DEG):

  - legs: under the crotch point, each side's three pieces (Dianteiro, Lateral, Traseiro) wrap that side's thigh, row
    by row at their own width (from the flat pattern) plus SEAM_GAP at each of the three seams (front-side,
    side-back, and the inseam on the leg's inner side). Each row goes round the thigh's own section (the convex hull of
    the body's points at that height, legs apart), offset until its round is the row's round (isometric: a strip round
    a convex curve of its length; never closer than MIN_CLEAR, the inseam then opens). As the sleeves' cones: on one
    hip ellipse the inseams started 41-46 cm apart. Rows above the crotch point keep the hip ellipse; BLEND above it
    the two are mixed.
Checks the start as vestir_ajuste_inicio.py: points inside the body, cloth/body edge crossings, pieces crossing, and
stretch against the flat pattern.

    python vestir_shorts_inicio.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--nome carla] [--transicao 5] [--folga-min 0.8]
"""
import json, math, os, shutil, sys
import igl
import numpy as np
import trimesh
from scipy.spatial import ConvexHull

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
NAME = opt("--nome", "carla")
BLEND, MIN_CLEAR, SEAM_GAP = opt("--transicao", 5.0, float) / 100, opt("--folga-min", 0.8, float) / 100, 0.015

g = np.load(os.path.join(ENT, "%s_shorts.npz" % NAME))
bd = np.load(os.path.join(ENT, "%s_corpo.npz" % NAME))
V, F, P = g["V"].copy(), g["F"].astype(np.int64), g["piece"]
FL = g["flat_cm"] / 100
names, sn = list(g["piece_names"]), [str(s) for s in g["seam_names"]]
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
seam = lambda a, b: g["seam_%d" % sn.index("%s + %s" % (a, b))]
rec = {"pernas": {}}
seam_ = lambda n_: g["seam_%d" % sn.index(n_)]

# Rafael 2026-11-30: "the back pieces (left and right) are misaligned and they need to align with the edge in the
# bottom": each Traseiro raised so its hem's seam ends meet its neighbours' (side seam with Lateral, inseam with
# Dianteiro; the mean of the two); then the waistband above the highest point of the waist edges it is sewn to
if "--alinha-traseiro" in argv:
    shifts = []
    for side in ("L", "R"):
        t_ = seam_("Traseiro_%s.side + Lateral_%s.back" % (side, side))
        i_ = seam_("Dianteiro_%s.inseam + Traseiro_%s.inseam" % (side, side))
        a_ = t_[np.argmin(V[t_[:, 0], 2])]
        b_ = i_[np.argmin(V[i_[:, 1], 2])]
        d_ = ((V[a_[1], 2] - V[a_[0], 2]) + (V[b_[0], 2] - V[b_[1], 2])) / 2
        V[P == names.index("Traseiro_" + side), 2] += d_
        shifts.append(round(float(d_ * 100), 2))
    waist_v = np.unique(np.concatenate([g["seam_%d" % i][:, 1] for i, n_ in enumerate(sn) if n_.startswith("Cos")]))
    band = np.isin(P, [names.index(n_) for n_ in names if n_.startswith("Cos")])
    dz_b = V[waist_v, 2].max() + 0.005 - V[band, 2].min()
    if dz_b > 0:
        V[band, 2] += dz_b
    rec["traseiro_subiu_cm"] = shifts
    rec["cos_subiu_cm"] = round(float(max(dz_b, 0) * 100), 2)


ANG = np.linspace(-math.pi, math.pi, 1441)[:-1]
DIRS = np.stack([np.cos(ANG), np.sin(ANG)], 1)
SMOOTH = opt("--suaviza", 3.0, float) / 100     # rows' outlines averaged over +-SMOOTH in height (2026-11-30: the hips'
                                                 # shape changes fast, row-to-row drift stretched vertical edges 10-25 %)


def outline(z, keep, centre_x=None):
    """(centre, support per direction) of the body's convex outline at z, points kept by keep(xy)."""
    sec = slice_xy(z)
    sec = sec[keep(sec)]
    if len(sec) < 4:
        return None
    hull = sec[ConvexHull(sec).vertices]
    c = hull.mean(0) if centre_x is None else np.array([centre_x, hull[:, 1].mean()])
    return c, np.array([((hull - c) @ u).max() for u in DIRS])


def smooth_outline(z, keep, z_max=None, centre_x=None):
    """outline() averaged over heights z-SMOOTH..z+SMOOTH (clamped under z_max), gaussian weights; with its round."""
    acc_c, acc_s, wsum = 0, 0, 0
    for dz in np.linspace(-SMOOTH, SMOOTH, 7):
        zz = z + dz if z_max is None else min(z + dz, z_max)
        o = outline(zz, keep, centre_x)
        if o is None:
            continue
        w = math.exp(-0.5 * (dz / (SMOOTH / 2 + 1e-9)) ** 2)
        acc_c, acc_s, wsum = acc_c + w * o[0], acc_s + w * o[1], wsum + w
    c, sup = acc_c / wsum, acc_s / wsum
    cur = c + DIRS * sup[:, None]
    return c, float(np.linalg.norm(np.roll(cur, -1, 0) - cur, axis=1).sum()), DIRS, sup, ANG


OFF = {n_: float(np.median(V[P == i, 2] - FL[P == i, 1])) for i, n_ in enumerate(names)}
yof = lambda pn, z: z - OFF[pn]       # a height as that piece's own flat y (2026-11-30: one y for all pieces mixed
                                      # heights: widths from different rows, p50 13 % stretch)


BODY_MESH = trimesh.Trimesh(B, BF, process=False)


def slice_xy(z):
    """The body's exact outline at height z (the plane through its triangles), as (x, y) points. 2026-11-30: a 1.2 cm
    slab of the coarse body caught 6-9 vertices and the hulls jumped row to row (59.8, 50.0, 62.6 cm round)."""
    sec = BODY_MESH.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None:
        return np.zeros((0, 2))
    return np.asarray(sec.vertices)[:, :2]


def edge_x(piece_idx, verts):
    """The x (flat, m) of a piece's edge as a function of flat y: from that edge's seam vertices."""
    pts = FL[np.unique(verts)]
    o = np.argsort(pts[:, 1])
    return lambda y: float(np.interp(y, pts[o, 1], pts[o, 0]))


for side, sx in (("L", 1.0), ("R", -1.0)):
    D, Lt, T = "Dianteiro_" + side, "Lateral_" + side, "Traseiro_" + side
    ins = seam(D + ".inseam", T + ".inseam")
    d_side, t_side = seam(D + ".side", Lt + ".front"), seam(T + ".side", Lt + ".back")
    z_c = float(V[np.unique(ins.ravel()), 2].max())                  # the crotch point: the inseam's top
    # each piece's lead and trail edge (round the thigh: front inner -> outer side -> back inner)
    order = [(D, edge_x(names.index(D), ins[:, 0]), edge_x(names.index(D), d_side[:, 0])),
             (Lt, edge_x(names.index(Lt), d_side[:, 1]), edge_x(names.index(Lt), t_side[:, 1])),
             (T, edge_x(names.index(T), t_side[:, 0]), edge_x(names.index(T), ins[:, 1]))]
    moved, opened, rows = 0, 0, {}
    targets = {}
    for k, (pn, lead, trail) in enumerate(order):
        # the crotch point itself (z == z_c) belongs to the leg (Rafael 2026-11-30: the front pieces' groin vertex sat
        # exactly at z_c, went to the hips' ring at the centre front while its neighbours and its back partner wrapped
        # the thigh: the inseam started 16-18 cm open there and the model went crazy)
        idx = np.where((P == names.index(pn)) & (V[:, 2] <= z_c + 1e-6))[0]
        for v in idx:
            z = V[v, 2]
            y = FL[v, 1]
            widths = [abs(tr(yof(pj, z)) - ld(yof(pj, z))) for pj, ld, tr in order]
            s_in = abs(FL[v, 0] - lead(y))
            s = SEAM_GAP / 2 + sum(widths[:k]) + k * SEAM_GAP + s_in
            per = sum(widths) + 3 * SEAM_GAP
            key = round(z, 3)
            if key not in rows:
                rows[key] = smooth_outline(z, (lambda sx_: lambda xy: sx_ * xy[:, 0] > 0.0)(sx), z_max=z_c - 0.002)[:4]
            c, P_h, dirs, sup = rows[key]
            off = (per - P_h) / (2 * math.pi)
            if off < MIN_CLEAR:
                off = MIN_CLEAR
                opened += 1
            curve = c + dirs * (sup + off)[:, None]
            # start on the leg's inner side (towards x = 0), go round through the front (-y), the outer side, the back
            th_in = math.pi if sx > 0 else 0.0
            k_in = int(np.argmin(np.abs(np.angle(np.exp(1j * (np.arctan2(dirs[:, 1], dirs[:, 0]) - th_in))))))
            step = 1 if sx > 0 else -1          # L: increasing angle goes inner -> front (-y) -> outer; R: decreasing
            # increasing angle from pi wraps to -pi..: inner(pi) -> -3pi/4 (inner front) -> -pi/2 (front) -> 0 (outer)
            Cc = curve[(k_in + step * np.arange(len(curve))) % len(curve)]
            Cc = np.vstack([Cc, Cc[:1]])
            cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Cc, axis=0), axis=1))])
            sa = s * cum[-1] / per
            p_xy = np.array([np.interp(sa, cum, Cc[:, 0]), np.interp(sa, cum, Cc[:, 1])])
            targets[v] = p_xy
            moved += 1
    for v, p in targets.items():
        V[v, :2] = p
    rec["pernas"][side] = {"ponto_do_gancho_z": round(z_c, 3), "pontos_movidos": moved, "pontos_com_folga_minima": opened}


# --- hips: above each side's crotch point, the six pieces round the hips' own section, row by row (the ellipse
# blended into the thighs' rows stretched the cloth p99 293 %). Ring: front centre -> left -> back centre -> right.
fc, bc = seam("Dianteiro_L.crotch", "Dianteiro_R.crotch"), seam("Traseiro_L.crotch", "Traseiro_R.crotch")
sides = {}
for side in ("L", "R"):
    D, Lt, T = "Dianteiro_" + side, "Lateral_" + side, "Traseiro_" + side
    sides[side] = (seam(D + ".side", Lt + ".front"), seam(T + ".side", Lt + ".back"),
                   float(V[np.unique(seam(D + ".inseam", T + ".inseam").ravel()), 2].max()))
dL, tL, zcL = sides["L"]
dR, tR, zcR = sides["R"]
ring = [("Dianteiro_L", edge_x(0, fc[:, 0]), edge_x(0, dL[:, 0]), zcL),
        ("Lateral_L", edge_x(0, dL[:, 1]), edge_x(0, tL[:, 1]), zcL),
        ("Traseiro_L", edge_x(0, tL[:, 0]), edge_x(0, bc[:, 0]), zcL),
        ("Traseiro_R", edge_x(0, bc[:, 1]), edge_x(0, tR[:, 0]), zcR),
        ("Lateral_R", edge_x(0, tR[:, 1]), edge_x(0, dR[:, 1]), zcR),
        ("Dianteiro_R", edge_x(0, dR[:, 0]), edge_x(0, fc[:, 1]), zcR)]
# the crotch dip (Rafael 2026-11-30: "there is a problem in the back ... some bridge that makes no sense"): the hips'
# outline is convex, so at the centre back it passed over the buttocks (y 0.13) while the rows just under the crotch
# point wrapped the inner thigh (y 0): adjacent rows 13 cm apart, 62 back edges over 50 %. Near the crotch point the
# outline's middle (between the thighs) dips to the crotch point, fully at its height, fading over DIP_H above
DIP_H = opt("--mergulho", 8.0, float) / 100
crotch_pts = []
for side in ("L", "R"):
    ins_ = seam("Dianteiro_%s.inseam" % side, "Traseiro_%s.inseam" % side)
    top_ = ins_[np.argmax(V[ins_[:, 0], 2])]
    crotch_pts += [V[top_[0]], V[top_[1]]]
Y_CROTCH = float(np.mean([p_[1] for p_ in crotch_pts]))
Z_CROTCH = float(np.mean([p_[2] for p_ in crotch_pts]))


def dip(curve, z):
    f = 1.0 - (z - Z_CROTCH) / DIP_H
    if f <= 0:
        return curve
    sec = slice_xy(z)
    inner = np.abs(sec[:, 0]).min() if len(sec) else 0.0         # the thighs' inner edge (the gap's half width)
    w = np.clip(1.0 - np.abs(curve[:, 0]) / max(inner + 0.02, 1e-3), 0.0, 1.0)
    out = curve.copy()
    out[:, 1] += (Y_CROTCH - out[:, 1]) * min(f, 1.0) * w
    return out


# 2026-11-30, second try: the dip fixed the centre, but the whole back row still jumped between the thigh's wrap
# (z just under the crotch point) and the hips' ring (just over it): two tubes below, one ring above. As a real pair
# of shorts, just over the crotch point the ring is the two thighs' tubes joined at the crotch (a figure eight: left
# leg front -> outer -> back, through the crotch, right leg back -> outer -> front), opening into the hips' outline
# over DIP_H. Each ring point is the blend of the two at the same share of the ring's length.
LEG_SIDE = {"L": lambda xy: xy[:, 0] > 0.0, "R": lambda xy: xy[:, 0] < 0.0}


def leg_curve(side, z, half_round):
    c_, P_h_, dirs_, sup_ = smooth_outline(min(z, Z_CROTCH - 0.002), LEG_SIDE[side], z_max=Z_CROTCH - 0.002)[:4]
    off_ = max((half_round - P_h_) / (2 * math.pi), MIN_CLEAR)
    cur = c_ + dirs_ * (sup_ + off_)[:, None]
    th_in = math.pi if side == "L" else 0.0
    k_in = int(np.argmin(np.abs(np.angle(np.exp(1j * (ANG - th_in))))))
    return cur[(k_in + np.arange(len(cur))) % len(cur)]          # from the inner side, increasing angle


def figure_eight(z, per):
    return np.vstack([leg_curve("L", z, per / 2), leg_curve("R", z, per / 2)])


def resample(curve, n):
    C = np.vstack([curve, curve[:1]])
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    t = np.linspace(0, cum[-1], n, endpoint=False)
    return np.stack([np.interp(t, cum, C[:, 0]), np.interp(t, cum, C[:, 1])], 1)


hip_rows, hip_moved, hip_open = {}, 0, 0
hip_targets = {}
for k, (pn, lead, trail, z_c) in enumerate(ring):
    for v in np.where((P == names.index(pn)) & (V[:, 2] > z_c + 1e-6))[0]:
        z, y = V[v, 2], FL[v, 1]
        widths = [abs(tr(yof(pj, z)) - ld(yof(pj, z))) for pj, ld, tr, _ in ring]
        s = SEAM_GAP / 2 + sum(widths[:k]) + k * SEAM_GAP + abs(FL[v, 0] - lead(y))
        per = sum(widths) + 6 * SEAM_GAP
        key = round(z, 3)
        if key not in hip_rows:
            hip_rows[key] = smooth_outline(z, lambda xy: np.abs(xy[:, 0]) < 0.35, centre_x=0.0)
        c, P_h, dirs, sup, ang = hip_rows[key]
        off = (per - P_h) / (2 * math.pi)
        if off < MIN_CLEAR:
            off = MIN_CLEAR
            hip_open += 1
        curve = c + dirs * (sup + off)[:, None]
        k0 = int(np.argmin(np.abs(ang + math.pi / 2)))          # front centre (-y), then towards +x (increasing angle)
        Cc = curve[(k0 + np.arange(len(curve))) % len(curve)]
        f8 = 1.0 - (z - Z_CROTCH) / DIP_H
        if f8 > 0:
            n_ = len(Cc)
            ring_r, eight_r = resample(Cc, n_), resample(figure_eight(z, per), n_)
            Cc = (1 - min(f8, 1.0)) * ring_r + min(f8, 1.0) * eight_r
        Cc = np.vstack([Cc, Cc[:1]])
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Cc, axis=0), axis=1))])
        sa = s * cum[-1] / per
        hip_targets[v] = np.array([np.interp(sa, cum, Cc[:, 0]), np.interp(sa, cum, Cc[:, 1])])
        hip_moved += 1
for v, p in hip_targets.items():
    V[v, :2] = p
rec["quadril"] = {"pontos_movidos": hip_moved, "pontos_com_folga_minima": hip_open, "gancho_y": round(Y_CROTCH, 3), "gancho_z": round(Z_CROTCH, 3), "mergulho_cm": DIP_H * 100}


# --relaxa-gancho (2026-11-30): the crotch extensions run almost horizontally on the pattern and fold under the crotch
# on the body, which no row rule follows (the bridge Rafael saw at the back). In the band from BAND_LO under to
# BAND_HI over the crotch point, each piece is relaxed as-rigid-as-possible (libigl) with every point outside the
# band held where the rows put it: the band takes the shape that best keeps the pattern's lengths.
if "--relaxa-gancho" in argv:
    BAND_LO, BAND_HI = 0.02, opt("--gancho-acima", 8.0, float) / 100
    rec["relaxa_gancho"] = {}
    for pn in names:
        if pn.startswith("Cos"):
            continue
        i = names.index(pn)
        vi = np.where(P == i)[0]
        remap = -np.ones(len(V), dtype=np.int64)
        remap[vi] = np.arange(len(vi))
        Fp = remap[F[np.all(P[F] == i, axis=1)]]
        zc_ = Z_CROTCH
        free = (V[vi, 2] > zc_ - BAND_LO) & (V[vi, 2] < zc_ + BAND_HI)
        if not free.any():
            continue
        b = np.where(~free)[0].astype(np.int32)
        rest = np.column_stack([FL[vi, 0], FL[vi, 1], np.zeros(len(vi))])       # the flat pattern is the rest shape
        data = igl.ARAPData()
        data.max_iter = 100
        igl.arap_precomputation(rest, Fp, 3, b, data)
        U = igl.arap_solve(V[vi][b], data, V[vi].copy())
        V[vi[free]] = U[free]
        rec["relaxa_gancho"][pn] = int(free.sum())
    # each side kept on its own side of the centre line in the band (2026-11-30, Cibele: the two sides' crotch
    # extensions crossed at the centre, 21 front and 27 back crossings): they meet there without passing
    band_ = V[:, 2] < Z_CROTCH + BAND_HI      # the legs' tubes too (Cibele: they touched at x = 0 just under the band)
    for pn in names:
        if pn.endswith("_L") or pn.endswith("_R"):
            m_ = band_ & (P == names.index(pn))
            sx_ = 1.0 if pn.endswith("_L") else -1.0
            V[m_, 0] = sx_ * np.maximum(sx_ * V[m_, 0], 0.003)


def edges_of(F_):
    return np.unique(np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1), axis=0)


def crossings(Va, Fa, Vb, Fb):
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


E = edges_of(F)
st = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) / np.linalg.norm(FL[E[:, 0]] - FL[E[:, 1]], axis=1) - 1
rec["esticamento_pct"] = {"p50": round(float(np.percentile(st, 50) * 100), 2), "p99": round(float(np.percentile(st, 99) * 100), 2),
                          "max": round(float(st.max() * 100), 2), "min": round(float(st.min() * 100), 2)}
sd = igl.signed_distance(np.ascontiguousarray(V), B, BF)[0]
rec["pele"] = {"pontos_dentro": int((sd < 0).sum()), "abaixo_de_3mm": int((sd < 0.003).sum()), "min_cm": round(float(sd.min() * 100), 2)}
rec["arestas_roupa_corpo"] = crossings(V, F, B, BF)
pair = {}
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        n_ = crossings(V, F[np.all(P[F] == i, axis=1)], V, F[np.all(P[F] == j, axis=1)])
        if n_:
            pair["%s x %s" % (names[i], names[j])] = n_
rec["pecas_que_se_cruzam"] = pair
rec["costuras_abertas_cm"] = {n_: round(float(np.linalg.norm(V[g["seam_%d" % i][:, 0]] - V[g["seam_%d" % i][:, 1]], axis=1).max() * 100), 1)
                              for i, n_ in enumerate(sn)}
os.makedirs(OUT, exist_ok=True)
for fn in os.listdir(ENT):
    if fn != "%s_shorts.npz" % NAME and os.path.isfile(os.path.join(ENT, fn)):
        shutil.copy(os.path.join(ENT, fn), os.path.join(OUT, fn))
data = {k: g[k] for k in g.files}
data["V"] = V
data["V_antes_ajuste"] = g["V"]
np.savez(os.path.join(OUT, "%s_shorts.npz" % NAME), **data)
json.dump(rec, open(os.path.join(OUT, "shorts_inicio.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(rec, indent=1, ensure_ascii=False))
