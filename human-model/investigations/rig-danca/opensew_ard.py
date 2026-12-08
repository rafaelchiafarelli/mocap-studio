"""Professional patterns from a pattern CAD (Audaces .plt, HPGL) as opensew-2 garments on the MPFB woman (Rafael,
2026-11-28: the ARADEFE "conjunto" in G:\\mocap-studio-downloads\\models\\conjunto_top_shorts): ARD-031 shorts
(sweat shorts with side strips and a ribbed waistband) and ARD-030 cropped hooded jacket.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        human-model/investigations/rig-danca/opensew_ard.py SHORTS_ZIP JACKET_ZIP OUT_PREFIX [--costurar] [--tamanho M] [--mapa] [--cores] [--corrigir] [--alinhavar [--pose-t] [--pontos-iguais] [--colisao-fina]]

Writes OUT_PREFIX_montado.blend (pieces arranged on the body, not sewn: edit the pattern there, see
review\\2026-11-28\\editar_molde\\LEIA_como_editar_o_molde.txt) and, with --costurar, OUT_PREFIX_costurado.blend.

How the .plt is read (checked against the MOLDE PDFs, size M, every edge to 0.05 cm):
- HPGL, 400 plotter units per cm; every size of a piece is a closed polyline, P < M < G < GG by perimeter; PIECES
  below gives each piece's size-M polyline index (and the other sizes, smallest first).
- Edges are split at the outline's corners (turns over CORNER_DEG); EDGES names them in that order. The pieces are drawn
  lying down (waist / hem to the left), so each piece has its own rotation or mirror to stand upright with the
  character's left at +x, as opensew's bodices are (front seen from the front, back seen from behind, mirrored).
- Lines are taken as they are: the cut lines, seam allowance included (not stated in the files).
With --mapa both files carry a seam map (collection MAPA_costuras, legend in OUT_PREFIX_legenda.txt and the text
LEGENDA_costuras): each seam numbered (C01.. jacket, S01.. shorts) and coloured; drafted, both edges it joins and
some of its springs; sewn, its welded edge, red where it stayed open. Pieces tinted apart.
Left out: the cuffs (ribbing, PUNHO) and the hood lining (FORRO CAPUZ), not needed for the drape.
"""
import json, math, sys, zipfile
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SEW = "--costurar" in argv
# --mapa: every seam numbered and coloured (both edges it joins and the springs between them), pieces tinted, for
# telling what is sewn to what (Rafael 2026-11-28: "está horroroso, ... identificar o que está costurado com o que")
MAP = "--mapa" in argv
# --cores: each pattern piece one strong colour, the same on the garment on the body and on the flat pattern piece,
# named in the legend (Rafael 2026-11-28: "o cós frontal, por exemplo, será azul")
COLOURS = "--cores" in argv
# --corrigir: the seam fixes of 2026-11-28 (Rafael: "faça a correção da costura"), two general rules:
#  1. every seam edge gets at least SEAM_MIN_POINTS boundary points: a piece's mesh is made finer when its shortest
#     seam edge is under SEAM_MIN_POINTS x opensew's resolution (1.8 cm). The waistband's 2.3 cm side parts got 0-1
#     points and opensew skipped those four seams (S11, S12, S15, S16: no springs at all).
#  2. arranged by its seams: from place()'s arrangement, pieces step in height and spin while the start length of all
#     the garment's seams drops, a spring through the body counting as SPRING_CROSS_COST more (arrange_by_seams). Measured on the
#     first build: every seam starting under ~8 cm closed; the ones that opened started 15-35 cm apart with springs
#     through the body (hood to neckline C13/C14/C16/C17, back sleeve cap C06/C09, shoulders C03/C04).
FIX = "--corrigir" in argv
# --alinhavar (Rafael 2026-11-28, "caminho 1"): sewn without opensew's sewing springs. opensew lays the pieces apart
# round the body and springs pull the edges together; where they start apart the springs run through the body and
# drag the cloth through it (sleeves, shoulders, crotch, hood: every failure so far). Here a geometric pass first
# (alinhavar, "basting") brings each seam's two edges together while the pieces keep their pattern lengths and stay
# outside the body and the garments under them, sliding round it instead of through; then every seam is welded at
# once and the cloth only settles (opensew's solver, gravity). opensew's cd.sew is not used. Implies rule 1 of
# --corrigir (>= SEAM_MIN_POINTS per seam edge), not its arrangement.
BASTE = "--alinhavar" in argv
# 300 iterations closing at 70%: pieces stretched at the seam instead of sliding as a whole, shoulders left 2-3.5 cm
# apart; 800 closing at 60%, the pairs put back together after each pass from then on
BASTE_ITERS, BASTE_CLOSE, BASTE_CLEAR, BASTE_WELD = 800, 0.6, 0.005, 0.015
BASTE_LENGTH_PASSES = 10
# With --alinhavar, from the cloth tutorials Rafael pointed to (2026-11-29, PIXXO 3D "Make A Hoodie In Blender" and
# "Make A Shirt", Ghost Studios "Creating Clothes using Cloth Simulations"):
# --pose-t: the body in a T pose (arms horizontal, elbows straight) while the pieces are drafted, basted and welded;
#   the cloth then settles while the arms go down to MPFB's rest pose (T_HOLD frames held, T_DOWN going down,
#   T_SETTLE after). The tutorials all start so ("if the arms are not up it will be a big mess"); here the jacket's
#   unsettled cloth sat squeezed between the lowered left arm and the hip.
# --pontos-iguais: each seam welded one vertex to one vertex. Where one edge has more vertices than the other, the
#   shorter is split at the longer's points (by arc length along the basted seam) instead of several vertices being
#   merged into one (the tutorials: "same amount of vertices, otherwise you get triangles and it won't work").
# --colisao-fina: collision distances as in the tutorials: the body's outer thickness 1 mm, the cloth's 2 mm (opensew
#   uses 4 mm, the cloth floating off the skin). Stored on the scene for opensew_fisica.py.
T_POSE = "--pose-t" in argv
# --fotos: the garment's cloth kept as hidden objects quadro_NNN_<garment> at a few frames of the settle
SNAPSHOTS = {2, T_HOLD_SNAP := 10, 30, 50, 70, 90, 130} if "--fotos" in argv else set()
EQUAL_POINTS = "--pontos-iguais" in argv
FINE_COLLISION = "--colisao-fina" in argv
T_HOLD, T_SETTLE = 10, 40
# arms ARM_DROP_DEG below horizontal, not level: opensew wraps a sleeve round the arm from the direction away from the
# body at the shoulder, which for a level arm is the arm itself; the wrap degenerated (sleeves round half the arm, 6
# of 12 sectors) and the basted sleeve closed beside the arm (2026-11-29). MPFB's rest pose is ~48 deg below.
ARM_DROP_DEG = float(argv[argv.index("--braco-graus") + 1]) if "--braco-graus" in argv else 20.0
# --atrito-descida F: the body's cloth friction while the arms go down (opensew: 60, so jackets stay on the
# shoulders); restored after
DESCENT_FRICTION = float(argv[argv.index("--atrito-descida") + 1]) if "--atrito-descida" in argv else None
T_DOWN = int(argv[argv.index("--descida") + 1]) if "--descida" in argv else 50   # frames the arms take to go down
BODY_THICKNESS, CLOTH_DISTANCE = 0.001, 0.002
   # pattern-length passes per iteration (4 in the first run: seam ends stretched up to 6x)
