"""Stage B4 (Rafael 2026-11-29): the altered pieces brought close to the body, still unsewn, without stretching them.
ZOZO takes a shell's rest shape from its starting geometry (the UV only orients it: ppf-cts-solver builder.rs
shell_rest_frame), so any stretch made while placing a piece would become the garment's size. Each piece is
therefore only rolled, as paper is: wrapped on a cylinder, which keeps every length of the flat pattern.

    BLENDER -b IN.blend --python human-model/investigations/rig-danca/molde_aproximar.py -- OUT.blend \
        CIBELE_MOLDE.json CARLA_MOLDE.json

IN.blend: moldes_em_volta_zozo.blend (bodies hidden, "<name>_colisor" colliders, ZOZO connection). Its flat
"*_em_volta" meshes and seam curves are replaced by "*_aproximado" ones. Placement (the character faces -Y):
- jacket Frente and Costas on one elliptical cylinder round the trunk, Frente centred at the front, Costas at the
  back; the cylinder's girth is the two pieces' width at the underarm plus SEAM_GAP at each side seam, grown only
  if the body needs more room (then the side seams open wider); the high shoulder points LIFT over the shoulder top;
- each sleeve rolled on a cylinder round its arm (MPFB's A pose), its middle on top of the arm, the underarm seam
  closing underneath; its girth is the cap's width plus SEAM_GAP, grown to clear the arm;
- shorts: Dianteiro, Lateral and Traseiro of each side round one elliptical cylinder at the hips, in order round the
  body; the right side's pieces LAYER further out than the left, as the crotch extensions pass the centre lines;
- the waistband halves on a cylinder at the waist; the hood halves flat at the sides of the head (as before).
Checks: every mesh edge against the flat pattern (stretch), every garment point against the collider, every seam
segment against the collider (does it cross the body), and the seam lengths.
"""
import colorsys, json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import molde_ard as A
import molde_em_volta as EV
import tape

SEAM_GAP = 0.015      # metres between two edges to be sewn
CLEAR = 0.015         # metres the cloth keeps off the skin
LIFT = 0.015
LAYER = 0.01
RING = 2000           # points on an ellipse when measuring arc length
SLEEVE_OWN_WIDTH = False   # True: each sleeve rolled at its own width (seam just SEAM_GAP open), arm or no arm
                           # (inflar_exportar.py: sewn with no body)
SLEEVE_CONE = False        # True (Rafael 2026-11-30, "the end of the sleeve ... make sure the geometry is correct"):
                           # under the cap, each height of the sleeve rolled at its own width there (a cone), not the
                           # widest width: on one cylinder the 24.9 cm end covered half of it, its seam started 14.7 cm
                           # open, and the last 10 cm folded back over the hand. Never tighter than the arm/hand + CLEAR


# ------------------------------------------------------------------ body

def body_data(body, x_off):
    """Landmarks and the skin split into trunk/legs and arms, measured with the body on x = 0."""
    verts = EV.rest_verts(body) - np.array((x_off, 0.0, 0.0))
    index = {g.index: g.name for g in body.vertex_groups}
    groups = {nm: [] for nm in index.values()}
    for v in body.data.vertices:
        for e in v.groups:
            if e.weight > 0:
                groups[index[e.group]].append(v.index)
    topo = tape.Topology([list(p.vertices) for p in body.data.polygons], groups)
    m = tape.landmarks(topo, verts)
    j = m["joint"]
    v = verts[:tape.N_BODY]

    def seg(p, a, b):
        ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)
    arm = [("l-shoulder", "l-elbow"), ("l-elbow", "l-hand"), ("r-shoulder", "r-elbow"), ("r-elbow", "r-hand")]
    trunk = [("head", "neck"), ("neck", "pelvis"), ("neck", "l-shoulder"), ("neck", "r-shoulder"), ("pelvis", "l-upper-leg"),
             ("pelvis", "r-upper-leg"), ("l-upper-leg", "l-knee"), ("r-upper-leg", "r-knee"), ("l-knee", "l-ankle"), ("r-knee", "r-ankle")]
    is_arm = np.min([seg(v, j[a], j[b]) for a, b in arm], axis=0) < np.min([seg(v, j[a], j[b]) for a, b in trunk], axis=0)
    sh = lambda p: np.asarray(p) + np.array((x_off, 0.0, 0.0))
    return {"m": m, "trunk": v[~is_arm] + np.array((x_off, 0, 0)), "arm": v[is_arm] + np.array((x_off, 0, 0)),
            "j": {k: sh(p) for k, p in j.items()}, "acromion": {"L": sh(m["acromion_l"]), "R": sh(m["acromion_r"])},
            "neck_point_z": float(m["neck_point_l"][2]), "waist": float(m["waist"]), "crotch": float(m["crotch"]),
            "neck_base_z": float(m["neck_loop"][:, 2].mean()), "x_off": x_off,
            "head": v[v[:, 2] > m["neck_loop"][:, 2].mean() + 0.04] + np.array((x_off, 0, 0))}


