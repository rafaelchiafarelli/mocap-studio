"""Dressing on the body in the T pose (Rafael 2026-11-29, third try: "a pressão é para fazer o papel do corpo ... é
possível fazer já no corpo? daí não precisa da pressão"; "podemos fazer na pose T"). Export for vestir_zozo_rodar.py:

    BLENDER -b --python human-model/investigations/rig-danca/vestir_t_exportar.py -- OUT_DIR NAME BODY.blend MOLDE.json \
        [--roupa casaco] [--iter 600] [--sem-capuz] [--costura 1.0]

The body: BODY.blend's Cibele as she is (nothing thinned), arms turned to the T pose (vestir_exportar.arms), without
MPFB's helpers, as a collider moving on the solver's timeline: costura (T, 1 s), assentar (gravity, 0.5 s), T para A
(1 s), then the blend's frames (A held, the start, the walk).
The garment: molde_aproximar.py's rolled placement round the T-posed body (sleeves at their own width), then BASTED
here before the solver, so no seam starts open and drags cloth across (2026-11-29: seams 6-29 cm apart pulled the
cloth inwards): an iterative projection that keeps every mesh edge at its flat-pattern length, brings the two sides
of every seam to SEAM_TARGET apart, and keeps every point CLEAR outside the skin. ZOZO takes the start as the rest
shape, so what the basting leaves in edge lengths is the garment's error: reported. The bending rest is the flat
pattern (flat_cm), given to the solver, so the basting's lumps are not remembered as the cloth's shape.
"""
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import molde_em_volta as EV
import molde_aproximar as MA
import vestir_exportar as VX

SEAM_TARGET = 0.005   # metres between the two sides of a seam after basting (touching pieces are refused)
CLEAR = 0.015         # metres every garment point keeps outside the skin
PHASES = [("costura", 1.0), ("assentar", 0.5), ("t_para_a", 1.0)]
CUT_Z = {"casaco": 0.45, "shorts": 0.30}   # the collider kept above this height (rest, metres): MPFB's toes cross each other at rest
                           # (14 triangles), which the solver refuses once the body moves; the jacket never reaches them


SEAM_STEP = 0.25      # share of the remaining seam gap closed per round (all at once stretched the pattern 43%, p99)
EDGE_PASSES = 10
RELAX = 200           # last rounds: the seams held where they are, the edges and the skin only


def baste(X, edges, L0, pairs, tree, iters, log):
    """Position-based basting. Each round: the seams pulled a step towards their meeting point (ramping up over the
    first half), then the edges back to their flat lengths (Jacobi, EDGE_PASSES passes), then the skin pushed out;
    the last RELAX rounds without the seam pull."""
    X = X.copy()
    a, b = edges[:, 0], edges[:, 1]
    pa, pb = pairs[:, 0], pairs[:, 1]
    n = len(X)
    cnt = np.bincount(np.concatenate([a, b]), minlength=n).astype(float)[:, None]
    for it in range(iters + RELAX):
        w = min(1.0, 2.0 * it / iters) * SEAM_STEP if it < iters else 0.0
        d = X[pb] - X[pa]
        L = np.linalg.norm(d, axis=1, keepdims=True)
        move = (1 - SEAM_TARGET / np.maximum(L, 1e-9)) * d * 0.5 * w
        move[L[:, 0] < SEAM_TARGET] = 0.0
        X[pa] += move
        X[pb] -= move
        for _ in range(EDGE_PASSES):
            d = X[b] - X[a]
            L = np.linalg.norm(d, axis=1, keepdims=True)
            c = (1 - L0[:, None] / np.maximum(L, 1e-9)) * d * 0.5
            acc = np.zeros_like(X)
            np.add.at(acc, a, c)
            np.add.at(acc, b, -c)
            X += acc / np.maximum(cnt, 1)
        for i in range(n):
            loc, nrm, _, dist = tree.find_nearest(Vector(X[i]))
            if loc is None:
                continue
            s = (Vector(X[i]) - loc).dot(nrm)
            if s < CLEAR:
                X[i] = np.array(loc + nrm * CLEAR)
        if it % 100 == 0 or it == iters + RELAX - 1:
            gap = np.linalg.norm(X[pb] - X[pa], axis=1)
            Ls = np.linalg.norm(X[b] - X[a], axis=1)
            st = np.abs(Ls - L0) / L0
            log.append("alinhavo %d: costura media %.1f max %.1f cm; aresta fora do molde media %.2f%% p99 %.2f%% max %.1f%%"
                       % (it, gap.mean() * 100, gap.max() * 100, st.mean() * 100, np.percentile(st, 99) * 100, st.max() * 100))
    return X


