"""Staged sewing in ZOZO's solver, without Blender (Rafael 2026-11-29: the order a garment is really sewn in).
Runs under the solver distribution's own Python (its frontend), on the GPU:

    <solver>\\python\\python.exe costura_zozo_rodar.py ENTRADA_DIR SAIDA_DIR NAME GARMENT [FRAMES] [SETTLE_FRAMES]

(with <solver>, <solver>\\bin and <solver>\\python on PATH and <solver> on PYTHONPATH, as the distribution's
headless.bat sets them). Reads costura_exportar.py's NAME_GARMENT.npz, NAME_colisor.npz and NAME_plano.json.
One solve per stage; the seams of earlier stages stay sewn. Every stage starts from the flat pieces (ZOZO takes the
start as the cloth's rest shape, so the rest stays the pattern) and pins carry the cloth to where the last stage ended
in T_MOVE seconds, passing through anything on the way, then let go. In a sewing stage
there is no gravity (as on a table), momentum is off (ZOZO's inactive momentum, as its fitting example starts) and
the pieces no seam has reached yet are pinned where they lie; the last stage ("assentar") frees everything with
gravity. After each stage: every stitch's gap, and every triangle edge against the flat pattern (stretch).
Blender's coordinates (Z up) in and out; the solver is Y up.
"""
import json, os, sys, time, traceback
import numpy as np
from frontend import App

ent, out, name, garment = sys.argv[1:5]
FRAMES = int(sys.argv[5]) if len(sys.argv) > 5 else 80
SETTLE = int(sys.argv[6]) if len(sys.argv) > 6 else 120
MAT = {"model": "baraff-witkin", "density": 1.0, "young-mod": 2000.0, "bend": 3.67, "strain-limit": 0.08,
       "friction": 0.4}        # fabric preset "Wool" of the add-on, as a stand-in for the sweat fleece (moletom)

to_y = lambda V: np.column_stack([V[:, 0], V[:, 2], -V[:, 1]])     # Blender (Z up) -> solver (Y up)
to_z = lambda V: np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])

g = np.load(os.path.join(ent, "%s_%s.npz" % (name, garment)))
b = np.load(os.path.join(ent, "%s_colisor.npz" % name))
plan = json.load(open(os.path.join(ent, "%s_plano.json" % name)))[garment]
F, flat = g["F"], g["flat_cm"] / 100.0
piece, names = g["piece"], list(g["piece_names"])
seam_names = list(g["seam_names"])
seams = [g["seam_%d" % i] for i in range(len(seam_names))]
edges = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
flat_len = np.linalg.norm(flat[edges[:, 0]] - flat[edges[:, 1]], axis=1)
os.makedirs(out, exist_ok=True)

