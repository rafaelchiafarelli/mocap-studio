"""The sleeves' ends carried to the wrists by rigid pins, past the tucked hand (Rafael 2026-11-30; for
vestir_zozo_rodar.py --alfinetes --rigido).

With the sleeves rolled as cones (vestir_t_exportar.py --manga-cone), each sleeve's end is a closed ring of its own
length (the cuff edge + the seam gap, 26.4 cm, radius 4.2 cm), and the fingers reach 4.55 cm from the arm's axis: a
round ring cannot pass, and the solver will not stretch it past 8 %. Seen along the arm the hand is flat: the union
hull of all its sections is about 24.2 cm round. So each end:
  - from T_SHAPE0 to T_SHAPE1, still past the fingertips, takes the shape of that hull, offset until its round is the
    end's length times STRETCH (the seam's gap kept under the arm, the points in their order round the arm);
  - from T_SHAPE1 to T_MOVE, slides straight along the arm to x = WRIST_X keeping that shape;
  - is let go at T_RELEASE.

    python vestir_boca_planejar.py ENTRADA_DIR [--pulso-x 0.60] [--estica 1.04] [--tempos 0.4 0.7 1.4 1.5]

Writes ENTRADA_DIR/cibele_casaco_alfinetes.json (overwrites) and boca.json.
"""
import json, math, os, sys
import numpy as np
from scipy.spatial import ConvexHull

argv = sys.argv[1:]
ENT = argv[0]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
NAME = opt("--nome", "cibele", str)   # the character (file prefix); 2026-11-30: was fixed to cibele
WRIST_X, STRETCH = opt("--pulso-x", 0.60), opt("--estica", 1.04)
T = [float(argv[argv.index("--tempos") + 1 + i]) for i in range(4)] if "--tempos" in argv else [0.4, 0.7, 1.4, 1.5]
N_SLIDE = 8

g = np.load(os.path.join(ENT, NAME + "_casaco.npz"))
bd = np.load(os.path.join(ENT, NAME + "_corpo.npz"))
V, P, FL = g["V"], g["piece"], g["flat_cm"]
names, sn = list(g["piece_names"]), [str(s) for s in g["seam_names"]]
B = bd["frames"][0].astype(np.float64)
pins, info = [], {}
for side, sx in (("L", 1.0), ("R", -1.0)):
    sl = np.where(P == names.index("Manga_" + side))[0]
    under = g["seam_%d" % sn.index("Manga_%s.under_front + Manga_%s.under_back" % (side, side))]
    c_front, c_back = under[0, 0], under[0, 1]
    xm = np.abs(V[sl, 0]).max()
    end = sl[np.abs(V[sl, 0]) > xm - 0.012]
    d = FL[c_back] - FL[c_front]
    end = end[np.argsort((FL[end] - FL[c_front]) @ d)]
    seg = np.linalg.norm(np.diff(V[end], axis=0), axis=1)
    L_edge = float(np.sum(np.linalg.norm(np.diff(FL[end], axis=0), axis=1))) / 100
    gap = float(np.linalg.norm(V[c_front] - V[c_back]))
    s_edge = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(FL[end], axis=0), axis=1))]) / 100
    # the hand's union hull (from the wrist out), in (y, z)
    H = B[(sx * B[:, 0] > WRIST_X) & (B[:, 2] > 1.1)][:, 1:]
    hull = H[ConvexHull(H).vertices]
    c = hull.mean(0)
    per_hull = float(np.linalg.norm(np.roll(hull, -1, 0) - hull, axis=1).sum())
    target_len = (L_edge + gap) * STRETCH
    off = (target_len - per_hull) / (2 * math.pi)
    ang = np.linspace(0, 2 * math.pi, 721)[:-1]
    dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
    curve = c + dirs * (np.array([((hull - c) @ u).max() for u in dirs]) + off)[:, None]
    # start under the arm, turn the way the end goes now (front corner -> back corner)
    k0 = int(np.argmin(curve[:, 1]))
    cur_ang = np.unwrap(np.arctan2(V[end, 2] - c[1], V[end, 1] - c[0]))
    turn = 1 if cur_ang[-1] > cur_ang[0] else -1
    order = (k0 + turn * np.arange(len(curve))) % len(curve)
    C = curve[order]
    C = np.vstack([C, C[:1]])
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    s_on = (gap / 2 + s_edge) * STRETCH * cum[-1] / target_len      # the gap split either side of the bottom
    YZ = np.stack([np.interp(s_on, cum, C[:, 0]), np.interp(s_on, cum, C[:, 1])], 1)
    shaped = np.column_stack([V[end, 0], YZ])                          # at the end's own x, past the fingertips
    if "--so-desliza" in argv:      # the start already has the hand's shape (vestir_ajuste_inicio.py --mao-forma)
        shaped = V[end].copy()
    times, way = [T[1]], [shaped]
    for k in range(1, N_SLIDE + 1):
        p = shaped.copy()
        p[:, 0] = V[end, 0] + (sx * WRIST_X - V[end, 0]) * k / N_SLIDE
        times.append(T[1] + (T[2] - T[1]) * k / N_SLIDE)
        way.append(p)
    # the first stretch (T[0] -> T[1]) is the reshape; vestir_zozo_rodar.py starts each path at 0: hold until T[0]
    times = [T[0]] + times
    way = [V[end].copy()] + way
    pins.append({"nome": "%s boca" % side, "indices": end.tolist(), "caminho_t": times, "caminho": [w.tolist() for w in way]})
    tips = B[sx * B[:, 0] > 0.55]
    info[side] = {"pontos": len(end), "boca_cm": round((L_edge + gap) * 100, 1), "casco_da_mao_cm": round(per_hull * 100, 1),
                  "folga_cm": round(off * 100, 2), "x_inicio": round(float(V[end, 0].mean()), 3), "x_pulso": sx * WRIST_X,
                  "pontas_dos_dedos_x": round(float(np.abs(tips[:, 0]).max()), 3)}
json.dump({"forca": 1.0, "t_mover": T[2], "t_soltar": T[3], "alfinetes": pins}, open(os.path.join(ENT, NAME + "_casaco_alfinetes.json"), "w"), indent=1)
json.dump(info, open(os.path.join(ENT, "boca.json"), "w"), indent=1)
print(json.dumps(info, indent=1))