# ------------------------------------------------------------------ ellipses

class Ellipse:
    """x = cx + a sin(phi), y = cy - b cos(phi): phi = 0 at the front (-Y), pi/2 at the character's left (+X)."""

    def __init__(self, cx, cy, a, b):
        self.cx, self.cy, self.a, self.b = cx, cy, a, b
        phi = np.linspace(0, 2 * np.pi, RING + 1)
        p = np.stack([cx + a * np.sin(phi), cy - b * np.cos(phi)], 1)
        self.phi = phi
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self.P = float(self.s[-1])

    def at(self, s):
        """The point at arc length s from the front, s > 0 towards the left, wrapping round."""
        s = s % self.P
        ph = float(np.interp(s, self.s, self.phi))
        return self.cx + self.a * math.sin(ph), self.cy - self.b * math.cos(ph)

    def grown(self, d):
        return Ellipse(self.cx, self.cy, self.a + d, self.b + d)

    def scaled_to(self, P):
        k = P / self.P
        return Ellipse(self.cx, self.cy, self.a * k, self.b * k)


def clearing_ellipse(pts, z_lo, z_hi, clear):
    """The smallest ellipse of the body's own proportions (at its widest level) holding every point in the height
    range, then CLEAR further out."""
    p = pts[(pts[:, 2] >= z_lo) & (pts[:, 2] <= z_hi)]
    cx, cy = (p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 1].min() + p[:, 1].max()) / 2
    a0, b0 = (p[:, 0].max() - p[:, 0].min()) / 2, (p[:, 1].max() - p[:, 1].min()) / 2
    k = float(np.sqrt(((p[:, 0] - cx) / a0) ** 2 + ((p[:, 1] - cy) / b0) ** 2).max())
    return Ellipse(cx, cy, a0 * k + clear, b0 * k + clear)


# ------------------------------------------------------------------ pattern helpers

def top_point(piece, edge):
    pts = A.edge(piece, edge)
    return max(pts, key=lambda p: p[1])


def width_at(piece, y):
    xs, pts = [], A.outline(piece)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 - y) * (y2 - y) < 0:
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return (max(xs) - min(xs)) / 100 if len(xs) >= 2 else 0.0


# ------------------------------------------------------------------ placement

