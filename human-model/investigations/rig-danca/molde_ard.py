"""The ARADEFE patterns (ARD-030 cropped hooded jacket, ARD-031 sweat shorts) as plain data, no Blender: the .plt read
from the zips, each piece upright in cm (+x = the character's left, +y up), cut into named edges, and the seams.
Taken from opensew_ard.py (same polylines, transforms, edge names, seam list and directions), which needs Blender
and opensew; this module is what molde_ajuste.py and molde_cena.py share (Rafael 2026-11-29).

A piece is {"edges": [(name, [(x, y), ...]), ...]} in outline order; an edge's last point is the next one's first.
A seam is (piece_a, edge_a, piece_b, edge_b, same): same is True when edge_a's start meets edge_b's end.
"""
import math, zipfile

SIZES = ["P", "M", "G", "GG"]
CORNER_DEG = 28.0
ELASTIC = 0.92          # opensew_ard.py: the waistband at this share of the waist girth (the 4 cm elastic)
BAND_HEIGHT_CM = 5.0    # the ribbed waistband, 10 cm cut and folded


def read_plt(zpath, member_suffix=".plt"):
    z = zipfile.ZipFile(zpath)
    name = [n for n in z.namelist() if n.lower().endswith(member_suffix)][0]
    paths, cur = [], None
    for cmd in z.read(name).decode("latin-1").replace("\n", "").replace("\r", "").split(";"):
        cmd = cmd.strip()
        if not cmd:
            continue
        op, args = cmd[:2], cmd[2:]
        nums = [float(v) for v in args.split(",") if v.strip()] if args else []
        pts = [(nums[i] / 400.0, nums[i + 1] / 400.0) for i in range(0, len(nums) - 1, 2)]
        if op == "PU":
            if cur and len(cur) > 1:
                paths.append(cur)
            cur = pts[-1:] if pts else None
        elif op == "PD" and cur is not None:
            cur.extend(pts)
    if cur and len(cur) > 1:
        paths.append(cur)
    return paths


def split_edges(p):
    q = p[:-1] if math.dist(p[0], p[-1]) < 0.05 else p
    n, idx = len(q), []
    for i in range(n):
        a, b, c = q[i - 1], q[i], q[(i + 1) % n]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
        if math.degrees(math.acos(max(-1.0, min(1.0, cosang)))) > CORNER_DEG:
            idx.append(i)
    return [[q[(idx[k] + t) % n] for t in range(((idx[(k + 1) % len(idx)] - idx[k]) % n) + 1)]
            for k in range(len(idx))]


def length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def cut(pts, fractions):
    total, out, cur, acc, k = length(pts), [], [pts[0]], 0.0, 0
    targets = [f * total for f in fractions]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.dist(a, b)
        while k < len(targets) and acc + seg >= targets[k] - 1e-9:
            t = (targets[k] - acc) / seg if seg > 0 else 0.0
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            cur.append(p)
            out.append(cur)
            cur = [p]
            k += 1
        cur.append(b)
        acc += seg
    out.append(cur)
    return out


TF = {
    "rot_ccw": lambda x, y: (-y, x), "rot_ccw_mirror": lambda x, y: (y, x),
    "rot_cw": lambda x, y: (y, -x), "rot_cw_mirror": lambda x, y: (-y, -x),
    "keep": lambda x, y: (x, y), "mirror": lambda x, y: (-x, y),
}


