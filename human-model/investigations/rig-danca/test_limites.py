"""Synthetic checks of limites.py: inside stays, outside lands on the boundary, the quaternion's sign doesn't matter, and the
shoulder and hip read the motions the right way round."""
import math
import numpy as np
import limites as L

LIM = L.load()
LEFT = L.joints(LIM, (1, 0, 0))
RIGHT = L.joints(LIM, (-1, 0, 0))
DOWN = np.array([0, 0, -1.0])


def turn(axis, deg):
    return L.quat_axis_angle(axis, math.radians(deg))


def moved(q, v):
    return L.matrix_from_quat(q) @ v


def test_inside_unchanged():
    j = LEFT["ombro"]
    q = L.quat_mul(turn((1, 0, 0), -40), turn((0, 0, -1), 20))  # some flexion, some twist
    p, s, t = j.project(q)
    assert s == 0 and t == 0
    assert np.allclose(L.matrix_from_quat(p), L.matrix_from_quat(q), atol=1e-9)


def test_sign_irrelevant():
    j = LEFT["quadril"]
    q = L.quat_mul(turn((0, 1, 0), 70), turn((0, 0, -1), 80))
    a, sa, ta = j.project(q)
    b, sb, tb = j.project(-q)
    assert np.allclose(L.matrix_from_quat(a), L.matrix_from_quat(b), atol=1e-9)
    assert abs(sa - sb) < 1e-9 and abs(ta - tb) < 1e-9


def test_flexion_reads_forward():
    # the left thigh swung 60 degrees forward: flexion, inside; 150 forward: past 120, back onto it
    for side, j in (("L", LEFT["quadril"]), ("R", RIGHT["quadril"])):
        q = turn((1, 0, 0), -60)  # about +X, negative: down moves towards -Y, the front
        assert moved(q, DOWN)[1] < 0
        (fl, ab), tw = j.measure(q)
        assert abs(fl - 60) < 1e-6 and abs(ab) < 1e-6 and abs(tw) < 1e-6
        p, s, t = j.project(turn((1, 0, 0), -150))
        (fl, ab), _ = j.measure(p)
        assert abs(fl - 120) < 1e-6 and abs(s - 30) < 1e-6


def test_abduction_mirrors():
    # abduction moves the left thigh to +X and the right to -X; adduction of either is limited to 20
    for out, j in ((1, LEFT["quadril"]), (-1, RIGHT["quadril"])):
        q = L.quat_axis_angle(np.cross(DOWN, (out, 0, 0)), math.radians(30))
        assert moved(q, DOWN)[0] * out > 0
        (fl, ab), _ = j.measure(q)
        assert abs(ab - 30) < 1e-6
        p, s, _ = j.project(L.quat_axis_angle(np.cross(DOWN, (-out, 0, 0)), math.radians(35)))
        (fl, ab), _ = j.measure(p)
        assert abs(ab + 20) < 1e-6 and abs(s - 15) < 1e-6


def test_diagonal_lands_on_ellipse():
    j = LEFT["quadril"]
    k = (np.array(j.axes[0]) + np.array(j.axes[1])) / math.sqrt(2)  # flexion and abduction together
    p, s, _ = j.project(L.quat_axis_angle(k, math.radians(100)))
    (fl, ab), _ = j.measure(p)
    assert abs((fl / 120) ** 2 + (ab / 40) ** 2 - 1) < 1e-6 and s > 0


def test_twist_clamped_and_named():
    # external rotation turns the front of the left thigh outwards (+X); the hip allows 45
    j = LEFT["quadril"]
    sign = 1 if moved(turn(DOWN, 10), np.array([0, -1.0, 0]))[0] > 0 else -1
    q = turn(DOWN, 60 * sign)
    (_, _), tw = j.measure(q)
    assert abs(tw - 60) < 1e-6
    p, s, t = j.project(q)
    assert abs(j.measure(p)[1] - 45) < 1e-6 and abs(t - 15) < 1e-6 and s < 1e-9


def test_zero_limit_side():
    # a one-way motion: a limit of 0 keeps that side at 0
    j = L.Joint(DOWN, [(DOWN, (0, -1, 0), 90, 0), (DOWN, (1, 0, 0), 10, 10)], ((0, -1, 0), (1, 0, 0), 5, 5))
    p, s, _ = j.project(turn((1, 0, 0), 30))  # backwards
    (fl, ab), _ = j.measure(p)
    assert abs(fl) < 1e-6 and abs(s - 30) < 1e-6


