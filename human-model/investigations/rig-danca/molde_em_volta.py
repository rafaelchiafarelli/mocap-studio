"""The altered patterns, still flat, placed round each character where they will be sewn (Rafael 2026-11-29: "a frente
da blusa vai para a frente do personagem, a manga vai para o topo, a costa vai para a costa"), so the seams (loose
edges joining the points sewn together) can be checked against the body. Nothing is sewn or simulated.

    BLENDER -b --python human-model/investigations/rig-danca/molde_em_volta.py -- OUT.blend \
        CIBELE.blend CIBELE_MOLDE.json CARLA.blend CARLA_MOLDE.json

Placement (the character faces -Y, her left is +X; every piece in its own plane, GAP off the skin):
- front plane: jacket Frente (its high shoulder point at the body's), shorts Dianteiro_L/R (centre-front top at
  x = 0, 5 cm under the waist: the band sits above), band Cos_F (top at the waist);
- back plane: Costas, Traseiro_L/R, Cos_B, the same way;
- sleeves lying over each arm (MPFB's A pose): the cap's top at the shoulder's tip, the sleeve along the arm, its
  front edge to the front;
- side planes: the shorts' side strips at the hips, the hood's halves at the head (neck edge at the neck's base).
Landmarks from the editor's tape (hm_editor/tape.py), on the body at rest.
"""
import colorsys, math, os, sys
import bpy, bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import json
import molde_ard as A
import tape

GAP = 0.04
STEP_CM = 2.0
SPACING = 3.0

def material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


def resample(pts, n):
    total = A.length(pts)
    if n < 2 or total == 0:
        return [pts[0], pts[-1]]
    out, i, seg_start = [pts[0]], 0, 0.0
    for t in [total * k / (n - 1) for k in range(1, n - 1)]:
        while i < len(pts) - 2 and seg_start + math.dist(pts[i], pts[i + 1]) < t:
            seg_start += math.dist(pts[i], pts[i + 1])
            i += 1
        seg = math.dist(pts[i], pts[i + 1]) or 1e-9
        u = (t - seg_start) / seg
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u))
    out.append(pts[-1])
    return out


def counts(pieces, seams):
    c = {}
    for pa, ea, pb, eb, _ in seams:
        if pa in pieces and pb in pieces:
            n = max(3, round(max(A.length(A.edge(pieces[pa], ea)), A.length(A.edge(pieces[pb], eb))) / STEP_CM) + 1)
            c.setdefault((pa, ea), n)
            c.setdefault((pb, eb), n)
    return c


def rest_verts(body):
    keys = body.data.shape_keys.key_blocks
    n = len(body.data.vertices)

    def read(k):
        c = np.empty(n * 3)
        k.data.foreach_get("co", c)
        return c
    basis = read(keys[0])
    mix = basis.copy()
    for k in keys[1:]:
        if k.value != 0:
            mix += k.value * (read(k) - basis)
    M = np.array(body.matrix_world)
    return mix.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def landmarks(body):
    index = {g.index: g.name for g in body.vertex_groups}
    groups = {nm: [] for nm in index.values()}
    for v in body.data.vertices:
        for e in v.groups:
            if e.weight > 0:
                groups[index[e.group]].append(v.index)
    topo = tape.Topology([list(p.vertices) for p in body.data.polygons], groups)
    verts = rest_verts(body)
    m = tape.landmarks(topo, verts)
    v = verts[:tape.N_BODY]
    j = m["joint"]
    trunk = v[(np.abs(v[:, 0]) < 0.17)]
    band = lambda lo, hi: trunk[(trunk[:, 2] > lo) & (trunk[:, 2] < hi)]
    upper = band(m["waist"], m["armpit"])
    lower = band(m["crotch"], m["waist"])
    head = v[v[:, 2] > m["neck_loop"][:, 2].mean() + 0.04]
    hips = v[(v[:, 2] > m["crotch"]) & (v[:, 2] < m["waist"]) & (np.abs(v[:, 0]) < 0.25)]
    return {
        "x": float((j["l-upper-leg"][0] + j["r-upper-leg"][0]) / 2),
        "neck_point_z": float(m["neck_point_l"][2]), "waist_z": float(m["waist"]), "neck_base_z": float(m["neck_loop"][:, 2].mean()),
        "front_upper": float(upper[:, 1].min()), "back_upper": float(upper[:, 1].max()),
        "front_lower": float(lower[:, 1].min()), "back_lower": float(lower[:, 1].max()),
        "hip_side": float(np.abs(hips[:, 0] - (j["l-upper-leg"][0] + j["r-upper-leg"][0]) / 2).max()),
        "hip_mid_y": float((lower[:, 1].min() + lower[:, 1].max()) / 2),
        "head_side": float(np.abs(head[:, 0]).max()), "head_mid_y": float((head[:, 1].min() + head[:, 1].max()) / 2),
        "acromion": {"L": np.array(m["acromion_l"]), "R": np.array(m["acromion_r"])},
        "hand": {"L": np.array(j["l-hand"]), "R": np.array(j["r-hand"])},
        "shoulder": {"L": np.array(j["l-shoulder"]), "R": np.array(j["r-shoulder"])},
        "upper_arm_r": None,
        "trunk": trunk,
    }


