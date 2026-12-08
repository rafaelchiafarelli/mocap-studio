"""Rafael's pins, second form (2026-11-29, late night): "we need the cloth to move to the pin", with rigid pins.

The first form (vestir_alfinetes_planejar.py) failed twice:
  - its pull pins stopped 8-15 cm short of their targets;
  - as rigid pins, the solver blew up at 12 % of the path. Each path ran straight through the shoulder, and
    neighbouring pins squeezed (-24 %) and then stretched (+98 %) the cloth between them.
Here every seam EDGE is pinned whole and carried onto a line drawn on the T-posed body. Its points are laid out by
the cloth's own length along that line (never stretched), and its partner edge goes beside it, SIDE mm apart, so
the seam starts practically closed. Each side gets:
  - ring: a loop round the arm's root, in the plane x = trunk side + RING_X, the arm's section offset outwards until
    its length equals the armhole's. The armhole (Frente.arm + Costas.arm) and the sleeve cap (cap_front + cap_back)
    go round it, the bottom at the armpit corners and the top at the shoulder end. Sleeve outside, body inside;
  - underarm: along the arm's underside from the ring's bottom to the wrist (the narrowest section past the elbow);
  - side: from the ring's bottom straight down the trunk's side;
  - shoulder: from the ring's top along the shoulder's top towards the neck.
Paths: each vertex goes from where it is to its target through N_WAY waypoints, each pushed CLEAR cm off the skin
along the nearest skin normal. A vertex belongs to one pin only; corners take the first edge that claims them.

    python vestir_alinhavo_planejar.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--fora 1.5] [--folga 2] [--lado 3]
        [--mover 1.5] [--soltar 2.0] [--gravidade 2.5] [--fim 3.5]

Writes SAIDA_ENTRADA_DIR like vestir_alfinetes_planejar.py, with "caminho" per pin (times + targets per waypoint),
plus alinhavo_alvos.npz (the lines, for drawing).
"""
import json, os, sys
import numpy as np
from scipy.spatial import ConvexHull, cKDTree

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
OFF, CLEAR, SIDE = opt("--fora", 1.5) / 100, opt("--folga", 2.0) / 100, opt("--lado", 3.0) / 1000
T_MOVE, T_RELEASE, T_GRAVITY, T_END = opt("--mover", 1.5), opt("--soltar", 2.0), opt("--gravidade", 2.5), opt("--fim", 3.5)
N_WAY, RING_X = opt("--pontos-caminho", 24, int), 0.03

g = np.load(os.path.join(ENT, "cibele_casaco.npz"))
bd = np.load(os.path.join(ENT, "cibele_corpo.npz"))
plan = json.load(open(os.path.join(ENT, "cibele_casaco_plano.json")))
V = g["V"].astype(np.float64)
B, BF = bd["frames"][0].astype(np.float64), bd["F"]
names = [str(n) for n in g["seam_names"]]
seam = lambda n: g["seam_%d" % names.index(n)]

# skin normals, for keeping paths off the body
fn = np.cross(B[BF[:, 1]] - B[BF[:, 0]], B[BF[:, 2]] - B[BF[:, 0]])
BN = np.zeros_like(B)
for k in range(3):
    np.add.at(BN, BF[:, k], fn)
BN /= np.maximum(np.linalg.norm(BN, axis=1, keepdims=True), 1e-12)
tree = cKDTree(B)


import igl


def signed(p):
    out = igl.signed_distance(np.ascontiguousarray(p, dtype=np.float64), B, BF.astype(np.int64))
    return out[0], out[2]          # signed distance, closest point


def off_skin(p, clear):
    """Points pushed to at least `clear` off the skin (true signed distance; 2026-11-29: the nearest-vertex normal
    let a path into the armpit)."""
    p = np.array(p, dtype=np.float64)
    for _ in range(6):
        sd, cp = signed(p)
        bad = sd < clear
        if not bad.any():
            break
        d = p[bad] - cp[bad]
        n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        n[sd[bad] < 0] *= -1
        p[bad] = cp[bad] + n * clear
    return p