def jacket(pieces, B, report):
    f, c = pieces["Frente"], pieces["Costas"]
    hps_f, cf = A.edge(f, "shoulder_L")[0], A.edge(f, "neck_L")[0]
    hps_b, cb = A.edge(c, "neck_L")[0], A.edge(c, "neck_R")[0]
    z_hps = B["neck_point_z"] + LIFT
    zf = lambda y: z_hps + (y - hps_f[1]) / 100
    zb = lambda y: z_hps + (y - hps_b[1]) / 100
    y_ua_f = A.edge(f, "arm_R")[0][1]
    hem = min(p[1] for p in A.outline(f))
    # the trunk up to the high shoulder point (shoulder blades included), arms left out
    lowest = min(zf(hem), zb(min(p[1] for p in A.outline(c))))
    body = clearing_ellipse(B["trunk"], lowest, B["neck_point_z"], CLEAR)
    Wf, Wb = width_at(f, y_ua_f - 1.0), width_at(c, A.edge(c, "arm_L")[0][1] - 1.0)
    want = Wf + Wb + 2 * SEAM_GAP
    E = body.scaled_to(want) if want >= body.P else body
    side_gap = (E.P - Wf - Wb) / 2
    report.append("casaco: cilindro do tronco %.1f cm de volta (corpo pedia %.1f); laterais a %.1f cm"
                  % (E.P * 100, body.P * 100, side_gap * 100))
    back0 = E.P / 2
    place = {
        "Frente": lambda x, y: (*E.at((x - cf[0]) / 100), zf(y)),
        "Costas": lambda x, y: (*E.at(back0 - (x - cb[0]) / 100), zb(y)),
    }
    # sleeves
    for s in ("L", "R"):
        m = pieces["Manga_" + s]
        apex = A.edge(m, "cap_back")[0]
        top = max(p[1] for p in A.outline(m))
        S, H = B["j"][("l-" if s == "L" else "r-") + "shoulder"], B["j"][("l-" if s == "L" else "r-") + "hand"]
        a = (H - S) / np.linalg.norm(H - S)
        front = np.array((0.0, -1.0, 0.0)) - a * (-a[1])
        front /= np.linalg.norm(front)
        lift = np.cross(a, front)
        if lift[2] < 0:
            lift = -lift
        ce0, ce1 = A.edge(m, "cap_front")[0], A.edge(m, "under_back")[0]
        W = math.dist(ce0, ce1) / 100
        rel = B["arm"] - S
        along = rel @ a
        radial = np.linalg.norm(rel - np.outer(along, a), axis=1)
        own = (along > 0.06) & (along < 0.62) & (radial < 0.12)      # the arm, not chest points taken for arm
        r_need = float(radial[own].max()) + CLEAR
        r = (W + SEAM_GAP) / (2 * math.pi) if SLEEVE_OWN_WIDTH else max((W + SEAM_GAP) / (2 * math.pi), r_need)
        t0 = float((B["acromion"][s] - S) @ a)
        trunk_rel = B["trunk"] - S
        # slide the sleeve out along the arm until its cylinder leaves the trunk alone
        for _ in range(40):
            al = trunk_rel @ a
            rad = np.linalg.norm(trunk_rel - np.outer(al, a), axis=1)
            sleeve_len = (top - min(p[1] for p in A.outline(m))) / 100
            hit = np.any((al > t0) & (al < t0 + sleeve_len) & (rad < r + 0.005))
            if not hit:
                break
            t0 += 0.005
        report.append("manga %s: cilindro de %.1f cm de volta (largura %.1f + %.1f), comeca %.1f cm do ombro pelo braco; costura de baixo a %.1f cm"
                      % (s, 2 * math.pi * r * 100, W * 100, SEAM_GAP * 100, t0 * 100, (2 * math.pi * r - W) * 100))
        if SLEEVE_CONE:
            # the underarm edges in pattern cm, as x of y; the width and its middle at each height
            uf, ub = np.array(A.edge(m, "under_front")), np.array(A.edge(m, "under_back"))
            of, ob_ = np.argsort(uf[:, 1]), np.argsort(ub[:, 1])
            y_corner = min(ce0[1], ce1[1])
            all_arm = (along > 0.0) & (radial < 0.12)

            def cone_r(y, uf=uf, ub=ub, of=of, ob_=ob_, y_corner=y_corner, r=r, t0=t0, top=top, along=along, radial=radial, all_arm=all_arm):
                yy = min(y, y_corner)
                xf, xb = np.interp(yy, uf[of, 1], uf[of, 0]), np.interp(yy, ub[ob_, 1], ub[ob_, 0])
                own_r = (abs(xb - xf) / 100 + SEAM_GAP) / (2 * math.pi)
                t = t0 + (top - y) / 100
                near = all_arm & (np.abs(along - t) < 0.015)
                need = float(radial[near].max()) + CLEAR if near.any() else 0.0
                return max(own_r, need), (xf + xb) / 2

            def cone_place(x, y, S=S, a=a, lift=lift, front=front, t0=t0, top=top, cone_r=cone_r):
                rr, cx = cone_r(y)
                ang = (x - cx) / 100 / rr
                return tuple(S + a * (t0 + (top - y) / 100) + rr * (math.cos(ang) * lift - math.sin(ang) * front))
            place["Manga_" + s] = cone_place
            r_end, _ = cone_r(min(p[1] for p in A.outline(m)))
            report.append("manga %s: cone, raio %.1f cm na cava a %.1f cm na boca" % (s, r * 100, r_end * 100))
        else:
            place["Manga_" + s] = (lambda S, a, lift, front, r, t0, apex, top: lambda x, y: tuple(
                S + a * (t0 + (top - y) / 100) + r * (math.cos((x - apex[0]) / 100 / r) * lift - math.sin((x - apex[0]) / 100 / r) * front)))(
                S, a, lift, front, r, t0, apex, top)
    # hood halves, flat at the sides of the head, the neck edge at the neck's base
    head = B["head"]
    hx = float(np.abs(head[:, 0] - B["x_off"]).max())
    hy = float((head[:, 1].min() + head[:, 1].max()) / 2)
    for s, sign in (("L", 1.0), ("R", -1.0)):
        h = pieces["Capuz_" + s]
        nb, neck_y = A.edge(h, "neck_back")[0]
        fx = A.edge(h, "face")[0][0]
        span, d = abs(fx - nb) / 100, (1.0 if fx > nb else -1.0)     # towards the face is towards the front
        place["Capuz_" + s] = (lambda sign, nb, neck_y, span, d: lambda x, y: (
            B["x_off"] + sign * (hx + CLEAR + 0.02), hy + span / 2 - (x - nb) * d / 100, B["neck_base_z"] + (y - neck_y) / 100))(sign, nb, neck_y, span, d)
    return place