def jacket_specs():
    neck_f, neck_b, hood_neck = 29.04, 24.30, 38.61
    hb, hf = neck_b / 2 / hood_neck, (neck_b / 2 + neck_f / 2) / hood_neck
    cap_front = 22.84 / (22.84 + 27.99)
    hood_edges = [("neck", [("neck_back", hb), ("neck_front", hf), ("neck_over", None)]), "face", "crown"]
    specs = {
        "Frente": dict(poly=[59, 83, 60, 61], tf="rot_ccw",
                       edges=["side_R", "arm_R", "shoulder_R", ("neck", [("neck_R", 0.5), ("neck_L", None)]),
                              "shoulder_L", "arm_L", "side_L", "hem"]),
        "Costas": dict(poly=[36, 57, 37, 38], tf="rot_ccw_mirror",
                       edges=["side_L", "arm_L", "shoulder_L", ("neck", [("neck_L", 0.5), ("neck_R", None)]),
                              "shoulder_R", "arm_R", "side_R", "hem"]),
        "Manga_L": dict(poly=[0, 19, 1, 2], tf="rot_ccw",
                        edges=["under_front", ("cap", [("cap_front", cap_front), ("cap_back", None)]), "under_back", "cuff"]),
        "Manga_R": dict(poly=[0, 19, 1, 2], tf="rot_ccw",
                        edges=["under_front", ("cap", [("cap_front", cap_front), ("cap_back", None)]), "under_back", "cuff"]),
        "Capuz_L": dict(poly=[123, 155, 124, 125], tf="keep", edges=hood_edges),
        "Capuz_R": dict(poly=[123, 155, 124, 125], tf="mirror", edges=hood_edges),
    }
    seams = [
        ("Frente", "side_L", "Costas", "side_L", True), ("Frente", "side_R", "Costas", "side_R", True),
        ("Frente", "shoulder_L", "Costas", "shoulder_L", True), ("Frente", "shoulder_R", "Costas", "shoulder_R", True),
        ("Manga_L", "cap_front", "Frente", "arm_L", True), ("Manga_L", "cap_back", "Costas", "arm_L", True),
        ("Manga_L", "under_front", "Manga_L", "under_back", True),
        ("Manga_R", "cap_front", "Frente", "arm_R", False), ("Manga_R", "cap_back", "Costas", "arm_R", False),
        ("Manga_R", "under_front", "Manga_R", "under_back", True),
        ("Capuz_L", "crown", "Capuz_R", "crown", False),
        ("Capuz_L", "neck_back", "Costas", "neck_L", True), ("Capuz_L", "neck_front", "Frente", "neck_L", True),
        ("Capuz_L", "neck_over", "Frente", "neck_R", True),
        ("Capuz_R", "neck_back", "Costas", "neck_R", False), ("Capuz_R", "neck_front", "Frente", "neck_R", False),
        ("Capuz_R", "neck_over", "Frente", "neck_L", False),
    ]
    return specs, seams


def shorts_specs():
    lat = [("waist_back", 0.5), ("waist_front", None)]
    specs = {
        "Dianteiro_R": dict(poly=[0, 22, 1, 2], tf="rot_cw", edges=["side", "waist", "crotch", "inseam", "hem"]),
        "Dianteiro_L": dict(poly=[0, 22, 1, 2], tf="rot_cw_mirror", edges=["side", "waist", "crotch", "inseam", "hem"]),
        "Traseiro_R": dict(poly=[23, 48, 24, 25], tf="rot_cw_mirror", edges=["inseam", "crotch", "waist", "side", "hem"]),
        "Traseiro_L": dict(poly=[23, 48, 24, 25], tf="rot_cw", edges=["inseam", "crotch", "waist", "side", "hem"]),
        "Lateral_L": dict(poly=[50, 74, 51, 52], tf="rot_cw_mirror", edges=["back", ("waist", lat), "front", "hem"]),
        "Lateral_R": dict(poly=[50, 74, 51, 52], tf="rot_cw", edges=["back", ("waist", lat), "front", "hem"]),
    }
    seams = [
        ("Dianteiro_L", "side", "Lateral_L", "front", True), ("Traseiro_L", "side", "Lateral_L", "back", True),
        ("Dianteiro_R", "side", "Lateral_R", "front", True), ("Traseiro_R", "side", "Lateral_R", "back", True),
        ("Dianteiro_L", "inseam", "Traseiro_L", "inseam", True), ("Dianteiro_R", "inseam", "Traseiro_R", "inseam", True),
        ("Dianteiro_L", "crotch", "Dianteiro_R", "crotch", False), ("Traseiro_L", "crotch", "Traseiro_R", "crotch", False),
        ("Cos_F", "b_dL", "Dianteiro_L", "waist", True), ("Cos_F", "b_dR", "Dianteiro_R", "waist", False),
        ("Cos_F", "b_latL", "Lateral_L", "waist_front", True), ("Cos_F", "b_latR", "Lateral_R", "waist_front", False),
        ("Cos_B", "b_tL", "Traseiro_L", "waist", False), ("Cos_B", "b_tR", "Traseiro_R", "waist", True),
        ("Cos_B", "b_latL", "Lateral_L", "waist_back", False), ("Cos_B", "b_latR", "Lateral_R", "waist_back", True),
        ("Cos_F", "side_L", "Cos_B", "side_L", False), ("Cos_F", "side_R", "Cos_B", "side_R", False),
    ]
    return specs, seams


