"""Rafael's fences (2026-11-30): small guides that make "a path for the cloth to follow into place" while the seams
close, then let go. Not pins: the stitches still pull, the fences only block the wrong way.

Built for vestir_t_exportar.py's start (the G jacket rolled round the T-posed Cibele), each side:
  - shoulder: a thin vertical wall standing on the shoulder's top along the shoulder seam's line (x from NECK_X to
    SHOULDER_X), from GAP above the skin to SH_H above it. The front edge comes from the front and the back edge from
    behind; neither can run past the other (2026-11-29: the right shoulder's front edge overran the back's and locked
    8 cm open);
  - arm and armpit: a wall hanging under the arm along its underside, from the armpit (the trunk's side) to the
    sleeve's end past the wrist, from GAP under the skin down to ARM_H. The sleeve's two edges meet under the arm,
    one each side of it; the cuff closes under the hand.
Each wall is a strip of triangles about RES apart. Triangles within GAP of the skin or of the cloth's start are cut
out (the solver refuses a start where anything touches). vestir_zozo_rodar.py --cercas pins them in place, friction
0, colliding only until the sewing phase ends.

    python vestir_cercas.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--res 1.0] [--folga 0.5] [--ombro-altura 6] [--braco-altura 4]

Copies ENTRADA_DIR's garment, body and plan, and writes cibele_casaco_cercas.npz (cerca_i_V, cerca_i_F, names) and
cercas.json (sizes, triangles cut).
"""
import json, os, shutil, sys
import igl
import numpy as np
from scipy.spatial import cKDTree

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
RES, GAP = opt("--res", 1.0) / 100, opt("--folga", 0.5) / 100
SKIN_GAP = opt("--pele", 0.3) / 100   # 2026-11-30: 1 cm under the fence let the cloth slide under it
SH_H, ARM_H = opt("--ombro-altura", 6.0) / 100, opt("--braco-altura", 4.0) / 100
NECK_X, SHOULDER_X = 0.08, 0.19
# which fences: ombro (shoulder walls), braco (under the arm), empurra (the hand-shaped ring pushing the sleeve's end
# to the wrist), cotovelo (the elbow ring); default as on 2026-11-30 morning: ombro,braco,empurra
KINDS = (argv[argv.index("--pecas") + 1] if "--pecas" in argv else "ombro,braco,empurra").split(",")
# each fence's motion: a list of ops {"tipo": "mover"|"escala", ...}, times in s (vestir_zozo_rodar.py applies them)
T_GRIP, T_PUSH, T_OPEN, T_LEAVE = 0.4, 1.4, 1.7, 2.0
ops = {}

g = np.load(os.path.join(ENT, "cibele_casaco.npz"))
bd = np.load(os.path.join(ENT, "cibele_corpo.npz"))
V, P = g["V"], g["piece"]
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
cloth = cKDTree(V)


