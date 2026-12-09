"""Anatomical joint limits as a projection of a joint's rotation (corpo-molas task 2). Plain numpy, no Blender: drive_controls.py
and rig_controls.py call it from Blender, test_limites.py from pytest.

A joint is described in the body's own axes at rest by:
- `a`, the twist axis (the segment's direction in the neutral pose);
- two swing motions, each a pair of directions: the motion moves `from` towards `to` (shoulder flexion moves the arm, `a`,
  towards the front); its rotation axis is `from x to`, and the opposite turn is the opposite motion (extension);
- a twist motion, also a pair (external rotation moves the front towards the outside).
The rotation relative to the neutral pose is split into swing and twist (swing after twist, q = swing * twist). The swing
vector (axis times angle, perpendicular to `a`) is read along the two motions' axes; each quadrant has an ellipse through its
two limits; a swing outside is scaled back onto it. The twist is clamped to its range. Inside stays exactly as it was.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path=None):
    return json.load(open(path or os.path.join(HERE, "limites.json")))


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def quat_from_matrix(m):
    m = np.asarray(m, float)
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s])
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1.0 + m[i, i] - m[j, j] - m[k, k]) * 2
        q = np.zeros(4)
        q[0] = (m[k, j] - m[j, k]) / s
        q[1 + i] = 0.25 * s
        q[1 + j] = (m[j, i] + m[i, j]) / s
        q[1 + k] = (m[k, i] + m[i, k]) / s
    return q / np.linalg.norm(q)


def matrix_from_quat(q):
    w, x, y, z = _unit(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def quat_mul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def quat_axis_angle(axis, angle):
    axis = _unit(axis)
    return np.concatenate([[math.cos(angle / 2)], math.sin(angle / 2) * axis])


def rotvec(q):
    """Axis times angle (radians, in [0, pi]) of a unit quaternion; q and -q give the same."""
    q = _unit(q)
    if q[0] < 0:
        q = -q
    s = np.linalg.norm(q[1:])
    if s < 1e-12:
        return np.zeros(3)
    return q[1:] / s * 2 * math.atan2(s, q[0])


def swing_twist(q, a):
    """q = swing * twist, twist about the unit axis a. Returns (swing quaternion, twist angle in radians, in (-pi, pi])."""
    q = _unit(q)
    if q[0] < 0:
        q = -q
    p = np.dot(q[1:], a)
    tw = np.array([q[0], *(p * a)])
    n = np.linalg.norm(tw)
    if n < 1e-12:  # a half turn about an axis perpendicular to a: no twist
        return q, 0.0
    tw /= n
    ang = 2 * math.atan2(np.dot(tw[1:], a), tw[0])
    ang = (ang + math.pi) % (2 * math.pi) - math.pi
    conj = tw * np.array([1, -1, -1, -1])
    return quat_mul(q, conj), ang


class Joint:
    """One joint's limits in the body's axes. `swing` is two (from, to, positive_deg, negative_deg) motions, `twist` one
    (from, to, positive_deg, negative_deg), angles in degrees from the neutral pose."""

    def __init__(self, a, swing, twist):
        self.a = _unit(a)
        self.axes, self.lims = [], []
        for frm, to, pos, neg in swing:
            k = np.cross(_unit(frm), _unit(to))
            k = k - np.dot(k, self.a) * self.a
            self.axes.append(_unit(k))
            self.lims.append((math.radians(pos), math.radians(neg)))
        frm, to, pos, neg = twist
        self.twist_sign = 1.0 if np.dot(np.cross(_unit(frm), _unit(to)), self.a) >= 0 else -1.0
        self.twist_lim = (math.radians(pos), math.radians(neg))

    def measure(self, q):
        """The swing along each motion and the twist, in degrees (positive = the motion named first)."""
        sw, tw = swing_twist(q, self.a)
        s = rotvec(sw)
        return [math.degrees(float(np.dot(s, k))) for k in self.axes], math.degrees(tw * self.twist_sign)

    def project(self, q):
        """(the nearest allowed rotation as a quaternion, how far past the limit in degrees: swing, twist)."""
        sw, tw = swing_twist(q, self.a)
        s = rotvec(sw)
        c = [float(np.dot(s, k)) for k in self.axes]
        rest = s - c[0] * self.axes[0] - c[1] * self.axes[1]  # ~0: the swing lies in the plane perpendicular to a
        lims = []
        for x, (pos, neg) in zip(c, self.lims):
            lim = pos if x >= 0 else neg
            if lim <= 1e-9:
                lims.append(None)
            else:
                lims.append(lim)
        c2 = [0.0 if lim is None else x for x, lim in zip(c, lims)]
        r = math.sqrt(sum((x / lim) ** 2 for x, lim in zip(c2, lims) if lim is not None))
        if r > 1:
            c2 = [x / r for x in c2]
        swing_over = math.degrees(math.sqrt(sum((x - y) ** 2 for x, y in zip(c, c2))))
        s2 = c2[0] * self.axes[0] + c2[1] * self.axes[1] + rest
        t = tw * self.twist_sign
        t2 = min(max(t, -self.twist_lim[1]), self.twist_lim[0])
        twist_over = math.degrees(abs(t - t2))
        ang = np.linalg.norm(s2)
        swq = quat_axis_angle(s2, ang) if ang > 1e-12 else np.array([1.0, 0, 0, 0])
        out = quat_mul(swq, quat_axis_angle(self.a, t2 * self.twist_sign))
        return out, swing_over, twist_over


def joints(lim, side_out, palm=None, radial=None, forearm=None, shin=None):
    """The limited joints of one side, in the body's axes at rest (X the body's left, Y back, Z up). side_out is +X on the
    left, -X on the right; palm and radial are the hand's palm normal and thumb side, forearm and shin the segments'
    directions at rest (the wrist's and ankle's twist axes)."""
    F, U, O = np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), _unit(side_out)
    D = -U
    o, q = lim["ombro"], lim["quadril"]
    out = {
        "ombro": Joint(D, [(D, F, o["flexao"], o["extensao"]), (D, O, o["abducao"], o["aducao"])],
                       (F, O, o["rotacao_externa"], o["rotacao_interna"])),
        "quadril": Joint(D, [(D, F, q["flexao"], q["extensao"]), (D, O, q["abducao"], q["aducao"])],
                         (F, O, q["rotacao_externa"], q["rotacao_interna"])),
    }
    if palm is not None:
        p, r, a = _unit(palm), _unit(radial), _unit(forearm)
        w = lim["punho"]
        out["punho"] = Joint(a, [(a, p, w["flexao"], w["extensao"]), (a, r, w["radial"], w["ulnar"])],
                             (p, r, w["supinacao"], w["pronacao"]))
    if shin is not None:
        t = lim["tornozelo"]
        out["tornozelo"] = Joint(shin, [(F, U, t["dorsiflexao"], t["plantiflexao"]), (-U, -O, t["inversao"], t["eversao"])],
                                 (F, O, t["rotacao_externa"], t["rotacao_interna"]))
    return out


# ---------------------------------------------------------------- on a rig (numpy matrices, armature space = the body's axes)
# joint: (bone, its parent whose turn it is measured against, neutral: "down" for the ball joints, "rest" for wrist and ankle)
RIG_JOINTS = {"ombro": ("upper_arm", "spine.004", "down"), "quadril": ("thigh", "spine", "down"),
              "punho": ("hand", "forearm", "rest"), "tornozelo": ("foot", "shin", "rest")}


def rot_between(a, b):
    """The smallest rotation (3x3) taking direction a onto b."""
    a, b = _unit(a), _unit(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-12:
        if c > 0:
            return np.eye(3)
        p = np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0])
        return matrix_from_quat(quat_axis_angle(p, math.pi))
    return matrix_from_quat(quat_axis_angle(v, math.atan2(np.linalg.norm(v), c)))


def rig_spec(rest, lim, prefix=""):
    """Per side and joint: the bone, its parent, its neutral orientation N (3x3, the rest turned so the segment points down
    for shoulder and hip, the rest itself for wrist and ankle) and its Joint. `rest` maps bone names (with `prefix`, e.g.
    "ORG-" in Rigify's control rig) to 4x4 armature-space matrices at rest; a bone points along its Y. The palm is the side
    the thumb's base is on, turned a quarter about the hand (left: hand x thumb, right: thumb x hand): the anatomical
    position (arm down, palm forward, thumb out) gives it for both sides."""
    R = lambda n: np.asarray(rest[prefix + n], float)
    spec = {}
    for s, out in (("L", (1.0, 0, 0)), ("R", (-1.0, 0, 0))):
        hand_a = R(f"hand.{s}")[:3, 1]
        th = R(f"thumb.01.{s}")[:3, 3] - R(f"hand.{s}")[:3, 3]
        radial = _unit(th - np.dot(th, _unit(hand_a)) * _unit(hand_a))
        palm = np.cross(_unit(hand_a), radial) if s == "L" else np.cross(radial, _unit(hand_a))
        js = joints(lim, out, palm=palm, radial=radial, forearm=hand_a, shin=R(f"shin.{s}")[:3, 1])
        spec[s] = {}
        for j, (bone, parent, neutral) in RIG_JOINTS.items():
            b = f"{bone}.{s}"
            par = parent if "." in parent or parent.startswith("spine") else f"{parent}.{s}"
            Rr = R(b)[:3, :3]
            N = rot_between(Rr[:, 1], (0, 0, -1)) @ Rr if neutral == "down" else Rr
            spec[s][j] = {"bone": prefix + b, "parent": prefix + par, "N": N, "parent_rest": R(par)[:3, :3],
                          "joint": js[j]}
    return spec


def joint_rotation(sp, M):
    """The joint's rotation from neutral, as a quaternion in the body's rest axes. M maps bone names to 4x4 posed
    armature-space matrices."""
    Qp = np.asarray(M[sp["parent"]], float)[:3, :3] @ sp["parent_rest"].T
    Rc = np.asarray(M[sp["bone"]], float)[:3, :3]
    return quat_from_matrix(Qp.T @ Rc @ sp["N"].T), Qp, Rc


def correction(sp, M):
    """(C, pivot, swing past in degrees, twist past in degrees): C (3x3) turns the bone, about its head (pivot), into its
    limits; the identity when it is inside."""
    q, Qp, Rc = joint_rotation(sp, M)
    q2, so, to = sp["joint"].project(q)
    pivot = np.asarray(M[sp["bone"]], float)[:3, 3]
    if so <= 1e-9 and to <= 1e-9:
        return np.eye(3), pivot, 0.0, 0.0
    Rn = Qp @ matrix_from_quat(q2) @ sp["N"]
    return Rn @ Rc.T, pivot, so, to
