"""Professional patterns from a pattern CAD (Audaces .plt, HPGL) as opensew-2 garments on the MPFB woman (Rafael,
2026-11-28: the ARADEFE "conjunto" in G:\\mocap-studio-downloads\\models\\conjunto_top_shorts): ARD-031 shorts
(sweat shorts with side strips and a ribbed waistband) and ARD-030 cropped hooded jacket.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        human-model/investigations/rig-danca/opensew_ard.py SHORTS_ZIP JACKET_ZIP OUT_PREFIX [--costurar] [--tamanho M]

Writes OUT_PREFIX_montado.blend (pieces arranged on the body, not sewn: edit the pattern there, see
review\\2026-11-28\\editar_molde\\LEIA_como_editar_o_molde.txt) and, with --costurar, OUT_PREFIX_costurado.blend.

How the .plt is read (checked against the MOLDE PDFs, size M, every edge to 0.05 cm):
- HPGL, 400 plotter units per cm; every size of a piece is a closed polyline, P < M < G < GG by perimeter; PIECES
  below gives each piece's size-M polyline index (and the other sizes, smallest first).
- Edges are split at the outline's corners (turns over CORNER_DEG); EDGES names them in that order. The pieces are drawn
  lying down (waist / hem to the left), so each piece has its own rotation or mirror to stand upright with the
  character's left at +x, as opensew's bodices are (front seen from the front, back seen from behind, mirrored).
- Lines are taken as they are: the cut lines, seam allowance included (not stated in the files).
Left out: the cuffs (ribbing, PUNHO) and the hood lining (FORRO CAPUZ), not needed for the drape.
"""
import json, math, sys, zipfile
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SEW = "--costurar" in argv
SIZE = argv[argv.index("--tamanho") + 1] if "--tamanho" in argv else "M"
# HIP_BACK pieces turned by this fraction of their half-width's arc: at 1.0 they wrapped round to the sides and 110 of
# the shorts' 174 sewing springs started out crossing the body; 0.3 -> 34 (0.6 -> 49, 0.0 -> 38), 2026-11-28
BACK_SPIN = float(argv[argv.index("--giro-traseiro") + 1]) if "--giro-traseiro" in argv else 0.3
# the shorts have no sleeves, so patch 0002 leaves their sewing force unlimited; their inseams and crotch run from the
# front of the pelvis to the back, through it, and unlimited springs dragged the shorts through the body (they fell
# 3 m). Capped as 0002 does for sleeves, they stay on the body.
SHORTS_SEW_FORCE, SHORTS_STITCH_FRAMES = 15.0, 75
_opts = {SIZE, str(argv[argv.index("--giro-traseiro") + 1]) if "--giro-traseiro" in argv else None}
shorts_zip, jacket_zip, out_prefix = [a for a in argv if not a.startswith("--") and a not in _opts][:3]
CORNER_DEG = 28.0
SIZES = ["P", "M", "G", "GG"]


def read_plt(zpath, member_suffix):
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
    """Split a polyline at arc-length fractions (cumulative, in (0,1))."""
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


# (polyline indices smallest size first, transform (cm drawing -> upright cm, +x = character's left), edge names in
#  outline order; an edge given as a list is cut there into named parts by the fractions that follow it)
TF = {  # (x, y) of the drawing, centred -> (x', y')
    "rot_ccw": lambda x, y: (-y, x),        # neck/cap at the drawing's right goes up
    "rot_ccw_mirror": lambda x, y: (y, x),
    "rot_cw": lambda x, y: (y, -x),         # waist at the drawing's left goes up
    "rot_cw_mirror": lambda x, y: (-y, -x),
    "keep": lambda x, y: (x, y),
    "mirror": lambda x, y: (-x, y),
}


