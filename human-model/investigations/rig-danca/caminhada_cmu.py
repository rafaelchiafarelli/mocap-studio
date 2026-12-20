"""The MPFB woman of the ARADEFE outfit (opensew_ard.py's WOMAN, rigify.human rig) standing in MPFB's A pose, then
starting to walk with a captured walk from the CMU motion capture database (cgspeed BVH; "free for use in research and
commercial projects worldwide", acknowledgement: "The data used in this project was obtained from mocap.cs.cmu.edu").
For a cloth solver's pre-roll: the garment is put on in the A pose, which holds still, then the walk.

    python3 human-model/blender_run.py human-model/investigations/rig-danca/caminhada_cmu.py BVH OUT.blend
        [--parado 1.0] [--rampa 1.5] [--fps 24] [--corpo BODY.blend] [--sem-dq]

--parado: seconds held in the A pose (the rest pose, frame 1 on).
--sem-dq: Preserve Volume off on the body's main Armature modifier (on by default since 2026-12-08), as rig_body.py.
--rampa: seconds of the start. The pose blends from the A pose into the walk while the walk's clock speeds up from
    stopped to real time, so the root starts at rest. This start is made here, not captured: CMU's walks start
    already walking.
Retargeting: each source joint's world rotation away from the BVH's zero pose (a T pose) is put on the matching
rig bone, after turning that bone from MPFB's rest onto the source's zero-pose direction (arms from A to T).
The root moves by the source hips scaled by leg length; the height is set so the planted foot meets the floor.
Shoulders (clavicles) and fingers stay at rest against their parents; the arms take only the direction
of upper arm and forearm (their twist stays MPFB's), and the hand lies in line with the forearm (MPFB's rest wrist
is bent back: the fingers pointed forwards). Anatomical limits (corpo-molas task 2, limites.py): every frame, shoulder
and hip, then wrist and ankle, are turned back onto their limits with everything below them, before the frame is keyed.
Writes OUT.blend and OUT.json (frames, slide of the planted foot, floor contact, `limites` per joint)."""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
BVH, OUT = argv[0], argv[1]


def opt(name, default):
    return float(argv[argv.index(name) + 1]) if name in argv else default


HOLD_S, RAMP_S, FPS = opt("--parado", 1.0), opt("--rampa", 1.5), int(opt("--fps", 24))

# ---------------------------------------------------------------- BVH
def read_bvh(path):
    tok = open(path).read().split()
    joints, stack, i = [], [], 0
    while tok[i] != "MOTION":
        t = tok[i]
        if t in ("ROOT", "JOINT"):
            joints.append({"name": tok[i + 1], "parent": stack[-1] if stack else None, "offset": None, "chan": []})
            i += 2
        elif t == "End":
            joints.append({"name": joints[stack[-1]]["name"] + "_end", "parent": stack[-1], "offset": None, "chan": []})
            i += 2
        elif t == "{":
            stack.append(len(joints) - 1); i += 1
        elif t == "}":
            stack.pop(); i += 1
        elif t == "OFFSET":
            joints[stack[-1]]["offset"] = np.array([float(x) for x in tok[i + 1:i + 4]]); i += 4
        elif t == "CHANNELS":
            n = int(tok[i + 1]); joints[stack[-1]]["chan"] = tok[i + 2:i + 2 + n]; i += 2 + n
        else:
            i += 1
    nf, ft = int(tok[i + 2]), float(tok[i + 5])
    data = np.array([float(x) for x in tok[i + 6:]]).reshape(nf, -1)
    return joints, data, ft