def section(x0, zmin=1.1, zmax=1.45):
    return B[(np.abs(B[:, 0] - x0) < 0.006) & (B[:, 2] > zmin) & (B[:, 2] < zmax)]


def polyline_at(P, s):
    """Points at arc lengths s along polyline P."""
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.clip(s, 0, cum[-1])
    return np.stack([np.interp(s, cum, P[:, k]) for k in range(3)], 1), cum[-1]


def edge_lengths(idx):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V[idx], axis=0), axis=1))])


def smooth_line(L, axis, keep_first=True):
    """A line made to move one way along `axis` and smoothed across it (2026-11-29: the raw lowest-point / outermost-
    point lines zigzagged front to back, ate arc length and squeezed a 38 cm seam into 20 cm of arm)."""
    L = np.array(L, dtype=np.float64)
    other = [k for k in range(3) if k != axis]
    for k in other:
        v = L[:, k].copy()
        med = np.array([np.median(v[max(0, i - 3):i + 4]) for i in range(len(v))])
        L[:, k] = np.convolve(np.pad(med, 3, mode="edge"), np.ones(7) / 7, mode="valid")
    if keep_first:
        L[0] = L[0] * 0 + L[0]
    return L


def report_line(name, L):
    seg = np.linalg.norm(np.diff(L, axis=0), axis=1)
    line_len[name] = round(float(seg.sum() * 100), 1)


line_len = {}
ring_info = {}

trunk_x = max(x for x in np.arange(0.10, 0.25, 0.005) if len(B[(np.abs(B[:, 0] - x) < 0.004) & (B[:, 2] < 1.0) & (B[:, 2] > 0.9)]))
targets, owner, lines = {}, {}, {}


# the seam edges' ends (corners): pinned triangles spanning two lines fold over there and blow up the solver
# (2026-11-29: ring + shoulder, ring + side), so the cloth within CORNER of a corner stays free
CORNER = opt("--canto", 3.0) / 100
ends = np.unique(np.concatenate([[g["seam_%d" % i][0], g["seam_%d" % i][-1]] for i in range(len(names))]).ravel())
near_corner = cKDTree(V[ends]).query(V)[0] < CORNER


def claim(idx, P, name):
    for v, p in zip(idx, P):
        v = int(v)
        if v not in targets and not near_corner[v]:
            targets[v] = p
            owner[v] = name