def jacket_pieces():
    neck_f, neck_b, hood_neck = 29.04, 24.30, 38.61
    over = (2 * hood_neck - neck_f - neck_b) / 2.0          # the hood's front crossing past centre front, each side
    hb, hf = neck_b / 2 / hood_neck, (neck_b / 2 + neck_f / 2) / hood_neck
    cap_front = 22.84 / (22.84 + 27.99)                     # cap shared as the front and back armholes are
    hood_edges = [("neck", [("neck_back", hb), ("neck_front", hf), ("neck_over", None)]), "face", "crown"]
    return {
        "Frente": dict(poly=[59, 83, 60, 61], tf="rot_ccw", anchor="TORSO_FRONT", ease=0.03,
                       edges=["side_R", "arm_R", "shoulder_R", ("neck", [("neck_R", 0.5), ("neck_L", None)]),
                              "shoulder_L", "arm_L", "side_L", "hem"]),
        "Costas": dict(poly=[36, 57, 37, 38], tf="rot_ccw_mirror", anchor="TORSO_BACK", ease=0.03,
                       edges=["side_L", "arm_L", "shoulder_L", ("neck", [("neck_L", 0.5), ("neck_R", None)]),
                              "shoulder_R", "arm_R", "side_R", "hem"]),
        "Manga_L": dict(poly=[0, 19, 1, 2], tf="rot_ccw", anchor="ARM_L", ease=0.02,
                        edges=["under_front", ("cap", [("cap_front", cap_front), ("cap_back", None)]),
                               "under_back", "cuff"]),
        "Manga_R": dict(poly=[0, 19, 1, 2], tf="rot_ccw", anchor="ARM_R", ease=0.02,
                        edges=["under_front", ("cap", [("cap_front", cap_front), ("cap_back", None)]),
                               "under_back", "cuff"]),
        "Capuz_L": dict(poly=[123, 155, 124, 125], tf="keep", anchor="TORSO_LEFT", ease=0.06, wrap=0.8, spin=0.62,
                        edges=hood_edges),
        "Capuz_R": dict(poly=[123, 155, 124, 125], tf="mirror", anchor="TORSO_RIGHT", ease=0.06, wrap=0.8, spin=-0.62,
                        edges=hood_edges),
    }, [
        ("Frente", "side_L", "Costas", "side_L"), ("Frente", "side_R", "Costas", "side_R"),
        ("Frente", "shoulder_L", "Costas", "shoulder_L"), ("Frente", "shoulder_R", "Costas", "shoulder_R"),
        ("Manga_L", "cap_front", "Frente", "arm_L"), ("Manga_L", "cap_back", "Costas", "arm_L"),
        ("Manga_L", "under_front", "Manga_L", "under_back"),
        ("Manga_R", "cap_front", "Frente", "arm_R"), ("Manga_R", "cap_back", "Costas", "arm_R"),
        ("Manga_R", "under_front", "Manga_R", "under_back"),
        ("Capuz_L", "crown", "Capuz_R", "crown"),
        ("Capuz_L", "neck_back", "Costas", "neck_L"), ("Capuz_L", "neck_front", "Frente", "neck_L"),
        ("Capuz_L", "neck_over", "Frente", "neck_R"),
        ("Capuz_R", "neck_back", "Costas", "neck_R"), ("Capuz_R", "neck_front", "Frente", "neck_R"),
        ("Capuz_R", "neck_over", "Frente", "neck_L"),
    ]


ELASTIC = 0.92   # the waistband at this fraction of the body's girth where it sits (the 4 cm elastic's pull)


def cos_half(back, band_len):
    """Half of the ribbed waistband (70 x 10 cm cut, folded: 5 cm tall), its lower edge cut in the proportion of the
    waist edges it gathers (the shorts' waist is 98.7 cm). Its length is the ELASTIC's, not the rib's 70 cm: the tech
    sheet has an inner 4 cm elastic, and a band no tighter than the waist held nothing (first run: the shorts fell
    off the body). The elastic's length is not in the files: ELASTIC x the waist girth at the band's height."""
    w, h = band_len / 2.0, 0.05
    if back:
        parts = [("b_latR", 7.14 / 2), ("b_tR", 21.18), ("b_tL", 21.18), ("b_latL", 7.14 / 2)]
    else:
        parts = [("b_latR", 7.14 / 2), ("b_dR", 21.01), ("b_dL", 21.01), ("b_latL", 7.14 / 2)]
    total = sum(v for _, v in parts)
    segs, x = [], -w / 2
    for name, v in parts:
        x2 = x + w * v / total
        segs.append((name, [Vector((x, -h / 2)), Vector((x2, -h / 2))]))
        x = x2
    segs += [("side_L", [Vector((w / 2, -h / 2)), Vector((w / 2, h / 2))]),
             ("top", [Vector((w / 2, h / 2)), Vector((-w / 2, h / 2))]),
             ("side_R", [Vector((-w / 2, h / 2)), Vector((-w / 2, -h / 2))])]
    return segs