V0 = g["V"].copy()          # the flat pieces round the body: every stage starts here, so the rest shape is the pattern
V = V0.copy()               # where the last stage ended
T_MOVE = 0.25               # seconds the pins take to carry the cloth from the flat pieces to the last result
MOVE_FRAMES = 20
done, report = [], []
for k, st in enumerate(plan["etapas"]):
    t0 = time.time()
    settle = not st["costuras"]
    done += st["costuras"]
    free_pieces = set(range(len(names))) if settle else {int(piece[i]) for s in done for i in seams[s].ravel()}
    held = [i for i in range(len(V)) if int(piece[i]) not in free_pieces]
    free = [i for i in range(len(V)) if int(piece[i]) in free_pieces]
    moving = k > 0
    anchor = []
    if moving and not held:
        # pins that are all released and hold every vertex would make the release pose the rest shape (ZOZO's pin
        # docs); one vertex stays pinned for good so the rest shape stays the flat pattern
        anchor = [free.pop(len(free) // 2)]
    pinned = held
    rows = np.concatenate([seams[s] for s in done]) if done else np.zeros((0, 2), int)
    tag = "%s_%s_%s" % (name, garment, st["etapa"])
    rec = {"etapa": st["etapa"], "costuras_novas": st["nomes"], "pecas_soltas": sorted(names[i] for i in free_pieces),
           "vertices_presos": len(held), "ancora": anchor}
    try:
        app = App.create(tag)
        app.asset.add.tri("roupa", to_y(V0), F)
        app.asset.add.tri("corpo", to_y(b["V"]), b["F"])
        if len(rows):
            Ind = np.column_stack([rows[:, 0], rows[:, 1], rows[:, 1], rows[:, 1]]).astype(np.int64)
            W = np.tile(np.array([1.0, 1.0, 0.0, 0.0]), (len(rows), 1))
            app.asset.add.stitch("costuras", (Ind, W))
        scene = app.scene.create()
        obj = scene.add("roupa")
        for key, val in MAT.items():
            obj.param.set(key, val)
        if len(rows):
            obj.stitch("costuras")
        if held:
            # pieces not sewn yet: they never moved, so they stay where they are, held
            obj.pin(held)
        if moving:
            obj.pin(free).set_allow_intersection(True).move_to(to_y(V[free]), 0.0, T_MOVE).unpin(T_MOVE)
            if anchor:
                obj.pin(anchor).set_allow_intersection(True).move_to(to_y(V[anchor]), 0.0, T_MOVE)
        scene.add("corpo").pin()
        scene = scene.build()
        session = app.session.create(scene)
        p = session.param.set("frames", (SETTLE if settle else FRAMES) + (MOVE_FRAMES if moving else 0)).set("dt", 0.01)
        if settle:
            p.set("gravity", [0.0, -9.8, 0.0])
        else:
            p.set("gravity", [0.0, 0.0, 0.0])
            if moving:
                # the pins carry the cloth with momentum on; inactive momentum (no inertia) only once they let go
                p.dyn("inactive-momentum").time(T_MOVE).hold().change(True)
            else:
                p.set("inactive-momentum")
        session = session.build()
        session.start(blocking=True)
        got = session.get.vertex()
        if got is None:
            raise RuntimeError("no frame came back")
        Vy, frame = got
        # the solver hands the vertices back in its own order: matched through the first saved frame, which is
        # the input itself
        first = session.get.vertex(0)
        if first is None or int(first[1]) != 0:
            raise RuntimeError("no frame 0 to match the vertex order: %r" % (None if first is None else first[1]))
        S0 = np.asarray(first[0], dtype=np.float64)
        A_in = to_y(V0)
        order = np.empty(len(A_in), dtype=np.int64)
        for c in range(0, len(A_in), 512):          # nearest point, in chunks
            d = ((A_in[c:c + 512, None, :] - S0[None, :, :]) ** 2).sum(-1)
            order[c:c + 512] = d.argmin(1)
        if len(np.unique(order)) != len(order):
            raise RuntimeError("vertex order: %d points matched twice" % (len(order) - len(np.unique(order))))
        if moving:
            # where the pins left the cloth: against where they were taking it
            for fr in (MOVE_FRAMES // 2, MOVE_FRAMES, MOVE_FRAMES + 2):
                gr = session.get.vertex(fr)
                if gr is not None:
                    Vr = to_z(np.asarray(gr[0], dtype=np.float64)[order])
                    rec.setdefault("distancia_ao_alvo_cm", {})[str(int(gr[1]))] = round(float(np.linalg.norm(Vr - V, axis=1).max()) * 100, 2)
        V = to_z(np.asarray(Vy, dtype=np.float64)[order])
        rec["quadro_final"] = int(frame)
        rec["terminou"] = bool(session.finished())
    except Exception as e:
        rec["erro"] = "%s: %s" % (type(e).__name__, e)
        rec["traceback"] = traceback.format_exc()[-2000:]
        try:
            rec["log"] = session.get.log.stderr(40)
        except Exception:
            pass
        report.append(rec)
        print("ERRO", tag, rec["erro"], flush=True)
        break
    gaps = {seam_names[s]: np.linalg.norm(V[seams[s][:, 0]] - V[seams[s][:, 1]], axis=1) for s in done}
    rec["costuras_abertas_cm"] = {n: [round(float(x.mean()) * 100, 2), round(float(x.max()) * 100, 2)] for n, x in gaps.items()}
    L3 = np.linalg.norm(V[edges[:, 0]] - V[edges[:, 1]], axis=1)
    s = (L3 - flat_len) / np.maximum(flat_len, 1e-9)
    rec["esticamento_pct"] = {"medio": round(float(np.abs(s).mean()) * 100, 2), "p99": round(float(np.percentile(np.abs(s), 99)) * 100, 2),
                              "max": round(float(np.abs(s).max()) * 100, 2)}
    rec["segundos"] = round(time.time() - t0, 1)
    np.savez(os.path.join(out, "%s.npz" % tag), V=V, F=F)
    report.append(rec)
    json.dump(report, open(os.path.join(out, "%s_%s_relatorio.json" % (name, garment)), "w"), indent=1, ensure_ascii=False)
    print("ETAPA", tag, "esticamento", rec["esticamento_pct"], "maior abertura",
          max((v[1] for v in rec["costuras_abertas_cm"].values()), default=0), "s", rec["segundos"], flush=True)
json.dump(report, open(os.path.join(out, "%s_%s_relatorio.json" % (name, garment)), "w"), indent=1, ensure_ascii=False)
print("FIM", name, garment, flush=True)