def extreme(L, z_lo, z_hi, side):
    """The body's front (side=-1, smallest y) or back (side=+1, largest y) over a height range, the arms left out."""
    t = L["trunk"]
    t = t[(t[:, 2] >= z_lo) & (t[:, 2] <= z_hi)]
    return float(t[:, 1].min()) if side < 0 else float(t[:, 1].max())


def placer(L, pieces, upper_arm_cm):
    """{piece: f(x_cm, y_cm) -> world point}."""
    f = {}
    cx = L["x"]

    def plane_front(y_plane, ax, ay, X0, Z0):
        return lambda x, y: (X0 + (x - ax) / 100, y_plane, Z0 + (y - ay) / 100)

    def span(piece, ay, Z0):
        """The heights the piece covers once its anchor (piece y ay) is at Z0."""
        ys = [p[1] for p in A.outline(piece)]
        return Z0 + (min(ys) - ay) / 100, Z0 + (max(ys) - ay) / 100

    def plane(names, ay_of, Z0, side):
        lo = min(span(pieces[n], ay_of(n), Z0)[0] for n in names)
        hi = max(span(pieces[n], ay_of(n), Z0)[1] for n in names)
        return extreme(L, lo, hi, side) + side * GAP

    if "Frente" in pieces:
        yF = plane(["Frente"], lambda n: A.edge(pieces[n], "shoulder_L")[0][1], L["neck_point_z"], -1)
        yB = plane(["Costas"], lambda n: A.edge(pieces[n], "neck_L")[0][1], L["neck_point_z"], +1)
    if "Dianteiro_L" in pieces:
        ztop = L["waist_z"] - A.BAND_HEIGHT_CM / 100
        yFl = min(plane(["Dianteiro_L", "Dianteiro_R"], lambda n: A.edge(pieces[n], "crotch")[0][1], ztop, -1), L["front_lower"] - GAP)
        yBl = max(plane(["Traseiro_L", "Traseiro_R"], lambda n: A.edge(pieces[n], "waist")[0][1], ztop, +1), L["back_lower"] + GAP)
    if "Frente" in pieces:
        hps = A.edge(pieces["Frente"], "shoulder_L")[0]        # left high shoulder point
        cf = A.edge(pieces["Frente"], "neck_L")[0]
        f["Frente"] = plane_front(yF, cf[0], hps[1], cx, L["neck_point_z"])
        hpsb = A.edge(pieces["Costas"], "neck_L")[0]
        cb = A.edge(pieces["Costas"], "neck_R")[0]
        f["Costas"] = plane_front(yB, cb[0], hpsb[1], cx, L["neck_point_z"])
        r = upper_arm_cm / (2 * math.pi) / 100
        for s in ("L", "R"):
            m = pieces["Manga_" + s]
            top = max(p[1] for p in A.outline(m))
            apex = A.edge(m, "cap_back")[0]                    # the cap's split point, its top
            a = L["hand"][s] - L["shoulder"][s]
            a = a / np.linalg.norm(a)
            across = np.array((0.0, 1.0, 0.0)) - a * a[1]
            across /= np.linalg.norm(across)
            lift = np.cross(a, across)
            if lift[2] < 0:
                lift = -lift
            o = L["acromion"][s] + lift * (r + GAP)
            f["Manga_" + s] = (lambda o, a, across, apex, top: lambda x, y: tuple(o + a * (top - y) / 100 + across * (x - apex[0]) / 100))(o, a, across, apex, top)
        for s, sign in (("L", 1.0), ("R", -1.0)):
            h = pieces["Capuz_" + s]
            neck_y = A.edge(h, "neck_back")[0][1]
            nb = A.edge(h, "neck_back")[0][0]
            x_side = cx + sign * (L["head_side"] + GAP)
            # the hood's neck edge (back corner to the front corner) centred on the head, front to the front
            span = abs(A.edge(h, "face")[0][0] - nb) / 100
            back_x = L["head_mid_y"] + span / 2
            f["Capuz_" + s] = (lambda x_side, nb, neck_y, back_x: lambda x, y: (x_side, back_x - abs(x - nb) / 100, L["neck_base_z"] + (y - neck_y) / 100))(x_side, nb, neck_y, back_x)
    if "Dianteiro_L" in pieces:
        top = L["waist_z"] - A.BAND_HEIGHT_CM / 100
        for s in ("L", "R"):
            d = pieces["Dianteiro_" + s]
            cf = A.edge(d, "crotch")[0]
            f["Dianteiro_" + s] = plane_front(yFl, cf[0], cf[1], cx, top)
            t = pieces["Traseiro_" + s]
            cb = A.edge(t, "waist")[0]
            f["Traseiro_" + s] = plane_front(yBl, cb[0], cb[1], cx, top)
        for s, sign in (("L", 1.0), ("R", -1.0)):
            p = pieces["Lateral_" + s]
            ytop = max(q[1] for q in A.outline(p))
            back_sign = 1.0 if A.edge(p, "back")[0][0] > 0 else -1.0    # the strip's back edge goes to +Y
            f["Lateral_" + s] = (lambda sign, back_sign, ytop: lambda x, y: (cx + sign * (L["hip_side"] + GAP), L["hip_mid_y"] + back_sign * x / 100, top + (y - ytop) / 100))(sign, back_sign, ytop)
        for name, yp in (("Cos_F", yFl - 0.01), ("Cos_B", yBl + 0.01)):
            b = pieces[name]
            ytop = max(q[1] for q in A.outline(b))
            f[name] = plane_front(yp, 0.0, ytop, cx, L["waist_z"])
    return f