def test_wrist_and_ankle_axes():
    w = L.joints(LIM, (1, 0, 0), palm=(-1, 0, 0), radial=(0, -1, 0), forearm=DOWN, shin=DOWN)
    q = L.quat_axis_angle(np.cross(DOWN, (-1, 0, 0)), math.radians(90))  # bent towards the palm
    (fl, rad), _ = w["punho"].measure(q)
    assert abs(fl - 90) < 1e-6
    p, s, _ = w["punho"].project(q)
    assert abs(w["punho"].measure(p)[0][0] - 75) < 1e-6
    toes_up = L.quat_axis_angle(np.cross((0, -1, 0), (0, 0, 1)), math.radians(30))
    (df, inv), _ = w["tornozelo"].measure(toes_up)
    assert abs(df - 30) < 1e-6
    p, s, _ = w["tornozelo"].project(toes_up)
    assert abs(w["tornozelo"].measure(p)[0][0] - 20) < 1e-6


def _arm_rest():
    """A tiny body at rest, MPFB-like: arms 40 degrees out, forearm and hand in line, thumb forward, legs down, feet forward."""
    def m(head, y, x):
        y = np.array(y, float) / np.linalg.norm(y)
        x = np.array(x, float) - np.dot(x, y) * y
        x /= np.linalg.norm(x)
        out = np.eye(4)
        out[:3, 0], out[:3, 1], out[:3, 2], out[:3, 3] = x, y, np.cross(x, y), head
        return out
    arm = (math.sin(math.radians(40)), 0, -math.cos(math.radians(40)))
    r = {}
    for s, o in (("L", 1), ("R", -1)):
        a = (arm[0] * o, 0, arm[2])
        r[f"upper_arm.{s}"] = m((0.15 * o, 0, 1.3), a, (0, 1, 0))
        r[f"forearm.{s}"] = m((0.15 * o + 0.3 * a[0], 0, 1.3 + 0.3 * a[2]), a, (0, 1, 0))
        r[f"hand.{s}"] = m((0.15 * o + 0.55 * a[0], 0, 1.3 + 0.55 * a[2]), a, (0, 1, 0))
        r[f"thumb.01.{s}"] = m((0.15 * o + 0.56 * a[0], -0.03, 1.3 + 0.56 * a[2]), a, (0, 1, 0))  # thumb forward
        r[f"thigh.{s}"] = m((0.1 * o, 0, 0.85), (0, 0, -1), (1, 0, 0))
        r[f"shin.{s}"] = m((0.1 * o, 0, 0.45), (0, 0, -1), (1, 0, 0))
        r[f"foot.{s}"] = m((0.1 * o, 0, 0.07), (0, -1, -0.3), (1, 0, 0))
    r["spine"] = m((0, 0, 0.75), (0, 0, 1), (1, 0, 0))
    r["spine.004"] = m((0, 0, 1.2), (0, 0, 1), (1, 0, 0))
    return r


def test_rig_spec_rest_and_correction():
    rest = _arm_rest()
    spec = L.rig_spec(rest, LIM)
    for s in "LR":
        for j in ("ombro", "quadril", "punho", "tornozelo"):
            C, _, so, to = L.correction(spec[s][j], rest)
            assert so == 0 and to == 0 and np.allclose(C, np.eye(3))
    # the left arm at rest is 40 degrees out: abduction 40
    (fl, ab), tw = spec["L"]["ombro"]["joint"].measure(L.joint_rotation(spec["L"]["ombro"], rest)[0])
    assert abs(ab - 40) < 1e-6 and abs(fl) < 1e-6 and abs(tw) < 1e-6
    # the left thigh swung 120 degrees back: extension past 20; the correction brings it to 20
    M = dict(rest)
    Rb = L.matrix_from_quat(L.quat_axis_angle((1, 0, 0), math.radians(120)))  # about +X: down goes back
    m = M["thigh.L"].copy()
    m[:3, :3] = Rb @ m[:3, :3]
    M["thigh.L"] = m
    C, piv, so, to = L.correction(spec["L"]["quadril"], M)
    assert abs(so - 100) < 1e-6  # 120 back against 20
    m2 = m.copy()
    m2[:3, :3] = C @ m[:3, :3]
    M["thigh.L"] = m2
    (fl, ab), _ = spec["L"]["quadril"]["joint"].measure(L.joint_rotation(spec["L"]["quadril"], M)[0])
    assert abs(fl + 20) < 1e-6
