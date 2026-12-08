"""Where the cloth gets caught (Rafael 2026-11-30: "a simulação não consegue falar qual é a parte do pano que prendeu
em qual parte do corpo ... tenho quase certeza que ou é embaixo do braço ou é na virilha"). ZOZO stops with
"object 0 is caught by the pinned vertices of object 1" and no place. Over a run's saved frames this reports:

  - armpit pinch: cloth points closer than D to an arm AND to the trunk on the same side at once;
  - groin pinch: cloth points closer than D to both thighs at once;
  - interpenetration: cloth points inside the body (signed distance < 0), by the body part nearest them;
  - the tightest gap: for each pinched point, the sum of its two distances (the room the cloth has).

Body parts are labelled once, on the first frame (the dressing pose: arms in T, legs apart), and follow the body's
vertex numbers through the motion: arms |x| > ARM_X above ARM_Z, thighs under the body's crotch (its lowest point
near x = 0), split by the sign of x, the trunk the rest.

    python vestir_prende.py ENTRADA_DIR SAIDA_NPZ NAME [--ultimos 20] [--d 1.0] [--json OUT.json]
"""
import json, os, sys
import igl
import numpy as np
from scipy.spatial import cKDTree

argv = sys.argv[1:]
ENT, SAI, NAME = argv[:3]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
LAST, D = opt("--ultimos", 20, int), opt("--d", 1.0, float) / 100
ARM_X, ARM_Z = 0.17, 1.10

bd = np.load(os.path.join(ENT, "%s_corpo.npz" % NAME))
BF, BFR = bd["F"].astype(np.int64), bd["frames"]
res = np.load(SAI)
CF = res["frames"]
n = len(CF)
B0 = BFR[0]
near_mid = B0[(np.abs(B0[:, 0]) < 0.015) & (B0[:, 2] > 0.5) & (B0[:, 2] < 1.1)]
z_crotch = float(near_mid[:, 2].min())
part = np.full(len(B0), "tronco", dtype=object)
part[(B0[:, 0] > ARM_X) & (B0[:, 2] > ARM_Z)] = "braco_L"
part[(B0[:, 0] < -ARM_X) & (B0[:, 2] > ARM_Z)] = "braco_R"
part[(B0[:, 2] < z_crotch) & (B0[:, 0] >= 0)] = "coxa_L"
part[(B0[:, 2] < z_crotch) & (B0[:, 0] < 0)] = "coxa_R"
idx = {p: np.where(part == p)[0] for p in ("braco_L", "braco_R", "tronco", "coxa_L", "coxa_R")}
rec = {"gancho_do_corpo_z": round(z_crotch, 3), "quadros_salvos": n, "d_cm": D * 100, "quadros": {}}
print("body crotch z %.3f; parts: %s" % (z_crotch, {k: len(v) for k, v in idx.items()}))
print("frame | axila L: pts / folga min cm | axila R | virilha: pts / folga min | dentro do corpo (por parte)")
for k in range(max(0, n - LAST), n):
    B, C = BFR[k].astype(np.float64), CF[k].astype(np.float64)
    dist = {p: cKDTree(B[i]).query(C)[0] for p, i in idx.items()}
    row = {}
    for name_, a, b in (("axila_L", "braco_L", "tronco"), ("axila_R", "braco_R", "tronco"), ("virilha", "coxa_L", "coxa_R")):
        m = (dist[a] < D) & (dist[b] < D)
        room = dist[a][m] + dist[b][m]
        row[name_] = {"pontos": int(m.sum()), "folga_min_cm": round(float(room.min() * 100), 2) if m.any() else None,
                      "onde": np.round(C[m][np.argmin(room)], 3).tolist() if m.any() else None}
    sd, fi, _ = igl.signed_distance(np.ascontiguousarray(C), B, BF)[:3]
    inside = sd < 0
    parts_in = {}
    if inside.any():
        nearest_part = part[BF[fi[inside], 0]]
        for p_ in np.unique(nearest_part):
            sel = nearest_part == p_
            parts_in[p_] = {"pontos": int(sel.sum()), "fundo_mm": round(float(-sd[inside][sel].min() * 1000), 1)}
    row["dentro_do_corpo"] = parts_in
    rec["quadros"][k] = row
    f = lambda r: "%3d / %s" % (r["pontos"], "-" if r["folga_min_cm"] is None else "%.2f" % r["folga_min_cm"])
    print("%5d | %s | %s | %s | %s" % (k, f(row["axila_L"]), f(row["axila_R"]), f(row["virilha"]),
                                      {p_: "%d pts, %.1f mm" % (v["pontos"], v["fundo_mm"]) for p_, v in parts_in.items()} or "-"))
last = rec["quadros"][n - 1]
print("last frame %d, the tightest places:" % (n - 1))
for name_ in ("axila_L", "axila_R", "virilha"):
    print("   %-8s %s" % (name_, last[name_]))
if "--json" in argv:
    json.dump(rec, open(opt("--json", ""), "w"), indent=1, ensure_ascii=False)
