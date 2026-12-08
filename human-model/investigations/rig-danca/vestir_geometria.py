"""Rafael (2026-11-29, late night): "move the cloth to the pin before the simulation", done as geometry, not physics.

ZOZO's rigid pins could not yield: every conflict with the body or other cloth killed the solve. So here each piece
is deformed as-rigid-as-possible (libigl ARAP) with its seam edges held on the lines vestir_alinhavo_planejar.py
drew on the T-posed body; their targets are each pin path's last waypoint. Then:
  - points closer than CLEAR to the skin (true signed distance) are pushed out to CLEAR, held, and ARAP is solved
    again, up to N_PUSH rounds;
  - stretch is measured against the starting geometry (the pieces rolled isometrically from the flat pattern,
    <= 0.4 % off it). ZOZO takes the start as the rest shape, so what is measured here becomes the cloth's rest.
Writes SAIDA_ENTRADA_DIR for vestir_zozo_rodar.py with the deformed garment and NO pins (the stitches close the
3 mm partner gaps): phase "costura" (no gravity) then "assentar".

    python vestir_geometria.py PLANO_DIR SAIDA_ENTRADA_DIR [--folga 0.8] [--rodadas 4] [--iter 60]
        [--costura 1.0] [--assentar 1.5]

PLANO_DIR is vestir_alinhavo_planejar.py's output (cibele_casaco.npz, cibele_corpo.npz, cibele_casaco_alfinetes.json).
"""
import json, os, sys
import igl
import numpy as np

argv = sys.argv[1:]
PLAN, OUT = argv[:2]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
CLEAR, N_PUSH, ITER = opt("--folga", 0.8) / 100, opt("--rodadas", 4, int), opt("--iter", 60, int)
STEP = opt("--passo", 0.4) / 100
T_SEW, T_SETTLE = opt("--costura", 1.0), opt("--assentar", 1.5)

g = np.load(os.path.join(PLAN, "cibele_casaco.npz"))
bd = np.load(os.path.join(PLAN, "cibele_corpo.npz"))
pj = json.load(open(os.path.join(PLAN, "cibele_casaco_alfinetes.json")))
V, F, P = g["V"].astype(np.float64), g["F"].astype(np.int64), g["piece"]
B, BF = bd["frames"][0].astype(np.float64), bd["F"].astype(np.int64)

target = {}
ONLY = argv[argv.index("--so") + 1].split(",") if "--so" in argv else None   # e.g. --so ombro: only those lines
for pn in pj["alfinetes"]:
    if ONLY and not any(w in pn["nome"] for w in ONLY):
        continue
    for v, p in zip(pn["indices"], pn["caminho"][-1]):
        target[int(v)] = np.asarray(p)


def signed(p):
    out = igl.signed_distance(np.ascontiguousarray(p), B, BF)
    return out[0], out[2]


def arap(Vp, Fp, b, bc, U0):
    data = igl.ARAPData()
    data.max_iter = ITER
    igl.arap_precomputation(Vp, Fp, 3, b.astype(np.int32), data)
    return igl.arap_solve(bc, data, U0)


TRUNK_X = pj.get("tronco_x", 0.155)


def radial_out(Q):
    """Each point marched out from its arm's axis (|x| past the trunk, at arm height) or the trunk's vertical axis
    until CLEAR off the skin."""
    out = []
    for q in Q:
        if abs(q[0]) > TRUNK_X and q[2] > 1.1:
            sec = B[(np.abs(B[:, 0] - q[0]) < 0.006) & (B[:, 2] > 1.1)]
            c = np.array([q[0], *sec[:, 1:].mean(0)]) if len(sec) else q
            d = q - c
            d[0] = 0
        else:
            sec = B[(np.abs(B[:, 2] - q[2]) < 0.006) & (np.abs(B[:, 0]) < TRUNK_X)]
            c = np.array([0.0, sec[:, 1].mean() if len(sec) else 0.0, q[2]])
            d = q - c
            d[2] = 0
        d /= max(np.linalg.norm(d), 1e-9)
        p = q.copy()
        for _ in range(60):
            if signed(p[None])[0][0] >= CLEAR:
                break
            p = p + d * 0.003
        out.append(p)
    return np.array(out)


