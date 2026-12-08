"""Small ZOZO tests before dressing a character by inflation (Rafael 2026-11-29: sew everything, let the cloth's own
volume hold it open, put it on the character, let ZOZO fit it; and the elastic waistband). Runs under the solver
distribution's own Python, like costura_zozo_rodar.py:

    <solver>\\python\\python.exe teste_zozo_pequeno.py SAIDA_DIR tubo PRESSAO [boca] [puxa FORCA] [virado] [tampa]
    <solver>\\python\\python.exe teste_zozo_pequeno.py SAIDA_DIR elastico ENCOLHE [YOUNG_COS]

tubo: a 40 x 50 cm rectangle rolled into a tube (its rest shape: rolling keeps every length), its long edges 1.5 cm
apart and stitched, no gravity, the "pressure" parameter pushing every face out along its normal; tells what a
pressure value does to a sewn tube (does it close, round out, stretch, crumple).
elastico: the top of a pair of shorts as a 100 cm tube 20 cm tall, its top edge stitched to a 100 cm casing 4 cm
tall whose length shrinks (shrink-x keyed from 1 to ENCOLHE over 1 s: the elastic inside it) round a 75 cm waist
cylinder, gravity off until 1.2 s (or the loose band falls before it shrinks), then on; tells whether the band holds on the waist and the tube gathers under it.
Every run writes <tag>.npz (input, result, faces) and <tag>.json: stitch gaps, stretch against the rest shape, the
bend angle between neighbouring faces (a crumple check: stretch alone missed crumpling on 2026-11-29), roundness.
Solver Y up; the tests are built in it directly.
"""
import json, math, os, sys, time, traceback
import numpy as np
from frontend import App

MAT = {"model": "baraff-witkin", "density": 1.0, "young-mod": 2000.0, "bend": 3.67, "strain-limit": 0.08,
       "friction": 0.4}        # the add-on's "Wool" preset, as in costura_zozo_rodar.py
FPS = 24
SKIN_FRICTION = 0.5     # ZOZO's default friction is 0 and a contact takes the smaller side: a collider left at 0 is ice
STEP = 0.02


def sheet(nu, nv, du, dv):
    """A grid nu x nv cells, flat (u, v) coordinates in metres and triangles."""
    u, v = np.meshgrid(np.arange(nu + 1) * du, np.arange(nv + 1) * dv, indexing="ij")
    flat = np.column_stack([u.ravel(), v.ravel()])
    idx = lambda i, j: i * (nv + 1) + j
    F = []
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [(a, b, c), (a, c, d)] if (i + j) % 2 == 0 else [(a, b, d), (b, c, d)]
    return flat, np.array(F, dtype=np.int32), idx


def roll(flat, radius, y0, centre=(0.0, 0.0)):
    """u round a vertical cylinder (Y up), v up: lengths kept."""
    ph = flat[:, 0] / radius
    return np.column_stack([centre[0] + radius * np.sin(ph), y0 + flat[:, 1], centre[1] + radius * np.cos(ph)])


def outward(V, F):
    """Faces ordered so their normal points away from the vertical axis."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    c = V[F].mean(1)
    r = c.copy()
    r[:, 1] = 0
    flip = (n * r).sum(1) < 0
    F = F.copy()
    F[flip] = F[flip][:, [0, 2, 1]]
    return F


def lid(rim, centre_of_volume, rings=3, away=0.005):
    """A disk closing an opening: concentric rings from the rim (its points in order) to their centroid, AWAY metres
    further out of the volume than the rim (touching geometry is refused as a self-intersection). Faces point out of
    the volume. Returns V (the rim's points first, in order) and F."""
    out_dir = rim.mean(0) - centre_of_volume
    rim = rim + away * out_dir / np.linalg.norm(out_dir)
    c = rim.mean(0)
    n = len(rim)
    V = [rim]
    for k in range(rings - 1, 0, -1):
        V.append(c + (rim - c) * k / rings)
    V = np.vstack(V + [c[None]])
    F = []
    for r in range(rings - 1):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            F += [(a, b, b + n), (a, b + n, a + n)]
    ctr = len(V) - 1
    for i in range(n):
        F.append(((rings - 1) * n + i, (rings - 1) * n + (i + 1) % n, ctr))
    F = np.array(F, dtype=np.int32)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if ((V[F].mean(1) - centre_of_volume) * nrm).sum(1).mean() < 0:
        F = F[:, [0, 2, 1]]
    return V, F


LID = {"model": "baraff-witkin", "density": 0.2, "young-mod": 50.0, "bend": 0.1, "strain-limit": 0.0, "friction": 0.0}
NEVER = [(1.0e4, 1.0e4 + 1.0)]      # a collision window after the end: the lids never collide


def edges_of(F):
    return np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)


