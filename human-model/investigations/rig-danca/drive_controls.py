"""Step 2 of rig-danca: the capture moves the controls of HM_controles; HM_rig, which deforms the skin, is baked from them.

    python3 human-model/blender_run.py --blend 01_rig_controles.blend human-model/investigations/rig-danca/drive_controls.py \
        CAPTURE.npz OUT.blend REPORT.json [--sigma 2] [--hold 15] [--ramp 45]

CAPTURE.npz is a two-camera capture levelled by pose-capture's foot_contacts.py (`points_m`, metres, Blender axes, the floor at
z = 0, and `contact`), or one passed through amplify_capture.py first (the take's rescue gain; neutral by default, Rafael
2026-11-15). Landmarks are filled across gaps and smoothed by a gaussian of `--sigma` frames, as drive_capture.py does.

Positions are retargeted, not copied: the captured woman (~1.70 m) is taller than the body (1.59 m) and built differently.
- Torso: the `torso` control takes the pelvis' frame (hip line, and mid-hip to mid-shoulder), its place the captured hips'
  path scaled by hip height (`k`), started where the body stands at rest; the `chest` control takes the shoulders' frame, and
  its Limit Rotation (rig_controls.py) keeps it within the anatomy. Head and neck follow the chest.
- Each hand and foot: an IK control placed from the body's own shoulder or hip joint along the captured limb's direction, at
  the captured reach scaled by the limb lengths (body over capture, per frame): a bent limb stays as bent, whatever the sizes.
  The elbow's or knee's pole goes `POLE_M` out along the side the captured joint bends to. Feet keep the captured sole (heel
  to toe) and hands the captured knuckles (wrist to the middle of index and pinky, index and pinky across).
- Feet on the floor: the lowest point of each sole (heel or toe tip) never goes under z = 0. While foot_contacts.py marks a
  heel or toe on the floor, the ankle's place on the floor is held where the foot landed (it can still roll heel to toe).
  A held foot out of the leg's reach lowers the hips (knees bend), at most MAX_DROP_M, smoothed in time as drive_capture.py
  (a running maximum, then a gaussian), or the hips jump when a foot lifts.
Pre-roll: `--hold` frames at rest (MPFB's A pose), then `--ramp` frames easing into the dance's first frame; the cloth and the
hands' pendulums settle there.

HM_rig is then baked from the controls, and hands that sink into the body are moved out (hand_contact.py), baked again: each of its bones copies its `ORG-` twin, and the result is keyed (rotation, and the
location of the bones that have one). HM_controles keeps its keys: edit them and run bake_rig.py again.
Anatomical limits (corpo-molas task 2, limites.json through limites.py): every frame, before its keys, shoulder and hip, then
wrist and ankle, are measured on the control rig's ORG bones; a joint past its limit is turned back onto it by turning its
controls about the joint (shoulder: hand_ik and the elbow's pole; hip: foot_ik and the knee's pole; wrist: hand_ik; ankle:
foot_ik), so no keyed frame asks for an impossible pose. Knee and elbow keep their IK limits (rig_controls.py), the chest its
Limit Rotation. After the smoothing and the hands' rounds every joint is measured again.
REPORT.json: frames, the limits reached (knee, elbow, chest, and `limites` per joint), how far each hand and foot stayed from
its target, the hips' drop.
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
import bake_rig
import hand_contact
import limites as LM

argv = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return type(default)(v)
    return default


SIGMA = opt("--sigma", 2.0)
HOLD = opt("--hold", 15)
RAMP = opt("--ramp", 45)
npz, out, report_path = argv[0], argv[1], argv[2]
POLE_M = 0.5
SMOOTH_KEYS = 1.5  # the controls' keys, smoothed in time over the dance (frames)
POLE_BEND_DEG = (10.0, 30.0)  # the captured bend plane counts from 10 degrees, fully from 30
REACH = 0.997  # a held leg is kept this much short of straight (~9 degrees of knee): drive_capture.py's 0.98 bent every held
# knee ~23 degrees, more than the dancer's median 15 (first runs)
MAX_DROP_M = 0.25

d = np.load(npz)
fps = float(d["fps"])


def smooth(x, sigma):
    if sigma <= 0:
        return x
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)])
    return np.stack([np.tensordot(k, pad[i:i + 2 * r + 1], axes=(0, 0)) for i in range(len(x))])


def fill_gaps(x):
    x = x.copy()
    t = np.arange(len(x))
    flat = x.reshape(len(x), -1)
    for k in range(flat.shape[1]):
        ok = np.isfinite(flat[:, k])
        if ok.any() and not ok.all():
            flat[:, k] = np.interp(t, t[ok], flat[ok, k])
    return flat.reshape(x.shape)


RAW = fill_gaps(d["points_m"].astype(float))
C = smooth(RAW, SIGMA)  # T, 33, 3
CONTACT = d["contact"].astype(bool) if "contact" in d.files else np.zeros((len(C), 2, 3), bool)
T = len(C)
N = dict(sh_l=11, sh_r=12, el_l=13, el_r=14, wr_l=15, wr_r=16, pinky_l=17, pinky_r=18, index_l=19, index_r=20, hip_l=23,
         hip_r=24, knee_l=25, knee_r=26, ank_l=27, ank_r=28, heel_l=29, heel_r=30, toe_l=31, toe_r=32)
L2 = {"L": "l", "R": "r"}


def cap(t, n):
    return Vector(C[t, N[n]])


ctl, rig = bpy.data.objects["HM_controles"], bpy.data.objects["HM_rig"]
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = int(round(fps)), 1.0
F0 = HOLD + RAMP + 1  # the dance's first frame
scene.frame_start, scene.frame_end = 1, F0 + T - 1
P, B = ctl.pose.bones, ctl.data.bones


def rest(name):
    return B[name].matrix_local.copy()


def head_rest(name):
    return B[name].head_local.copy()


def frame_from(x, up):
    """Columns X (the body's left), Y (back), Z (up): the body's own axes at rest."""
    x = x.normalized()
    z = (up - up.dot(x) * x).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def frame3(a, b):
    """Columns a, b made orthogonal to a, and a x b."""
    a = a.normalized()
    b = (b - b.dot(a) * a).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


# the body at rest
HIP_J = {s: head_rest(f"ORG-thigh.{s}") for s in "LR"}
HIPS_REST = (HIP_J["L"] + HIP_J["R"]) / 2
LEG = {s: (head_rest(f"ORG-shin.{s}") - HIP_J[s]).length + (head_rest(f"ORG-foot.{s}") - head_rest(f"ORG-shin.{s}")).length for s in "LR"}
ARM = {s: (head_rest(f"ORG-forearm.{s}") - head_rest(f"ORG-upper_arm.{s}")).length
       + (head_rest(f"ORG-hand.{s}") - head_rest(f"ORG-forearm.{s}")).length for s in "LR"}
ANKLE_REST = {s: head_rest(f"ORG-foot.{s}") for s in "LR"}
SOLE_PTS = {s: [B[f"ORG-heel.02.{s}"].head_local - ANKLE_REST[s], B[f"ORG-heel.02.{s}"].tail_local - ANKLE_REST[s],
                B[f"ORG-toe.{s}"].tail_local - ANKLE_REST[s]] for s in "LR"}
REST_FLOOR = min((ANKLE_REST[s] + p).z for s in "LR" for p in SOLE_PTS[s])
FOOT_FRAME_REST, HAND_FRAME_REST = {}, {}
for s in "LR":
    sole = B[f"ORG-toe.{s}"].tail_local - (B[f"ORG-heel.02.{s}"].head_local + B[f"ORG-heel.02.{s}"].tail_local) / 2
    sole.z = 0
    FOOT_FRAME_REST[s] = frame3(sole, Vector((0, 0, 1)))
    knuckles = (head_rest(f"ORG-f_index.01.{s}") + head_rest(f"ORG-f_pinky.01.{s}")) / 2 - head_rest(f"ORG-hand.{s}")
    across = head_rest(f"ORG-f_index.01.{s}") - head_rest(f"ORG-f_pinky.01.{s}")
    HAND_FRAME_REST[s] = frame3(knuckles, across)

# the capture, scaled to the body
hips_c = (C[:, N["hip_l"]] + C[:, N["hip_r"]]) / 2
# the capture scaled about the floor by leg length (body over dancer). Scaled by hip height instead (the body's at rest, legs
# straight, over the dancer's median, knees bent) the hips sat too high and the held feet pulled them down ~60 mm (first run)
cap_leg = np.median([np.linalg.norm(C[:, N[f"knee_{x}"]] - C[:, N[f"hip_{x}"]], axis=1)
                     + np.linalg.norm(C[:, N[f"ank_{x}"]] - C[:, N[f"knee_{x}"]], axis=1) for x in "lr"])
k = (LEG["L"] + LEG["R"]) / 2 / float(cap_leg)


def hips_place(t):
    """Where the body's mid-hip goes: its rest place moved along the floor by the captured hips' path, and the captured
    hips' height, both scaled by k."""
    return Vector((HIPS_REST.x + (hips_c[t, 0] - hips_c[0, 0]) * k, HIPS_REST.y + (hips_c[t, 1] - hips_c[0, 1]) * k,
                   hips_c[t, 2] * k))


def pelvis(t):
    return frame_from(cap(t, "hip_l") - cap(t, "hip_r"), (cap(t, "sh_l") + cap(t, "sh_r")) / 2 - (cap(t, "hip_l") + cap(t, "hip_r")) / 2)


def chest_frame(t):
    return frame_from(cap(t, "sh_l") - cap(t, "sh_r"), (cap(t, "sh_l") + cap(t, "sh_r")) / 2 - (cap(t, "hip_l") + cap(t, "hip_r")) / 2)


def foot_rot(t, s):
    k2 = L2[s]
    heel, toe, ank = cap(t, f"heel_{k2}"), cap(t, f"toe_{k2}"), cap(t, f"ank_{k2}")
    return frame3(toe - heel, ank - (heel + toe) / 2) @ FOOT_FRAME_REST[s].transposed()


def hand_rot(t, s):
    k2 = L2[s]
    wr = cap(t, f"wr_{k2}")
    knuckles = (cap(t, f"index_{k2}") + cap(t, f"pinky_{k2}")) / 2 - wr
    return frame3(knuckles, cap(t, f"index_{k2}") - cap(t, f"pinky_{k2}")) @ HAND_FRAME_REST[s].transposed()


def extension(upper, mid, end, side):
    """How straight a limb is, per frame: the joint-to-end distance over the two segments' lengths (1 = straight), from
    the unsmoothed capture, then smoothed. Smoothing the points first shortens a straight limb (the mean of points on an
    arc lies inside it): a straight captured arm came out bent 16 degrees (first runs)."""
    a, b, c = (RAW[:, N[f"{n}_{side}"]] for n in (upper, mid, end))
    e = np.linalg.norm(c - a, axis=1) / (np.linalg.norm(b - a, axis=1) + np.linalg.norm(c - b, axis=1))
    return np.clip(smooth(e[:, None], SIGMA)[:, 0], 0.0, 1.0)


EXT = {(u, s): extension(u, m, e, L2[s]) for u, m, e in (("hip", "knee", "ank"), ("sh", "el", "wr")) for s in "LR"}


def limb_target(t, s, upper, mid, end, joint_body, body_len, default_dir):
    """The end's place for the body: from its own joint along the captured (smoothed) direction, as straight as the captured
    limb (`extension`) at the body's limb length; and the pole, POLE_M out from the knee or elbow. The pole's direction is the
    way the captured limb bends only when it clearly bends (POLE_BEND_DEG): a nearly straight limb has no bend plane, its
    direction turned at random and the IK twisted the whole leg (Rafael, 2026-11-15: "a perna fica totalmente retorcida"; the
    thigh measured 150 degrees from rest at frame 70). Under it the pole fades to `default_dir` (knee towards the toes, elbow
    behind the chest)."""
    k2 = L2[s]
    a, b, c = cap(t, f"{upper}_{k2}"), cap(t, f"{mid}_{k2}"), cap(t, f"{end}_{k2}")
    cap_len = (b - a).length + (c - b).length
    r = body_len / cap_len
    end_pos = joint_body + (c - a).normalized() * body_len * float(EXT[(upper, s)][t])
    line = (c - a).normalized()
    off = (b - a) - (b - a).dot(line) * line
    mid_pos = joint_body + (b - a) * r
    bend = math.degrees((b - a).angle(c - b)) if (b - a).length > 1e-6 and (c - b).length > 1e-6 else 0.0
    w = min(1.0, max(0.0, (bend - POLE_BEND_DEG[0]) / (POLE_BEND_DEG[1] - POLE_BEND_DEG[0])))
    d = default_dir - default_dir.dot(line) * line
    d = d.normalized() if d.length > 1e-6 else default_dir.normalized()
    if off.length > 1e-6:
        d = (w * off.normalized() + (1 - w) * d)
    pole = mid_pos + d.normalized() * POLE_M
    return end_pos, pole, True


def knee_dir(t, s):
    return foot_rot(t, s) @ FOOT_FRAME_REST[s].col[0]


def elbow_dir(t):
    return chest_frame(t).col[1]  # the chest's back


def sole_low(ankle, rot, s):
    return min((ankle + rot @ p).z for p in SOLE_PTS[s])


# the body's height comes from its feet: the captured hip height scaled by k put the body's hips where the dancer's were,
# but she stands with her knees bent ~15 degrees (median) and the body's legs are its own, so the held feet pulled the hips
# down ~60 mm in every frame (first run). Here the hips go up or down by what the feet on the floor need to rest on it
# (their mean), smoothed in time; frames with no foot on the floor take the line between their neighbours.
lift = np.full(T, np.nan)
for t in range(T):
    Rp = pelvis(t).to_quaternion().to_matrix()
    hp = hips_place(t)
    need = []
    for i, s in enumerate("LR"):
        if CONTACT[t, i, 1:].any():
            ank, _, _ = limb_target(t, s, "hip", "knee", "ank", hp + Rp @ (HIP_J[s] - HIPS_REST), LEG[s], knee_dir(t, s))
            need.append(REST_FLOOR - sole_low(ank, foot_rot(t, s), s))
    if need:
        lift[t] = float(np.mean(need))
lift = smooth(fill_gaps(lift[:, None]), 3.0)[:, 0] if np.isfinite(lift).any() else np.zeros(T)

# first pass: feet targets, held feet, hips drop
plan = []
held = {"L": None, "R": None}
needed = np.zeros(T)
for t in range(T):
    Rp = pelvis(t).to_quaternion().to_matrix()
    hp = hips_place(t) + Vector((0, 0, lift[t]))
    hipj = {s: hp + Rp @ (HIP_J[s] - HIPS_REST) for s in "LR"}
    feet = {}
    for i, s in enumerate("LR"):
        rot = foot_rot(t, s)
        ank, pole, has_pole = limb_target(t, s, "hip", "knee", "ank", hipj[s], LEG[s], knee_dir(t, s))
        ank.z += max(0.0, REST_FLOOR - sole_low(ank, rot, s))  # never under the floor
        on_floor = CONTACT[t, i, 1:].any()
        if on_floor:
            if held[s] is None:
                held[s] = Vector((ank.x, ank.y))
            ank.x, ank.y = held[s]
            ank.z += REST_FLOOR - sole_low(ank, rot, s)  # held on the floor
            h = Vector((hipj[s].x - ank.x, hipj[s].y - ank.y)).length
            L = LEG[s] * REACH
            v = hipj[s].z - ank.z
            if h < L and v > math.sqrt(L * L - h * h):
                needed[t] = max(needed[t], v - math.sqrt(L * L - h * h))
        else:
            held[s] = None
        feet[s] = (ank, rot, pole, has_pole, on_floor)
    plan.append((hp, feet))
needed = np.minimum(needed, MAX_DROP_M)
env = np.array([needed[max(0, i - 8): i + 9].max() for i in range(T)])
drop = smooth(env[:, None], 4.0)[:, 0]

for pb in P:
    pb.rotation_mode = "QUATERNION"


def set_matrix(name, m):
    pb = P[name]
    pb.matrix = m
    pb.scale = (1, 1, 1)  # pb.matrix writes leave rounding scale behind (pose-capture gotcha)
    bpy.context.view_layer.update()


LIM = LM.load()
SPEC = LM.rig_spec({b.name: np.array(b.matrix_local) for b in B}, LIM, prefix="ORG-")
LIMIT_CONTROLS = {"ombro": ("hand_ik", "upper_arm_ik_target"), "quadril": ("foot_ik", "thigh_ik_target"),
                  "punho": ("hand_ik",), "tornozelo": ("foot_ik",)}
LIMIT_ORDER = ("ombro", "quadril", "punho", "tornozelo")  # the big joints first: they carry the hand and foot
LIMIT_BONES = sorted({SPEC[s][j][k] for s in "LR" for j in LIMIT_ORDER for k in ("bone", "parent")})
limit_log = {f"{j}.{s}": [] for j in LIMIT_ORDER for s in "LR"}


def posed():
    return {n: np.array(P[n].matrix) for n in LIMIT_BONES}


def apply_limits(t, log=None, order=LIMIT_ORDER):
    """Each joint past its limit is turned back onto it by turning its controls about the joint."""
    log = limit_log if log is None else log
    moved_feet = {}
    for j in order:
        for s in "LR":
            C, piv, so, to = LM.correction(SPEC[s][j], posed())
            if so <= 1e-6 and to <= 1e-6:
                continue
            log[f"{j}.{s}"].append((t, so, to))
            Cm = Matrix(C.tolist()).to_4x4()
            pv = Vector(piv.tolist())
            turn = Matrix.Translation(pv) @ Cm @ Matrix.Translation(-pv)
            for c in LIMIT_CONTROLS[j]:
                name = f"{c}.{s}"
                before = P[name].head.copy()
                set_matrix(name, turn @ P[name].matrix)
                if c == "foot_ik":
                    moved_feet[s] = max(moved_feet.get(s, 0.0), (P[name].head - before).length)
    return moved_feet


CONTROLS = ["torso", "hips", "chest", "foot_ik.L", "foot_ik.R", "thigh_ik_target.L", "thigh_ik_target.R", "hand_ik.L",
            "hand_ik.R", "upper_arm_ik_target.L", "upper_arm_ik_target.R"]


LAST_Q = {}


def key(frame):
    """Keys every control; each quaternion takes the sign nearest the last one keyed. Blender interpolates a quaternion's
    four numbers apart, so between keys of opposite sign (the same turn) it swings through a large, wrong turn."""
    for n in CONTROLS:
        q = P[n].rotation_quaternion
        if n in LAST_Q and LAST_Q[n].dot(q) < 0:
            P[n].rotation_quaternion = -q
        LAST_Q[n] = P[n].rotation_quaternion.copy()
        P[n].keyframe_insert("rotation_quaternion", frame=frame)
        P[n].keyframe_insert("location", frame=frame)


def reset():
    for n in CONTROLS:
        P[n].rotation_quaternion, P[n].location, P[n].scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


reset()
key(1)
key(HOLD)
TORSO_OFF = head_rest("torso") - HIPS_REST
rep = {"frames_dance": T, "first_dance_frame": F0, "fps": scene.render.fps, "sigma": SIGMA, "hips_scale_k": round(k, 4),
       "hips_lift_from_feet_mm": {"min": round(float(lift.min()) * 1000, 1), "max": round(float(lift.max()) * 1000, 1)},
       "hips_drop_mm_max": round(float(drop.max()) * 1000, 1), "hips_drop_mm_p95": round(float(np.percentile(drop, 95)) * 1000, 1),
       "drop_needed_capped_frames": int((needed >= MAX_DROP_M).sum()), "held_frames": {s: int(CONTACT[:, i, 1:].any(1).sum()) for i, s in enumerate("LR")}}
miss = {n: [] for n in ("foot.L", "foot.R", "hand.L", "hand.R")}
chest_clamp, knee, elbow = [], {"L": [], "R": []}, {"L": [], "R": []}
held_foot_moved = {"L": [], "R": []}
for t in range(T):
    reset()
    hp, feet = plan[t]
    hp = hp - Vector((0, 0, drop[t]))
    Rp = pelvis(t).to_quaternion().to_matrix()
    set_matrix("torso", Matrix.Translation(hp + Rp @ TORSO_OFF) @ (Rp @ rest("torso").to_3x3()).to_4x4())
    want = chest_frame(t).to_quaternion().to_matrix()
    set_matrix("chest", Matrix.Translation(P["chest"].head) @ (want @ rest("chest").to_3x3()).to_4x4())
    got = P["chest"].matrix.to_3x3() @ rest("chest").to_3x3().inverted()
    chest_clamp.append(math.degrees((got.to_quaternion().rotation_difference(want.to_quaternion())).angle))
    for s in "LR":
        ank, rot, pole, has_pole, _ = feet[s]
        ik = "foot_ik." + s
        set_matrix(ik, Matrix.Translation(ank + rot @ (head_rest(ik) - ANKLE_REST[s])) @ (rot @ rest(ik).to_3x3()).to_4x4())
        if has_pole:
            set_matrix(f"thigh_ik_target.{s}", Matrix.Translation(pole) @ rest(f"thigh_ik_target.{s}").to_3x3().to_4x4())
        shoulder = P[f"ORG-upper_arm.{s}"].head.copy()
        wr, pole, has_pole = limb_target(t, s, "sh", "el", "wr", shoulder, ARM[s], elbow_dir(t))
        hr = hand_rot(t, s)
        ik = "hand_ik." + s
        set_matrix(ik, Matrix.Translation(wr + hr @ (head_rest(ik) - head_rest(f"ORG-hand.{s}"))) @ (hr @ rest(ik).to_3x3()).to_4x4())
        if has_pole:
            set_matrix(f"upper_arm_ik_target.{s}", Matrix.Translation(pole) @ rest(f"upper_arm_ik_target.{s}").to_3x3().to_4x4())
        miss[f"foot.{s}"].append((P[f"ORG-foot.{s}"].head - ank).length)
        miss[f"hand.{s}"].append((P[f"ORG-hand.{s}"].head - wr).length)
    moved = apply_limits(t)
    for i, s in enumerate("LR"):
        if CONTACT[t, i, 1:].any() and moved.get(s, 0.0) > 0.005:
            held_foot_moved[s].append(moved[s])
    for s in "LR":
        for store, a, b in ((knee, "thigh", "shin"), (elbow, "upper_arm", "forearm")):
            u = P[f"ORG-{a}.{s}"].vector.normalized()
            l = P[f"ORG-{b}.{s}"].vector.normalized()
            store[s].append(math.degrees(u.angle(l)))
    key(F0 + t)

for n, v in miss.items():
    v = np.array(v) * 1000
    rep[f"{n}_short_of_target_mm"] = {"p50": round(float(np.median(v)), 1), "p95": round(float(np.percentile(v, 95)), 1),
                                       "max": round(float(v.max()), 1), "frames_over_20mm": int((v > 20).sum())}
cc = np.array(chest_clamp)
rep["chest_limited_frames"] = int((cc > 1).sum())
rep["chest_limited_deg_max"] = round(float(cc.max()), 1)
for name, store, top in (("knee", knee, 140), ("elbow", elbow, 145)):
    for s in "LR":
        a = np.array(store[s])
        rep[f"{name}_{s}_bend_deg"] = {"min": round(float(a.min()), 1), "max": round(float(a.max()), 1),
                                       "frames_at_limit": int(((a > top - 1) | (a < 0.5)).sum())}

# the controls' keys smoothed in time over the dance: a foot let go by the floor jumped up to 10 cm in one frame from where it
# was held to where the capture put it, and the poles and the chest limit made jumps too (Rafael, 2026-11-15: "saltos de
# posição de um quadro para outro"; measured on v2 up to 10 cm at the feet, 11 at the shins, 19 at the right hand)
from bpy_extras import anim_utils
ad = ctl.animation_data
bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
smoothed = 0
for fc in bag.fcurves:
    if not any(f'"{n}"' in fc.data_path for n in CONTROLS):
        continue
    co = np.empty(len(fc.keyframe_points) * 2)
    fc.keyframe_points.foreach_get("co", co)
    co = co.reshape(-1, 2)
    dance = co[:, 0] >= F0
    if dance.sum() > 3:
        co[dance, 1] = smooth(co[dance, 1][:, None], SMOOTH_KEYS)[:, 0]
        fc.keyframe_points.foreach_set("co", co.ravel())
        fc.update()
        smoothed += 1
rep["keys_smoothed"] = {"curves": smoothed, "sigma_frames": SMOOTH_KEYS}
# the smoothing averages a limited frame with its neighbours and can leave it a few degrees past (the right wrist up to 5.7,
# first run): the smoothed keys are projected again
again = {k: [] for k in limit_log}
LAST_Q.clear()
for t in range(T):
    scene.frame_set(F0 + t)
    apply_limits(t, again)
    key(F0 + t)
rep["limits_again_after_smoothing"] = {k: len(v) for k, v in again.items() if v}
rep["bake"] = bake_rig.bake(ctl, rig, scene.frame_start, scene.frame_end)
rep["hands_against_body"] = hand_contact.run(ctl, rig, bpy.data.objects["HM_body"], F0, T, bake_rig.bake)
# the hands moved off the body turn the forearm, and the wrist can end past its limit again (the right one up to 5.7
# degrees in 6 frames, first run): the wrists alone are projected once more (a turn about the wrist, the hand stays where
# the contact put it) and HM_rig baked again
wrists = {k: [] for k in limit_log}
for t in range(T):
    scene.frame_set(F0 + t)
    apply_limits(t, wrists, order=("punho",))
    for s in "LR":
        P[f"hand_ik.{s}"].keyframe_insert("rotation_quaternion", frame=F0 + t)
if any(wrists.values()):
    bake_rig.bake(ctl, rig, scene.frame_start, scene.frame_end)
rep["wrists_again_after_hands"] = {k: len(v) for k, v in wrists.items() if v}


def limits_report():
    """Per joint: the frames the projection turned back and by how much the capture asked past the limit, then what is left
    past it in the keyed result (after the keys' smoothing and the hands' rounds)."""
    left = {k: [] for k in limit_log}
    for t in range(T):
        scene.frame_set(F0 + t)
        M = posed()
        for j in LIMIT_ORDER:
            for s in "LR":
                q = LM.joint_rotation(SPEC[s][j], M)[0]
                _, so, to = SPEC[s][j]["joint"].project(q)
                if max(so, to) > 1.0:
                    left[f"{j}.{s}"].append(max(so, to))
    out = {}
    for k, v in limit_log.items():
        out[k] = {"frames_turned_back": len(v),
                  "asked_past_swing_deg_max": round(max((x[1] for x in v), default=0.0), 1),
                  "asked_past_twist_deg_max": round(max((x[2] for x in v), default=0.0), 1),
                  "left_past_1deg_frames": len(left[k]), "left_past_deg_max": round(max(left[k], default=0.0), 1)}
    out["held_foot_moved_by_hip_limit"] = {s: {"frames": len(v), "max_mm": round(max(v, default=0.0) * 1000, 1)}
                                           for s, v in held_foot_moved.items()}
    return out


rep["limites"] = limits_report()
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1)
print(json.dumps(rep, indent=1))