def shorts_pieces(band_len):
    lat = [("waist_back", 0.5), ("waist_front", None)]   # the waist edge runs from the back edge to the front edge
    return {
        "Dianteiro_R": dict(poly=[0, 22, 1, 2], tf="rot_cw", anchor="HIP_FRONT", side=-1, ease=0.02,
                            edges=["side", "waist", "crotch", "inseam", "hem"]),
        "Dianteiro_L": dict(poly=[0, 22, 1, 2], tf="rot_cw_mirror", anchor="HIP_FRONT", side=1, ease=0.02,
                            edges=["side", "waist", "crotch", "inseam", "hem"]),
        "Traseiro_R": dict(poly=[23, 48, 24, 25], tf="rot_cw_mirror", anchor="HIP_BACK", side=-1, ease=0.02,
                           edges=["inseam", "crotch", "waist", "side", "hem"]),
        "Traseiro_L": dict(poly=[23, 48, 24, 25], tf="rot_cw", anchor="HIP_BACK", side=1, ease=0.02,
                           edges=["inseam", "crotch", "waist", "side", "hem"]),
        "Lateral_L": dict(poly=[50, 74, 51, 52], tf="rot_cw_mirror", anchor="TORSO_LEFT", ease=0.02,
                          edges=["back", ("waist", lat), "front", "hem"]),
        "Lateral_R": dict(poly=[50, 74, 51, 52], tf="rot_cw", anchor="TORSO_RIGHT", ease=0.02,
                          edges=["back", ("waist", lat), "front", "hem"]),
        "Cos_F": dict(segs=cos_half(False, band_len), anchor="TORSO_FRONT", ease=0.006),
        "Cos_B": dict(segs=cos_half(True, band_len), anchor="TORSO_BACK", ease=0.006),
    }, [
        ("Dianteiro_L", "side", "Lateral_L", "front"), ("Traseiro_L", "side", "Lateral_L", "back"),
        ("Dianteiro_R", "side", "Lateral_R", "front"), ("Traseiro_R", "side", "Lateral_R", "back"),
        ("Dianteiro_L", "inseam", "Traseiro_L", "inseam"), ("Dianteiro_R", "inseam", "Traseiro_R", "inseam"),
        ("Dianteiro_L", "crotch", "Dianteiro_R", "crotch"), ("Traseiro_L", "crotch", "Traseiro_R", "crotch"),
        ("Cos_F", "b_dL", "Dianteiro_L", "waist"), ("Cos_F", "b_dR", "Dianteiro_R", "waist"),
        ("Cos_F", "b_latL", "Lateral_L", "waist_front"), ("Cos_F", "b_latR", "Lateral_R", "waist_front"),
        ("Cos_B", "b_tL", "Traseiro_L", "waist"), ("Cos_B", "b_tR", "Traseiro_R", "waist"),
        ("Cos_B", "b_latL", "Lateral_L", "waist_back"), ("Cos_B", "b_latR", "Lateral_R", "waist_back"),
        ("Cos_F", "side_L", "Cos_B", "side_L"), ("Cos_F", "side_R", "Cos_B", "side_R"),
    ]


def build_segments(poly_cm, spec):
    edges = split_edges(poly_cm)
    if len(edges) != len(spec["edges"]):
        raise RuntimeError("%d edges found, %d named" % (len(edges), len(spec["edges"])))
    xs = [p[0] for p in poly_cm]
    ys = [p[1] for p in poly_cm]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    tf = TF[spec["tf"]]
    segs, lengths = [], {}
    for pts, name in zip(edges, spec["edges"]):
        up = [tuple(v / 100.0 for v in tf(x - cx, y - cy)) for x, y in pts]
        if isinstance(name, tuple):
            base, parts = name
            fr, acc = [], 0.0
            for _, f in parts[:-1]:
                fr.append(f)
            pieces = cut(up, fr)
            for (pname, _), ppts in zip(parts, pieces):
                segs.append((pname, [Vector(p) for p in ppts]))
                lengths[pname] = round(length(ppts) * 100, 2)
        else:
            segs.append((name, [Vector(p) for p in up]))
            lengths[name] = round(length(up) * 100, 2)
    return segs, lengths