def build(paths, spec, size):
    poly = paths[spec["poly"][SIZES.index(size)]]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    tf = TF[spec["tf"]]
    up = [tf(x - cx, y - cy) for x, y in poly]
    edges = split_edges(up)
    if len(edges) != len(spec["edges"]):
        raise RuntimeError("%d edges found, %d named" % (len(edges), len(spec["edges"])))
    out = []
    for pts, name in zip(edges, spec["edges"]):
        if isinstance(name, tuple):
            for (pname, _), ppts in zip(name[1], cut(pts, [f for _, f in name[1][:-1]])):
                out.append((pname, [tuple(p) for p in ppts]))
        else:
            out.append((name, [tuple(p) for p in pts]))
    return {"edges": out}


def band(back, band_len_cm, parts):
    """Half of the ribbed waistband (opensew_ard.py's cos_half), its lower edge cut in proportion to the waist
    edges it gathers; parts = [(edge name, waist length it gathers), ...] from the character's right to left."""
    w, h = band_len_cm / 2.0, BAND_HEIGHT_CM
    total = sum(v for _, v in parts)
    edges, x = [], -w / 2
    for name, v in parts:
        x2 = x + w * v / total
        edges.append((name, [(x, -h / 2), (x2, -h / 2)]))
        x = x2
    edges += [("side_L", [(w / 2, -h / 2), (w / 2, h / 2)]), ("top", [(w / 2, h / 2), (-w / 2, h / 2)]),
              ("side_R", [(-w / 2, h / 2), (-w / 2, -h / 2)])]
    return {"edges": edges}


def band_parts(pieces, back):
    L = lambda p, e: length(edge(pieces[p], e))
    if back:
        return [("b_latR", L("Lateral_R", "waist_back")), ("b_tR", L("Traseiro_R", "waist")),
                ("b_tL", L("Traseiro_L", "waist")), ("b_latL", L("Lateral_L", "waist_back"))]
    return [("b_latR", L("Lateral_R", "waist_front")), ("b_dR", L("Dianteiro_R", "waist")),
            ("b_dL", L("Dianteiro_L", "waist")), ("b_latL", L("Lateral_L", "waist_front"))]


def edge(piece, name):
    return next(p for n, p in piece["edges"] if n == name)


def outline(piece):
    pts = []
    for _, p in piece["edges"]:
        pts.extend(p[:-1])
    return pts


def load(shorts_zip, jacket_zip, size):
    """Both garments at one size: ({piece: piece}, seams) each, the waistband left to the caller (its length is the
    body's waist)."""
    js, jseams = jacket_specs()
    ss, sseams = shorts_specs()
    jp, sp = read_plt(jacket_zip), read_plt(shorts_zip)
    return ({k: build(jp, v, size) for k, v in js.items()}, jseams), ({k: build(sp, v, size) for k, v in ss.items()}, sseams)