def smooth(a, w=5):
    a = np.asarray(a, dtype=np.float64)
    return np.convolve(np.pad(a, w // 2, mode="edge"), np.ones(w) / w, mode="valid")


def wall(xs, ys, z_top, z_bottom):
    """A vertical strip over the line (xs, ys), from z_top[i] down to z_bottom[i], rows about RES apart."""
    n_rows = max(2, int(np.ceil(np.max(np.abs(z_top - z_bottom)) / RES)) + 1)
    Vw, Fw = [], []
    for i, (x, y, zt, zb) in enumerate(zip(xs, ys, z_top, z_bottom)):
        for r in range(n_rows):
            Vw.append([x, y, zt + (zb - zt) * r / (n_rows - 1)])
    for i in range(len(xs) - 1):
        for r in range(n_rows - 1):
            a, b = i * n_rows + r, (i + 1) * n_rows + r
            Fw += [[a, b, a + 1], [b, b + 1, a + 1]]
    return np.array(Vw), np.array(Fw, dtype=np.int64)


import trimesh

CLOTH_F = g["F"].astype(np.int64)


def edges_of(F_):
    return np.unique(np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1), axis=0)


def crossing(Va, Ea, mesh):
    """Which edges (Va[Ea]) pass through `mesh`: (edge ids, triangle ids)."""
    o = Va[Ea[:, 0]]
    d = Va[Ea[:, 1]] - o
    L = np.linalg.norm(d, axis=1)
    ti, ri, loc = mesh.ray.intersects_id(o, d / L[:, None], multiple_hits=True, return_locations=True)
    hit = np.linalg.norm(loc - o[ri], axis=1) <= L[ri] + 1e-9
    return ri[hit], ti[hit]


def trim(Vw, Fw):
    """Drop triangles touching or crossing the skin or the cloth's start, then unused vertices. 2026-11-30: a
    vertex-distance test alone left 24 fence triangles crossing cloth triangles between their points."""
    sd = igl.signed_distance(np.ascontiguousarray(Vw), B, BF)[0]
    dcl = np.sqrt(igl.point_mesh_squared_distance(np.ascontiguousarray(Vw), V.astype(np.float64), CLOTH_F)[0])
    ok_v = (sd > SKIN_GAP * 0.8) & (dcl > GAP)
    keep = ok_v[Fw].all(1)
    fence = trimesh.Trimesh(Vw, Fw, process=False)
    for Vo, Fo in ((V.astype(np.float64), CLOTH_F), (B, BF)):
        other = trimesh.Trimesh(Vo, Fo, process=False)
        _, t = crossing(Vo, edges_of(Fo), fence)          # their edges through the fence
        keep[np.unique(t)] = False
        Ew = edges_of(Fw)
        e, _ = crossing(Vw, Ew, other)                       # the fence's edges through them
        bad_v = np.unique(Ew[e].ravel())
        keep &= ~np.isin(Fw, bad_v).any(1)
    F2 = Fw[keep]
    used = np.unique(F2)
    remap = -np.ones(len(Vw), dtype=np.int64)
    remap[used] = np.arange(len(used))
    return Vw[used], remap[F2], int((~keep).sum())


def section(x0, zmin=1.1, zmax=1.45):
    return B[(np.abs(B[:, 0] - x0) < 0.006) & (B[:, 2] > zmin) & (B[:, 2] < zmax)]


trunk_x = max(x for x in np.arange(0.10, 0.25, 0.005) if len(B[(np.abs(B[:, 0] - x) < 0.004) & (B[:, 2] < 1.0) & (B[:, 2] > 0.9)]))
fences, info = [], {}
for side, sx in (("R", -1.0), ("L", 1.0)):
    sleeve = P == list(g["piece_names"]).index("Manga_%s" % side)
    # --- shoulder ---
    xs, ys, zs = [], [], []
    for x in np.arange(NECK_X, SHOULDER_X + 1e-6, RES):
        s_ = B[(np.abs(B[:, 0] - sx * x) < 0.006) & (B[:, 2] > 1.25) & (B[:, 2] < 1.42) & (np.abs(B[:, 1]) < 0.10)]
        if not len(s_):
            continue
        top = s_[s_[:, 2] > s_[:, 2].max() - 0.01]
        xs.append(sx * x), ys.append(top[:, 1].mean()), zs.append(s_[:, 2].max())
    ys, zs = smooth(ys), smooth(zs)
    Vw, Fw = wall(np.array(xs), ys, zs + SH_H, zs + SKIN_GAP)
    Vw, Fw, cut = trim(Vw, Fw)
    if "ombro" in KINDS:
        fences.append(("%s_ombro" % side, Vw, Fw))
        # leaves straight up once the seams are guided (collision windows do nothing in this ZOZO build)
        ops[len(fences) - 1] = [{"tipo": "mover", "delta": [0.0, 0.0, 0.5], "t0": T_OPEN, "t1": T_LEAVE}]
    info["%s_ombro" % side] = {"incluida": "ombro" in KINDS, "triangulos": len(Fw), "cortados": cut, "x": [round(min(xs), 3), round(max(xs), 3)]}
    # --- arm, armpit to the sleeve's end ---
    x_end = np.abs(V[sleeve, 0]).max()
    xs, ys, zs = [], [], []
    for x in np.arange(trunk_x, x_end + 1e-6, RES):
        s_ = section(sx * min(x, np.abs(B[:, 0]).max() - 0.005))
        if not len(s_):
            continue
        low = s_[s_[:, 2] < s_[:, 2].min() + 0.01]
        xs.append(sx * x), ys.append(low[:, 1].mean()), zs.append(s_[:, 2].min())
    ys, zs = smooth(ys, 7), smooth(zs, 7)
    Vw, Fw = wall(np.array(xs), ys, zs - SKIN_GAP, zs - ARM_H)
    Vw, Fw, cut = trim(Vw, Fw)
    if "braco" in KINDS:
        fences.append(("%s_braco" % side, Vw, Fw))
        ops[len(fences) - 1] = [{"tipo": "mover", "delta": [0.0, 0.0, -0.5], "t0": T_OPEN, "t1": T_LEAVE}]
    info["%s_braco" % side] = {"incluida": "braco" in KINDS, "triangulos": len(Fw), "cortados": cut, "x": [round(min(np.abs(xs)), 3), round(max(np.abs(xs)), 3)]}

# --- wrist ring (Rafael, 2026-11-30: "the end of the sleeve has to end at the wrists ... otherwise the hand will
# cross the sewing"): a flat ring across the arm whose hole is the hand's outline seen along the arm (+ GAP), so the
# hand passes through it and the rest catches the sleeve's end (37 cm round, the PUNHO piece is left out; the hand
# reaches 8.5 cm from the wrist's centre, the sleeve's end 7.5 cm, so a round hole would let the sleeve through).
# It starts just past the sleeve's end and moves to the wrist (the arm's narrowest section past the elbow) while the
# seams close, then stops colliding with the other fences.
from scipy.spatial import ConvexHull
moves = {}
if "empurra" in KINDS or "cotovelo" in KINDS:
    for side, sx in (("R", -1.0), ("L", 1.0)):
        sleeve = P == list(g["piece_names"]).index("Manga_%s" % side)
        # the wrist: the narrowest section in the 8 cm before the hand widens (2026-11-30: a search from the elbow
        # took a thin section mid-forearm, x 0.53)
        widths = {round(x, 3): np.ptp(section(sx * x)[:, 1]) for x in np.arange(0.45, 0.75, 0.01) if len(section(sx * x))}
        hand_x = min(x for x, wd in widths.items() if x > 0.5 and wd > 1.4 * np.median([widths[k] for k in widths if k < x]))
        # 3 cm before the hand, centre from a thick slice (the forearm's mesh is coarse: 2-3 points per 1 cm slice)
        wrist_x = opt("--pulso-x", hand_x - 0.03)   # 2026-11-30: with the thumb tucked the detector moved to 0.65; 0.60 measured open
        w = B[(np.abs(B[:, 0] - sx * wrist_x) < 0.015) & (B[:, 2] > 1.1)]
        c = np.array([w[:, 1].mean(), w[:, 2].mean()])
        hand = B[(sx * B[:, 0] > wrist_x) & (B[:, 2] > 1.1)][:, 1:]
        hull = hand[ConvexHull(hand).vertices]
        ang = np.linspace(-np.pi, np.pi, 49)[:-1]
        dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
        r_in = np.array([((hull - c) @ u).max() for u in dirs]) + GAP
        r_out = np.full_like(r_in, max(r_in.max(), 0.08) + 0.04)
        x0 = sx * (np.abs(V[sleeve, 0]).max() + 0.01)
        Vr, Fr = [], []
        for k, (u, a, b_) in enumerate(zip(dirs, r_in, r_out)):
            Vr.append([x0, *(c + u * a)])
            Vr.append([x0, *(c + u * b_)])
        n = len(dirs)
        for k in range(n):
            i0, o0, i1, o1 = 2 * k, 2 * k + 1, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1
            Fr += [[i0, o0, i1], [o0, o1, i1]]
        Vr, Fr = np.array(Vr), np.array(Fr, dtype=np.int64)
        if "empurra" in KINDS:
            fences.append(("%s_punho" % side, Vr, Fr))
            # pushes the sleeve's end to the wrist, then opens wide and leaves past the hand, before T to A
            # scale centres given explicitly (2026-11-30: ZOZO scaled about the origin, not the centroid, and dragged
            # the elbow ring from x 0.44 to 0.23)
            ops[len(fences) - 1] = [{"tipo": "mover", "delta": [sx * wrist_x - x0, 0.0, 0.0], "t0": T_GRIP, "t1": T_PUSH},
                                    {"tipo": "escala", "fator": 3.0, "t0": T_PUSH, "t1": T_OPEN, "centro": [sx * wrist_x, float(c[0]), float(c[1])]},
                                    {"tipo": "mover", "delta": [sx * 1.2, 0.0, 0.0], "t0": T_OPEN, "t1": T_LEAVE}]
        # --- elbow ring (Rafael, 2026-11-30: "make an elbow band", a guide): a round ring outside the sleeve at the
        # elbow that closes onto the arm (GAP_E off the skin) before the push, so the sleeve's gathers stack against
        # it between elbow and wrist; then it opens and leaves past the hand like the pusher
        if "cotovelo" in KINDS:
            shoulder_x = 0.185
            elbow_x = shoulder_x + 0.55 * (wrist_x - shoulder_x)
            we = B[(np.abs(B[:, 0] - sx * elbow_x) < 0.015) & (B[:, 2] > 1.1)]
            ce = np.array([we[:, 1].mean(), we[:, 2].mean()])
            r_skin = np.linalg.norm(we[:, 1:] - ce, axis=1).max()
            tube = V[sleeve & (np.abs(V[:, 0] - sx * elbow_x) < 0.012)]
            r_tube = np.linalg.norm(tube[:, 1:] - ce, axis=1).max()
            r0, width = r_tube + 0.01, 0.03
            Ve, Fe = [], []
            for u in dirs:
                Ve.append([sx * elbow_x, *(ce + u * r0)])
                Ve.append([sx * elbow_x, *(ce + u * (r0 + width))])
            for k in range(n):
                i0, o0, i1, o1 = 2 * k, 2 * k + 1, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1
                Fe += [[i0, o0, i1], [o0, o1, i1]]
            Ve, Fe = np.array(Ve), np.array(Fe, dtype=np.int64)
            Ve, Fe, cut_e = trim(Ve, Fe)
            grip = (r_skin + 0.008) / r0
            fences.append(("%s_cotovelo" % side, Ve, Fe))
            ec = [sx * elbow_x, float(ce[0]), float(ce[1])]
            ops[len(fences) - 1] = [{"tipo": "escala", "fator": grip, "t0": 0.0, "t1": T_GRIP, "centro": ec},
                                    {"tipo": "escala", "fator": 4.0, "t0": T_PUSH, "t1": T_OPEN, "centro": ec},
                                    {"tipo": "mover", "delta": [sx * 1.2, 0.0, 0.0], "t0": T_OPEN, "t1": T_LEAVE}]
            info["%s_cotovelo" % side] = {"x": round(float(sx * elbow_x), 3), "raio_pele_cm": round(float(r_skin * 100), 1),
                                          "raio_manga_cm": round(float(r_tube * 100), 1), "raio_inicial_cm": round(float(r0 * 100), 1),
                                          "fecha_para_cm": round(float(r0 * grip * 100), 1), "cortados": cut_e}
        info["%s_punho" % side] = {"triangulos": len(Fr), "x_inicio": round(float(x0), 3), "x_pulso": round(float(sx * wrist_x), 3), "x_mao": round(float(sx * hand_x), 3),
                                   "furo_raio_cm": [round(float(r_in.min() * 100), 1), round(float(r_in.max() * 100), 1)],
                                   "anel_raio_cm": round(float(r_out[0] * 100), 1)}

os.makedirs(OUT, exist_ok=True)
for fn in ("cibele_casaco.npz", "cibele_corpo.npz", "cibele_casaco_plano.json"):
    shutil.copy(os.path.join(ENT, fn), os.path.join(OUT, fn))
np.savez(os.path.join(OUT, "cibele_casaco_cercas.npz"), names=np.array([n for n, _, _ in fences]),
         **{"cerca_%d_V" % i: v for i, (_, v, _) in enumerate(fences)}, **{"cerca_%d_F" % i: f for i, (_, _, f) in enumerate(fences)},
         **{"cerca_%d_ops" % i: np.array(json.dumps(o)) for i, o in ops.items()})
json.dump({"pecas": KINDS, "tempos_s": {"agarra": T_GRIP, "empurra": T_PUSH, "abre": T_OPEN, "sai": T_LEAVE}, "tronco_x": round(float(trunk_x), 3), "folga_cm": GAP * 100, "cercas": info}, open(os.path.join(OUT, "cercas.json"), "w"), indent=1)
print(json.dumps(info, indent=1))