SEAM_MIN_POINTS = 3
SPRING_CROSS_COST = 0.15     # metres added per spring that crosses the body
ARRANGE_SWEEPS = 40
SIZE = argv[argv.index("--tamanho") + 1] if "--tamanho" in argv else "M"
# HIP_BACK pieces turned by this fraction of their half-width's arc: at 1.0 they wrapped round to the sides and 110 of
# the shorts' 174 sewing springs started out crossing the body; 0.3 -> 34 (0.6 -> 49, 0.0 -> 38), 2026-11-28
BACK_SPIN = float(argv[argv.index("--giro-traseiro") + 1]) if "--giro-traseiro" in argv else 0.3
# the shorts have no sleeves, so patch 0002 leaves their sewing force unlimited; their inseams and crotch run from the
# front of the pelvis to the back, through it, and unlimited springs dragged the shorts through the body (they fell
# 3 m). Capped as 0002 does for sleeves, they stay on the body.
SHORTS_SEW_FORCE, SHORTS_STITCH_FRAMES = 15.0, 75
_opts = {SIZE, str(argv[argv.index("--giro-traseiro") + 1]) if "--giro-traseiro" in argv else None,
         argv[argv.index("--descida") + 1] if "--descida" in argv else None,
         argv[argv.index("--braco-graus") + 1] if "--braco-graus" in argv else None,
         argv[argv.index("--atrito-descida") + 1] if "--atrito-descida" in argv else None}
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
    }, [   # 5th: True when the first edge's start meets the second edge's end (both edges in outline order)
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
    }, [   # 5th: True when the first edge's start meets the second edge's end (both edges in outline order)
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


def arm_bones(side):
    names = {b.name.lower(): b.name for b in rig.pose.bones}
    out = []
    for part in ("upper_arm", "forearm"):
        key = "%s.%s" % (part, side.lower())
        if key not in names:
            raise RuntimeError("no %s in the rig" % key)
        out.append(rig.pose.bones[names[key]])
    return out


def key_arms(frame):
    for side in ("L", "R"):
        for pb in arm_bones(side):
            pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler",
                               frame=frame)


def set_t_pose():
    """Upper arm then forearm turned (about the joint, in world space) to point out sideways ARM_DROP_DEG below
    horizontal, elbows straight. Keyed T on frames 1 and T_HOLD, MPFB's rest pose on T_HOLD + T_DOWN."""
    from mathutils import Matrix
    for pb in [b for side in ("L", "R") for b in arm_bones(side)]:
        pb.matrix_basis.identity()
    key_arms(T_HOLD + T_DOWN)
    angles = {}
    for side in ("L", "R"):
        for pb in arm_bones(side):
            ctx.view_layer.update()
            mw = rig.matrix_world
            head, tail = mw @ pb.head, mw @ pb.tail
            d = (tail - head).normalized()
            drop = math.radians(ARM_DROP_DEG)
            target = Vector(((1.0 if head.x > 0 else -1.0) * math.cos(drop), 0.0, -math.sin(drop)))
            q = d.rotation_difference(target)
            angles[pb.name] = round(math.degrees(q.angle), 1)
            world = mw @ pb.matrix
            new = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ world
            pb.matrix = mw.inverted() @ new
    ctx.view_layer.update()
    key_arms(1)
    key_arms(T_HOLD)
    return angles


T_ANGLES = None
if T_POSE:
    T_ANGLES = set_t_pose()
    scn.frame_set(1)
bpy.ops.cd.set_avatar()
m = avatar.measure(ctx, body, force=True)
z = {k: avatar.z_of(m, k) for k in ("neck", "shoulder", "waist", "hip", "crotch")}
H, zmin = m["height"], m["zmin"]
arm_total = sum(m["limbs"][k]["len"] for k in ("arm_l", "farm_l"))
rep = {"tamanho": SIZE, "corpo_cm": {k: round(v * 100, 1) for k, v in z.items()}, "pecas": {}}
if T_ANGLES:
    rep["pose_t_graus"] = T_ANGLES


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