def axis_rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {"X": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "Y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "Z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def fk(joints, row):
    """World rotation and position of every joint, BVH axes."""
    R, P, col = [None] * len(joints), [None] * len(joints), 0
    for j, jt in enumerate(joints):
        loc, rot = np.zeros(3), np.eye(3)
        for c in jt["chan"]:
            v = row[col]; col += 1
            if c.endswith("position"):
                loc["XYZ".index(c[0])] = v
            else:
                rot = rot @ axis_rot(c[0], v)
        p = jt["parent"]
        if p is None:
            R[j], P[j] = rot, jt["offset"] + loc
        else:
            R[j], P[j] = R[p] @ rot, P[p] + R[p] @ jt["offset"]
    return R, P


joints, data, frame_time = read_bvh(BVH)
J = {jt["name"]: k for k, jt in enumerate(joints)}
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # BVH Y up, facing +Z  ->  Blender Z up, facing -Y
src = [fk(joints, row) for row in data]
src_R = np.array([[C @ r @ C.T for r in R] for R, _ in src])
src_P = np.array([[C @ p for p in P] for _, P in src])
zero_R, zero_P = fk(joints, np.zeros(data.shape[1]))
zero_P = np.array([C @ p for p in zero_P])

# heading: the walk goes towards -Y
hips = src_P[:, J["Hips"]]
d = hips[-1, :2] - hips[0, :2]
yaw = math.atan2(-1.0, 0.0) - math.atan2(d[1], d[0])
G = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
src_R = np.einsum("ij,fkjl->fkil", G, src_R)
src_P = np.einsum("ij,fkj->fki", G, src_P)

# ---------------------------------------------------------------- body
# --corpo BLEND (2026-11-30, Carla = 2nd_test_female): an existing MPFB body (its shape keys baked, no rig) instead
# of the ARADEFE woman; it gets rigify.human as medir_extra.py did
BODY_BLEND = argv[argv.index("--corpo") + 1] if "--corpo" in argv else None
if BODY_BLEND:
    bpy.ops.wm.open_mainfile(filepath=BODY_BLEND)
else:
    bpy.ops.wm.read_homefile(use_empty=True)
for mod in ("rigify", "bl_ext.user_default.mpfb"):
    bpy.ops.preferences.addon_enable(module=mod)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
WOMAN = {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.55,
         "height": 0.52, "cupsize": 0.55, "firmness": 0.6,
         "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}   # = opensew_ard.py
if BODY_BLEND:
    body = next(o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys)
    for o in list(bpy.data.objects):
        if o is not body:
            bpy.data.objects.remove(o, do_unlink=True)
else:
    body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                     feet_on_ground=True, scale=0.1, macro_detail_dict=WOMAN)
rig = HumanService.add_builtin_rig(body, "rigify.human")
body.name, rig.name = "corpo", "rig"
scn = bpy.context.scene

# MPFB leaves vertex groups for bones rigify.human does not have: the eyeballs' DEF-eye_master.* (their vertices stayed
# where they were when the body walked off: long bars back to the start) go to the head; the limbs' twist groups
# DEF-<segment>.<side>.001 get their twist bones (../pose-capture/ossos_torcao.py, corpo-molas task 1).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1])), "..", "pose-capture"))
import ossos_torcao as ot
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1])))
import limites as LM
twist_bones = ot.add_twist_bones(rig)
merged = ot.merge_eye_weights(body, rig)
DQ = "--sem-dq" not in argv
ot.set_dq(body, rig, DQ)

# target bone <- source joint (rotation) and the source segment giving its zero-pose direction (None: keep the rest)
MAP = {"spine": ("Hips", None), "spine.001": ("LowerBack", None), "spine.002": ("Spine", None),
       "spine.003": ("Spine1", None), "spine.004": ("Spine1", None), "spine.005": ("Neck1", None),
       "spine.006": ("Head", None)}
for s, S in (("L", "Left"), ("R", "Right")):
    # shoulder and hand stay at MPFB's rest against their parents: CMU's clavicle raised the shoulders to the ears and
    # its hand twisted the palm backwards (first build, 2026-11-29)
    MAP.update({f"upper_arm.{s}": (f"{S}Arm", (f"{S}Arm", f"{S}ForeArm")),
                f"forearm.{s}": (f"{S}ForeArm", (f"{S}ForeArm", f"{S}Hand")),
                f"hand.{s}": (f"{S}ForeArm", (f"{S}ForeArm", f"{S}Hand")),   # in line with the forearm
                f"thigh.{s}": (f"{S}UpLeg", (f"{S}UpLeg", f"{S}Leg")),
                f"shin.{s}": (f"{S}Leg", (f"{S}Leg", f"{S}Foot")),
                f"foot.{s}": (f"{S}Foot", (f"{S}Foot", f"{S}ToeBase")),
                f"toe.{s}": (f"{S}ToeBase", (f"{S}ToeBase", f"{S}ToeBase_end"))})

# arms by direction only: CMU's forearm twist turned the palms out and forwards (first build, 2026-11-29)
SWING = {f"{p}.{s}" for p in ("upper_arm", "forearm", "hand") for s in "LR"}


def rot_between(a, b):
    a, b = Vector(a).normalized(), Vector(b).normalized()
    return np.array(a.rotation_difference(b).to_matrix())


bones = list(rig.data.bones)
order = sorted(bones, key=lambda b: len(b.parent_recursive))
rest = {b.name: np.array(b.matrix_local) for b in bones}
align = {}
for name, (j, seg) in MAP.items():
    if seg is None:
        align[name] = np.eye(3)
    else:
        bd = rest[name][:3, 1]   # a bone points along its Y
        align[name] = rot_between(bd, zero_P[J[seg[1]]] - zero_P[J[seg[0]]])

