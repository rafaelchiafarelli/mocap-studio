"""Pattern-making measures the editor's tape (hm_editor/tape.py) doesn't take yet, on the same landmarks, no bpy
(Rafael 2026-11-29: contorno de cava, gancho total, gancho sentado; to move into tape.py on an editor branch later).

- contorno_cava: the tape round the arm's root through the shoulder's tip (acromion) and the armpit, pulled taut
  (a convex hull in the plane through those two points that holds the front-back axis).
- gancho_total / gancho_frente / gancho_costas: from the front waist through the crotch to the back waist, on the
  midline, bridging the hollow between the buttocks (hull of the midline cut and two cuts 4 cm either side, these
  only above the crotch); split at its lowest point.
- comprimento_corpo: the high shoulder point (neck point) to the waist, vertical; Rafael sets the garment's own
  length, this is only the body's.
gancho_sentado needs the body seated: medir_extra.py poses the rig and calls seated_rise here.
"""
import numpy as np
import tape

Y = np.array((0.0, 1.0, 0.0))


def _armpit_point(topology, verts, m):
    """Where arm and trunk meet, just under the level where they join: between the trunk's and the left arm's
    nearest sides."""
    z = m["armpit"] - 0.01
    loops = tape._horizontal(topology, verts, z)
    trunk = tape._torso(loops)
    arm = [p for p in loops if p[:, 0].mean() > trunk[:, 0].max() - 0.02 and p is not trunk]
    side = trunk[np.argmax(trunk[:, 0])]
    if not arm:
        return side
    a = min(arm, key=lambda p: p[:, 0].min())
    inner = a[np.argmin(a[:, 0])]
    return (side + inner) / 2


def contorno_cava(topology, verts, m):
    A = m["acromion_l"]
    P = _armpit_point(topology, verts, m)
    n = np.cross(A - P, Y)
    n /= np.linalg.norm(n)
    mid = (A + P) / 2
    loops = tape.section(topology, verts, mid, n)
    loop = tape._nearest_loop(loops, mid)
    hull = tape.hull_loop(loop, n)
    return tape.length_of(hull), hull


def _hull2(p):
    pts = sorted(set(map(tuple, np.round(p, 6))))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return np.array(lo[:-1] + hi[:-1])   # counter-clockwise


def gancho(topology, verts, m):
    waist, crotch = m["waist"], m["crotch"]
    pts = []
    for x in (0.0, 0.04, -0.04):
        for loop in tape.section(topology, verts, np.array((x, 0.0, 0.0)), np.array((1.0, 0.0, 0.0))):
            keep = loop[(loop[:, 2] <= waist) & (loop[:, 2] > crotch - 0.15)]
            if x != 0.0:
                keep = keep[keep[:, 2] > crotch + 0.03]
            pts.append(keep)
    p = np.concatenate(pts)
    yz = p[:, 1:3]
    h = _hull2(yz)                                       # (y, z); the body faces -y
    top = h[:, 1] > waist - 0.01
    front = int(np.flatnonzero(top)[np.argmin(h[top, 0])])
    back = int(np.flatnonzero(top)[np.argmax(h[top, 0])])
    low = int(np.argmin(h[:, 1]))
    # walk from the front top the way that reaches the lowest point before the back top
    n = len(h)
    for step in (1, -1):
        path, i = [front], front
        while i != back:
            i = (i + step) % n
            path.append(i)
        if low in path:
            break
    chain = h[path]
    k = path.index(low)
    seg = np.linalg.norm(np.diff(chain, axis=0), axis=1)
    return {"gancho_total": float(seg.sum()), "gancho_frente": float(seg[:k].sum()),
            "gancho_costas": float(seg[k:].sum()), "caminho_yz": chain}


def comprimento_corpo(m):
    return float(m["neck_point_l"][2] - m["waist"])


def extra(topology, verts):
    """The new measures in metres, the landmarks and the paths."""
    m = tape.landmarks(topology, verts)
    cava, cava_loop = contorno_cava(topology, verts, m)
    g = gancho(topology, verts, m)
    return {"contorno_cava": cava, "gancho_total": g["gancho_total"], "gancho_frente": g["gancho_frente"],
            "gancho_costas": g["gancho_costas"], "comprimento_corpo": comprimento_corpo(m)}, \
        {"contorno_cava": cava_loop, "gancho": g["caminho_yz"]}, m


def seated_rise(standing, seated, m, joint):
    """Waist to the seat, vertical, at the side: the side-of-waist vertex followed into the seated body, and the seat
    as the lowest skin under the pelvis and thighs (the hands kept out by staying within the hips' width)."""
    v0, v1 = standing[:tape.N_BODY], seated[:tape.N_BODY]
    wz = m["waist"]
    near = np.flatnonzero(np.abs(v0[:, 2] - wz) < 0.006)
    side = near[np.argmax(v0[near, 0])]
    lo =float(joint["l-knee"][2]) + 0.05
    region = np.flatnonzero((v0[:, 2] > lo) & (v0[:, 2] < wz) & (np.abs(v0[:, 0]) < 0.20))
    seat = float(v1[region, 2].min())
    return float(v1[side, 2] - seat)