PT = {"side": "lateral", "arm": "cava", "shoulder": "ombro", "neck": "decote", "hem": "barra", "cap": "cabeca_manga",
      "front": "frente", "back": "costas", "under": "sob_braco", "cuff": "punho", "face": "rosto", "crown": "topo",
      "over": "cruzamento", "waist": "cintura", "crotch": "gancho", "inseam": "entreperna", "top": "topo",
      "b": "cos", "dL": "dianteiro_E", "dR": "dianteiro_D", "tL": "traseiro_E", "tR": "traseiro_D",
      "latL": "lateral_E", "latR": "lateral_D", "R": "D", "L": "E"}


def pt(name):
    return "_".join(PT.get(w, w) for w in name.split("_"))


MAPS = []   # (garment object, tag, piece a, edge a, piece b, edge b) per seam, filled by make_garment when --mapa


def tag_seams(g, gname, objs, seams):
    """Each seam as a vertex group MAP_<tag> on the garment (both edges), and MAPA_<tag> / MAPB_<tag> per side; the
    groups survive opensew's sew (the weld keeps a merged vertex's groups), so the sewn garment can be mapped too."""
    pieces = [o for o in build.garment_pieces(ctx, gname)]
    offset, base = {}, 0
    for o in pieces:
        offset[o.name] = base
        base += len(o.data.vertices)
    letter = gname[0]
    for n, (a, sa, b, sb) in enumerate(seams, 1):
        tag = "%s%02d" % (letter, n)
        ia = [offset[objs[a].name] + i for i in patterns.segment_verts(objs[a], sa)]
        ib = [offset[objs[b].name] + i for i in patterns.segment_verts(objs[b], sb)]
        g.vertex_groups.new(name="MAP_" + tag).add(ia + ib, 1.0, 'REPLACE')
        g.vertex_groups.new(name="MAPA_" + tag).add(ia, 1.0, 'REPLACE')
        g.vertex_groups.new(name="MAPB_" + tag).add(ib, 1.0, 'REPLACE')
        MAPS.append((g, tag, a, sa, b, sb))


def seam_colour(k, n):
    import colorsys
    h = (k * 0.618034) % 1.0
    r, gg, b = colorsys.hsv_to_rgb(h, 0.95, 1.0)
    return (r, gg, b, 1.0)


def flat_mat(name, rgba, emit=False):
    mt = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mt.diffuse_color = rgba
    mt.use_nodes = True
    bsdf = mt.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        if emit:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = 0.6
    return mt


# --cores: (colour name, RGB) per piece; left and right pieces apart (E = character's left)
PIECE_COLOURS = {
    "Shorts_Dianteiro_L": ("vermelho", (0.85, 0.08, 0.08)), "Shorts_Dianteiro_R": ("laranja", (1.0, 0.45, 0.0)),
    "Shorts_Traseiro_L": ("amarelo", (1.0, 0.88, 0.05)), "Shorts_Traseiro_R": ("verde-limao", (0.55, 0.9, 0.1)),
    "Shorts_Lateral_L": ("verde-escuro", (0.03, 0.45, 0.12)), "Shorts_Lateral_R": ("turquesa", (0.05, 0.8, 0.75)),
    "Shorts_Cos_F": ("azul", (0.05, 0.25, 0.95)), "Shorts_Cos_B": ("roxo", (0.5, 0.1, 0.8)),
    "Casaco_Frente": ("rosa", (1.0, 0.35, 0.7)), "Casaco_Costas": ("marrom", (0.5, 0.28, 0.08)),
    "Casaco_Manga_L": ("azul-claro", (0.45, 0.72, 1.0)), "Casaco_Manga_R": ("lilas", (0.78, 0.6, 1.0)),
    "Casaco_Capuz_L": ("cinza-escuro", (0.25, 0.25, 0.25)), "Casaco_Capuz_R": ("branco", (0.95, 0.95, 0.95)),
}


def tint_pieces(g, gname):
    """A distinct colour per pattern piece on the garment (by the piece's vertex group): pale with --mapa alone,
    PIECE_COLOURS with --cores, also given to the flat pattern piece."""
    pieces = build.garment_pieces(ctx, gname)
    g.data.materials.clear()
    gi = {}
    for k, o in enumerate(pieces):
        import colorsys
        if COLOURS and o.name in PIECE_COLOURS:
            mt = flat_mat("COR_" + o.name, (*PIECE_COLOURS[o.name][1], 1.0))
            o.data.materials.clear()
            o.data.materials.append(mt)
            g.data.materials.append(mt)
        else:
            r, gg, b = colorsys.hsv_to_rgb((k * 0.13 + (0.5 if gname == "Shorts" else 0.0)) % 1.0, 0.18, 0.92)
            g.data.materials.append(flat_mat("MAPA_peca_" + o.name, (r, gg, b, 1.0)))
        vg = g.vertex_groups.get(o.name)
        if vg:
            gi[vg.index] = k
    owner = {}
    for v in g.data.vertices:
        for e in v.groups:
            if e.group in gi and e.weight > 0.5:
                owner[v.index] = gi[e.group]
                break
    for p in g.data.polygons:
        ks = [owner.get(i) for i in p.vertices if i in owner]
        if ks:
            p.material_index = max(set(ks), key=ks.count)


def group_set(g, name):
    vg = g.vertex_groups.get(name)
    if vg is None:
        return set()
    out = set()
    for v in g.data.vertices:
        for e in v.groups:
            if e.group == vg.index and e.weight > 0.5:
                out.add(v.index)
                break
    return out


def edge_curve(name, segs, radius, mat, coll):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution = radius, 2
    for p, q in segs:
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (*p, 1.0)
        sp.points[1].co = (*q, 1.0)
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    return ob


def label(text, pos, normal, size, mat, coll, name):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = text, size, "CENTER", "CENTER"
    cu.extrude = 0.0006
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    ob.location = pos + normal * 0.006
    ob.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
    coll.objects.link(ob)
    return ob