leg = lambda P, s: np.linalg.norm(P[J[f"{s}Leg"]] - P[J[f"{s}UpLeg"]]) + np.linalg.norm(P[J[f"{s}Foot"]] - P[J[f"{s}Leg"]])
tb = rig.data.bones
tgt_leg = sum((tb[f"thigh.{s}"].tail_local - tb[f"thigh.{s}"].head_local).length +
              (tb[f"shin.{s}"].tail_local - tb[f"shin.{s}"].head_local).length for s in "LR") / 2
scale = tgt_leg / ((leg(zero_P, "Left") + leg(zero_P, "Right")) / 2)
root_rest = rest["spine"][:3, 3].copy()


def pose_mats(f, z_off):
    """Armature-space matrix of every bone for source frame f (walk, full weight)."""
    M = {}
    for b in order:
        n = b.name
        par = M[b.parent.name] if b.parent else None
        L = rest[n] if par is None else np.linalg.inv(rest[b.parent.name]) @ rest[n]
        base = L if par is None else par @ L
        if n in SWING:   # direction only: the bone swings from where its parent carries it, keeping MPFB's twist
            a, b2 = MAP[n][1]
            want = src_R[f, J[a]] @ (zero_P[J[b2]] - zero_P[J[a]])
            m = base.copy(); m[:3, :3] = rot_between(base[:3, 1], want) @ base[:3, :3]
        elif n in MAP:
            Rw = src_R[f, J[MAP[n][0]]] @ align[n] @ rest[n][:3, :3]
            m = base.copy(); m[:3, :3] = Rw
            if par is None:
                h = src_P[f, J["Hips"]] - src_P[0, J["Hips"]]
                m[:3, 3] = root_rest + scale * np.array([h[0], h[1], 0.0]) + np.array([0, 0, z_off(f)])
        else:
            m = base
        M[n] = m
    return M


def basis_of(M):
    out = {}
    for b in order:
        n = b.name
        L = rest[n] if b.parent is None else np.linalg.inv(rest[b.parent.name]) @ rest[n]
        P = np.eye(4) if b.parent is None else M[b.parent.name]
        out[n] = np.linalg.inv(P @ L) @ M[n]
    return out


# the floor: the hips' height so that the lowest foot point of each frame sits, at its median, on the rest ankle/toe level
def foot_low(M):
    pts = [M[f"{p}.{s}"] @ np.array([0, y, 0, 1]) for s in "LR" for p, y in (("foot", 0), ("toe", 0), ("toe", tb["toe.L"].length))]
    return min(p[2] for p in pts)


rest_low = foot_low({b.name: rest[b.name] for b in bones})
hz = lambda f: scale * (src_P[f, J["Hips"], 2] - src_P[0, J["Hips"], 2])
lows = np.array([foot_low(pose_mats(f, hz)) for f in range(len(data))])
z0 = rest_low - float(np.median(lows))   # most frames have one foot down at the lowest point: put that on the floor
lowest = np.array(lows) + z0
z_off = lambda f: hz(f) + z0

# ---------------------------------------------------------------- timeline
smooth = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
dt = 1.0 / FPS
hold_n, ramp_n = round(HOLD_S * FPS), round(RAMP_S * FPS)
src_dur = (len(data) - 1) * frame_time
t_src, frames = 0.0, []
k = 0
while True:
    tau = (k - hold_n) * dt
    if k < hold_n:
        w, rate = 0.0, 0.0
    else:
        w = smooth(tau / RAMP_S)
        rate = smooth(tau / RAMP_S)
    frames.append((k + 1, w, t_src))
    t_src += rate * dt
    if t_src > src_dur:
        break
    k += 1

scn.render.fps = FPS
scn.frame_start, scn.frame_end = 1, frames[-1][0]
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
last_q = {}
LIM_SPEC = LM.rig_spec(rest, LM.load())
below_of = {b.name: [c.name for c in b.children_recursive] for b in bones}
limit_log = {f"{j}.{s}": [] for j in LM.RIG_JOINTS for s in "LR"}


def limited(M, fr):
    """Each joint past its limit turned back onto it, with every bone below it (an FK chain)."""
    for j in ("ombro", "quadril", "punho", "tornozelo"):
        for s in "LR":
            sp = LIM_SPEC[s][j]
            C, piv, so, to = LM.correction(sp, M)
            if so <= 1e-6 and to <= 1e-6:
                continue
            limit_log[f"{j}.{s}"].append((fr, so, to))
            T4 = np.eye(4)
            T4[:3, :3] = C
            T4[:3, 3] = piv - C @ piv
            for n in [sp["bone"]] + below_of[sp["bone"]]:
                M[n] = T4 @ M[n]
    return M


