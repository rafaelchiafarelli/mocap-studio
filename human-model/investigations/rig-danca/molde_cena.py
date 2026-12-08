"""A file for Rafael to look at the made-to-measure patterns, nothing sewn (2026-11-29): Cibele and Carla standing, each
with her altered patterns laid flat on the floor in front of her (one mesh per garment: a face per piece, the seams as
loose edges joining the points that are sewn together, the same number of points on both sides of a seam), and beside
her the original base-size pieces and the altered ones overlaid (blue = original, red = altered).

    BLENDER -b --python human-model/investigations/rig-danca/molde_cena.py -- OUT.blend \
        CIBELE.blend CIBELE_MOLDE.json CARLA.blend CARLA_MOLDE.json

CIBELE.blend: caminhada_16_16.blend ("corpo" + "rig", shown at rest); CARLA.blend: 2nd_test_female.blend ("Human").
*_MOLDE.json: molde_ajuste.py's output. Look from above (numpad 7) at the patterns.
"""
import colorsys, math, os, sys
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json
import molde_ard as A

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
CHARS = [("Cibele", argv[1], argv[2], ["corpo", "rig"]), ("Carla", argv[3], argv[4], ["Human"])]
STEP_CM = 2.0          # boundary points every ~2 cm
GAP = 0.08             # metres between pieces
Z = 0.003
JACKET_ROW = ["Manga_R", "Frente", "Costas", "Manga_L", "Capuz_R", "Capuz_L"]
SHORTS_ROW = ["Lateral_R", "Dianteiro_R", "Traseiro_R", "Traseiro_L", "Dianteiro_L", "Lateral_L", "Cos_F", "Cos_B"]

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


def material(name, rgb, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    return m


def resample(pts, n):
    total = A.length(pts)
    if n < 2 or total == 0:
        return [pts[0], pts[-1]]
    out, acc, i = [pts[0]], 0.0, 0
    targets = [total * k / (n - 1) for k in range(1, n - 1)]
    seg_start = 0.0
    for t in targets:
        while i < len(pts) - 2 and seg_start + math.dist(pts[i], pts[i + 1]) < t:
            seg_start += math.dist(pts[i], pts[i + 1])
            i += 1
        seg = math.dist(pts[i], pts[i + 1]) or 1e-9
        u = (t - seg_start) / seg
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u))
    out.append(pts[-1])
    return out


def counts(pieces, seams):
    """Points per edge: a seam's two edges get the same count (from the longer)."""
    c = {}
    for pa, ea, pb, eb, _ in seams:
        if pa in pieces and pb in pieces:
            n = max(3, round(max(A.length(A.edge(pieces[pa], ea)), A.length(A.edge(pieces[pb], eb))) / STEP_CM) + 1)
            c.setdefault((pa, ea), n)
            c.setdefault((pb, eb), n)
    return c


def bbox(piece):
    pts = A.outline(piece)
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def layout(pieces, rows, x_centre, y_top):
    """World offset (metres) of each piece's own coordinates: rows of pieces side by side on the floor, the piece's
    up pointing away from the viewer (+Y, towards the body)."""
    off, y = {}, y_top
    for row in rows:
        names = [n for n in row if n in pieces]
        widths = [(bbox(pieces[n])[1] - bbox(pieces[n])[0]) / 100 for n in names]
        height = max((bbox(pieces[n])[3] - bbox(pieces[n])[2]) / 100 for n in names)
        x = x_centre - (sum(widths) + GAP * (len(names) - 1)) / 2
        for n, w in zip(names, widths):
            b = bbox(pieces[n])
            off[n] = (x - b[0] / 100, y - b[3] / 100)
            x += w + GAP
        y -= height + 0.15
    return off


def label(text, loc, size, coll, rgb=(0.05, 0.05, 0.05), rot_z=0.0):
    cu = bpy.data.curves.new("txt_" + text[:20], "FONT")
    cu.body, cu.size, cu.align_x = text, size, "CENTER"
    ob = bpy.data.objects.new("rotulo_" + text[:30], cu)
    ob.location = (loc[0], loc[1], Z + 0.001)
    ob.rotation_euler = (0, 0, rot_z)
    ob.data.materials.append(material("texto", rgb))
    coll.objects.link(ob)
    return ob


