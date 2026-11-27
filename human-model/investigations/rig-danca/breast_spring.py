"""Breasts as damped springs on the chest (Rafael, 2026-11-15: they moved only up and down, with the skin waves, and need to
move sideways too: physics, not a rule).

    python3 human-model/blender_run.py --blend MOTION.blend human-model/investigations/rig-danca/breast_spring.py OUT.blend REPORT.json seios.json

MOTION.blend has HM_rig keyed (drive_controls.py, hand_pendulum.py). Per side, the tip of the `breast.<side>` bone is a mass on
a spring that holds it where the posed chest puts it (its rest place, carried by the breast's parent). The spring's frequency
is set per direction of the chest (vertical, lateral, front-back) and damped as a fraction of critical damping; it is driven
by the acceleration of that rest place (the chest moving under the breast), so a turn swings it sideways and a bounce
up and down. Its offset is capped at `deslocamento_max_m`. The bone is then turned so its tip reaches the mass, and keyed,
over drive_controls.py's keys. Gravity is in MPFB's standing shape already. Values in seios.json, by eye.
The chest's path is smoothed over `suavizar_quadros` (a gaussian) before its acceleration is taken; `subpassos` steps per frame.
REPORT.json: per side, the tip's offset (mm) along the chest's vertical, lateral and front-back axes: p95 and max.
"""
import json, math, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, report_path, params_path = argv[:3]
P = json.load(open(params_path, encoding="utf-8"))
rig, scene = bpy.data.objects["HM_rig"], bpy.context.scene
PB, B = rig.pose.bones, rig.data.bones
fps = scene.render.fps / scene.render.fps_base
first, last = scene.frame_start, scene.frame_end
S = int(P["subpassos"])
dt = 1.0 / fps / S
zeta = float(P["amortecimento"])
cap = float(P["deslocamento_max_m"])
SMOOTH_FRAMES = float(P["suavizar_quadros"])
W = np.array([2 * math.pi * P["frequencia_hz"][k] for k in ("lateral", "frente_tras", "vertical")])  # chest X, Y, Z

# where each breast's tip should be (posed, no spring), and the chest's axes, every frame
names = [f"breast.{s}" for s in "LR"]
rest_tip, chest = {n: [] for n in names}, []
for f in range(first, last + 1):
    scene.frame_set(f)
    M = rig.matrix_world
    chest.append(np.array((M.to_3x3() @ PB["spine.003"].matrix.to_3x3()).normalized()))
    for n in names:
        rest_tip[n].append(np.array(M @ PB[n].tail))
chest = np.array(chest)  # T, 3, 3: columns are the chest bone's axes in the world
# the chest's own frame: x to the body's left, z up along the spine, y the rest
axes = []
for R in chest:
    up = R[:, 1]  # a spine bone points up its Y
    x = np.cross(up, R[:, 2])
    x /= np.linalg.norm(x)
    y = np.cross(up, x)
    axes.append(np.stack([x, y, up], 1))
axes = np.array(axes)

rep = {"params": P}
offsets = {}
for n in names:
    X = np.array(rest_tip[n])  # T, 3
    T = len(X)
    # the acceleration from the chest's path smoothed over SMOOTH_FRAMES: the capture's chest noise (8-11 degrees rms in
    # pose-capture), differentiated twice, kept both breasts at the cap (first run: p95 36-41 mm sideways)
    r = int(3 * SMOOTH_FRAMES)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / SMOOTH_FRAMES) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(X[:1], r, 0), X, np.repeat(X[-1:], r, 0)])
    Xs = np.stack([k @ pad[i:i + 2 * r + 1] for i in range(T)])
    e, v = np.zeros(3), np.zeros(3)  # offset and its speed, in the world
    off = np.zeros((T, 3))
    for t in range(1, T):
        a_tgt = (Xs[min(t + 1, T - 1)] - 2 * Xs[t] + Xs[t - 1]) * fps * fps
        A = axes[t]
        for _ in range(S):
            el, vl = A.T @ e, A.T @ v  # in the chest's frame
            acc_l = -W * W * el - 2 * zeta * W * vl - A.T @ a_tgt
            vl = vl + acc_l * dt
            el = el + vl * dt
            mag = np.linalg.norm(el)
            if mag > cap:
                el *= cap / mag
                vl -= (vl @ el) / (el @ el) * el if (vl @ el) > 0 else 0
            e, v = A @ el, A @ vl
        off[t] = e
    offsets[n] = off
    loc = np.einsum("tji,tj->ti", axes, off) * 1000  # mm along chest x (lateral), y (front-back), z (vertical)
    rep[n] = {k: {"p95_mm": round(float(np.percentile(np.abs(loc[:, i]), 95)), 1), "max_mm": round(float(np.abs(loc[:, i]).max()), 1)}
              for i, k in enumerate(("lateral", "frente_tras", "vertical"))}

# turn each breast bone so its tip reaches the mass, and key it
prev = {}
for i, f in enumerate(range(first, last + 1)):
    scene.frame_set(f)
    Mi = rig.matrix_world.inverted()
    for n in names:
        pb = PB[n]
        head = pb.head.copy()
        now = pb.tail - head
        goal = Mi @ Vector(rest_tip[n][i] + offsets[n][i]) - head
        rot = now.rotation_difference(goal).to_matrix()
        pb.matrix = Matrix.Translation(head) @ (rot @ pb.matrix.to_3x3()).to_4x4()
        pb.scale = (1, 1, 1)
        bpy.context.view_layer.update()
        q = pb.rotation_quaternion.copy()
        if n in prev and prev[n].dot(q) < 0:
            pb.rotation_quaternion = -q
        prev[n] = pb.rotation_quaternion.copy()
        pb.keyframe_insert("rotation_quaternion", frame=f)
scene.frame_set(first)
bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1)
print(json.dumps({n: rep[n] for n in names}, indent=1))