for side, sx in (("R", -1.0), ("L", 1.0)):
    cf, cb = seam("Manga_%s.cap_front + Frente.arm_%s" % (side, side)), seam("Manga_%s.cap_back + Costas.arm_%s" % (side, side))
    under = seam("Manga_%s.under_front + Manga_%s.under_back" % (side, side))
    sh = seam("Frente.shoulder_%s + Costas.shoulder_%s" % (side, side))
    sd = seam("Frente.side_%s + Costas.side_%s" % (side, side))

    # --- ring at the arm's root ---
    xr = sx * (trunk_x + RING_X)
    # the ring encloses the arm's root over its first 8 cm, not one section (2026-11-29: the deltoid just past a
    # single-section ring was fatter than it, and pushing the sleeve out over it tore the cap 400 %)
    S = np.concatenate([section(xr + sx * dx) for dx in np.arange(0.0, 0.081, 0.01)])
    hull = ConvexHull(S[:, 1:3])
    poly = S[hull.vertices][:, 1:3]
    c = poly.mean(0)
    # armhole edges, each ordered from the armpit corner (bottom) to the shoulder end (top)
    body_front = cf[:, 1]              # Frente.arm: cf runs underarm corner -> cap top
    body_back = cb[::-1, 1]            # Costas.arm: cb runs cap top -> underarm corner
    sleeve_front, sleeve_back = cf[:, 0], cb[::-1, 0]
    L_front, L_back = edge_lengths(body_front)[-1], edge_lengths(body_back)[-1]
    perim = np.sum(np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1))
    d_ring = max(OFF, (L_front + L_back - perim) / (2 * np.pi))
    ring_info[side] = {"perimetro_braco_cm": round(float(perim * 100), 1), "cava_cm": round(float((L_front + L_back) * 100), 1), "folga_cm": round(float(d_ring * 100), 1)}
    ang = np.linspace(0, 2 * np.pi, 361)[:-1]
    dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
    support = np.array([((poly - c) @ u).max() for u in dirs])

    def make_ring(d):
        """The hull offset by d (radial support + d), from the bottom through the front to the top and the back."""
        ring2 = c + dirs * (support + d)[:, None]
        k0 = int(np.argmin(ring2[:, 1]))
        R2 = ring2[np.r_[k0:len(ring2), 0:k0 + 1]]
        if R2[len(R2) // 4, 0] > c[0]:                   # make the first quarter the front (smaller y)
            R2 = R2[::-1]
        r = np.column_stack([np.full(len(R2), xr), R2])
        return r, np.sum(np.linalg.norm(np.diff(r, axis=0), axis=1))

    # the armhole on its ring; the sleeve cap, longer than the armhole (its ease), on its own wider ring round the
    # same arm (2026-11-30: on the armhole's ring the cap was squeezed, turned into the deltoid and tore when pushed
    # out); the 1-2 cm between the two rings is left to the stitches
    Lc_front, Lc_back = edge_lengths(sleeve_front)[-1], edge_lengths(sleeve_back)[-1]
    d_cap = max(d_ring, (Lc_front + Lc_back - perim) / (2 * np.pi))
    ring_info[side].update({"copa_cm": round(float((Lc_front + Lc_back) * 100), 1), "folga_copa_cm": round(float(d_cap * 100), 1)})
    ring, ring_len = make_ring(d_ring)
    cap_ring, cap_len = make_ring(d_cap)
    top_s = ring_len * L_front / (L_front + L_back)       # the shoulder end on the ring
    cap_top_s = cap_len * Lc_front / (Lc_front + Lc_back)
    bottom, _ = polyline_at(ring, np.array([0.0]))
    top, _ = polyline_at(ring, np.array([top_s]))
    lines["%s_anel" % side] = ring
    lines["%s_anel_copa" % side] = cap_ring

    def on_ring(R_, idx, s0, s1, shift):
        f = edge_lengths(idx)
        s = s0 + (s1 - s0) * f / f[-1]
        P, _ = polyline_at(R_, s)
        P[:, 0] += shift
        return P

    # body inside (towards the trunk), sleeve outside
    claim(body_front, on_ring(ring, body_front, 0, top_s, -sx * SIDE), "%s cava frente" % side)
    claim(body_back, on_ring(ring, body_back, ring_len, top_s, -sx * SIDE), "%s cava costas" % side)
    claim(sleeve_front, on_ring(cap_ring, sleeve_front, 0, cap_top_s, sx * SIDE), "%s copa frente" % side)
    claim(sleeve_back, on_ring(cap_ring, sleeve_back, cap_len, cap_top_s, sx * SIDE), "%s copa costas" % side)

    # --- underarm: from the ring's bottom to the wrist ---
    xs = np.arange(abs(xr), B[:, 0].max() * 1.0 - 0.005, 0.01)
    widths = []
    for x in xs:
        s_ = section(sx * x)
        widths.append(np.ptp(s_[:, 1]) + np.ptp(s_[:, 2]) if len(s_) else np.inf)
    widths = np.array(widths)
    past_elbow = xs > abs(xr) + 0.30
    wrist_x = xs[past_elbow][np.argmin(widths[past_elbow])]
    under_line = [bottom[0]]
    for x in np.arange(abs(xr) + 0.02, wrist_x + 0.10, 0.01):
        s_ = section(sx * x)
        if not len(s_):          # past the fingertips: carry on level
            under_line.append(under_line[-1] + np.array([sx * 0.01, 0, 0]))
            continue
        low = s_[s_[:, 2] < s_[:, 2].min() + 0.01]
        under_line.append(np.array([sx * x, low[:, 1].mean(), s_[:, 2].min() - OFF]))
    under_line = np.array(under_line)
    under_line[1:] = smooth_line(under_line[1:], 0)
    report_line("%s_manga_baixo" % side, under_line)
    lines["%s_manga_baixo" % side] = under_line
    uf, ub = under[::-1, 0], under[::-1, 1]                # from the armpit corner to the cuff
    for idx, sh_y, nm in ((uf, -SIDE, "frente"), (ub, SIDE, "costas")):
        P, Lline = polyline_at(under_line, edge_lengths(idx))
        P[:, 1] += sh_y
        claim(idx, P, "%s manga baixo %s" % (side, nm))

    # --- side: from the ring's bottom straight down ---
    zs = np.arange(bottom[0, 2], 0.80, -0.01)
    side_line = []
    for z in zs:
        s_ = B[(np.abs(B[:, 2] - z) < 0.006) & (np.abs(B[:, 0]) < trunk_x + 0.04) & (sx * B[:, 0] > 0)]   # trunk only, not the arm
        if not len(s_):
            continue
        # the side's middle: the trunk's outermost x at this height, and y halfway between its front and back
        # there (2026-11-29: the outermost point itself jumped between breast and back)
        rim = s_[sx * s_[:, 0] > sx * s_[:, 0].max() - 0.02]
        side_line.append(np.array([sx * (np.abs(s_[:, 0]).max() + OFF), (rim[:, 1].min() + rim[:, 1].max()) / 2, z]))
    side_line = np.array([bottom[0]] + list(smooth_line(np.array(side_line), 2)))
    report_line("%s_lado" % side, side_line)
    lines["%s_lado" % side] = side_line
    fr_side = sd[:, 0] if V[sd[0, 0], 2] > V[sd[-1, 0], 2] else sd[::-1, 0]
    bk_side = sd[:, 1] if V[sd[0, 1], 2] > V[sd[-1, 1], 2] else sd[::-1, 1]
    for idx, sh_y, nm in ((fr_side, -SIDE, "frente"), (bk_side, SIDE, "costas")):
        P, _ = polyline_at(side_line, edge_lengths(idx))
        P[:, 1] += sh_y
        claim(idx, P, "%s lado %s" % (side, nm))

    # --- shoulder: from the ring's top towards the neck, over the top ---
    sh_line = [top[0]]
    for x in np.arange(abs(xr) - 0.01, 0.06, -0.01):
        s_ = B[(np.abs(B[:, 0] - sx * x) < 0.006) & (B[:, 2] > 1.25) & (B[:, 2] < 1.42) & (np.abs(B[:, 1] - top[0, 1]) < 0.08)]
        if not len(s_):
            continue
        t_ = s_[s_[:, 2] > s_[:, 2].max() - 0.01]
        sh_line.append(np.array([sx * x, t_[:, 1].mean(), s_[:, 2].max() + OFF]))
    sh_line = np.array(sh_line)
    sh_line[1:] = smooth_line(sh_line[1:], 0)
    report_line("%s_ombro" % side, sh_line)
    lines["%s_ombro" % side] = sh_line
    fr_sh = sh[:, 0] if abs(V[sh[0, 0], 0]) > abs(V[sh[-1, 0], 0]) else sh[::-1, 0]
    bk_sh = sh[:, 1] if abs(V[sh[0, 1], 0]) > abs(V[sh[-1, 1], 0]) else sh[::-1, 1]
    for idx, sh_y, nm in ((fr_sh, -SIDE, "frente"), (bk_sh, SIDE, "costas")):
        P, _ = polyline_at(sh_line, edge_lengths(idx))
        P[:, 1] += sh_y
        claim(idx, P, "%s ombro %s" % (side, nm))

# one pin per name, each vertex with its own path
by_name = {}
for v, n in owner.items():
    by_name.setdefault(n, []).append(v)
times = np.linspace(0, T_MOVE, N_WAY + 1)[1:]
pins = []
tv = np.array(sorted(targets))
TP = off_skin(np.array([targets[v] for v in tv]), OFF * 0.8)
for v, p in zip(tv, TP):
    targets[int(v)] = p
for n, idx in by_name.items():
    idx = np.array(sorted(idx))
    P0, P1 = V[idx], np.array([targets[v] for v in idx])
    way = []
    for k, t in enumerate(times):
        f = (k + 1) / N_WAY
        p = P0 + (P1 - P0) * f
        way.append((off_skin(p, CLEAR) if k < N_WAY - 1 else p).tolist())
    pins.append({"nome": n, "indices": idx.tolist(), "caminho_t": times.tolist(), "caminho": way,
                 "distancia_cm": {"media": round(float(np.linalg.norm(P1 - P0, axis=1).mean() * 100), 1),
                                  "max": round(float(np.linalg.norm(P1 - P0, axis=1).max() * 100), 1)}})

# checks: stretch of every garment edge between two pinned points at the targets
F = g["F"]
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
pinned = np.array([v in targets for v in range(len(V))])
both = E[pinned[E[:, 0]] & pinned[E[:, 1]]]
T = V.copy()
for v, p in targets.items():
    T[v] = p
st = np.linalg.norm(T[both[:, 0]] - T[both[:, 1]], axis=1) / np.linalg.norm(V[both[:, 0]] - V[both[:, 1]], axis=1) - 1
full = int(np.all(pinned[F], axis=1).sum())
sd_t, _ = signed(np.array([targets[v] for v in tv]))
# dense: the straight stretches between waypoints too (2026-11-29: one cut 1 mm into the right underarm)
sd_w = []
for p_ in pins:
    pts = [V[np.array(p_["indices"])]] + [np.array(w) for w in p_["caminho"]]
    for k in range(len(pts) - 1):
        for f in np.linspace(0, 1, 6):
            sd_w.append(signed(pts[k] + (pts[k + 1] - pts[k]) * f)[0])
sd_w = np.concatenate(sd_w)
check = {"anel": ring_info, "linhas_cm": line_len, "alvo_mais_perto_da_pele_cm": round(float(sd_t.min() * 100), 2), "caminho_mais_perto_da_pele_cm": round(float(sd_w.min() * 100), 2),
         "triangulos_todos_presos": full, "arestas_entre_alfinetes": int(len(both)), "esticadas_mais_de_8pct": int((st > 0.08).sum()),
         "esticamento_max_pct": round(float(st.max() * 100), 1), "comprimidas_mais_de_20pct": int((st < -0.2).sum())}

FPS = plan["fps"]
phases = ["costura"] * int(round(T_GRAVITY * FPS)) + ["assentar"] * int(round((T_END - T_GRAVITY) * FPS))
os.makedirs(OUT, exist_ok=True)
np.savez(os.path.join(OUT, "cibele_casaco.npz"), **{k: g[k] for k in g.files})
np.savez(os.path.join(OUT, "cibele_corpo.npz"), F=bd["F"], frames=np.repeat(B[None].astype(np.float32), len(phases), 0))
np.savez(os.path.join(OUT, "alinhavo_alvos.npz"), **lines)
json.dump({"fps": FPS, "fase_por_quadro": phases, "origem": "vestir_alinhavo_planejar.py", "entrada": ENT},
          open(os.path.join(OUT, "cibele_casaco_plano.json"), "w"), indent=1)
json.dump({"forca": 1.0, "t_mover": T_MOVE, "t_soltar": T_RELEASE, "tronco_x": round(float(trunk_x), 3),
           "checagem": check, "alfinetes": pins}, open(os.path.join(OUT, "cibele_casaco_alfinetes.json"), "w"), indent=1, ensure_ascii=False)
print("tronco_x %.3f" % trunk_x, check)
for p in pins:
    print("%-24s %3d pontos  move media %5.1f max %5.1f cm" % (p["nome"], len(p["indices"]), p["distancia_cm"]["media"], p["distancia_cm"]["max"]))
