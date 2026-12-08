"""The ARADEFE PUNHO (ribbed cuff) on each sleeve, as an elastic band (Rafael, 2026-11-30: the G sleeve is 18 cm
longer than Cibele's arm on purpose, "the jacket sleeve should wrinkle", and the cuff holds it at the wrist).

The PUNHO in ARD-030.plt (paths 21 and 35; sizes nested): 13.0 cm one way in every size (cut height, folded in two),
18.4 / 19.8 / 21.2 / 22.6 cm the other way for P / M / G / GG (the round). Size G sewn: 21.2 - 1 cm of seam allowance
= ROUND cm round, about HEIGHT cm tall folded. Here it is one layer:
  - a closed tube round the wrist, from WRIST_X (elbow side) to WRIST_X + HEIGHT, coaxial with the wrist;
  - it starts loose, its round equal to the sleeve's end (so the seam is length for length), which keeps it about
    1.5 cm inside the rolled sleeve and clear of the hand;
  - its elbow-side edge is stitched to the sleeve's end edge by arc length, starting under the arm, where the
    sleeve's own underarm seam closes;
  - vestir_zozo_rodar.py --punhos shrinks it along its round (shrink-x, a UV along the round, strain limit 0, as the
    waistband test of 2026-11-29) from 1 to ROUND / sleeve end between T_SHRINK0 and T_SHRINK1.

    python vestir_punho.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--volta 20.2] [--altura 6] [--pulso-x 0.57]
        [--encolhe 1.0 2.0]

Copies ENTRADA_DIR's garment, body and plan, and writes cibele_casaco_punhos.npz and punhos.json.
"""
import json, math, os, shutil, sys
import igl
import numpy as np

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
ROUND, HEIGHT, WRIST_X = opt("--volta", 20.2) / 100, opt("--altura", 6.0) / 100, opt("--pulso-x", 0.57)
T_SHRINK = [float(argv[argv.index("--encolhe") + 1]), float(argv[argv.index("--encolhe") + 2])] if "--encolhe" in argv else [1.0, 2.0]

g = np.load(os.path.join(ENT, "cibele_casaco.npz"))
bd = np.load(os.path.join(ENT, "cibele_corpo.npz"))
V, P, FL = g["V"], g["piece"], g["flat_cm"]
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)
names, seam_names = list(g["piece_names"]), [str(s) for s in g["seam_names"]]
out = {}
info = {}
for side, sx in (("R", -1.0), ("L", 1.0)):
    sleeve = np.where(P == names.index("Manga_%s" % side))[0]
    under = g["seam_%d" % seam_names.index("Manga_%s.under_front + Manga_%s.under_back" % (side, side))]
    c_front, c_back = under[0, 0], under[0, 1]                      # the cuff's corners
    # the sleeve's end edge: its points at the far end, ordered along the flat pattern from front to back corner
    xmax = np.abs(V[sleeve, 0]).max()
    end = sleeve[np.abs(V[sleeve, 0]) > xmax - 0.012]
    d = FL[c_back] - FL[c_front]
    end = end[np.argsort((FL[end] - FL[c_front]) @ d)]
    assert end[0] == c_front and end[-1] == c_back, "cuff corners not at the ends of the sleeve's end edge"
    seg = np.linalg.norm(np.diff(V[end], axis=0), axis=1)
    L_end = seg.sum()
    frac = np.concatenate([[0], np.cumsum(seg)]) / L_end
    # wrist axis: centre of a thick slice at WRIST_X
    w = B[(np.abs(B[:, 0] - sx * WRIST_X) < 0.015) & (B[:, 2] > 1.1)]
    c = np.array([w[:, 1].mean(), w[:, 2].mean()])
    # which way round the sleeve's end goes (front corner -> back corner) about the arm, seen in (y, z)
    ang = np.unwrap(np.arctan2(V[end, 2] - c[1], V[end, 1] - c[0]))
    turn = np.sign(ang[-1] - ang[0]) or 1.0
    # the band: n_round x n_h grid, closed round; its round starts under the arm (angle -90 deg)
    n_round = 4 * (len(end) - 1)
    n_h = max(2, int(round(HEIGHT / 0.015)))
    r = L_end / (2 * math.pi)
    a0 = -math.pi / 2
    Vb, UVv = [], []
    for j in range(n_h + 1):
        x = sx * (WRIST_X + HEIGHT * j / n_h)
        for i in range(n_round):
            a = a0 + turn * 2 * math.pi * i / n_round
            Vb.append([x, c[0] + r * math.cos(a), c[1] + r * math.sin(a)])
            UVv.append([L_end * i / n_round, HEIGHT * j / n_h])
    Vb = np.array(Vb)
    Fb, UVf = [], []
    for j in range(n_h):
        for i in range(n_round):
            i1 = (i + 1) % n_round
            a, b, cc, dd = j * n_round + i, j * n_round + i1, (j + 1) * n_round + i1, (j + 1) * n_round + i
            ua = np.array(UVv)
            u_b = L_end * (i + 1) / n_round          # the seam column gets u = L_end, not 0
            uvq = {a: ua[a], b: [u_b, ua[b][1]], cc: [u_b, ua[cc][1]], dd: ua[dd]}
            for tri in ((a, b, cc), (a, cc, dd)):
                Fb.append(tri)
                UVf.append(np.array([uvq[t] for t in tri], dtype=np.float32))
    Fb = np.array(Fb, dtype=np.int64)
    # faces outwards (away from the wrist axis)
    cen = Vb[Fb].mean(1)
    nrm = np.cross(Vb[Fb[:, 1]] - Vb[Fb[:, 0]], Vb[Fb[:, 2]] - Vb[Fb[:, 0]])
    radial = cen.copy()
    radial[:, 0] = 0
    radial[:, 1:] -= c
    flip = (nrm * radial).sum(1) < 0
    Fb[flip] = Fb[flip][:, ::-1]
    for k in np.where(flip)[0]:
        UVf[k] = UVf[k][::-1]
    # stitches: each sleeve-end point to the band's elbow-side ring at its arc fraction
    ring_idx = np.round(frac * n_round).astype(int) % n_round
    cross = np.column_stack([ring_idx, end])
    sd = igl.signed_distance(np.ascontiguousarray(Vb), B, BF)[0]
    out["punho_%s_V" % side] = Vb
    out["punho_%s_F" % side] = Fb
    out["punho_%s_uv" % side] = np.array(UVf)
    out["punho_%s_costura" % side] = cross
    out["punho_%s_encolhe" % side] = np.array([ROUND / L_end])
    info[side] = {"volta_inicial_cm": round(L_end * 100, 1), "volta_final_cm": round(ROUND * 100, 1),
                  "encolhe": round(ROUND / L_end, 3), "raio_inicial_cm": round(r * 100, 1),
                  "x": [round(sx * WRIST_X, 3), round(sx * (WRIST_X + HEIGHT), 3)],
                  "pele_min_cm": round(float(sd.min() * 100), 2),
                  "distancia_manga_ao_punho_cm": round(float(np.linalg.norm(V[end] - Vb[ring_idx], axis=1).mean() * 100), 1)}
out["encolhe_t"] = np.array(T_SHRINK)
os.makedirs(OUT, exist_ok=True)
for fn in ("cibele_casaco.npz", "cibele_corpo.npz", "cibele_casaco_plano.json"):
    shutil.copy(os.path.join(ENT, fn), os.path.join(OUT, fn))
np.savez(os.path.join(OUT, "cibele_casaco_punhos.npz"), **out)
json.dump(info, open(os.path.join(OUT, "punhos.json"), "w"), indent=1)
print(json.dumps(info, indent=1))