def garment_mesh(name, pieces, seams, off, coll, colours):
    """One mesh: a face per piece from its resampled outline, and a loose edge for every pair of seam points."""
    c = counts(pieces, seams)
    bm = bmesh.new()
    verts = {}                       # (piece, edge) -> [BMVert]
    mat_of = {}
    for pname, piece in pieces.items():
        ox, oy = off[pname]
        ring, first = [], None
        for k, (ename, pts) in enumerate(piece["edges"]):
            n = c.get((pname, ename), max(2, round(A.length(pts) / STEP_CM) + 1))
            rp = resample(pts, n)
            vs = []
            for j, (x, y) in enumerate(rp):
                if j == 0 and ring:
                    vs.append(ring[-1])          # the previous edge's last point
                    continue
                if k == len(piece["edges"]) - 1 and j == len(rp) - 1:
                    vs.append(first)             # closes on the first edge's start
                    continue
                v = bm.verts.new((ox + x / 100, oy + y / 100, Z))
                vs.append(v)
                if first is None:
                    first = v
                ring.append(v)
            verts[(pname, ename)] = vs
        f = bm.faces.new(ring)
        mat_of[f] = pname
    seam_edges = 0
    for pa, ea, pb, eb, same in seams:
        if (pa, ea) not in verts or (pb, eb) not in verts:
            continue
        a, b = verts[(pa, ea)], verts[(pb, eb)]
        if same:
            b = b[::-1]
        n = max(len(a), len(b))
        for i in range(n):
            va = a[round(i * (len(a) - 1) / (n - 1))]
            vb = b[round(i * (len(b) - 1) / (n - 1))]
            if va is not vb and bm.edges.get((va, vb)) is None:
                bm.edges.new((va, vb))
                seam_edges += 1
    me = bpy.data.meshes.new(name)
    names = list(pieces)
    for pn in names:
        me.materials.append(colours[pn])
    for f in bm.faces:
        f.material_index = names.index(mat_of[f])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.show_wire = True
    return ob, seam_edges


def outline_curve(name, piece, off, coll, mat, dz):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.002
    sp = cu.splines.new("POLY")
    pts = A.outline(piece)
    sp.points.add(len(pts) - 1)
    ox, oy = off
    for i, (x, y) in enumerate(pts):
        sp.points[i].co = (ox + x / 100, oy + y / 100, Z + dz, 1.0)
    sp.use_cyclic_u = True
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)


blue, red = material("original_azul", (0.05, 0.25, 0.95)), material("ajustado_vermelho", (0.95, 0.05, 0.05))
report = []
for ci, (char, blend, molde_path, objs) in enumerate(CHARS):
    x0 = ci * 9.0
    root = collection(char)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in objs if n in src.objects]
    body = next(o for o in dst.objects if o.type == "MESH")
    for o in dst.objects:
        root.objects.link(o)
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
            o.name = char + "_rig"
            o.location.x += x0 - (body.location.x if body.parent is None else 0.0)
    body.name = char
    if body.parent is None:
        body.location.x = x0
    molde = json.load(open(molde_path))
    title = "%s  -  casaco base %s, shorts base %s (ABNT NBR 16933, colher)" % (char, molde["casaco"]["tamanho_base"], molde["shorts"]["tamanho_base"])
    lab = collection(char + "_rotulos", root)
    label(title, (x0, -0.35), 0.09, lab)
    # altered patterns in front of her
    front = collection(char + "_moldes_ajustados", root)
    for gi, g in enumerate(("casaco", "shorts")):
        pieces = molde[g]["ajustado"]
        seams = [tuple(s) for s in molde[g]["costuras"]]
        hue0 = 0.92 if g == "casaco" else 0.55
        cols = {}
        for k, pn in enumerate(pieces):
            rgb = colorsys.hsv_to_rgb((hue0 + 0.07 * k) % 1.0, 0.35, 0.95)
            cols[pn] = material("%s_%s" % (g, pn), rgb)
        rows = [JACKET_ROW] if g == "casaco" else [SHORTS_ROW[:6], SHORTS_ROW[6:]]
        off = layout(pieces, rows, x0, -0.55 if g == "casaco" else -1.45)
        ob, ne = garment_mesh("%s_%s_ajustado" % (char, g), pieces, seams, off, front, cols)
        for pn in pieces:
            b = bbox(pieces[pn])
            label(pn, (off[pn][0] + (b[0] + b[1]) / 200, off[pn][1] + b[2] / 100 - 0.06), 0.035, lab)
        report.append("%s %s: %d pecas, %d arestas de costura" % (char, g, len(pieces), ne))
    # overlay beside her
    side = collection(char + "_original_x_ajustado", root)
    xs = x0 + 4.3
    label("%s: azul = original (tamanho base), vermelho = ajustado" % char, (xs, -0.35), 0.07, lab)
    for g in ("casaco", "shorts"):
        orig, alt = molde[g]["original"], molde[g]["ajustado"]
        rows = [JACKET_ROW] if g == "casaco" else [SHORTS_ROW[:6], SHORTS_ROW[6:]]
        union = {pn: {"edges": orig[pn]["edges"] + alt[pn]["edges"]} for pn in orig}
        off = layout(union, rows, xs, -0.55 if g == "casaco" else -1.45)
        for pn in orig:
            outline_curve("%s_%s_%s_original" % (char, g, pn), orig[pn], off[pn], side, blue, 0.0)
            outline_curve("%s_%s_%s_ajustado" % (char, g, pn), alt[pn], off[pn], side, red, 0.001)
            b = bbox(orig[pn])
            label(pn, (off[pn][0] + (b[0] + b[1]) / 200, off[pn][1] + min(b[2], bbox(alt[pn])[2]) / 100 - 0.06), 0.035, lab)

sun = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sun.rotation_euler = (math.radians(40), 0, math.radians(20))
scene.collection.objects.link(sun)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("RESULT", "; ".join(report))
