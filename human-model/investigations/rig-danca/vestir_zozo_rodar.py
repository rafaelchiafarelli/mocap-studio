"""Dressing by inflation in ZOZO's solver (Rafael 2026-11-29), under the solver distribution's own Python:

    <solver>\\python\\python.exe vestir_zozo_rodar.py ENTRADA_DIR SAIDA_DIR NAME GARMENT [--pressao 10] [--tag X] [--sem-inercia]

Reads vestir_exportar.py's NAME_GARMENT.npz, NAME_corpo.npz and NAME_GARMENT_plano.json. One solve over the whole
timeline: the garment (every seam stitched from the start, rest shape = the rolled pieces = the pattern) inflated
by PRESSAO while the thin body in T sits inside it; the body grows; the pressure goes to 0 (esvaziar) and gravity
comes on (assentar); T to A; the walk. The openings other than the hem are closed by lids (own objects, stitched to
the rim, the same pressure, light and soft, never colliding); the scene is shifted so the origin is the hem's centre.
The body: a shell with no stiffness, every vertex pinned and moved frame to frame (as the add-on's
static_deform_animation), friction SKIN_FRICTION (ZOZO's default friction is 0, and a contact takes the smaller
side). The hood (sem_pressao) gets no pressure.
Writes SAIDA_DIR/<tag>.npz (the garment on every frame, Blender coordinates) and <tag>.json: per phase end, the
seams' gaps, stretch against the pattern, the bend angle between faces (crumpling), garment points inside the body.
"""
import json, os, sys, time, traceback
import numpy as np
from frontend import App

argv = sys.argv[1:]
ent, out, name, garment = argv[:4]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
PRESSURE = opt("--pressao", 10.0, float)
TAG = opt("--tag", "%s_%s_pressao%g" % (name, garment, PRESSURE))
MAT = {"model": "baraff-witkin", "density": 1.0, "young-mod": 2000.0, "bend": 3.67, "strain-limit": 0.08,
       "friction": 0.4}        # the add-on's "Wool" preset (stand-in for moletom), as in costura_zozo_rodar.py
LID = {"model": "baraff-witkin", "density": 0.2, "young-mod": 50.0, "bend": 0.1, "strain-limit": 0.0, "friction": 0.0}
SKIN = {"density": 1.0, "young-mod": 100.0, "poiss-rat": 0.25, "bend": 0.0, "friction": 0.5}   # every vertex pinned: only the friction matters
NEVER = [(1.0e4, 1.0e4 + 1.0)]

to_y = lambda V: np.column_stack([V[..., 0], V[..., 2], -V[..., 1]]) if V.ndim == 2 else np.stack([V[..., 0], V[..., 2], -V[..., 1]], -1)
to_z = lambda V: np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])