def garment_mesh(name, pieces, seams, place, coll, colours):
    c = counts(pieces, seams)
    bm = bmesh.new()
    verts, mat_of = {}, {}
    for pname, piece in pieces.items():
        ring, first = [], None
        for k, (ename, pts) in enumerate(piece["edges"]):
            n = c.get((pname, ename), max(2, round(A.length(pts) / STEP_CM) + 1))
            vs = []
            for j, (x, y) in enumerate(resample(pts, n)):
                if j == 0 and ring:
                    vs.append(ring[-1])
                    continue
                if k == len(piece["edges"]) - 1 and j == n - 1:
                    vs.append(first)
                    continue
                v = bm.verts.new(place[pname](x, y))
                vs.append(v)
                first = first or v
                ring.append(v)
            verts[(pname, ename)] = vs
        mat_of[bm.faces.new(ring)] = pname
    lengths, pairs = [], []
    for pa, ea, pb, eb, same in seams:
        if (pa, ea) not in verts or (pb, eb) not in verts:
            continue
        a, b = verts[(pa, ea)], verts[(pb, eb)]
        if same:
            b = b[::-1]
        n = max(len(a), len(b))
        segs = []
        for i in range(n):
            va, vb = a[round(i * (len(a) - 1) / (n - 1))], b[round(i * (len(b) - 1) / (n - 1))]
            segs.append((va.co.copy(), vb.co.copy()))
            if va is not vb and bm.edges.get((va, vb)) is None:
                bm.edges.new((va, vb))
                lengths.append((va.co - vb.co).length)
        pairs.append(("%s.%s + %s.%s" % (pa, ea, pb, eb), segs))
    me = bpy.data.meshes.new(name)
    names = list(pieces)
    for pn in names:
        me.materials.append(colours[pn])
    for f_ in bm.faces:
        f_.material_index = names.index(mat_of[f_])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.show_wire = True
    return ob, lengths, pairs


