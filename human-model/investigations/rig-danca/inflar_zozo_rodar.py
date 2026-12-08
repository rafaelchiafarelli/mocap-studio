"""Sew the whole garment, then inflate it, with no body and no gravity (Rafael 2026-11-29, second try). Under the
solver distribution's own Python:

    <solver>\\python\\python.exe inflar_zozo_rodar.py ENTRADA_DIR SAIDA_DIR NAME GARMENT [--pressao 10]

Reads inflar_exportar.py's NAME_GARMENT.npz. Every seam stitched from the start; no pressure while sewing
(0-COSTURA s), then the pressure rises to PRESSAO over RAMPA s and holds until the end. The lids (own objects,
stitched to the openings, the same pressure, light and soft, never colliding) close the volume. The hood has no
pressure. Writes SAIDA_DIR/<tag>.npz (garment and lids on every frame) and <tag>.json: at the end of the sewing and
at the end, the seams' gaps, stretch against the pattern, the bend angle between faces, and how far the pressure
moved the cloth from where the sewing left it.
"""
import json, os, sys, time, traceback
import numpy as np
from frontend import App

argv = sys.argv[1:]
ent, out, name, garment = argv[:4]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
PRESSURE = opt("--pressao", 10.0, float)
TAG = opt("--tag", "%s_%s_costura_e_pressao%g_tampa_rigida" % (name, garment, PRESSURE))
FPS, T_SEW, T_RAMP, T_END = 24, 2.0, 0.5, 3.5
MAT = {"model": "baraff-witkin", "density": 1.0, "young-mod": 2000.0, "bend": 3.67, "strain-limit": 0.08,
       "friction": 0.4}        # the add-on's "Wool" preset (stand-in for moletom)
LID = {"model": "baraff-witkin", "density": 1.0, "young-mod": 2000.0, "bend": 0.1, "strain-limit": 0.08, "friction": 0.0}
# as stiff as the cloth: a soft lid (young 50, first run) took all the pressure and ballooned while the cloth did not move
NEVER = [(1.0e4, 1.0e4 + 1.0)]
to_y = lambda V: np.column_stack([V[:, 0], V[:, 2], -V[:, 1]])
to_z = lambda V: np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])

g = np.load(os.path.join(ent, "%s_%s.npz" % (name, garment)))
V, F = g["V"], g["F"]
seams = [g["seam_%d" % i] for i in range(len(g["seam_names"]))]
n_lids = len([k for k in g.files if k.startswith("tampa_") and k.endswith("_V")])
lids = [(g["tampa_%d_V" % i], g["tampa_%d_F" % i], g["tampa_%d_aro" % i]) for i in range(n_lids)]
n_frames = int(round(T_END * FPS))
os.makedirs(out, exist_ok=True)
rec = {"tag": TAG, "pressao": PRESSURE, "costura_s": T_SEW, "rampa_s": T_RAMP, "fim_s": T_END, "quadros_pedidos": n_frames}
t0 = time.time()
session = None
try:
    app = App.create(TAG)
    app.asset.add.tri("roupa", to_y(V), F)
    rows = np.concatenate(seams)
    app.asset.add.stitch("costuras", (np.column_stack([rows[:, 0], rows[:, 1], rows[:, 1], rows[:, 1]]).astype(np.int64),
                                       np.tile(np.array([1.0, 1.0, 0.0, 0.0]), (len(rows), 1))))
    for i, (lv, lf, _) in enumerate(lids):
        app.asset.add.tri("tampa_%d" % i, to_y(lv), lf)
    scene = app.scene.create()
    scene.set_param_anim_times([0.0, T_SEW, T_SEW + T_RAMP])
    press = [0.0, 0.0, PRESSURE]
    o = scene.add("roupa")
    for k, v in MAT.items():
        o.param.set(k, v)
    o.param.set("pressure", PRESSURE)
    o.set_param_anim("pressure", press)
    o.set_param_spatial("pressure", g["sem_pressao"].astype(float), 0.0)
    o.stitch("costuras")
    for i, (lv, lf, aro) in enumerate(lids):
        lo = scene.add("tampa_%d" % i)
        for k, v in LID.items():
            lo.param.set(k, v)
        lo.param.set("pressure", PRESSURE)
        lo.set_param_anim("pressure", press)
        lo.collision_windows(NEVER)
        r = np.column_stack([np.arange(len(aro)), aro])
        scene.cross_stitch("tampa_%d" % i, "roupa", np.column_stack([r[:, 0]] * 3 + [r[:, 1]] * 3).astype(np.int64),
                           np.tile(np.array([1.0, 0, 0, 1.0, 0, 0]), (len(r), 1)))
    scene = scene.build()
    session = app.session.create(scene)
    session.param.set("frames", n_frames).set("fps", FPS).set("dt", 0.01).set("gravity", [0.0, 0.0, 0.0])
    session = session.build()
    session.start(blocking=True)
    rec["terminou"] = bool(session.finished())