def shorts(pieces, B, report):
    top = B["waist"] - A.BAND_HEIGHT_CM / 100
    piece_top = {n: max(p[1] for p in A.outline(pieces[n])) for n in pieces}
    z = lambda n: (lambda y: top + (y - piece_top[n]) / 100)
    lo = min(z(n)(min(p[1] for p in A.outline(pieces[n]))) for n in pieces if not n.startswith("Cos"))
    body = clearing_ellipse(B["trunk"], lo, B["waist"], CLEAR)
    ring = [("Dianteiro_L", "crotch", "side"), ("Lateral_L", "front", "back"), ("Traseiro_L", "side", "waist"),
            ("Traseiro_R", "waist", "side"), ("Lateral_R", "back", "front"), ("Dianteiro_R", "side", "crotch")]
    xs = {}
    for n, lead, trail in ring:
        p = pieces[n]
        xl = top_point(p, lead)[0] if lead != "waist" else A.edge(p, "waist")[0][0]
        xt = top_point(p, trail)[0] if trail != "waist" else A.edge(p, "waist")[0][0]
        xs[n] = (xl, xt)
    W = {n: abs(xs[n][1] - xs[n][0]) / 100 for n in xs}
    want = sum(W.values()) + 6 * SEAM_GAP
    E = body.scaled_to(want) if want >= body.P else body
    gap = (E.P - sum(W.values())) / 6
    report.append("shorts: cilindro do quadril %.1f cm de volta (corpo pedia %.1f); costuras a %.1f cm; lado direito %.0f cm por fora"
                  % (E.P * 100, body.P * 100, gap * 100, LAYER * 100))
    place, s = {}, gap / 2
    for n, lead, trail in ring:
        xl, xt = xs[n]
        d = 1.0 if xt > xl else -1.0
        Ei = E if n.endswith("_L") else E.grown(LAYER)     # same arc lengths on the outer ellipse: no stretch
        place[n] = (lambda Ei, s0, xl, d, zz: lambda x, y: (*Ei.at(s0 + (x - xl) * d / 100), zz(y)))(Ei, s, xl, d, z(n))
        s += W[n] + gap
    # waistband at the waist
    wb = clearing_ellipse(B["trunk"], B["waist"] - 0.02, B["waist"] + 0.06, CLEAR + 0.005)
    bl = {n: (max(p[0] for p in A.outline(pieces[n])) - min(p[0] for p in A.outline(pieces[n]))) / 100 for n in ("Cos_F", "Cos_B")}
    Eb = wb.scaled_to(sum(bl.values()) + 2 * SEAM_GAP) if sum(bl.values()) + 2 * SEAM_GAP > wb.P else wb
    report.append("cos: cilindro da cintura %.1f cm de volta para %.1f cm de cos; laterais a %.1f cm"
                  % (Eb.P * 100, sum(bl.values()) * 100, (Eb.P - sum(bl.values())) / 2 * 100))
    for n, s0, d in (("Cos_F", 0.0, 1.0), ("Cos_B", Eb.P / 2, -1.0)):
        place[n] = (lambda s0, d, zz: lambda x, y: (*Eb.at(s0 + d * x / 100), zz(y)))(s0, d, (lambda n: lambda y: B["waist"] + (y - piece_top[n]) / 100)(n))
    return place