U = V.copy()
log = []
for piece in np.unique(P):
    vi = np.where(P == piece)[0]
    remap = -np.ones(len(V), dtype=np.int64)
    remap[vi] = np.arange(len(vi))
    Fp = remap[F[np.all(P[F] == piece, axis=1)]]
    Vp = V[vi]
    held = {int(remap[v]): p for v, p in target.items() if P[v] == piece}
    # --fixar-abaixo Z: the piece's points under Z held where they are, so only the top moves (2026-11-30: with only
    # the shoulder lines held, Kabsch turned the whole front 102 deg and opened the side seams 82 cm)
    if "--fixar-abaixo" in argv and held:
        z0 = float(argv[argv.index("--fixar-abaixo") + 1])
        for k in np.where(Vp[:, 2] < z0)[0]:
            held.setdefault(int(k), Vp[k].copy())
    if not held:          # a piece with no line: left where it is
        log.append({"peca": str(g["piece_names"][piece]), "pontos": len(vi), "presos_nas_linhas": 0})
        continue
    # first guess: the piece moved whole (turn + slide, Kabsch on its held points), then what is left spread
    # harmonically. 2026-11-29: with the harmonic spread alone the sleeves did not turn round the arm, 585 points
    # went inside it, and pushing them out stretched the sleeves 500 %
    b = np.array(sorted(held), dtype=np.int64)
    bc = np.array([held[k] for k in b])
    ca, cb_ = Vp[b].mean(0), bc.mean(0)
    Hm = (Vp[b] - ca).T @ (bc - cb_)
    Us, _, Vt = np.linalg.svd(Hm)
    Rm = Vt.T @ Us.T
    if np.linalg.det(Rm) < 0:
        Vt[-1] *= -1
        Rm = Vt.T @ Us.T
    Vr = (Vp - ca) @ Rm.T + cb_
    if "--sem-giro" in argv:     # no whole-piece move: the harmonic spread starts from where the piece is
        Rm, Vr = np.eye(3), Vp.copy()
    D = igl.harmonic(Vp, Fp, b, bc - Vr[b], 2) if len(b) else np.zeros_like(Vp)
    Up = arap(Vp, Fp, b, bc, Vr + D)
    rigid_deg = float(np.degrees(np.arccos(np.clip((np.trace(Rm) - 1) / 2, -1, 1))))
    b_lines = b.copy()
    pushed_total = 0
    inside0 = (signed(Up)[0] < 0).sum()
    for r in range(N_PUSH):
        sd, cp = signed(Up)
        bad = np.where(sd < CLEAR)[0]
        bad = bad[~np.isin(bad, b_lines)]          # pushed points may be pushed again; the seam lines stay
        if not len(bad):
            break
        # out along the limb's or the trunk's radius, not to the nearest skin (2026-11-29: a sleeve cutting through
        # the arm was pushed to the arm's far side and stretched 500 %)
        for k, p in zip(bad, radial_out(Up[bad])):
            step = p - Up[k]
            n_ = np.linalg.norm(step)
            if n_ > STEP:      # small steps, so ARAP spreads the push instead of tearing (2026-11-29: 456 %)
                p = Up[k] + step * STEP / n_
            held[int(k)] = p
        pushed_total += len(bad)
        b = np.array(sorted(held), dtype=np.int64)
        bc = np.array([held[k] for k in b])
        Up = arap(Vp, Fp, b, bc, Up)
    U[vi] = Up
    log.append({"peca": str(g["piece_names"][piece]), "pontos": len(vi), "presos_nas_linhas": int(sum(P[v] == piece for v in target)),
                "empurrados_para_fora": pushed_total,
                "giro_inteiro_graus": round(rigid_deg, 1), "dentro_antes_de_empurrar": int(inside0)})

# checks
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
st = np.linalg.norm(U[E[:, 0]] - U[E[:, 1]], axis=1) / np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) - 1
sd, _ = signed(U)
seams = [g["seam_%d" % i] for i in range(len(g["seam_names"]))]
gaps = np.concatenate([np.linalg.norm(U[s[:, 0]] - U[s[:, 1]], axis=1) for s in seams]) * 100
ten, com = st[st > 0], -st[st < 0]
pct = lambda x, q: round(float(np.percentile(x, q) * 100), 2) if len(x) else 0.0
rec = {"pecas": log,
       "esticamento_pct": {"p50": pct(ten, 50), "p95": pct(ten, 95), "p99": pct(ten, 99), "max": round(float(st.max() * 100), 1),
                           "arestas_acima_de_3pct": int((st > 0.03).sum()), "acima_de_8pct": int((st > 0.08).sum()), "arestas": len(st)},
       "compressao_pct": {"p50": pct(com, 50), "p95": pct(com, 95), "max": round(float(-st.min() * 100), 1)},
       "pele_cm": {"min": round(float(sd.min() * 100), 2), "pontos_dentro": int((sd < 0).sum()), "abaixo_de_5mm": int((sd < 0.005).sum())},
       "costuras_abertas_cm": {"media": round(float(gaps.mean()), 2), "p95": round(float(np.percentile(gaps, 95)), 2), "max": round(float(gaps.max()), 2)}}

FPS = 24
phases = ["costura"] * int(round(T_SEW * FPS)) + ["assentar"] * int(round(T_SETTLE * FPS))
os.makedirs(OUT, exist_ok=True)
data = {k: g[k] for k in g.files}
data["V"] = U
data["V_antes_geometria"] = V
np.savez(os.path.join(OUT, "cibele_casaco.npz"), **data)
np.savez(os.path.join(OUT, "cibele_corpo.npz"), F=bd["F"], frames=np.repeat(B[None].astype(np.float32), len(phases), 0))
json.dump({"fps": FPS, "fase_por_quadro": phases, "origem": "vestir_geometria.py", "plano": PLAN},
          open(os.path.join(OUT, "cibele_casaco_plano.json"), "w"), indent=1)
json.dump(rec, open(os.path.join(OUT, "geometria.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(rec, indent=1, ensure_ascii=False))