except Exception as e:
    rec["erro"] = "%s: %s" % (type(e).__name__, e)
    rec["traceback"] = traceback.format_exc()[-2500:]
rec["segundos"] = round(time.time() - t0, 1)

kept, kept_lids = {}, {}
try:
    S0 = np.asarray(session.get.vertex(0)[0], dtype=np.float64)
    parts = [to_y(V)] + [to_y(lv) for lv, _, _ in lids]
    A_in = np.concatenate(parts)
    rec["vertices_entrada_saida"] = [len(A_in), len(S0)]
    order = np.empty(len(A_in), dtype=np.int64)
    for c in range(0, len(A_in), 256):
        order[c:c + 256] = ((A_in[c:c + 256, None, :] - S0[None]) ** 2).sum(-1).argmin(1)
    if len(np.unique(order)) != len(order):
        rec["aviso_ordem"] = "%d points matched twice" % (len(order) - len(np.unique(order)))
    cuts = np.cumsum([0] + [len(p) for p in parts])
    for fr in range(n_frames + 1):
        got = session.get.vertex(fr)
        if got is None:
            break
        X = np.asarray(got[0], dtype=np.float64)[order]
        kept[int(got[1])] = to_z(X[:cuts[1]])
        kept_lids[int(got[1])] = [to_z(X[cuts[i + 1]:cuts[i + 2]]) for i in range(len(lids))]
except Exception as e:
    rec["erro_leitura"] = "%s: %s" % (type(e).__name__, e)
rec["quadros_salvos"] = len(kept)

E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
rest = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
own, pairs = {}, []
for f, tri in enumerate(F):
    for a, c in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
        k = (min(a, c), max(a, c))
        if k in own:
            pairs.append((own[k], f))
        else:
            own[k] = f
pairs = np.array(pairs)


def bend(Vz):
    n = np.cross(Vz[F[:, 1]] - Vz[F[:, 0]], Vz[F[:, 2]] - Vz[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return np.degrees(np.arccos(np.clip((n[pairs[:, 0]] * n[pairs[:, 1]]).sum(1), -1, 1)))


st = lambda x: {"medio": round(float(np.abs(x).mean()), 2), "p99": round(float(np.percentile(np.abs(x), 99)), 2), "max": round(float(np.abs(x).max()), 2)}
names = list(g["seam_names"])
rec["etapas"] = {}
sewn = int(round(T_SEW * FPS))
for label, k in (("fim_da_costura", sewn), ("fim_com_pressao", max(kept) if kept else -1)):
    if k not in kept:
        continue
    Vz = kept[k]
    L3 = np.linalg.norm(Vz[E[:, 0]] - Vz[E[:, 1]], axis=1)
    open_ = {names[i]: round(float(np.linalg.norm(Vz[s[:, 0]] - Vz[s[:, 1]], axis=1).max() * 100), 1) for i, s in enumerate(seams)}
    rec["etapas"][label] = {"quadro": k, "esticamento_pct": st((L3 - rest) / rest * 100), "angulo_entre_faces_graus": st(bend(Vz)),
                            "costuras_abertas_cm_max": {n_: v for n_, v in open_.items() if v > 1.0},
                            "costuras_todas_ate_1cm": all(v <= 1.0 for v in open_.values())}
if sewn in kept and kept:
    d = np.linalg.norm(kept[max(kept)] - kept[sewn], axis=1)
    rec["a_pressao_moveu_o_pano_cm"] = st(d * 100)
if kept:
    np.savez(os.path.join(out, TAG + ".npz"), F=F, V0=V, seams=np.concatenate(seams),
             frames=np.array([kept[k] for k in sorted(kept)], dtype=np.float32),
             **{"tampa_%d_F" % i: lids[i][1] for i in range(len(lids))},
             **{"tampa_%d_frames" % i: np.array([kept_lids[k][i] for k in sorted(kept)], dtype=np.float32) for i in range(len(lids))})
json.dump(rec, open(os.path.join(out, TAG + ".json"), "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps({k: rec.get(k) for k in ("erro", "terminou", "quadros_salvos", "segundos", "etapas", "a_pressao_moveu_o_pano_cm")}, ensure_ascii=False)[:3500], flush=True)