def draw_map(state):
    """state 'montado': each edge of a seam as a tube in the seam's colour, a share of its springs as thin lines in the
    same colour, its tag at the middle of each edge. 'costurado': the seam's welded edges as one tube, its tag at
    the middle, open spots (seam vertices still on the cloth's border) in red."""
    old = bpy.data.collections.get("MAPA_costuras")
    if old:
        for o in list(old.all_objects):
            bpy.data.objects.remove(o)
        for c in list(old.children_recursive) + [old]:
            bpy.data.collections.remove(c)
    root = bpy.data.collections.new("MAPA_costuras")
    scn.collection.children.link(root)
    red = flat_mat("MAPA_aberto", (1.0, 0.0, 0.0, 1.0), emit=True)
    report, n = {}, len(MAPS)
    for k, (g, tag, a, sa, b, sb) in enumerate(MAPS):
        coll = bpy.data.collections.get("MAPA_" + g.cd.garment)
        if coll is None:
            coll = bpy.data.collections.new("MAPA_" + g.cd.garment)
            root.children.link(coll)
        me, mw = g.data, g.matrix_world
        mat = flat_mat("MAPA_" + tag, seam_colour(k, n), emit=True)
        nrm = [(mw.to_3x3() @ v.normal).normalized() for v in me.vertices]
        # drawn 7 mm off the cloth, outwards, so the garment's own thickness and subdivision do not hide it
        co = [mw @ v.co + n * 0.007 for v, n in zip(me.vertices, nrm)]
        A, B = group_set(g, "MAPA_" + tag), group_set(g, "MAPB_" + tag)
        both = A | B
        if state == "montado":
            ea = [(co[e.vertices[0]], co[e.vertices[1]]) for e in me.edges if set(e.vertices) <= A]
            eb = [(co[e.vertices[0]], co[e.vertices[1]]) for e in me.edges if set(e.vertices) <= B]
            springs = [e for e in me.edges if (e.vertices[0] in A and e.vertices[1] in B)
                       or (e.vertices[0] in B and e.vertices[1] in A)]
            edge_curve("MAPA_%s_borda_%s" % (tag, a), ea, 0.004, mat, coll)
            edge_curve("MAPA_%s_borda_%s" % (tag, b), eb, 0.004, mat, coll)
            step = max(1, len(springs) // 8)
            edge_curve("MAPA_%s_molas" % tag, [(co[e.vertices[0]], co[e.vertices[1]]) for e in springs[::step]],
                       0.0012, mat, coll)
            for side, vs in (("a", A), ("b", B)):
                if vs:
                    c = sum((co[i] for i in vs), Vector()) / len(vs)
                    i = min(vs, key=lambda j: (co[j] - c).length)
                    label(tag, co[i], nrm[i], 0.035, mat, coll, "MAPA_%s_rotulo_%s" % (tag, side))
            report[tag] = {"molas": len(springs)}
        else:
            border = {}
            face_count = {}
            for p in me.polygons:
                vs = list(p.vertices)
                for j in range(len(vs)):
                    key = (min(vs[j], vs[j - 1]), max(vs[j], vs[j - 1]))
                    face_count[key] = face_count.get(key, 0) + 1
            for key, c in face_count.items():
                if c == 1:
                    border[key[0]] = border[key[1]] = True
            es = [e for e in me.edges if set(e.vertices) <= both]
            closed = [(co[e.vertices[0]], co[e.vertices[1]]) for e in es
                      if face_count.get(tuple(sorted(e.vertices)), 0) >= 2]
            opened = [(co[e.vertices[0]], co[e.vertices[1]]) for e in es
                      if face_count.get(tuple(sorted(e.vertices)), 0) == 1]
            edge_curve("MAPA_%s_costura" % tag, closed, 0.004, mat, coll)
            if opened:
                edge_curve("MAPA_%s_ABERTO" % tag, opened, 0.0025, red, coll)
            if both:
                c = sum((co[i] for i in both), Vector()) / len(both)
                i = min(both, key=lambda j: (co[j] - c).length)
                label(tag, co[i], nrm[i], 0.035, mat, coll, "MAPA_%s_rotulo" % tag)
            report[tag] = {"arestas_fechadas": len(closed), "arestas_abertas": len(opened)}
    return report


def piece_labels():
    """The piece's name over each flat pattern piece (they lie in a row beside the body, in the XZ plane)."""
    coll = bpy.data.collections.new("CORES_nomes_das_pecas")
    scn.collection.children.link(coll)
    for o in [o for o in scn.objects if o.cd.is_pattern]:
        top = max(c[2] for c in o.bound_box)
        cu = bpy.data.curves.new("NOME_" + o.name, "FONT")
        cu.body = "%s\n%s" % (pt(o.name.split("_", 1)[1]), PIECE_COLOURS.get(o.name, ("",))[0])
        cu.size, cu.align_x = 0.05, "CENTER"
        cu.materials.append(flat_mat("COR_texto", (0.05, 0.05, 0.05, 1.0)))
        t = bpy.data.objects.new("NOME_" + o.name, cu)
        t.location = o.location + Vector((0.0, -0.01, top + 0.07))
        t.rotation_euler = (math.pi / 2, 0.0, 0.0)
        coll.objects.link(t)


def legend():
    lines = ["Mapa das costuras: cada costura tem um numero e uma cor.",
             "C = casaco, S = shorts. E = esquerda do corpo, D = direita.", ""]
    if COLOURS:
        lines += ["Cor de cada peca (no corpo e no molde ao lado):"]
        lines += ["  %-22s %s" % (pt(k.split("_", 1)[1]) + " (" + k.split("_")[0] + ")", v[0])
                  for k, v in PIECE_COLOURS.items()]
        lines += ["", "Costuras:"]
    for g, tag, a, sa, b, sb in MAPS:
        lines.append("%s   %s.%s  <->  %s.%s" % (tag, a, pt(sa), b, pt(sb)))
    return "\n".join(lines) + "\n"


def seam_cost(others_seams, f_of, bvh, n=12):
    """Start length of a piece's seams to pieces already placed: n paired points per seam (opensew's auto flip: the
    cheaper of the two directions), metres, plus SPRING_CROSS_COST per pair whose straight line crosses the body."""
    total, crossing = 0.0, 0
    for (oa, sa, ob_, sb) in others_seams:
        fa, fb = f_of(oa), f_of(ob_)
        A = [fa(oa.data.vertices[i].co.copy()) for i in patterns.segment_verts(oa, sa)]
        B = [fb(ob_.data.vertices[i].co.copy()) for i in patterns.segment_verts(ob_, sb)]
        if len(A) < 2 or len(B) < 2:
            continue
        def pairs(bb):
            return [(A[int(round(k / (n - 1) * (len(A) - 1)))], bb[int(round(k / (n - 1) * (len(bb) - 1)))])
                    for k in range(n)]
        best = min((pairs(B), pairs(B[::-1])), key=lambda ps: sum((p - q).length for p, q in ps))
        for p, q in best:
            d = q - p
            total += d.length
            if d.length > 1e-6 and bvh.ray_cast(p, d.normalized(), d.length)[0] is not None:
                crossing += 1
                total += SPRING_CROSS_COST
    return total, crossing


def arrange_by_seams(gname, objs, seams):
    """Local descent from place()'s arrangement: each piece but the first (which holds the garment where place() put
    it) tries one step up/down in height and one step each way in spin; a step is kept only if the start cost of ALL
    the garment's seams (seam_cost) drops. Sweeps until no step helps (at most ARRANGE_SWEEPS).
    (First try, 2026-11-28: each piece in turn on a wide grid against the pieces before it. It cut the hood's springs
    through the body 41 -> 9 but spun the shorts' back pieces round and opened seams that had closed: S04, S05, S06,
    S08, S14. Greedy and order-dependent, so replaced by this.)"""
    fwd, side = avatar.basis(scn.cd.facing)
    bvh = avatar.body_bvh(ctx)
    def f_of(o):
        return build.piece_transform(o, m, fwd, side)
    all_seams = [(objs[a], sa, objs[b], sb) for a, sa, b, sb in seams]
    def touching(o):
        return [t for t in all_seams if t[0] is o or t[2] is o]
    order = list(objs)[1:]
    start = {n: (objs[n].cd.height, objs[n].cd.spin) for n in order}
    with props.muted():
        c_first = seam_cost(all_seams, f_of, bvh)
        for sweep in range(ARRANGE_SWEEPS):
            moved = 0
            for name in order:
                o = objs[name]
                mine = touching(o)
                if not mine:
                    continue
                dh = 0.03 if o.cd.anchor in build.LIMB_ANCHORS else 0.006
                cur = seam_cost(mine, f_of, bvh)[0]
                h0, s0 = o.cd.height, o.cd.spin
                best = (cur, h0, s0)
                for h, sp in ((h0 + dh, s0), (h0 - dh, s0), (h0, s0 + 0.1), (h0, s0 - 0.1)):
                    o.cd.height, o.cd.spin = h, sp
                    c = seam_cost(mine, f_of, bvh)[0]
                    if c < best[0] - 1e-4:
                        best = (c, h, sp)
                o.cd.height, o.cd.spin = best[1], best[2]
                moved += best[1:] != (h0, s0)
            if not moved:
                break
        c_last = seam_cost(all_seams, f_of, bvh)
    out = {"varreduras": sweep + 1, "custo_m": [round(c_first[0], 2), round(c_last[0], 2)],
           "molas_cruzando": [c_first[1], c_last[1]], "pecas": {}}
    for n in order:
        o = objs[n]
        out["pecas"][n] = {"altura": [round(start[n][0], 4), round(o.cd.height, 4)],
                           "giro": [round(start[n][1], 3), round(o.cd.spin, 3)]}
    print("ARRUMAR", gname, json.dumps(out), flush=True)
    rep.setdefault("arrumado", {})[gname] = out


def baste(g, colliders):
    """Bring every seam's edges together on the arranged garment g (before any cloth): position-based passes of
    (1) the seam pairs (opensew's springs, g's loose edges) closed linearly to 0 over the first 70% of the iterations,
    (2) every cloth edge back to its length on the flat pattern piece, (3) each vertex pushed BASTE_CLEAR outside the
    colliders (the body and the garments already sewn), so seams slide round the body rather than through it.
    Writes the result into g's mesh; returns a report."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    me = g.data
    N = len(me.vertices)
    X = np.array([g.matrix_world @ v.co for v in me.vertices], dtype=np.float64)
    # rest lengths from the flat pattern: garment vertices are the pieces' vertices in garment_pieces order
    pieces = build.garment_pieces(ctx, g.cd.garment)
    flat = []
    for o in pieces:
        flat += [tuple(v.co) for v in o.data.vertices]
    flat = np.array(flat)
    used = set()
    for poly in me.polygons:
        vs = list(poly.vertices)
        for i in range(len(vs)):
            used.add((min(vs[i], vs[i - 1]), max(vs[i], vs[i - 1])))
    E = np.array(sorted(used))
    L = np.linalg.norm(flat[E[:, 0]] - flat[E[:, 1]], axis=1)
    S = np.array([tuple(e.vertices) for e in me.edges
                  if (min(e.vertices), max(e.vertices)) not in used])
    d0 = np.linalg.norm(X[S[:, 1]] - X[S[:, 0]], axis=1)
    # colliders: one BVH; a garment's normals are turned away from the body's axis at that height
    verts, tris, is_body = [], [], []
    for o in colliders:
        ev = o.evaluated_get(ctx.evaluated_depsgraph_get())
        mm = ev.to_mesh()
        base = len(verts)
        verts += [ev.matrix_world @ v.co for v in mm.vertices]
        for p in mm.polygons:
            tris.append(tuple(base + i for i in p.vertices))
            is_body.append(o is body)
        ev.to_mesh_clear()
    bvh = BVHTree.FromPolygons(verts, tris)
    deg = np.zeros(N)
    np.add.at(deg, E[:, 0], 1)
    np.add.at(deg, E[:, 1], 1)
    deg = np.maximum(deg, 1)[:, None]
    hold = int(BASTE_ITERS * BASTE_CLOSE)

    def outside(v):
        """v pushed BASTE_CLEAR outside the colliders if it is inside or closer (None if it is clear)."""
        loc, nrm, fi, dist = bvh.find_nearest(v)
        if loc is None or dist > 0.05:
            return None
        if not is_body[fi]:
            c = avatar.center_at(m, loc.z)
            if nrm.x * (loc.x - c.x) + nrm.y * (loc.y - c.y) < 0:
                nrm = -nrm
        if (v - loc).dot(nrm) < BASTE_CLEAR:
            return loc + nrm * BASTE_CLEAR
        return None

    for it in range(BASTE_ITERS):
        # seams: both ends of each pair move towards their meeting point, the midpoint, or the nearest point outside
        # the body when the midpoint is inside it (a shoulder seam meets on top of the shoulder, not in the trapezius);
        # each iteration covers 1/(iterations left) of the way, so the pairs meet at 70% and stay met
        Mp = (X[S[:, 0]] + X[S[:, 1]]) * 0.5
        for j in range(len(S)):
            o = outside(Vector(Mp[j]))
            if o is not None:
                Mp[j] = o
        a = min(1.0, 1.0 / max(1, hold - it))
        corr = np.zeros_like(X)
        cnt = np.zeros(N)
        np.add.at(corr, S[:, 0], (Mp - X[S[:, 0]]) * a)
        np.add.at(corr, S[:, 1], (Mp - X[S[:, 1]]) * a)
        np.add.at(cnt, S[:, 0], 1)
        np.add.at(cnt, S[:, 1], 1)
        X += corr / np.maximum(cnt, 1)[:, None]
        # pattern lengths (Jacobi, averaged per vertex)
        for _ in range(BASTE_LENGTH_PASSES):
            d = X[E[:, 1]] - X[E[:, 0]]
            ln = np.linalg.norm(d, axis=1)
            k = ((ln - L) / np.maximum(ln, 1e-9))[:, None] * 0.5
            corr = np.zeros_like(X)
            np.add.at(corr, E[:, 0], d * k)
            np.add.at(corr, E[:, 1], -d * k)
            X += corr / deg * 1.6
        # outside the colliders
        for i in range(N):
            o = outside(Vector(X[i]))
            if o is not None:
                X[i] = o
        if it >= hold:      # seams closed: ends back together after the length and collision passes
            Mp = (X[S[:, 0]] + X[S[:, 1]]) * 0.5
            cnt = np.zeros(N)
            acc = np.zeros_like(X)
            np.add.at(acc, S[:, 0], Mp)
            np.add.at(acc, S[:, 1], Mp)
            np.add.at(cnt, S[:, 0], 1)
            np.add.at(cnt, S[:, 1], 1)
            sel = cnt > 0
            X[sel] = acc[sel] / cnt[sel][:, None]
    gap = np.linalg.norm(X[S[:, 1]] - X[S[:, 0]], axis=1)
    # per seam (the --mapa groups): springs left over the weld gap, and the worst gap
    per_seam = {}
    tags = {vg.index: vg.name[5:] for vg in g.vertex_groups if vg.name.startswith("MAPA_")}
    owner = {}
    for v in me.vertices:
        for e in v.groups:
            if e.group in tags and e.weight > 0.5:
                owner.setdefault(v.index, set()).add(tags[e.group])
    for j, (a, b) in enumerate(S):
        for t in owner.get(int(a), set()) | owner.get(int(b), set()):
            r_ = per_seam.setdefault(t, [0, 0, 0.0])
            r_[0] += 1
            r_[1] += int(gap[j] > BASTE_WELD)
            r_[2] = max(r_[2], float(gap[j]) * 100)
    strain = np.linalg.norm(X[E[:, 1]] - X[E[:, 0]], axis=1) / np.maximum(L, 1e-9) - 1.0
    inv = g.matrix_world.inverted()
    for v, x in zip(me.vertices, X):
        v.co = inv @ Vector(x)
    me.update()
    return {"por_costura": {t: {"molas": v[0], "acima_solda": v[1], "max_cm": round(v[2], 1)}
                            for t, v in sorted(per_seam.items()) if v[1]},
            "molas": int(len(S)), "inicio_cm": [round(float(np.median(d0)) * 100, 1), round(float(d0.max()) * 100, 1)],
            "fim_cm": [round(float(np.median(gap)) * 100, 2), round(float(gap.max()) * 100, 2)],
            "fim_acima_solda": int((gap > BASTE_WELD).sum()),
            "estiramento_pct": {"p50": round(float(np.median(np.abs(strain))) * 100, 1),
                                "p95": round(float(np.percentile(np.abs(strain), 95)) * 100, 1),
                                "max": round(float(np.abs(strain).max()) * 100, 1)}}


SEAM_CHAINS = {}   # garment name -> [(tag, A vertex indices, B vertex indices)], set before any weld


def seam_chains(g, gname, objs, seams):
    pieces = build.garment_pieces(ctx, gname)
    offset, base = {}, 0
    for o in pieces:
        offset[o.name] = base
        base += len(o.data.vertices)
    out = []
    for n, (a, sa, b, sb) in enumerate(seams, 1):
        out.append(("%s%02d" % (gname[0], n),
                    [offset[objs[a].name] + i for i in patterns.segment_verts(objs[a], sa)],
                    [offset[objs[b].name] + i for i in patterns.segment_verts(objs[b], sb)]))
    SEAM_CHAINS[gname] = out


def zip_weld(g):
    """Weld each seam one vertex to one vertex (--pontos-iguais). On the basted garment both edges of a seam lie along
    the same curve; each is parametrised by arc length, the shorter-spaced edge's points that have no partner within
    ZIP_TOL of a spacing split the other edge there, then the two chains (now equal) are merged pairwise. Vertices
    shared by several seams (corners) are merged as one group. Loose edges (opensew's springs) are deleted."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(g.data)
    bm.verts.ensure_lookup_table()
    chains = [(t, [bm.verts[i] for i in A], [bm.verts[i] for i in B]) for t, A, B in SEAM_CHAINS[g.cd.garment]]
    loose = [e for e in bm.edges if not e.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="EDGES_FACES")
    parent = {}

    def find(v):
        while parent.get(v, v) is not v:
            v = parent[v]
        return v

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra is not rb:
            parent[rb] = ra

    def params(ch):
        acc = [0.0]
        for i in range(1, len(ch)):
            acc.append(acc[-1] + (ch[i].co - ch[i - 1].co).length)
        tot = acc[-1] or 1.0
        return [x / tot for x in acc]

    def split_at(ch, ts, t):
        k = max(0, min(len(ch) - 2, next(i for i in range(len(ts) - 1) if ts[i + 1] >= t)))
        e = bm.edges.get((ch[k], ch[k + 1]))
        if e is None:
            return False
        fac = (t - ts[k]) / max(1e-9, ts[k + 1] - ts[k])
        ne, nv = bmesh.utils.edge_split(e, ch[k], fac)
        ch.insert(k + 1, nv)
        ts.insert(k + 1, t)
        return True

    rep_z = {"divisoes": 0, "costuras": 0, "contagem_diferente": 0}
    for tag, A, B in chains:
        if len(A) < 2 or len(B) < 2:
            continue
        if (A[0].co - B[-1].co).length + (A[-1].co - B[0].co).length <                 (A[0].co - B[0].co).length + (A[-1].co - B[-1].co).length:
            B = B[::-1]
        tA, tB = params(A), params(B)
        tol = ZIP_TOL / max(len(A), len(B))
        for t in list(tA[1:-1]):
            if min(abs(t - x) for x in tB) > tol and split_at(B, tB, t):
                rep_z["divisoes"] += 1
        for t in list(tB[1:-1]):
            if min(abs(t - x) for x in tA) > tol and split_at(A, tA, t):
                rep_z["divisoes"] += 1
        if len(A) == len(B):
            for a, b in zip(A, B):
                union(a, b)
        else:   # leftovers within tolerance on both sides: pair each to its nearest in t, in order
            rep_z["contagem_diferente"] += 1
            for a, ta in zip(A, tA):
                union(a, B[min(range(len(B)), key=lambda j: abs(tB[j] - ta))])
            for b, tb in zip(B, tB):
                union(b, A[min(range(len(A)), key=lambda j: abs(tA[j] - tb))])
        rep_z["costuras"] += 1
    groups = {}
    for v in list(parent):
        groups.setdefault(find(v), set()).update({v, find(v)})
    targetmap = {}
    for root, members in groups.items():
        mid = Vector()
        for v in members:
            mid += v.co
        root.co = mid / len(members)
        for v in members:
            if v is not root:
                targetmap[v] = root
    bmesh.ops.weld_verts(bm, targetmap=targetmap)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    stray = [v for v in bm.verts if not v.link_edges]
    if stray:
        bmesh.ops.delete(bm, geom=stray, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    rep_z["soldados"] = len(targetmap)
    sizes = sorted((len(m_) for m_ in groups.values()), reverse=True)
    rep_z["maiores_grupos"] = sizes[:5]
    rep_z["faces_mais_de_4_lados"] = sum(1 for f in bm.faces if len(f.verts) > 4)
    rep_z["arestas_3_faces"] = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.to_mesh(g.data)
    bm.free()
    g.data.update()
    return rep_z


ZIP_TOL = 0.35    # a point has a partner when one lies within this fraction of the seam's spacing


def fine_collision(g=None):
    if not FINE_COLLISION:
        return
    if body.collision:
        body.collision.thickness_outer = BODY_THICKNESS
    for o in ([g] if g else [o for o in scn.objects if o.cd.is_garment]):
        for mod in o.modifiers:
            if mod.type == "CLOTH":
                mod.collision_settings.distance_min = CLOTH_DISTANCE
                mod.collision_settings.self_distance_min = CLOTH_DISTANCE


def sew_basted(g, colliders):
    """baste, then weld every seam (opensew's weld_seams), then opensew's cloth settles it (settle_frames) with the
    garments under it as cages, and the result is frozen as cd.sew + freeze_garment leave it."""
    scn.cd.garment_name = g.cd.garment
    scn.frame_set(1)
    for mod in list(g.modifiers):
        if mod.type == "CLOTH":
            g.modifiers.remove(mod)
    r = baste(g, colliders)
    keep = g.copy()     # the basted state before the weld, kept hidden to look at
    keep.data = g.data.copy()
    keep.name = "alinhavo_antes_da_solda_" + g.cd.garment
    keep.cd.is_garment = False
    keep.modifiers.clear()
    scn.collection.objects.link(keep)
    keep.hide_set(True)
    keep.hide_render = True
    if EQUAL_POINTS:
        r["solda_um_a_um"] = zip_weld(g)
    else:
        merged, skipped = sim.weld_seams(g, BASTE_WELD)
        r["soldados"], r["nao_soldados"] = merged, skipped
    r["abertas"] = len(build.loose_edges(g.data))
    sim.setup_cloth(ctx, g)
    for mod in g.modifiers:
        if mod.type == "CLOTH":
            mod.settings.shrink_min = scn.cd.shrink
            mod.point_cache.frame_start, mod.point_cache.frame_end = 1, 250
    sim.setup_layers(ctx)
    fine_collision(g)
    others = [o for o in scn.objects if o.cd.is_garment and o is not g]
    scn.frame_set(1)
    frames = (T_HOLD + T_DOWN + T_SETTLE) if T_POSE else scn.cd.settle_frames
    friction = body.collision.cloth_friction
    with sim.cages_only(others):
        for f in range(frames):
            if DESCENT_FRICTION is not None and T_POSE:
                body.collision.cloth_friction = DESCENT_FRICTION if f < T_HOLD + T_DOWN else friction
            scn.frame_set(scn.frame_current + 1)
            if SNAPSHOTS and scn.frame_current in SNAPSHOTS:     # the cloth at this frame, kept hidden
                ev = g.evaluated_get(ctx.evaluated_depsgraph_get())
                snap = bpy.data.objects.new("quadro_%03d_%s" % (scn.frame_current, g.cd.garment),
                                            bpy.data.meshes.new_from_object(ev))
                snap.matrix_world = g.matrix_world
                snap.data.materials.clear()
                for mt in g.data.materials:
                    snap.data.materials.append(mt)
                scn.collection.objects.link(snap)
                snap.hide_set(True)
                snap.hide_render = True
    body.collision.cloth_friction = friction
    r["assentado_quadros"] = frames
    sim.freeze_garment(ctx, g)
    scn.frame_set(1)
    print("ALINHAVO", g.cd.garment, json.dumps(r), flush=True)
    return r


# Which end of a seam meets which is pattern data (a paper pattern's notches), set per seam above. opensew guessed it
# from how far apart the drafted pieces lay (auto flip), and got 6 of 35 backwards (2026-11-29): S09 (the knot at the
# front of the shorts' waistband, there since the first build), C04 (right shoulder twisted: the spike) and the four
# hood-to-neckline seams C13 C14 C16 C17 (the jagged neckline, the crumpled hood). Checked one by one against the
# corner order of each edge. --sentido-auto goes back to opensew's guess.
AUTO_FLIP = "--sentido-auto" in argv


def make_garment(gname, zpath, suffix, pieces, seams5, layer):
    flips = [t[4] if len(t) > 4 else None for t in seams5]
    seams = [tuple(t[:4]) for t in seams5]
    paths = read_plt(zpath, suffix)
    objs = {}
    seam_edges = {}
    for a, sa, b, sb in seams:
        seam_edges.setdefault(a, set()).add(sa)
        seam_edges.setdefault(b, set()).add(sb)
    with props.muted():
        for name, spec in pieces.items():
            if "segs" in spec:
                segs = spec["segs"]
                lengths = {n: round(sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)) * 100, 2)
                           for n, pts in segs}
            else:
                segs, lengths = build_segments(paths[spec["poly"][SIZES.index(SIZE)]], spec)
            height, spin = place(name, spec, segs)
            target = None
            if FIX or BASTE:
                shortest = min(lengths[e] for e in seam_edges.get(name, lengths)) / 100.0
                if shortest < SEAM_MIN_POINTS * scn.cd.resolution:
                    target = shortest / SEAM_MIN_POINTS
                    rep.setdefault("malha_fina_cm", {})["%s_%s" % (gname, name)] = round(target * 100, 2)
            ob = patterns.create_panel(ctx, "%s_%s" % (gname, name), segs, target=target, garment=gname,
                                       anchor=spec["anchor"], height=height, ease=spec.get("ease", 0.02),
                                       wrap=spec.get("wrap", 1.0), spin=spin)
            objs[name] = ob
            rep["pecas"]["%s_%s" % (gname, name)] = lengths
    scn.cd.garment_name = gname
    for (a, sa, b, sb), fl in zip(seams, flips):
        s = scn.cd.seams.add()
        s.name = "%s.%s - %s.%s" % (a, sa, b, sb)
        s.obj_a, s.seg_a, s.obj_b, s.seg_b = objs[a], sa, objs[b], sb
        if fl is None or AUTO_FLIP:
            s.auto_flip = True
        else:
            s.auto_flip, s.flip = False, fl
    if FIX:
        arrange_by_seams(gname, objs, seams)
    g = build.sync_garment(ctx, None, gname)
    g.cd.layer = layer
    if BASTE:
        seam_chains(g, gname, objs, seams)
    if MAP or COLOURS:
        if MAP:
            tag_seams(g, gname, objs, seams)
        tint_pieces(g, gname)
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
if COLOURS:
    piece_labels()
if MAP:
    rep["mapa_montado"] = draw_map("montado")
    txt = bpy.data.texts.new("LEGENDA_costuras")
    txt.write(legend())
    open(out_prefix + "_legenda.txt", "w", encoding="utf-8").write(legend().replace("\n", "\r\n"))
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
    if MAP or COLOURS:
        for g in (shorts, jacket):
            tint_pieces(g, g.cd.garment)
    if MAP:
        rep["mapa_costurado"] = draw_map("costurado")
    bpy.ops.wm.save_as_mainfile(filepath=out_prefix + "_costurado.blend", copy=True)
if BASTE:
    done = []
    for g in (shorts, jacket):
        rep.setdefault("alinhavo", {})[g.cd.garment] = sew_basted(g, [body] + done)
        done.append(g)
    if MAP or COLOURS:
        for g in (shorts, jacket):
            tint_pieces(g, g.cd.garment)
    if MAP:
        rep["mapa_costurado"] = draw_map("costurado")
    if T_POSE:   # the garments are frozen in the rest pose: the rig back to rest, its T-pose keys removed
        rig.animation_data_clear()
        for pb in rig.pose.bones:
            pb.matrix_basis.identity()
    if FINE_COLLISION:
        scn["hm_colisao"] = {"corpo_espessura": BODY_THICKNESS, "tecido_distancia": CLOTH_DISTANCE}
        fine_collision()
    scn.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=out_prefix + "_alinhavado.blend", copy=True)
json.dump(rep, open(out_prefix + ".json", "w"), indent=1, ensure_ascii=False)
print("REPORT", json.dumps(rep, ensure_ascii=False))