def seam_curves(prefix, pairs, coll):
    """Each seam as its own coloured object, named after the two edges it joins: every pair of points sewn
    together as a thin line."""
    for k, (name, segs) in enumerate(pairs):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.0015
        for a, b in segs:
            sp = cu.splines.new("POLY")
            sp.points.add(1)
            sp.points[0].co = (*a, 1.0)
            sp.points[1].co = (*b, 1.0)
        rgb = colorsys.hsv_to_rgb((k * 0.618) % 1.0, 0.9, 0.9)
        cu.materials.append(material("costura_%02d" % k, rgb))
        ob = bpy.data.objects.new("%s_C%02d %s" % (prefix, k + 1, name), cu)
        coll.objects.link(ob)



def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    OUT = argv[0]
    CHARS = [("Cibele", argv[1], argv[2], ["corpo", "rig"]), ("Carla", argv[3], argv[4], ["Human"])]
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    report = []
    for ci, (char, blend, molde_path, objs) in enumerate(CHARS):
        x_off = ci * SPACING
        root = bpy.data.collections.new(char)
        scene.collection.children.link(root)
        with bpy.data.libraries.load(blend, link=False) as (src, dst):
            dst.objects = [n for n in objs if n in src.objects]
        body = next(o for o in dst.objects if o.type == "MESH")
        rig = next((o for o in dst.objects if o.type == "ARMATURE"), None)
        for o in dst.objects:
            root.objects.link(o)
        top_obj = rig if (rig and body.parent is rig) else body
        if rig:
            rig.data.pose_position = "REST"
            rig.name = char + "_rig"
        body.name = char
        top_obj.location.x -= top_obj.matrix_world.translation.x     # the tape wants the body on x = 0
        bpy.context.view_layer.update()
        L = landmarks(body)
        top_obj.location.x += x_off
        bpy.context.view_layer.update()
        L["x"] += x_off
        for k in ("acromion", "hand", "shoulder"):
            for s in L[k]:
                L[k][s] = L[k][s] + np.array((x_off, 0.0, 0.0))
        molde = json.load(open(molde_path))
        body_cm = molde["corpo_cm"]
        for g in ("casaco", "shorts"):
            pieces = molde[g]["ajustado"]
            seams = [tuple(s) for s in molde[g]["costuras"]]
            cols = {pn: material("%s_%s" % (g, pn), colorsys.hsv_to_rgb(((0.92 if g == "casaco" else 0.55) + 0.07 * k) % 1, 0.35, 0.95))
                    for k, pn in enumerate(pieces)}
            place = placer(L, pieces, body_cm["upper_arm"])
            ob, lens, pairs = garment_mesh("%s_%s_em_volta" % (char, g), pieces, seams, place, root, cols)
            sc_coll = bpy.data.collections.new("%s_%s_costuras_coloridas" % (char, g))
            root.children.link(sc_coll)
            seam_curves("%s_%s" % (char, g[:2]), pairs, sc_coll)
            report.append("%s %s: %d arestas de costura, %.1f a %.1f cm (mediana %.1f)" % (
                char, g, len(lens), 100 * min(lens), 100 * max(lens), 100 * sorted(lens)[len(lens) // 2]))
        cu = bpy.data.curves.new("t_" + char, "FONT")
        cu.body, cu.size, cu.align_x = char, 0.12, "CENTER"
        t = bpy.data.objects.new("rotulo_" + char, cu)
        t.location = (L["x"], L["front_lower"] - 0.4, 0.0)
        t.rotation_euler = (math.radians(90), 0, 0)
        root.objects.link(t)

    sun = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sun.rotation_euler = (math.radians(40), 0, math.radians(20))
    scene.collection.objects.link(sun)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("RESULT", "; ".join(report))


if __name__ == "__main__":
    main()
