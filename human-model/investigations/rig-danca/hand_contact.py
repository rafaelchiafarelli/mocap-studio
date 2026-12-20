"""Hands against the body, after drive_controls.py has baked HM_rig: a hand that sinks into the trunk or the thighs is moved out.

Rafael, 2026-11-15: the right hand went into the body. Body parts touch and yield, they are not kept apart (his standing
rule): the skin gives YIELD_M, and past that the hand's IK control is moved out along the skin's normal by the rest, so the
hand rests on the body and the arm's IK follows. Measured on the real skin each frame (HM_body as the rig deforms it):
- the hand's points: MPFB skin vertices weighted at least HAND_SHARE to the hand, palm, finger and thumb bones of that side;
- the body it can't enter: MPFB skin faces with no vertex weighted over ARM_SHARE to either arm (shoulder to fingertips);
- inside: a hand point whose nearest body face (within REACH_M) has it behind its normal.
The pushes are smoothed in time (a gaussian of SMOOTH_FRAMES, after a running maximum of their size, so a peak isn't cut),
added to the hand_ik controls' keys, and HM_rig is baked again; ITERATIONS rounds, each measuring what the last left.
"""
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

YIELD_M = 0.001  # Rafael, 2026-12-08: 5 mm "é um absurdo", 1 mm is realistic
HAND_SHARE = 0.5
ARM_SHARE = 0.2
REACH_M = 0.08
SMOOTH_FRAMES = 2.0
ITERATIONS = 3
N_BODY = 13380  # MPFB's body vertices come first, helpers after
ARM_BONES = ("shoulder", "upper_arm", "forearm", "hand", "palm", "f_", "thumb")
HAND_BONES = ("hand", "palm", "f_", "thumb")


def _bone_of(group, side):
    """The bone a group names on that side, or "": `forearm.L`, and MPFB's twist group `DEF-forearm.L.001` (a twist
    bone since corpo-molas task 1) both give `forearm`. Missing the twist groups made the forearm's distal half count
    as body, so every hand sat 80 mm 'inside' it in every frame (Rafael, 2026-12-08)."""
    name = group[len("DEF-"):] if group.startswith("DEF-") else group
    if name.endswith(".001"):
        name = name[:-len(".001")]
    return name.split(".")[0] if name.endswith("." + side) else ""


def _weights(body, prefixes, side):
    w = np.zeros(N_BODY)
    groups = {g.index for g in body.vertex_groups if _bone_of(g.name, side).startswith(prefixes)}
    for v in body.data.vertices[:N_BODY]:
        for g in v.groups:
            if g.group in groups:
                w[v.index] += g.weight
    return w


def _smooth(x, sigma):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)])
    return np.stack([np.tensordot(k, pad[i:i + 2 * r + 1], axes=(0, 0)) for i in range(len(x))])


def _display(body, on):
    for m in body.modifiers:
        if m.type in ("MASK", "SUBSURF", "NODES"):
            m.show_viewport = on


def measure(body, hands, faces, frames):
    """Per side and frame: the deepest hand point past the yield (m) and the push that takes it out (world vector)."""
    scene = bpy.context.scene
    out = {s: (np.zeros(len(frames)), np.zeros((len(frames), 3))) for s in hands}
    _display(body, False)
    for i, f in enumerate(frames):
        scene.frame_set(f)
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        M = np.array(body.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        tree = BVHTree.FromPolygons(co[:N_BODY].tolist(), faces)
        for s, idx in hands.items():
            deepest, push = 0.0, Vector((0, 0, 0))
            for p in co[idx]:
                p = Vector(p)
                loc, n, _, d = tree.find_nearest(p, REACH_M)
                if loc is None or (p - loc).dot(n) >= 0 or d <= YIELD_M:
                    continue
                if d > deepest:
                    deepest, push = d, n.normalized() * (d - YIELD_M)
            out[s][0][i], out[s][1][i] = deepest, push[:]
    _display(body, True)
    return out


def run(ctl, rig, body, first_dance, n_frames, bake):
    frames = list(range(first_dance, first_dance + n_frames))
    hands, arm = {}, np.zeros(N_BODY)
    for s in "LR":
        hands[s] = np.flatnonzero(_weights(body, HAND_BONES, s) >= HAND_SHARE)
        arm = np.maximum(arm, _weights(body, ARM_BONES, s))
    faces = [list(p.vertices) for p in body.data.polygons
             if max(p.vertices) < N_BODY and all(arm[v] <= ARM_SHARE for v in p.vertices)]
    rep = {"yield_mm": YIELD_M * 1000, "hand_points": {s: len(i) for s, i in hands.items()}, "body_faces": len(faces), "rounds": []}
    for it in range(ITERATIONS + 1):
        m = measure(body, hands, faces, frames)
        rnd = {s: {"frames_past_yield": int((m[s][0] > 0).sum()), "deepest_mm": round(float(m[s][0].max()) * 1000, 1)} for s in m}
        rep["rounds"].append(rnd)
        print("CONTATO", it, rnd)
        if it == ITERATIONS or all(v["frames_past_yield"] == 0 for v in rnd.values()):
            break
        for s in "LR":
            push = m[s][1]
            size = np.linalg.norm(push, axis=1)
            env = np.array([size[max(0, i - 3): i + 4].max() for i in range(len(size))])
            sm = _smooth(push, SMOOTH_FRAMES)
            sm_size = np.linalg.norm(sm, axis=1)
            scale = np.where(sm_size > 1e-9, np.maximum(1.0, env / np.maximum(sm_size, 1e-9)), 0.0)
            sm = sm * scale[:, None]
            pb = ctl.pose.bones["hand_ik." + s]
            for i, f in enumerate(frames):
                if np.linalg.norm(sm[i]) < 1e-5:
                    continue
                bpy.context.scene.frame_set(f)
                mat = pb.matrix.copy()
                mat.translation = mat.translation + Vector(sm[i])
                pb.matrix = mat
                pb.scale = (1, 1, 1)
                pb.keyframe_insert("location", frame=f)
        bake(ctl, rig, bpy.context.scene.frame_start, bpy.context.scene.frame_end)
    return rep