# ------------------------------------------------------------------ mesh

STEP_CM = 2.0


def piece_triangles(boundary_cm):
    """A constrained Delaunay triangulation of the flat piece: its boundary points and a triangular lattice inside,
    ~STEP_CM apart, in cm."""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector as V2
    xs, ys = [p[0] for p in boundary_cm], [p[1] for p in boundary_cm]
    pts = list(boundary_cm)
    h = STEP_CM * math.sqrt(3) / 2
    y, row = min(ys) + h / 2, 0
    poly = boundary_cm

    def inside(px, py):
        c = False
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
                c = not c
        return c

    def near_edge(px, py, d):
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            vx, vy = x2 - x1, y2 - y1
            L2 = vx * vx + vy * vy or 1e-12
            t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L2))
            if math.hypot(px - x1 - t * vx, py - y1 - t * vy) < d:
                return True
        return False
    while y < max(ys):
        x = min(xs) + (STEP_CM / 2 if row % 2 else 0.0)
        while x < max(xs):
            if inside(x, y) and not near_edge(x, y, 0.6 * STEP_CM):
                pts.append((x, y))
            x += STEP_CM
        y += h
        row += 1
    n = len(boundary_cm)
    edges = [(i, (i + 1) % n) for i in range(n)]
    out = delaunay_2d_cdt([V2(p) for p in pts], edges, [], 1, 1e-6)
    vco, _, faces = out[0], out[1], out[2]
    return [(v.x, v.y) for v in vco], [tuple(f) for f in faces], out[3]


def garment_mesh(name, pieces, seams, place, coll, colours, info=None):
    """One mesh per garment: each piece triangulated flat and placed; seams as loose edges between boundary points
    (the same count on both sides). Returns the object, the seam pairs, and per vertex its piece and flat point."""
    c = EV.counts(pieces, seams)
    bm = bmesh.new()
    verts_of_edge, flat_of, piece_of = {}, {}, {}
    for k, (pname, piece) in enumerate(pieces.items()):
        boundary, owners = [], []
        for ename, pts in piece["edges"]:
            n = c.get((pname, ename), max(2, round(A.length(pts) / EV.STEP_CM) + 1))
            rp = EV.resample(pts, n)
            start = len(boundary)
            boundary.extend(rp[:-1])
            owners.append((ename, start, len(rp)))
        co, faces, orig = piece_triangles(boundary)
        bv = [bm.verts.new(place[pname](x, y)) for x, y in co]
        for v, p in zip(bv, co):
            flat_of[v] = p
            piece_of[v] = pname
        # constraint points keep their index in delaunay_2d_cdt's output order: map via orig vertex list
        by_input = {}
        for out_i, ins in enumerate(orig):
            for i in ins:
                by_input[i] = bv[out_i]
        nb = len(boundary)
        for ename, start, n in owners:
            verts_of_edge[(pname, ename)] = [by_input[(start + j) % nb] for j in range(n)]
        for f in faces:
            try:
                face = bm.faces.new([bv[i] for i in f])
                face.material_index = k
            except ValueError:
                pass
    pairs = []
    for pa, ea, pb, eb, same in seams:
        if (pa, ea) not in verts_of_edge or (pb, eb) not in verts_of_edge:
            continue
        a, b = verts_of_edge[(pa, ea)], verts_of_edge[(pb, eb)]
        if same:
            b = b[::-1]
        n = max(len(a), len(b))
        segs, vpairs = [], []
        for i in range(n):
            va, vb = a[round(i * (len(a) - 1) / (n - 1))], b[round(i * (len(b) - 1) / (n - 1))]
            segs.append((va.co.copy(), vb.co.copy()))
            if va is not vb:
                vpairs.append((va, vb))
            if va is not vb and bm.edges.get((va, vb)) is None:
                bm.edges.new((va, vb))
        pairs.append(("%s.%s + %s.%s" % (pa, ea, pb, eb), segs))
        if info is not None:
            info.setdefault("_vpairs", []).append(((pa, ea, pb, eb), vpairs))
    stretch = {}
    for e in bm.edges:
        a, b = e.verts
        if not e.link_faces:
            continue
        flat = math.dist(flat_of[a], flat_of[b]) / 100
        if flat > 1e-5:
            pn = piece_of[a]
            stretch[pn] = round(max(stretch.get(pn, 0.0), abs((a.co - b.co).length - flat) / flat * 100), 2)
    per_vertex_piece = [piece_of[v] for v in bm.verts]
    if info is not None:
        bm.verts.index_update()
        info["seams"] = [(key, [(va.index, vb.index) for va, vb in vp]) for key, vp in info.pop("_vpairs", [])]
        info["flat_cm"] = [flat_of[v] for v in bm.verts]
        info["piece"] = per_vertex_piece
    me = bpy.data.meshes.new(name)
    for pn in pieces:
        me.materials.append(colours[pn])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.show_wire = True
    return ob, pairs, stretch, per_vertex_piece