g = np.load(os.path.join(ent, "%s_%s.npz" % (name, garment)))
bd = np.load(os.path.join(ent, "%s_corpo.npz" % name))
plan = json.load(open(os.path.join(ent, "%s_%s_plano.json" % (name, garment))))
FPS = plan["fps"]
V, F, flat = g["V"], g["F"], g["flat_cm"] / 100.0
seams = [g["seam_%d" % i] for i in range(len(g["seam_names"]))]
n_lids = len([k for k in g.files if k.startswith("tampa_") and k.endswith("_V")])
lids = [(g["tampa_%d_V" % i], g["tampa_%d_F" % i], g["tampa_%d_aro" % i]) for i in range(n_lids)]
body_F, frames = bd["F"], bd["frames"].astype(np.float64)
if "--colisor-ate" in argv:
    # 2026-11-30 (the hood thrown back to hang): the collider cut above Z at rest (the head left out), so the hood
    # does not have to pass over the head; the review files still show the whole body (they read ENTRADA's)
    z_top = opt("--colisor-ate", 9.0, float)
    keep = np.all(frames[0][body_F][:, :, 2] < z_top, axis=1)
    used = np.unique(body_F[keep])
    remap = np.full(len(frames[0]), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    body_F, frames = remap[body_F[keep]], frames[:, used]
phase_of = plan["fase_por_quadro"]
n_frames = len(phase_of)
t_of = lambda name_: phase_of.index(name_) / FPS
T_GRAVITY = t_of("assentar")
T_DEFLATE0 = t_of("esvaziar") if "esvaziar" in phase_of else max(T_GRAVITY - 0.5, 0.01)

# the origin at the hem's centre (solver coordinates)
O = to_y(V[g["barra"]]).mean(0) if "barra" in g.files else np.zeros(3)   # no pressure, no hem: the origin stays
Vy = to_y(V) - O
By = to_y(frames.reshape(-1, 3)).reshape(frames.shape) - O
os.makedirs(out, exist_ok=True)
rec = {"tag": TAG, "pressao": PRESSURE, "quadros_pedidos": n_frames, "origem_blender": to_z(O[None])[0].round(4).tolist()}
t0 = time.time()
try:
    app = App.create(TAG)
    app.asset.add.tri("roupa", Vy, F)
    rows = np.concatenate(seams)
    app.asset.add.stitch("costuras", (np.column_stack([rows[:, 0], rows[:, 1], rows[:, 1], rows[:, 1]]).astype(np.int64),
                                       np.tile(np.array([1.0, 1.0, 0.0, 0.0]), (len(rows), 1))))
    for i, (lv, lf, _) in enumerate(lids):
        app.asset.add.tri("tampa_%d" % i, to_y(lv) - O, lf)
    # Rafael's fences (vestir_cercas.py, 2026-11-30): held walls that guide the cloth while the seams close, then stop
    # colliding; friction 0 so the cloth slides along them
    fence_file = os.path.join(ent, "%s_%s_cercas.npz" % (name, garment))
    fences = []
    if "--cercas" in argv and os.path.exists(fence_file):
        fz = np.load(fence_file)
        for i, fname in enumerate(fz["names"]):
            fences.append(("cerca_%d" % i, to_y(fz["cerca_%d_V" % i]) - O, fz["cerca_%d_F" % i]))
            app.asset.add.tri(fences[-1][0], fences[-1][1], fences[-1][2])
    # the PUNHO cuffs (vestir_punho.py, 2026-11-30): elastic bands round the wrists, stitched to the sleeves' ends
    cuff_file = os.path.join(ent, "%s_%s_punhos.npz" % (name, garment))
    cuffs = []
    if "--punhos" in argv and os.path.exists(cuff_file):
        cz = np.load(cuff_file)
        for sd_ in ("L", "R"):
            if "punho_%s_V" % sd_ in cz.files:
                cuffs.append(("punho_" + sd_, to_y(cz["punho_%s_V" % sd_]) - O, cz["punho_%s_F" % sd_], cz["punho_%s_uv" % sd_],
                              cz["punho_%s_costura" % sd_], float(cz["punho_%s_encolhe" % sd_][0])))
                app.asset.add.tri(cuffs[-1][0], cuffs[-1][1], cuffs[-1][2])
        T_SHRINK = [float(x) for x in cz["encolhe_t"]]
        T_HOLD = opt("--punho-segura", T_SHRINK[0], float)
    app.asset.add.tri("corpo", By[0], body_F)
    scene = app.scene.create()
    if cuffs:     # one set of keyed times per scene: with cuffs, theirs (pressure is 0 then)
        assert PRESSURE == 0, "cuffs and pressure share the keyed times"
        scene.set_param_anim_times([0.0, T_SHRINK[0], T_SHRINK[1]])
    else:
        scene.set_param_anim_times([0.0, T_DEFLATE0, max(T_GRAVITY, T_DEFLATE0 + 0.01)])
    press = [PRESSURE, PRESSURE, 0.0]
    o = scene.add("roupa")
    for k, v in MAT.items():
        o.param.set(k, v)
    o.param.set("pressure", PRESSURE)
    o.set_param_anim("pressure", press)
    if g["sem_pressao"].any() and PRESSURE > 0:
        o.set_param_spatial("pressure", g["sem_pressao"].astype(float), 0.0)
    o.stitch("costuras")
    # --puxa-boca F (Rafael's pins on the sleeve's end, 2026-11-30): the sleeves' end edges pulled straight along the
    # arm to x = --boca-x (the wrist), keeping their distance from the hand, between 0.4 and 1.4 s, let go at 1.5 s;
    # a ring cannot push cloth that lies on the hand
    if "--puxa-boca" in argv:
        f_mouth, x_mouth = opt("--puxa-boca", 1000.0, float), opt("--boca-x", 0.60, float)
        rec["puxa_boca"] = {}
        for sd_, sx_ in (("L", 1.0), ("R", -1.0)):
            sl_ = np.where(g["piece"] == list(g["piece_names"]).index("Manga_" + sd_))[0]
            xm = np.abs(V[sl_, 0]).max()
            mouth = sl_[np.abs(V[sl_, 0]) > xm - 0.012]
            # to the end's place before vestir_ajuste_inicio.py's tilt (if any), moved to the wrist: a tilted end
            # pulled only along x would cut through the wrist (2026-11-30)
            base = g["V_antes_ajuste"] if "V_antes_ajuste" in g.files else V
            tgt = base[mouth].copy()
            tgt[:, 0] = sx_ * x_mouth
            delta = tgt - V[mouth]
            hm = o.pin(mouth.tolist())
            if f_mouth > 0:          # 0 = rigid (diagnosis: the solver names what blocks it)
                hm.pull(f_mouth)
            hm.move_by(to_y(delta), t_start=0.4, t_end=1.4).unpin(1.5)
            rec["puxa_boca"][sd_] = {"pontos": len(mouth), "de_x": round(float(xm), 3), "ate_x": x_mouth, "forca": f_mouth}
    # Rafael's pins (vestir_alfinetes_planejar.py, 2026-11-29): pull pins carrying a few points each to a target on
    # the skin, then let go; the stitches close the rest
    pin_file = os.path.join(ent, "%s_%s_alfinetes.json" % (name, garment))
    if "--alfinetes" in argv and os.path.exists(pin_file):
        pj = json.load(open(pin_file))
        strength = opt("--forca", pj["forca"], float)
        only = opt("--so", "", str).split(",") if "--so" in argv else None   # e.g. --so ombro,lado: only pins naming these
        for pn in pj["alfinetes"]:
            if only and not any(w in pn["nome"] for w in only):
                continue
            idx = np.asarray(pn["indices"], dtype=np.int64)
            target = to_y(V[idx] + np.asarray(pn["delta"])) - O if "delta" in pn else None
            h = o.pin(idx.tolist())
            if "--rigido" not in argv or "forca" in pn:   # 2026-11-29: a pull pin stopped 8-15 cm short; rigid = the
                h.pull(pn.get("forca", strength))         # point goes there. A pin's own "forca" makes it pull always
                                                           # (2026-11-30: the hood thrown back, rigid, failed CCD)
            if "caminho" in pn:          # vestir_alinhavo_planejar.py: waypoints kept off the skin
                t0 = 0.0
                for t1, way in zip(pn["caminho_t"], pn["caminho"]):
                    h.move_to(to_y(np.asarray(way)) - O, t_start=t0, t_end=t1)
                    t0 = t1
                h.unpin(pj["t_soltar"])
            else:
                h.move_to(target, t_start=0.0, t_end=pj["t_mover"]).unpin(pj["t_soltar"])
        rec["alfinetes"] = {"n": len(pj["alfinetes"]), "forca": None if "--rigido" in argv else strength, "t_mover": pj["t_mover"], "t_soltar": pj["t_soltar"]}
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
    if fences:
        T_FENCE_OFF = next((k for k, ph in enumerate(phase_of) if ph != "costura"), n_frames) / FPS
        for fname, _, _ in fences:
            fo = scene.add(fname)
            for k, v in SKIN.items():
                fo.param.set(k, v)
            fo.param.set("friction", 0.0)
            # an unpin time keeps the fence a solved (pinned) object: ZOZO reads collision windows only for those, a
            # static collider ignores them (2026-11-30: the fences kept colliding and trapped the cloth in T to A)
            hf = fo.pin()
            # a strong pull, so a fence can give a little where it pinches cloth against the skin (2026-11-30: rigid,
            # 3 mm off the skin, it caught the cloth); --cerca-forca 0 keeps it rigid
            if opt("--cerca-forca", 100.0, float) > 0:
                hf.pull(opt("--cerca-forca", 100.0, float))
            i_f = int(fname.split("_")[1])
            if "cerca_%d_mover" % i_f in fz.files:      # the wrist ring: moves along the arm while the seams close
                t_m = fz["mover_t"]
                hf.move_by(to_y(fz["cerca_%d_mover" % i_f][None])[0], t_start=float(t_m[0]), t_end=float(t_m[1]))
            if "cerca_%d_ops" % i_f in fz.files:        # vestir_cercas.py's motions: move, or scale about its centroid
                for op_ in json.loads(str(fz["cerca_%d_ops" % i_f])):
                    if op_["tipo"] == "mover":
                        hf.move_by(to_y(np.asarray(op_["delta"], dtype=np.float64)[None])[0], t_start=op_["t0"], t_end=op_["t1"])
                    else:
                        # an explicit centre: "centroid" mode scaled about the origin (2026-11-30)
                        cen_ = to_y(np.asarray(op_["centro"], dtype=np.float64)[None])[0] - O
                        hf.scale(op_["fator"], t_start=op_["t0"], t_end=op_["t1"], center=cen_.tolist(), center_mode="absolute")
            hf.unpin(1.0e4)
            fo.collision_windows([(0.0, T_FENCE_OFF)])
        rec["cercas"] = {"n": len(fences), "desligam_s": T_FENCE_OFF}
    for cname, cv, cf, cuv, crows, cshrink in cuffs:
        co = scene.add(cname)
        for k, v in dict(MAT, **{"strain-limit": 0.0}).items():
            co.param.set(k, v)
        co.set_uv([u_ for u_ in cuv])
        co.set_param_anim("shrink-x", [1.0, 1.0, cshrink])
        # held at the wrist while the seam drags the sleeve's end to it, then let go to shrink
        co.pin().pull(opt("--punho-forca", 100.0, float)).unpin(T_HOLD)
        scene.cross_stitch(cname, "roupa", np.column_stack([crows[:, 0]] * 3 + [crows[:, 1]] * 3).astype(np.int64),
                           np.tile(np.array([1.0, 0, 0, 1.0, 0, 0]), (len(crows), 1)))
    if cuffs:
        rec["punhos"] = {"n": len(cuffs), "segura_ate_s": T_HOLD, "encolhe_s": T_SHRINK, "encolhe": [c_[5] for c_ in cuffs]}
    b = scene.add("corpo")
    for k, v in SKIN.items():
        b.param.set(k, v)
    pin = b.pin()
    for k in range(n_frames - 1):
        pin.move_by(By[k + 1] - By[k], t_start=k / FPS, t_end=(k + 1) / FPS, transition="linear")
    scene = scene.build()
    session = app.session.create(scene)
    p = session.param.set("frames", n_frames - 1).set("fps", FPS).set("dt", 0.01).set("gravity", [0.0, 0.0, 0.0])
    p.dyn("gravity").time(T_GRAVITY).hold().change([0.0, -9.8, 0.0])
    if "--sem-inercia" in argv:
        # no momentum while sewing (ZOZO's inactive momentum, as its fitting example), on from the gravity on:
        # 2026-11-29 the right shoulder's front ran past the back's edge and lay over it, held 8 cm open by contact
        p.set("inactive-momentum", True)
        p.dyn("inactive-momentum").time(T_GRAVITY).hold().change(False)
    session = session.build()
    session.start(blocking=True)
    rec["terminou"] = bool(session.finished())
except Exception as e:
    rec["erro"] = "%s: %s" % (type(e).__name__, e)
    rec["traceback"] = traceback.format_exc()[-2500:]
    try:
        rec["log"] = session.get.log.stderr(40)
    except Exception:
        pass
rec["segundos"] = round(time.time() - t0, 1)

# the frames that came back, in the input's vertex order (matched through frame 0, which is the input)
kept = {}
fence_kept = {}
cuff_kept = {}
try:
    first = session.get.vertex(0)
    S0 = np.asarray(first[0], dtype=np.float64)
    parts = [Vy] + [to_y(lv) - O for lv, _, _ in lids] + [fv for _, fv, _ in fences] + [c_[1] for c_ in cuffs] + [By[0]]
    A_in = np.concatenate(parts)
    rec["vertices_entrada_saida"] = [len(A_in), len(S0)]
    try:
        from scipy.spatial import cKDTree
        d, order = cKDTree(S0).query(A_in)
    except ImportError:
        order = np.empty(len(A_in), dtype=np.int64)
        for c in range(0, len(A_in), 256):
            order[c:c + 256] = ((A_in[c:c + 256, None, :] - S0[None]) ** 2).sum(-1).argmin(1)
    if len(np.unique(order)) != len(order):
        rec["aviso_ordem"] = "%d points matched twice" % (len(order) - len(np.unique(order)))
    nV = len(Vy)
    for fr in range(n_frames):
        got = session.get.vertex(fr)
        if got is None:
            break
        kept[int(got[1])] = to_z(np.asarray(got[0], dtype=np.float64)[order[:nV]] + O)
        if cuffs:       # the cuffs' positions
            n_lid = sum(len(lv) for lv, _, _ in lids)
            n_fence = sum(len(fv) for _, fv, _ in fences)
            n_cuff = sum(len(c_[1]) for c_ in cuffs)
            a0 = nV + n_lid + n_fence
            cuff_kept[int(got[1])] = to_z(np.asarray(got[0], dtype=np.float64)[order[a0:a0 + n_cuff]] + O)
        if fences:      # the fences' own positions too (2026-11-30: to see where the wrist ring really went)
            n_lid = sum(len(lv) for lv, _, _ in lids)
            n_fence = sum(len(fv) for _, fv, _ in fences)
            fence_kept[int(got[1])] = to_z(np.asarray(got[0], dtype=np.float64)[order[nV + n_lid:nV + n_lid + n_fence]] + O)
except Exception as e:
    rec["erro_leitura"] = "%s: %s" % (type(e).__name__, e)
rec["quadros_salvos"] = len(kept)

# checks at each phase's last frame
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
rest = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)