for fr, w, ts in frames:
    f = min(int(round(ts / frame_time)), len(data) - 1)
    B = basis_of(limited(pose_mats(f, z_off), fr))
    spread = {n: Matrix(B[n].tolist()) for d, (g, _, _) in ot.SPREAD.items() for n in (d + ".L", d + ".R", g + ".L", g + ".R")}
    ot.spread_twist({b.name: b.matrix_local.copy() for b in bones}, spread)   # hand and foot turn along forearm and shin
    B.update({n: np.array(m) for n, m in spread.items()})
    for n in MAP:
        pb = rig.pose.bones[n]
        q = Matrix(B[n][:3, :3].tolist()).to_quaternion()
        q = Quaternion().slerp(q, w)
        if n in last_q and q.dot(last_q[n]) < 0:   # sign-continuous keys (see CLAUDE.md, quaternions)
            q.negate()
        last_q[n] = q
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=fr)
        if n == "spine":
            pb.location = Vector(B[n][:3, 3]) * w
            pb.keyframe_insert("location", frame=fr)

# no foot under the floor: where the lowest foot point goes under its rest height, the hips go up by the difference,
# smoothed over a few frames (the median placement left feet up to 38 mm under the floor, first build)
def lowest_now():
    return min(min(rig.pose.bones[f"foot.{s}"].head.z, rig.pose.bones[f"toe.{s}"].head.z, rig.pose.bones[f"toe.{s}"].tail.z)
               for s in "LR")


lift_total = 0.0
for _round in range(3):   # the smoothing spreads a one-frame need: three rounds take it out
    lift = []
    for fr, _, _ in frames:
        scn.frame_set(fr)
        lift.append(max(0.0, rest_low - lowest_now()))
    lift = np.array(lift)
    kern = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); kern /= kern.sum()
    lift = np.maximum(lift, np.convolve(np.pad(lift, 4, mode="edge"), kern, mode="valid"))   # never below the need
    lift = np.convolve(np.pad(lift, 4, mode="edge"), kern, mode="valid") * 1.0
    to_local = np.linalg.inv(rest["spine"][:3, :3])
    spine_pb = rig.pose.bones["spine"]
    for (fr, _, _), d_up in zip(frames, lift):
        scn.frame_set(fr)
        spine_pb.location = spine_pb.location + Vector(to_local @ np.array([0, 0, d_up]))
        spine_pb.keyframe_insert("location", frame=fr)
    lift_total = max(lift_total, float(lift.max()))
info_lift_mm = round(lift_total * 1000, 1)

# check: planted foot slide and floor, on the evaluated rig
info = {"helpers_without_parent": {b.name: [c.type + ":" + getattr(c, "subtarget", "") for c in rig.pose.bones[b.name].constraints]
                                   for b in bones if b.parent is None and b.name != "spine"}}
info.update({"merged_vertex_groups": merged, "twist_bones": ot.twist_vertex_counts(body, twist_bones), "dq": DQ, "bvh": os.path.basename(BVH), "fps": FPS, "frames": frames[-1][0], "hold_frames": hold_n, "ramp_frames": ramp_n,
        "source_s": round(src_dur, 2), "scale_m_per_unit": round(scale, 4), "walk_start_frame": hold_n + 1,
        "full_walk_from_frame": hold_n + ramp_n + 1})
slides, below, prev = [], [], None
for fr, _, _ in frames:
    scn.frame_set(fr)
    pts = {s: [rig.matrix_world @ rig.pose.bones[f"foot.{s}"].head, rig.matrix_world @ rig.pose.bones[f"toe.{s}"].head,
               rig.matrix_world @ rig.pose.bones[f"toe.{s}"].tail] for s in "LR"}
    low = {s: min(pts[s], key=lambda p: p.z) for s in "LR"}
    below.append(min(p.z for p in low.values()) - rest_low)
    if prev and fr > hold_n + ramp_n:
        s = min("LR", key=lambda s: low[s].z)
        if low[s].z - rest_low < 0.02:
            slides.append((low[s].xy - prev[s].xy).length * FPS)
    prev = low
info["planted_foot_slide_m_s"] = {"median": round(float(np.median(slides)), 3) if slides else None,
                                  "p95": round(float(np.percentile(slides, 95)), 3) if slides else None}
info["lowest_foot_point_vs_rest_mm"] = {"min": round(min(below) * 1000, 1), "median": round(float(np.median(below)) * 1000, 1)}
root_end = rig.matrix_world @ rig.pose.bones["spine"].head
info["hips_lifted_off_floor_max_mm"] = info_lift_mm
info["limites"] = {k: {"frames_turned_back": len(v), "asked_past_swing_deg_max": round(max((x[1] for x in v), default=0.0), 1),
                       "asked_past_twist_deg_max": round(max((x[2] for x in v), default=0.0), 1)} for k, v in limit_log.items()}
info["distance_walked_m"] = round((root_end.xy - Vector(root_rest[:2])).length, 2)
scn.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
json.dump(info, open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
print(json.dumps(info, indent=1))