def bend_angles(V, F):
    """The angle between the normals of every two faces sharing an edge, degrees."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    owner = {}
    pairs = []
    for f, tri in enumerate(F):
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            k = (min(a, b), max(a, b))
            if k in owner:
                pairs.append((owner[k], f))
            else:
                owner[k] = f
    p = np.array(pairs)
    return np.degrees(np.arccos(np.clip((n[p[:, 0]] * n[p[:, 1]]).sum(1), -1, 1)))


def stats(x):
    x = np.abs(np.asarray(x))
    return {"medio": round(float(x.mean()), 2), "p99": round(float(np.percentile(x, 99)), 2), "max": round(float(x.max()), 2)}


def run(tag, objects, stitches, cross, frames, gravity, anim_times=None, out=None):
    """objects: list of (name, V, F, params, extra) with extra a dict (pin, uv, anim). Returns the result per object
    in the input's vertex order, the frames kept and the log tail on error."""
    app = App.create(tag)
    for name, V, F, _, _ in objects:
        app.asset.add.tri(name, V, F)
    for name, rows in stitches.items():
        Ind = np.column_stack([rows[:, 0], rows[:, 1], rows[:, 1], rows[:, 1]]).astype(np.int64)
        W = np.tile(np.array([1.0, 1.0, 0.0, 0.0]), (len(rows), 1))
        app.asset.add.stitch("st_" + name, (Ind, W))
    scene = app.scene.create()
    if anim_times:
        scene.set_param_anim_times(anim_times)
    for name, V, F, params, extra in objects:
        o = scene.add(name)
        for k, v in params.items():
            o.param.set(k, v)
        if name in stitches:
            o.stitch("st_" + name)
        if extra.get("uv") is not None:
            o.set_uv(extra["uv"])
        for k, vals in extra.get("anim", {}).items():
            o.set_param_anim(k, vals)
        if extra.get("pin"):
            o.pin()
        for k, (w, target) in extra.get("spatial", {}).items():
            o.set_param_spatial(k, w, target)
        if extra.get("no_collision"):
            o.collision_windows(NEVER)
        if extra.get("pull"):
            idx, strength = extra["pull"]
            o.pin(list(map(int, idx))).pull(float(strength))
    for src, dst, rows in cross:
        ind = np.column_stack([rows[:, 0]] * 3 + [rows[:, 1]] * 3).astype(np.int64)
        w = np.tile(np.array([1.0, 0, 0, 1.0, 0, 0]), (len(rows), 1))
        scene.cross_stitch(src, dst, ind, w)
    scene = scene.build()
    session = app.session.create(scene)
    p = session.param.set("frames", frames).set("fps", FPS).set("dt", 0.01)
    # gravity: False, True, or the time (s) it switches on (off before, as while an elastic shrinks onto a waist)
    p.set("gravity", [0.0, -9.8, 0.0] if gravity is True else [0.0, 0.0, 0.0])
    if gravity is not True and gravity:
        p.dyn("gravity").time(float(gravity)).hold().change([0.0, -9.8, 0.0])
    session = session.build()
    t0 = time.time()
    session.start(blocking=True)
    dyn = [o for o in objects if not o[4].get("pin")]
    A_in = np.concatenate([o[1] for o in dyn])
    first = session.get.vertex(0)
    S0 = np.asarray(first[0], dtype=np.float64)
    order = np.empty(len(A_in), dtype=np.int64)
    for c in range(0, len(A_in), 512):
        d = ((A_in[c:c + 512, None, :] - S0[None, :, :]) ** 2).sum(-1)
        order[c:c + 512] = d.argmin(1)
    if len(np.unique(order)) != len(order):
        raise RuntimeError("vertex order: %d points matched twice" % (len(order) - len(np.unique(order))))
    kept = {}
    for fr in sorted({0, frames // 4, frames // 2, 3 * frames // 4, frames}):
        g = session.get.vertex(fr)
        if g is not None:
            kept[int(g[1])] = np.asarray(g[0], dtype=np.float64)[order]
    last = max(kept)
    res, k = {}, 0
    for o in dyn:
        n = len(o[1])
        res[o[0]] = {f: X[k:k + n] for f, X in kept.items()}
        k += n
    return res, last, round(time.time() - t0, 1), bool(session.finished())


def report_cloth(V, V0, F, rest_edges_len, edges):
    L = np.linalg.norm(V[edges[:, 0]] - V[edges[:, 1]], axis=1)
    return {"esticamento_pct": stats((L - rest_edges_len) / rest_edges_len * 100),
            "angulo_entre_faces_graus": stats(bend_angles(V, F)),
            "angulo_no_inicio_graus": stats(bend_angles(V0, F))}


def tubo(out, pressure, rim=False, pull=0.0, flip=False, lids=False):
    """rim: no pressure on the two rows next to each open end (where the rim turned out and gave thrust);
    pull: a soft pin of that strength on the ring at mid height (against the whole tube drifting);
    flip: the faces turned the other way (is ZOZO's outward normal the other one?);
    lids: each open end closed by a lid (its own object, stitched to the rim, the same pressure, no stiffness to
    speak of, never colliding): ZOZO's pressure is the gradient of the volume to the origin, right only for a
    closed surface (face_pressure.kernel.cpp)."""
    C, H, gap = 0.40, 0.50, 0.015
    nu, nv = round(C / STEP), round(H / STEP)
    flat, F, idx = sheet(nu, nv, C / nu, H / nv)
    r = (C + gap) / (2 * math.pi)
    V0 = roll(flat, r, 0.0)
    F = outward(V0, F)
    if flip:
        F = F[:, [0, 2, 1]]
    seam = np.array([(idx(0, j), idx(nu, j)) for j in range(nv + 1)])
    params = dict(MAT, pressure=float(pressure))
    extra = {}
    if rim:
        j = np.rint(flat[:, 1] / (H / nv)).astype(int)
        extra["spatial"] = {"pressure": (((j <= 1) | (j >= nv - 1)).astype(float), 0.0)}
    if pull:
        j = np.rint(flat[:, 1] / (H / nv)).astype(int)
        extra["pull"] = (np.nonzero(j == nv // 2)[0], pull)
    objs, cross = [("tubo", V0, F, params, extra)], []
    if lids:
        ctr = V0.mean(0)
        for name, j in (("tampa_baixo", 0), ("tampa_cima", nv)):
            ring = np.array([idx(i, j) for i in range(nu)])
            Vl, Fl = lid(V0[ring], ctr)
            objs.append((name, Vl, Fl, dict(LID, pressure=float(pressure)), {"no_collision": True}))
            cross.append((name, "tubo", np.column_stack([np.arange(nu), ring])))
    tag = "tubo_pressao_%g%s%s%s%s" % (pressure, "_sem_pressao_na_boca" if rim else "", "_puxa%g" % pull if pull else "",
                                       "_virado" if flip else "", "_tampado" if lids else "")
    res, last, secs, fin = run(tag, objs, {"tubo": seam}, cross, 48, False)
    E = edges_of(F)
    rest = np.linalg.norm(V0[E[:, 0]] - V0[E[:, 1]], axis=1)
    out_rec = {"teste": "tubo", "pressao": pressure, "quadros": last, "segundos": secs, "terminou": fin,
               "volta_cm": C * 100, "altura_cm": H * 100, "abertura_inicial_cm": gap * 100, "por_quadro": {}}
    for fr, V in sorted(res["tubo"].items()):
        rr = np.linalg.norm(V[:, [0, 2]] - V[:, [0, 2]].mean(0), axis=1)
        mid = flat[:, 1].round(4) == round(H / 2 // (H / nv) * (H / nv), 4)
        ring = V[mid]
        ang = np.arctan2(ring[:, 0] - ring[:, 0].mean(), ring[:, 2] - ring[:, 2].mean())
        ring = ring[np.argsort(ang)]
        per = float(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1).sum())
        rec = report_cloth(V, V0, F, rest, E)
        rec["costura_aberta_cm"] = stats(np.linalg.norm(V[seam[:, 0]] - V[seam[:, 1]], axis=1) * 100)
        rec["raio_cm"] = {"medio": round(float(rr.mean()) * 100, 2), "desvio": round(float(rr.std()) * 100, 2),
                          "redondo_seria": round(C / (2 * math.pi) * 100, 2)}
        rec["volta_no_meio_cm"] = round(per * 100, 2)
        rec["deslocamento_max_cm"] = round(float(np.linalg.norm(V - V0, axis=1).max()) * 100, 2)
        out_rec["por_quadro"][str(fr)] = rec
    np.savez(os.path.join(out, tag + ".npz"), V0=V0, V=res["tubo"][last], F=F, costura=seam,
             **{"V_%d" % f: X for f, X in res["tubo"].items()})
    return tag, out_rec


def elastico(out, shrink, young_band=None):
    Ct, Ht, Hb, Cw = 1.00, 0.20, 0.04, 0.75
    gap = 0.015
    nu = round(Ct / STEP)
    # the tube: shorts' top, 20 cm under the band
    ft, Ft, it = sheet(nu, round(Ht / STEP), Ct / nu, Ht / round(Ht / STEP))
    rt = (Ct + gap) / (2 * math.pi)
    Vt = roll(ft, rt, 0.80)
    Ft = outward(Vt, Ft)
    nvt = round(Ht / STEP)
    seam_t = np.array([(it(0, j), it(nu, j)) for j in range(nvt + 1)])
    # the casing with the elastic, 1 cm above the tube's top edge
    fb, Fb, ib = sheet(nu, 2, Ct / nu, Hb / 2)
    rb = rt
    Vb = roll(fb, rb, 0.80 + Ht + 0.01)
    Fb = outward(Vb, Fb)
    seam_b = np.array([(ib(0, j), ib(nu, j)) for j in range(3)])
    cross = np.array([(ib(i, 0), it(i, nvt)) for i in range(nu + 1)])
    uv = [fb[f].astype(np.float32) for f in Fb]           # u along the band: shrink-x shortens its length
    # the waist: a closed cylinder (capped tube) 75 cm round
    rw = Cw / (2 * math.pi)
    k = 48
    ang = np.arange(k) * 2 * math.pi / k
    ys = np.linspace(0.55, 1.25, 15)
    Vw = np.array([(rw * math.sin(a), y, rw * math.cos(a)) for y in ys for a in ang])
    Fw = []
    for j in range(len(ys) - 1):
        for i in range(k):
            a, b = j * k + i, j * k + (i + 1) % k
            Fw += [(a, b, b + k), (a, b + k, a + k)]
    Vw = np.vstack([Vw, [(0, ys[0], 0), (0, ys[-1], 0)]])
    nb, nt = len(Vw) - 2, len(Vw) - 1
    for i in range(k):
        Fw += [(nb, (i + 1) % k, i), (nt, (len(ys) - 1) * k + i, (len(ys) - 1) * k + (i + 1) % k)]
    Fw = outward(Vw, np.array(Fw, dtype=np.int32))
    band = dict(MAT, **{"strain-limit": 0.0})
    if young_band:
        band["young-mod"] = float(young_band)
    times = [0.0, 1.0, 3.0]
    tag = "elastico_%g%s" % (shrink, "_young%g" % young_band if young_band else "")
    objs = [("cintura", Vw, Fw, {"friction": SKIN_FRICTION}, {"pin": True}),
            ("shorts", Vt, Ft, dict(MAT), {}),
            ("cos", Vb, Fb, band, {"uv": uv, "anim": {"shrink-x": [1.0, float(shrink), float(shrink)]}})]
    res, last, secs, fin = run(tag, objs, {"shorts": seam_t, "cos": seam_b}, [("cos", "shorts", cross)], 72, 1.2,
                               anim_times=times)
    rec = {"teste": "elastico", "encolhe": shrink, "young_cos": young_band or MAT["young-mod"], "quadros": last,
           "segundos": secs, "terminou": fin, "cintura_cm": Cw * 100, "cos_e_shorts_volta_cm": Ct * 100,
           "elastico_em_repouso_cm": round(Ct * shrink * 100, 1), "por_quadro": {}}
    Et, Eb = edges_of(Ft), edges_of(Fb)
    rest_t = np.linalg.norm(Vt[Et[:, 0]] - Vt[Et[:, 1]], axis=1)
    for fr in sorted(res["cos"]):
        B, T = res["cos"][fr], res["shorts"][fr]
        mid = np.array([ib(i, 1) for i in range(nu + 1)])
        per = float(np.linalg.norm(np.diff(B[mid], axis=0), axis=1).sum())
        top = np.array([it(i, nvt) for i in range(nu + 1)])
        r_top = np.linalg.norm(T[top][:, [0, 2]], axis=1)
        q = {"cos_volta_cm": round(per * 100, 2), "cos_altura_cm": round(float(B[mid][:, 1].mean()) * 100, 2),
             "cos_caiu_cm": round(float(Vb[mid][:, 1].mean() - B[mid][:, 1].mean()) * 100, 2),
             "cos_distancia_da_cintura_cm": stats((np.linalg.norm(B[mid][:, [0, 2]], axis=1) - rw) * 100),
             "borda_do_shorts_raio_cm": stats(r_top * 100), "borda_do_shorts_comprimento_cm":
                 round(float(np.linalg.norm(np.diff(T[top], axis=0), axis=1).sum()) * 100, 2),
             "costura_cos_shorts_cm": stats(np.linalg.norm(B[cross[:, 0]] - T[cross[:, 1]], axis=1) * 100),
             "shorts": report_cloth(T, Vt, Ft, rest_t, Et)}
        rec["por_quadro"][str(fr)] = q
    np.savez(os.path.join(out, tag + ".npz"), Vt0=Vt, Vt=res["shorts"][last], Ft=Ft, Vb0=Vb, Vb=res["cos"][last], Fb=Fb,
             Vw=Vw, Fw=Fw, **{"Vt_%d" % f: X for f, X in res["shorts"].items()}, **{"Vb_%d" % f: X for f, X in res["cos"].items()})
    return tag, rec


if __name__ == "__main__":
    out, kind = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    try:
        if kind == "tubo":
            tag, rec = tubo(out, float(sys.argv[3]), "boca" in sys.argv[4:],
                            float(sys.argv[sys.argv.index("puxa") + 1]) if "puxa" in sys.argv else 0.0, "virado" in sys.argv[4:], "tampa" in sys.argv[4:])
        else:
            tag, rec = elastico(out, float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else None)
    except Exception as e:
        tag, rec = "%s_%s_erro" % (kind, "_".join(sys.argv[3:])), {"erro": "%s: %s" % (type(e).__name__, e),
                                                                   "traceback": traceback.format_exc()[-3000:]}
    json.dump(rec, open(os.path.join(out, tag + ".json"), "w"), indent=1, ensure_ascii=False)
    last = rec.get("por_quadro", {})
    print("RESULT", tag, json.dumps(last[max(last, key=int)] if last else rec, ensure_ascii=False)[:1500], flush=True)