def bend(Vz):
    n = np.cross(Vz[F[:, 1]] - Vz[F[:, 0]], Vz[F[:, 2]] - Vz[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    own, pairs = {}, []
    for f, tri in enumerate(F):
        for a, c in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            k = (min(a, c), max(a, c))
            if k in own:
                pairs.append((own[k], f))
            else:
                own[k] = f
    pp = np.array(pairs)
    return np.degrees(np.arccos(np.clip((n[pp[:, 0]] * n[pp[:, 1]]).sum(1), -1, 1)))


def inside(Vz, Bz):
    """Garment points under the skin: against the nearest body vertex and its normal."""
    n = np.zeros_like(Bz)
    fn = np.cross(Bz[body_F[:, 1]] - Bz[body_F[:, 0]], Bz[body_F[:, 2]] - Bz[body_F[:, 0]])
    for k in range(3):
        np.add.at(n, body_F[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    try:
        from scipy.spatial import cKDTree
        d, i = cKDTree(Bz).query(Vz)
    except ImportError:
        i = np.array([((Bz - p) ** 2).sum(1).argmin() for p in Vz])
        d = np.linalg.norm(Bz[i] - Vz, axis=1)
    s = ((Vz - Bz[i]) * n[i]).sum(1)
    under = (s < 0) & (d < 0.05)
    return int(under.sum()), round(float(-s[under].min()) * 1000, 1) if under.any() else 0.0


st = lambda x: {"medio": round(float(np.abs(x).mean()), 2), "p99": round(float(np.percentile(np.abs(x), 99)), 2), "max": round(float(np.abs(x).max()), 2)}
ends = {}
for k, ph in enumerate(phase_of):
    ends[ph] = k
rec["fases"] = {}
for ph, k in ends.items():
    if k not in kept:
        continue
    Vz = kept[k]
    L3 = np.linalg.norm(Vz[E[:, 0]] - Vz[E[:, 1]], axis=1)
    gaps = np.concatenate([np.linalg.norm(Vz[s_[:, 0]] - Vz[s_[:, 1]], axis=1) for s_ in seams])
    n_in, depth = inside(Vz, frames[k])
    rec["fases"][ph] = {"quadro": k, "esticamento_pct": st((L3 - rest) / rest * 100), "angulo_entre_faces_graus": st(bend(Vz)),
                        "costuras_abertas_cm": st(gaps * 100), "pontos_dentro_do_corpo": n_in, "mais_fundo_mm": depth}
if kept:
    if cuff_kept:
        np.save(os.path.join(out, TAG + "_punhos.npy"), np.array([cuff_kept[k] for k in sorted(cuff_kept)], dtype=np.float32))
    if fence_kept:
        np.save(os.path.join(out, TAG + "_cercas.npy"), np.array([fence_kept[k] for k in sorted(fence_kept)], dtype=np.float32))
    np.savez(os.path.join(out, TAG + ".npz"), F=F, V0=V, frames=np.array([kept[k] for k in sorted(kept)], dtype=np.float32),
             corpo_F=body_F, seams=np.concatenate(seams))
json.dump(rec, open(os.path.join(out, TAG + ".json"), "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps({k: rec.get(k) for k in ("erro", "terminou", "quadros_salvos", "segundos", "fases", "vertices_entrada_saida")}, ensure_ascii=False)[:3000], flush=True)