def thumbs(rig, w, palm):
    """Each thumb's three bones turned towards the hand's own axis (plus PALM of its z axis), by w in [0, 1]."""
    from mathutils import Quaternion
    if w <= 0:
        return
    for s_ in ("L", "R"):
        hand = rig.pose.bones["hand.%s" % s_]
        bpy.context.view_layer.update()
        target = (hand.matrix.col[1].xyz.normalized() + palm * hand.matrix.col[2].xyz.normalized()).normalized()
        for n in ("thumb.01", "thumb.02", "thumb.03"):
            pb = rig.pose.bones["%s.%s" % (n, s_)]
            bpy.context.view_layer.update()
            M = pb.matrix.copy()
            R = Quaternion().slerp(VX.rot_between(M.col[1].xyz, target).to_quaternion(), w).to_matrix()
            N = (R @ M.to_3x3()).to_4x4()
            N.translation = M.translation
            pb.matrix = N
    bpy.context.view_layer.update()


def legs(rig, w, deg):
    """Each thigh turned outwards about the body's front-to-back axis through its head, by deg * w (Rafael
    2026-11-30, Carla's shorts: the inseam's edges need room between the legs, as the thumbs for the sleeves)."""
    from mathutils import Matrix
    if w <= 0 or not deg:
        return
    for s_, sign in (("L", -1.0), ("R", 1.0)):
        pb = rig.pose.bones["thigh.%s" % s_]
        bpy.context.view_layer.update()
        M = pb.matrix.copy()
        R = Matrix.Rotation(math.radians(sign * deg * w), 3, "Y")
        N = (R @ M.to_3x3()).to_4x4()
        N.translation = M.translation
        pb.matrix = N
    bpy.context.view_layer.update()


