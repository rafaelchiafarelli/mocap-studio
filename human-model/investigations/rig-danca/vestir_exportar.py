"""Dressing by inflation, export (Rafael 2026-11-29: "costure tudo e deixe o volume interno com o volume gerado pelo
tecido esticado; esse mesh a gente posiciona sobre o personagem; depois deixa o zozo ajustar"; start in the T pose,
then the A pose, then walk). Writes what vestir_zozo_rodar.py (the solver's own Python) needs:

    BLENDER -b --python human-model/investigations/rig-danca/vestir_exportar.py -- OUT_DIR NAME BODY.blend MOLDE.json \
        [--roupa casaco] [--fino 0.5]

The body (BODY.blend: "corpo" rigged by "rig", its action the A pose, a start and a walk, caminhada_cmu.py) is
exported as a collider moving frame by frame on the solver's timeline (24 fps):
- costura (0-1.5 s): the T pose (upper arm, forearm and hand turned to horizontal, direction only), the body thin:
  every skin point pulled towards its bones (the closest point of each weighted bone, by weight) to FINO of its
  distance, so the garment is sewn round it without touching it;
- crescer (1.5-2.5 s): thin to full, still in T;
- esvaziar (2.5-3 s): the pressure goes to 0 (in the solver); assentar (3-3.5 s): gravity on;
- T para A (3.5-4.5 s); then the blend's own frames 1..end (A held, the start, the walk).
The garment: molde_aproximar.py's placement (each piece rolled, isometric, onto cylinders round the T-posed body: no
stretch, as ZOZO takes the start as the rest shape), every seam of the garment at once. Each piece's faces turned to
point away from the body (the pressure pushes along the face normal). The openings found from the mesh: boundary
edges not sewn, joined through the seams; the lowest (the hem, crossed by the trunk) is left open and the solver
puts the origin at its centre (ZOZO's pressure is the gradient of the volume to the origin: an opening in a plane
through the origin is closed by that plane); every other one gets a lid (vestir_zozo_rodar.py: own object, no
collision): the cuffs and the neck a sock long enough to pass the hand or the head. The hood has no pressure (its
halves cross at the front neck: no simple opening to close).
Blender coordinates (Z up, metres), the body at x = 0 on frame 1.
"""
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import molde_ard as A
import molde_em_volta as EV
import molde_aproximar as MA

HELPER_PREFIXES = ("helper-", "joint-", "HelperGeometry", "JointCubes")
FPS = 24
PHASES = [("costura", 1.5), ("crescer", 1.0), ("esvaziar", 0.5), ("assentar", 0.5), ("t_para_a", 1.0)]
ARM = ("upper_arm", "forearm", "hand")
LID_AWAY = 0.005
SOCK_PAST_HAND = 0.04


def opt(argv, name, default, cast=str):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def rot_between(a, b):
    return Vector(a).normalized().rotation_difference(Vector(b).normalized()).to_matrix()