# ------------------------------------------------------------------ checks

def checks(ob, stretch, vpiece, pairs, collider):
    dg = bpy.context.evaluated_depsgraph_get()
    me = collider.evaluated_get(dg).to_mesh()
    M = collider.matrix_world
    tree = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    collider.evaluated_get(dg).to_mesh_clear()
    worst = stretch
    inside = close = 0
    dmin = 1e9
    where = {}
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        loc, n, _, d = tree.find_nearest(p)
        dmin = min(dmin, d)
        if (p - loc).dot(n) < 0:
            inside += 1
            where[vpiece[v.index]] = where.get(vpiece[v.index], 0) + 1
        elif d < 0.005:
            close += 1
    crossing, lens = [], []
    for name, segs in pairs:
        hits = 0
        for a, b in segs:
            d = b - a
            L = d.length
            lens.append(L)
            if L > 1e-6 and tree.ray_cast(a, d.normalized(), L)[0] is not None:
                hits += 1
        if hits:
            crossing.append((name, hits, len(segs)))
    return {"esticamento_max_pct_por_peca": worst, "pontos_dentro_do_corpo": inside, "pontos_a_menos_de_5mm": close,
            "distancia_minima_mm": round(dmin * 1000, 1), "dentro_por_peca": where,
            "costura_cm": [round(min(lens) * 100, 1), round(sorted(lens)[len(lens) // 2] * 100, 1), round(max(lens) * 100, 1)],
            "costuras_que_atravessam_o_corpo": crossing}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    OUT, molde_paths = argv[0], dict(zip(("Cibele", "Carla"), argv[1:3]))
    for ob in list(bpy.data.objects):
        if ob.name.endswith("_em_volta") or "_C" in ob.name and ob.type == "CURVE":
            bpy.data.objects.remove(ob)
    for c in list(bpy.data.collections):
        if c.name.endswith("_costuras_coloridas"):
            bpy.data.collections.remove(c)
    result = {}
    for char in ("Cibele", "Carla"):
        body = bpy.data.objects[char]
        collider = bpy.data.objects[char + "_colisor"]
        x_off = round(body.matrix_world.translation.x if body.parent is None else body.parent.matrix_world.translation.x, 3)
        B = body_data(body, x_off)
        molde = json.load(open(molde_paths[char]))
        root = body.users_collection[0]
        report, res = [], {}
        for g, fn in (("casaco", jacket), ("shorts", shorts)):
            pieces = molde[g]["ajustado"]
            seams = [tuple(s) for s in molde[g]["costuras"]]
            place = fn(pieces, B, report)
            cols = {pn: EV.material("%s_%s" % (g, pn), colorsys.hsv_to_rgb(((0.92 if g == "casaco" else 0.55) + 0.07 * k) % 1, 0.35, 0.95))
                    for k, pn in enumerate(pieces)}
            ob, pairs, stretch, vpiece = garment_mesh("%s_%s_aproximado" % (char, g), pieces, seams, place, root, cols)
            sc = bpy.data.collections.new("%s_%s_costuras_coloridas" % (char, g))
            root.children.link(sc)
            EV.seam_curves("%s_%s" % (char, g[:2]), pairs, sc)
            res[g] = checks(ob, stretch, vpiece, pairs, collider)
            res[g]["triangulos"] = len(ob.data.polygons)
        result[char] = {"posicionamento": report, "conferencia": res}
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("RESULT", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