def arms_out(rig, w, deg):
    """Each upper arm turned outwards about the body's front-to-back axis through its head, by deg * w, over the
    motion's pose (Rafael 2026-11-30: in CMU 16_16 the upper arm runs 2-3 mm from the chest and the forearm reaches the
    hip, and the cloth between them is pinched: the runs stopped at frames 135-140). Interim, until task
    animation-body/pose-corrections/3-limb-clearance measures and corrects per frame."""
    from mathutils import Matrix
    if w <= 0 or not deg:
        return
    for s_, sign in (("L", -1.0), ("R", 1.0)):
        pb = rig.pose.bones["upper_arm.%s" % s_]
        bpy.context.view_layer.update()
        M = pb.matrix.copy()
        R = Matrix.Rotation(math.radians(sign * deg * w), 3, "Y")
        N = (R @ M.to_3x3()).to_4x4()
        N.translation = M.translation
        pb.matrix = N
    bpy.context.view_layer.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, name, blend, molde_path = argv[:4]
    garment = VX.opt(argv, "--roupa", "casaco")
    iters = VX.opt(argv, "--iter", 600, int)
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = ["corpo", "rig"]
        dst.scenes = src.scenes[:1]
    sc = bpy.context.scene
    for o in dst.objects:
        sc.collection.objects.link(o)
    body, rig = bpy.data.objects["corpo"], bpy.data.objects["rig"]
    n_action = dst.scenes[0].frame_end - dst.scenes[0].frame_start + 1
    sc.render.fps = VX.FPS
    sc.frame_set(1)
    rig.location.x -= (rig.matrix_world @ rig.pose.bones["spine"].head).x
    bpy.context.view_layer.update()
    col = body.copy()
    col.data = body.data.copy()
    sc.collection.objects.link(col)
    hidx = {g.index for g in col.vertex_groups if g.name.startswith(VX.HELPER_PREFIXES)}
    bodyg = col.vertex_groups.get("body")
    drop = [v.index for v in col.data.vertices if any(e.group in hidx and e.weight > 0 for e in v.groups)
            and not (bodyg and any(e.group == bodyg.index and e.weight > 0 for e in v.groups))]
    bm = bmesh.new()
    bm.from_mesh(col.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(col.data)
    bm.free()
    for mo in list(col.modifiers):
        if mo.type != "ARMATURE":
            col.modifiers.remove(mo)
    for mo in body.modifiers:
        if mo.type == "MASK":
            mo.show_viewport = False
    Fb = np.array([p.vertices[:] for p in col.data.polygons], dtype=np.int32)
    VX.arms(rig, 1.0)
    spread = VX.opt(argv, "--pernas-abertas", 0.0, float)    # the dressing pose the pieces are placed round
    if spread:
        legs(rig, 1.0, spread)
    VT_full = VX.evaluated(body)
    VT = VX.evaluated(col)
    tree = BVHTree.FromPolygons([tuple(p) for p in VT], [tuple(map(int, f)) for f in Fb])
    MA.EV.rest_verts = lambda ob: VT_full
    MA.SLEEVE_OWN_WIDTH = True
    MA.SLEEVE_CONE = "--manga-cone" in argv     # 2026-11-30: sleeves rolled as cones, closed to the end
    B = MA.body_data(body, 0.0)
    molde = json.load(open(molde_path))
    pieces = molde[garment]["ajustado"]
    # --cos-escala K (Rafael 2026-11-30: "the waistband has to increase in size by 20%"): the waistband pieces
    # lengthened by K about their middle, their height kept
    k_cos = VX.opt(argv, "--cos-escala", 1.0, float)
    if k_cos != 1.0:
        for pn in [n_ for n_ in pieces if n_.startswith("Cos")]:
            xs_ = [q[0] for _, pts in pieces[pn]["edges"] for q in pts]
            cx_ = (min(xs_) + max(xs_)) / 2
            pieces[pn] = {"edges": [(en, [((q[0] - cx_) * k_cos + cx_, q[1]) for q in pts]) for en, pts in pieces[pn]["edges"]]}
    seams_def = [tuple(s) for s in molde[garment]["costuras"]]
    log = []
    place = (MA.jacket if garment == "casaco" else MA.shorts)(pieces, B, log)
    if "--sem-capuz" in argv:
        # Rafael 2026-11-29: "o pescoço está completamente errado... seria possível tirar o capuz?": the hood's
        # pieces and seams left out (after placing: the placement reads them); the neckline stays an open edge
        pieces = {k: v for k, v in pieces.items() if not k.startswith("Capuz")}
        seams_def = [s for s in seams_def if s[0] in pieces and s[2] in pieces]
        log.append("sem capuz")
    cols = {pn: EV.material(pn, (0.8, 0.6, 0.7)) for pn in pieces}
    info = {}
    ob, _, _, _ = MA.garment_mesh("%s_%s" % (name, garment), pieces, seams_def, place, sc.collection, cols, info)
    me = ob.data
    me.calc_loop_triangles()
    V_roll = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    F = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
    names = list(pieces)
    piece = np.array([names.index(p) for p in info["piece"]], dtype=np.int32)
    flat = np.array(info["flat_cm"]) / 100.0
    seam_names = ["%s.%s + %s.%s" % k for k, _ in info["seams"]]
    seam_rows = [np.array(v, dtype=np.int32).reshape(-1, 2) for _, v in info["seams"]]
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
    L0 = np.linalg.norm(flat[E[:, 0]] - flat[E[:, 1]], axis=1)
    pairs = np.concatenate(seam_rows)
    gap0 = {n_: round(float(np.linalg.norm(V_roll[r[:, 0]] - V_roll[r[:, 1]], axis=1).max() * 100), 1) for n_, r in zip(seam_names, seam_rows)}
    # each sleeve slid out along its arm (whole: no stretch) until it crosses neither trunk piece (as inflar_exportar.py)
    if garment == "casaco":     # the shorts have no sleeves (2026-11-30, Carla's shorts)
        fp0 = piece[F[:, 0]]
        tr = lambda sel: BVHTree.FromPolygons([tuple(p) for p in V_roll], [tuple(map(int, f)) for f in F[sel]])
        trunk = tr(np.isin(fp0, [names.index("Frente"), names.index("Costas")]))
        slid = {}
        for s_, side in (("L", "l"), ("R", "r")):
            k = names.index("Manga_" + s_)
            ax = B["j"]["%s-hand" % side] - B["j"]["%s-shoulder" % side]
            ax /= np.linalg.norm(ax)
            moved = 0.0
            while trunk.overlap(tr(fp0 == k)) and moved < 0.3:
                V_roll[piece == k] += 0.005 * ax
                moved += 0.005
            slid["Manga_" + s_] = round(moved * 100, 1)
        log.append("mangas deslizadas pelo braco ate nao cruzar o tronco (cm): %s" % slid)
    # --iter 0: no basting; the rolled pieces as they are (exactly the pattern's size) and the solver sews them over
    # the body (2026-11-29: basting closed the seams only by stretching 1% of the edges 25-43%)
    V = baste(V_roll, E, L0, pairs, tree, iters, log) if iters > 0 else V_roll.copy()
    gap1 = {n_: round(float(np.linalg.norm(V[r[:, 0]] - V[r[:, 1]], axis=1).max() * 100), 1) for n_, r in zip(seam_names, seam_rows)}
    # crossings the solver would refuse: triangles of different pieces overlapping (seam neighbours excepted by
    # the 5 mm gap), and points inside the skin
    fp = piece[F[:, 0]]
    trees = {k: BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, f)) for f in F[fp == k]]) for k in range(len(names))}
    cross = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            o = trees[i].overlap(trees[j])
            if o:
                cross["%s x %s" % (names[i], names[j])] = len(o)
    # each hood half moved whole upwards (no stretch) until it keeps CLEAR off the skin: pushing its points one by
    # one folded the left half into itself at the neck (19 crossings, refused by the solver), and sideways its foot
    # met the trapezius (still 5 points in after 10 cm)
    def near_skin(idx):
        for i in idx:
            loc, nrm, _, _ = tree.find_nearest(Vector(V[i]))
            if loc is not None and (Vector(V[i]) - loc).dot(nrm) < CLEAR:
                return True
        return False
    hood_shift = {}
    for pn in ("Capuz_L", "Capuz_R"):
        if pn not in names:
            continue
        idx = np.nonzero(piece == names.index(pn))[0]
        moved = 0.0
        while near_skin(idx) and moved < 0.15:
            V[idx, 2] += 0.005
            moved += 0.005
        hood_shift[pn] = round(moved * 100, 1)
    log.append("metades do capuz levantadas (cm): %s" % hood_shift)
    inside = {}
    for i, p in enumerate(V):
        loc, nrm, _, _ = tree.find_nearest(Vector(p))
        if loc is not None and (Vector(p) - loc).dot(nrm) < CLEAR:
            if (Vector(p) - loc).dot(nrm) < 0:
                inside[names[piece[i]]] = inside.get(names[piece[i]], 0) + 1
            V[i] = np.array(loc + nrm * CLEAR)      # pushed out to CLEAR: the only change to the rolled pieces
    log.append("pontos dentro da pele empurrados para %.1f cm fora: %s" % (CLEAR * 100, inside))
    # triangles crossing the skin with all three corners outside (a 2 cm triangle over a hollow): their corners
    # pushed out 5 mm at a time along the skin's normal until none crosses (the solver refuses any crossing)
    pushed = {}
    for rnd in range(30):
        ct = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, f)) for f in F])
        hits = {fi for fi, _ in ct.overlap(tree)}
        if not hits:
            break
        for vi in {int(v) for fi in hits for v in F[fi]}:
            loc, nrm, _, _ = tree.find_nearest(Vector(V[vi]))
            V[vi] += np.array(nrm) * 0.005
            pushed[names[piece[vi]]] = pushed.get(names[piece[vi]], 0) + 1
    log.append("triangulos atravessando a pele: %d rodadas, empurroes por peca %s, sobraram %d" % (rnd, pushed, len(hits)))
    # the body on the solver's timeline: T held while sewing, gravity, T to A, then the blend's frames
    sew_s = VX.opt(argv, "--costura", 1.0, float)   # seconds of sewing in T (2026-11-29: 1 s left a shoulder 7 cm open)
    VX.PHASES = [(p_, sew_s if p_ == "costura" else d_) for p_, d_ in PHASES]
    tl = VX.timeline(n_action)
    frames = np.empty((len(tl), len(VT), 3), dtype=np.float32)
    # --polegar-dentro P (Rafael, 2026-11-30): the thumbs tucked in while dressing, as a person does with a tight
    # sleeve, opening as the arms come down. The open thumb makes the hand 27.7 cm round, the sleeve's end is 24.9
    # (+8 %); tucked (along the hand, P towards the palm, -0.3 tested) the hand is at most 20.8 cm
    palm = VX.opt(argv, "--polegar-dentro", None, float)
    arms_deg = VX.opt(argv, "--bracos-abertos", 0.0, float)
    thumb_bones = [rig.pose.bones["%s.%s" % (n, s_)] for s_ in ("L", "R") for n in ("thumb.01", "thumb.02", "thumb.03")]
    for k, (t, ph, af, w_t, g) in enumerate(tl):
        sc.frame_set(af)
        VX.arms(rig, w_t)
        base = [pb.matrix_basis.copy() for pb in thumb_bones]
        thigh_base = [rig.pose.bones["thigh.%s" % s_].matrix_basis.copy() for s_ in ("L", "R")]
        arm_base = [rig.pose.bones["upper_arm.%s" % s_].matrix_basis.copy() for s_ in ("L", "R")]
        arms_out(rig, 1.0 - w_t, arms_deg)       # the arms open as they come down from T, and stay open walking
        if palm is not None:
            thumbs(rig, w_t, palm)
        legs(rig, w_t, spread)
        frames[k] = VX.evaluated(col)
        for pb, mb in zip(thumb_bones, base):
            pb.matrix_basis = mb
        for s_, mb in zip(("L", "R"), thigh_base):
            rig.pose.bones["thigh.%s" % s_].matrix_basis = mb
        for s_, mb in zip(("L", "R"), arm_base):
            rig.pose.bones["upper_arm.%s" % s_].matrix_basis = mb
    if palm is not None:
        log.append("polegares dentro (palma %.2f) na costura, abrindo com os bracos de T para A" % palm)
    np.savez(os.path.join(out_dir, "%s_%s.npz" % (name, garment)), V=V, V_enrolado=V_roll, F=F, flat_cm=flat * 100, piece=piece,
             piece_names=np.array(names), seam_names=np.array(seam_names), sem_pressao=np.zeros(len(V), bool),
             **{"seam_%d" % i: r for i, r in enumerate(seam_rows)})
    keep_v = np.ones(len(VT), bool)
    if garment in CUT_Z:
        keep_v = frames[0][:, 2] > CUT_Z[garment]
        Fk = Fb[keep_v[Fb].all(1)]
        used = np.unique(Fk)
        remap = -np.ones(len(VT), int)
        remap[used] = np.arange(len(used))
        Fb, frames = remap[Fk].astype(np.int32), frames[:, used]
        log.append("colisor cortado abaixo de %.2f m: %d de %d vertices" % (CUT_Z[garment], len(used), len(VT)))
    np.savez(os.path.join(out_dir, "%s_corpo.npz" % name), F=Fb, frames=frames)
    plan = {"fps": VX.FPS, "fases": VX.PHASES, "quadros": len(tl), "fase_por_quadro": [p for _, p, _, _, _ in tl], "roupa": garment,
            "molde": os.path.basename(molde_path), "costuras_abertas_cm_enrolado": gap0, "costuras_abertas_cm_alinhavado": gap1,
            "pecas_que_se_cruzam": cross, "pontos_dentro_do_corpo": inside, "registro": log, "vertices": len(V)}
    json.dump(plan, open(os.path.join(out_dir, "%s_%s_plano.json" % (name, garment)), "w"), indent=1, ensure_ascii=False)
    print("RESULT", json.dumps({k: plan[k] for k in ("costuras_abertas_cm_alinhavado", "pecas_que_se_cruzam", "pontos_dentro_do_corpo", "registro")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