def arms(rig, w):
    """Upper arm, forearm and hand towards the horizontal (the character's left = +X), by w in [0, 1], direction
    only, over whatever pose the action has set."""
    if w <= 0:
        return
    for s, sign in (("L", 1.0), ("R", -1.0)):
        for n in ARM:
            pb = rig.pose.bones["%s.%s" % (n, s)]
            bpy.context.view_layer.update()
            M = pb.matrix.copy()
            q = rot_between(M.col[1].xyz, (sign, 0.0, 0.0)).to_quaternion()
            R = Quaternion().slerp(q, w).to_matrix()
            N = (R @ M.to_3x3()).to_4x4()
            N.translation = M.translation
            pb.matrix = N
    bpy.context.view_layer.update()


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    e.to_mesh_clear()
    M = np.array(ob.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def bone_weights(ob, rig):
    """Per vertex, its deforming bones and weights (normalised)."""
    deform = {b.name for b in rig.data.bones if b.use_deform}
    gname = {g.index: g.name for g in ob.vertex_groups}
    rows = []
    for v in ob.data.vertices:
        ws = [(gname[e.group], e.weight) for e in v.groups if e.weight > 0 and gname[e.group] in deform]
        t = sum(w for _, w in ws)
        rows.append([(n, w / t) for n, w in ws] if t > 0 else [])
    return rows


def thin(V, rows, rig, factor):
    """Every point pulled towards its bones: to FACTOR of its distance from the weighted closest bone points."""
    seg = {}
    Mw = rig.matrix_world
    for pb in rig.pose.bones:
        seg[pb.name] = (np.array(Mw @ pb.head), np.array(Mw @ pb.tail))
    C = V.copy()
    for i, r in enumerate(rows):
        if not r:
            continue
        c = np.zeros(3)
        for n, w in r:
            a, b = seg[n]
            ab = b - a
            t = np.clip((V[i] - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
            c += w * (a + t * ab)
        C[i] = c
    return C + factor * (V - C)


def timeline(n_action):
    """(time, phase, action frame, arms-to-T weight, thin->full weight) per solver frame."""
    out, t0 = [], 0.0
    for name, dur in PHASES:
        n = round(dur * FPS)
        for k in range(n):
            u = k / n
            w_t = 1.0 - smooth(u) if name == "t_para_a" else 1.0
            g = 0.0 if name == "costura" else smooth(u) if name == "crescer" else 1.0
            out.append((t0 + k / FPS, name, 1, w_t, g))
        t0 += n / FPS
    for f in range(1, n_action + 1):
        out.append((t0 + (f - 1) / FPS, "acao", f, 0.0, 1.0))
    return out


def openings(F, seams, V):
    """The garment's openings: boundary edges (one face) not sewn, with the sewn vertex pairs joined. Returns a list
    of loops, each a list of (vertex, next vertex) boundary edges in order (garment vertex indices)."""
    parent = list(range(len(V)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for rows in seams:
        for a, b in rows:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
    count, half = {}, {}
    for f in F:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            k = (min(a, b), max(a, b))
            count[k] = count.get(k, 0) + 1
            half[k] = (a, b)
    boundary = [half[k] for k, c in count.items() if c == 1]
    merged = {}
    for a, b in boundary:
        k = (min(find(a), find(b)), max(find(a), find(b)))
        if k[0] == k[1]:
            continue
        merged.setdefault(k, []).append((a, b))
    open_edges = [v[0] for k, v in merged.items() if len(v) == 1]
    nxt = {}
    for a, b in open_edges:
        nxt.setdefault(find(a), []).append((a, b))
    loops, used = [], set()
    for e in open_edges:
        if e in used:
            continue
        loop, cur = [], e
        while cur not in used:
            used.add(cur)
            loop.append(cur)
            cand = [x for x in nxt.get(find(cur[1]), []) if x not in used]
            if not cand:
                break
            cur = cand[0]
        loops.append(loop)
    return loops


def lid(rim, centre, along=None, sock=0.0, rings=3, step=0.03):
    """A closing surface for one opening: optionally a sock (a tube SOCK metres long along ALONG), then a disk of
    concentric rings to the centre. Starts LID_AWAY out of the garment. V's first len(rim) points are the rim, in
    order; faces in the fan order (rim i -> i+1); the caller turns them to match the garment."""
    out_dir = rim.mean(0) - centre if along is None else along
    out_dir = out_dir / np.linalg.norm(out_dir)
    n = len(rim)
    rim = rim + LID_AWAY * out_dir
    layers = [rim]
    for k in range(1, int(math.ceil(sock / step)) + 1 if sock > 0 else 1):
        layers.append(rim + out_dir * min(k * step, sock))
    end = layers[-1]
    c = end.mean(0)
    for k in range(rings - 1, 0, -1):
        layers.append(c + (end - c) * k / rings)
    V = np.vstack(layers + [c[None]])
    F = []
    for r in range(len(layers) - 1):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            F += [(a, b, b + n), (a, b + n, a + n)]
    ctr = len(V) - 1
    for i in range(n):
        F.append(((len(layers) - 1) * n + i, (len(layers) - 1) * n + (i + 1) % n, ctr))
    return V, np.array(F, dtype=np.int32)


def orient_pieces(V, F, piece, names, B):
    """Each piece's faces turned away from the body (the pressure pushes along the face normal): by a vote of its
    faces against the nearest skeleton segment (neck-pelvis, shoulder-hand), the hood's against the head's centre."""
    F = F.copy()
    j = B["j"]
    segs = [(j["neck"], j["pelvis"])] + [(j["%s-shoulder" % s], j["%s-hand" % s]) for s in "lr"]
    head_c = B["head"].mean(0)
    fc = V[F].mean(1)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])

    def axis_point(p, hood):
        if hood:
            return head_c
        best, bd = None, 1e9
        for a, b in segs:
            ab = b - a
            t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
            q = a + t * ab
            d = np.linalg.norm(p - q)
            if d < bd:
                best, bd = q, d
        return best
    fpiece = piece[F[:, 0]]
    flips = {}
    for k, pn in enumerate(names):
        sel = np.nonzero(fpiece == k)[0]
        if not len(sel):
            continue
        hood = pn.startswith("Capuz")
        vote = sum(np.sign(nrm[i] @ (fc[i] - axis_point(fc[i], hood))) for i in sel)
        if vote < 0:
            F[sel] = F[sel][:, [0, 2, 1]]
        flips[pn] = bool(vote < 0)
    return F, flips


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, name, blend, molde_path = argv[:4]
    garment = opt(argv, "--roupa", "casaco")
    fino = opt(argv, "--fino", 0.5, float)
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = ["corpo", "rig"]
        dst.scenes = src.scenes[:1]
    sc = bpy.context.scene
    for o in dst.objects:
        sc.collection.objects.link(o)
    body, rig = bpy.data.objects["corpo"], bpy.data.objects["rig"]
    src_scene = dst.scenes[0]
    n_action = src_scene.frame_end - src_scene.frame_start + 1
    sc.render.fps = FPS
    sc.frame_set(1)
    rig.location.x -= (rig.matrix_world @ rig.pose.bones["spine"].head).x
    bpy.context.view_layer.update()
    # the collider: the body without MPFB's helpers (costura_exportar.py)
    col = body.copy()
    col.data = body.data.copy()
    sc.collection.objects.link(col)
    hidx = {g.index for g in col.vertex_groups if g.name.startswith(HELPER_PREFIXES)}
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
        if mo.type not in ("ARMATURE",):
            col.modifiers.remove(mo)
    for mo in body.modifiers:
        if mo.type == "MASK":
            mo.show_viewport = False
    Fb = np.array([p.vertices[:] for p in col.data.polygons], dtype=np.int32)
    rows = bone_weights(col, rig)
    # the T pose, frame 1: landmarks from the whole body (helpers included: the tape reads MPFB's joint groups)
    arms(rig, 1.0)
    VT_full = evaluated(body)
    VT = evaluated(col)
    V_thin = thin(VT, rows, rig, fino)
    # the garment round the T-posed body (molde_aproximar.py's placement)
    MA.EV.rest_verts = lambda ob: VT_full
    B = MA.body_data(body, 0.0)
    molde = json.load(open(molde_path))
    pieces = molde[garment]["ajustado"]
    seams_def = [tuple(s) for s in molde[garment]["costuras"]]
    report = []
    place = (MA.jacket if garment == "casaco" else MA.shorts)(pieces, B, report)
    cols = {pn: EV.material(pn, (0.8, 0.6, 0.7)) for pn in pieces}
    info = {}
    ob, pairs, stretch, vpiece = MA.garment_mesh("%s_%s" % (name, garment), pieces, seams_def, place, sc.collection, cols, info)
    me = ob.data
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    F = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
    names = list(pieces)
    piece = np.array([names.index(p) for p in info["piece"]], dtype=np.int32)
    seam_names = ["%s.%s + %s.%s" % k for k, _ in info["seams"]]
    seam_rows = [np.array(v, dtype=np.int32).reshape(-1, 2) for _, v in info["seams"]]
    F, flips = orient_pieces(V, F, piece, names, B)
    j = B["j"]
    # openings of the pressurised part. The hood is left without pressure: each half's neck_over crosses to the
    # other side of the front neck, so its face opening is no simple loop a lid could close; it hangs free and the
    # growing head shapes it. The pressurised surface is then trunk + sleeves, open at the hem, the cuffs and the neck.
    unpress = np.array([names[p].startswith("Capuz") for p in piece])
    F_p = F[~unpress[F[:, 0]]]
    seams_p = [r for r in seam_rows if not unpress[r[0, 0]] and not unpress[r[0, 1]]]
    loops = openings(F_p, seams_p, V)
    loops = [L for L in loops if len(L) >= 3]
    loops.sort(key=lambda L: -len(L))
    ctr = V[~unpress].mean(0)
    desc = []
    for L in loops:
        idx = [a for a, _ in L]
        P = V[idx]
        desc.append({"pontos": len(idx), "centro": P.mean(0).round(3).tolist(), "z_medio": round(float(P[:, 2].mean()), 3)})
    hem = min(range(len(loops)), key=lambda k: V[[a for a, _ in loops[k]]][:, 2].mean())
    lids = []
    for k, L in enumerate(loops):
        if k == hem:
            continue
        idx = np.array([a for a, _ in L])
        P = V[idx]
        c = P.mean(0)
        along, sock, kind = None, 0.0, "disco"
        for s in "lr":
            h, sh = j["%s-hand" % s], j["%s-shoulder" % s]
            if np.linalg.norm(c - h) < 0.30:
                along, kind = (h - sh) / np.linalg.norm(h - sh), "punho"
        if along is None and abs(c[2] - B["neck_base_z"]) < 0.12:
            along, kind = np.array((0.0, 0.0, 1.0)), "decote"
        if along is not None:
            # a sock past whatever of the body lies beyond the opening, within 15 cm of its axis
            rel = VT - c
            ax = rel @ along
            near = (ax > -0.05) & (np.linalg.norm(rel - np.outer(ax, along), axis=1) < 0.15)
            sock = (float(ax[near].max()) if near.any() else 0.2) + SOCK_PAST_HAND
        Vl, Fl = lid(P, ctr, along, sock)
        # orientation: a loop runs along the garment's own boundary half-edges (rim i -> i+1, as in its faces) and
        # the lid's fan has the same order, so the lid is turned to run against them: one consistent closed surface
        Fl = Fl[:, [0, 2, 1]]
        lids.append({"V": Vl, "F": Fl, "aro": idx, "meia_m": round(sock, 3), "tipo": kind})
        desc[k]["tampa"] = "%s, meia %.0f cm" % (kind, sock * 100) if sock else kind
    desc[hem]["tampa"] = "barra: aberta, origem no centro"
    hem_idx = np.array([a for a, _ in loops[hem]])
    # the body on the solver's timeline
    tl = timeline(n_action)
    frames = np.empty((len(tl), len(VT), 3), dtype=np.float32)
    for i, (t, ph, af, w_t, g) in enumerate(tl):
        sc.frame_set(af)
        arms(rig, w_t)
        Vf = evaluated(col)
        if g < 1.0:
            Vf = V_thin + g * (Vf - V_thin) if ph in ("costura", "crescer") else Vf
        frames[i] = Vf
    np.savez(os.path.join(out_dir, "%s_%s.npz" % (name, garment)), V=V, F=F, flat_cm=np.array(info["flat_cm"]), piece=piece,
             piece_names=np.array(names), seam_names=np.array(seam_names), barra=hem_idx, sem_pressao=unpress,
             **{"seam_%d" % i: r for i, r in enumerate(seam_rows)},
             **{"tampa_%d_V" % i: l["V"] for i, l in enumerate(lids)}, **{"tampa_%d_F" % i: l["F"] for i, l in enumerate(lids)},
             **{"tampa_%d_aro" % i: l["aro"] for i, l in enumerate(lids)})
    np.savez(os.path.join(out_dir, "%s_corpo.npz" % name), F=Fb, frames=frames)
    plan = {"fps": FPS, "fases": [(p, d) for p, d in PHASES], "quadros": len(tl),
            "fase_por_quadro": [p for _, p, _, _, _ in tl], "fino": fino, "roupa": garment,
            "bocas": desc, "tampas": [{"pontos": len(l["aro"]), "meia_m": l["meia_m"], "tipo": l["tipo"]} for l in lids],
            "pecas_viradas": flips, "posicionamento": report, "vertices": len(V), "triangulos": len(F),
            "corpo_vertices": len(VT)}
    json.dump(plan, open(os.path.join(out_dir, "%s_%s_plano.json" % (name, garment)), "w"), indent=1, ensure_ascii=False)
    print("RESULT", json.dumps({k: plan[k] for k in ("quadros", "bocas", "tampas", "pecas_viradas", "vertices", "corpo_vertices")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