bpy.ops.wm.read_homefile(use_empty=True)
for mod in ("rigify", "bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=mod)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from clothing_design import avatar, build, library, patterns, props, sim

WOMAN = {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.55,
         "height": 0.52, "cupsize": 0.55, "firmness": 0.6,
         "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
ctx, scn = bpy.context, bpy.context.scene
body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                 feet_on_ground=True, scale=0.1, macro_detail_dict=WOMAN)
rig = HumanService.add_builtin_rig(body, "rigify.human")
body.name, rig.name = "corpo", "rig"
scn.frame_start, scn.frame_end = 1, 250
scn.frame_set(1)
for o in ctx.selected_objects:
    o.select_set(False)
body.select_set(True)
ctx.view_layer.objects.active = body
bpy.ops.cd.set_avatar()
m = avatar.measure(ctx, body, force=True)
z = {k: avatar.z_of(m, k) for k in ("neck", "shoulder", "waist", "hip", "crotch")}
H, zmin = m["height"], m["zmin"]
arm_total = sum(m["limbs"][k]["len"] for k in ("arm_l", "farm_l"))
rep = {"tamanho": SIZE, "corpo_cm": {k: round(v * 100, 1) for k, v in z.items()}, "pecas": {}}


def place(name, spec, segs):
    ys = [p.y for _, pts in segs for p in pts]
    xs = [p.x for _, pts in segs for p in pts]
    h, w = max(ys) - min(ys), max(xs) - min(xs)
    top = max(ys) - (max(ys) + min(ys)) / 2           # top above the piece's centre (create_panel centres it)
    a = spec["anchor"]
    if a.startswith("ARM"):
        # the cap's top at the shoulder joint, a little past it for the dropped shoulder
        return (top / arm_total) - 0.04, 0.0
    if a.startswith("HIP"):
        # the shorts' waist line at the natural waist (the ribbed waistband goes above it)
        # opensew turns HIP_BACK pieces the other way round (its back is laid mirrored): a left piece needs a negative spin
        spin = spec["side"] * library._arc_angle(m, z["hip"], w * 0.5) * (-BACK_SPIN if a == "HIP_BACK" else 1.0)
        return (z["waist"] - h / 2 - zmin) / H, spin
    if name.startswith("Cos_"):     # the waistband halves ("Costas" starts with "Cos" too)
        return (z["waist"] + h / 2 - zmin) / H, 0.0
    if a in ("TORSO_LEFT", "TORSO_RIGHT") and name.startswith("Lateral"):
        return (z["waist"] - h / 2 - zmin) / H, 0.0
    if name.startswith("Capuz"):
        return (z["neck"] + avatar.neck_girth(m) * 0.30 - zmin) / H, spec.get("spin", 0.0)
    # bodices: their top at opensew's shoulder line (shoulder joint + SHELF), as its own tops
    return (z["shoulder"] + library.SHELF - h / 2 - zmin) / H, spec.get("spin", 0.0)


def make_garment(gname, zpath, suffix, pieces, seams, layer):
    paths = read_plt(zpath, suffix)
    objs = {}
    with props.muted():
        for name, spec in pieces.items():
            if "segs" in spec:
                segs = spec["segs"]
                lengths = {n: round(sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)) * 100, 2)
                           for n, pts in segs}
            else:
                segs, lengths = build_segments(paths[spec["poly"][SIZES.index(SIZE)]], spec)
            height, spin = place(name, spec, segs)
            ob = patterns.create_panel(ctx, "%s_%s" % (gname, name), segs, garment=gname,
                                       anchor=spec["anchor"], height=height, ease=spec.get("ease", 0.02),
                                       wrap=spec.get("wrap", 1.0), spin=spin)
            objs[name] = ob
            rep["pecas"]["%s_%s" % (gname, name)] = lengths
    scn.cd.garment_name = gname
    for a, sa, b, sb in seams:
        s = scn.cd.seams.add()
        s.name = "%s.%s - %s.%s" % (a, sa, b, sb)
        s.obj_a, s.seg_a, s.obj_b, s.seg_b = objs[a], sa, objs[b], sb
        s.auto_flip = True
    g = build.sync_garment(ctx, None, gname)
    g.cd.layer = layer
    sim.setup_cloth(ctx, g)
    sim.ensure_collider(ctx, body)
    sim.setup_layers(ctx)
    return g


band_len = ELASTIC * avatar.girth_at(m, z["waist"] + 0.025)
rep["cos_elastico_cm"] = round(band_len * 100, 1)
rep["cintura_corpo_no_cos_cm"] = round(avatar.girth_at(m, z["waist"] + 0.025) * 100, 1)
sp, ss = shorts_pieces(band_len)
shorts = make_garment("Shorts", shorts_zip, ".plt", sp, ss, 0)
jp, js = jacket_pieces()
jacket = make_garment("Casaco", jacket_zip, ".plt", jp, js, 1)
scn.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out_prefix + "_montado.blend", copy=True)
rep["montado"] = out_prefix + "_montado.blend"

if SEW:
    for g in (shorts, jacket):
        scn.cd.garment_name = g.cd.garment
        scn.frame_set(1)
        shorts_now = g is shorts
        scn.cd.sew_force = SHORTS_SEW_FORCE if shorts_now else 0.0
        scn.cd.stitch_frames = SHORTS_STITCH_FRAMES if shorts_now else 25
        bpy.ops.cd.sew()
        sim.freeze_garment(ctx, g)
        rep.setdefault("abertas", {})[g.cd.garment] = len(build.loose_edges(g.data))
    scn.cd.sew_force, scn.cd.stitch_frames = 0.0, 25
    scn.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=out_prefix + "_costurado.blend", copy=True)
json.dump(rep, open(out_prefix + ".json", "w"), indent=1, ensure_ascii=False)
print("REPORT", json.dumps(rep, ensure_ascii=False))
