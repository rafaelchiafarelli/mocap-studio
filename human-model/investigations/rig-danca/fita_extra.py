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
- umbigo / linha_do_quadril (Rafael 2026-12-07): the navel, found as the deepest pit of the front midline profile
  (MPFB has no navel group), and the hip line, by default halfway between the navel's and the glutes' sections
  (the glutes: the tape's `hip`, the fullest seat).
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


PROFILE_STEP_M = 0.002     # the front midline profile, one sample every 2 mm of height
PIT_WINDOW_M = 0.03        # the skin within 3 cm above and below a pit must be further forward on both sides
PIT_SIDE_MIN_M = 0.01      # near the window's ends, at least 1 cm of profile on each side
PIT_MIN_M = 0.001          # a pit shallower than 1 mm is no navel
MIDLINE_OFFSET_M = 0.002   # MPFB's midline vertices sit exactly on the plane; an edge cut misses them


def pit(z, y, window=PIT_WINDOW_M, side_min=PIT_SIDE_MIN_M, minimum=PIT_MIN_M):
    """The deepest pit of a front profile y(z), sampled evenly in z (body faces -Y, so a pit is a local rise of y):
    a sample whose skin is further forward (smaller y) on both sides within `window`. Returns (index, depth in m).
    Raises ValueError if no pit reaches `minimum`."""
    z, y = np.asarray(z, float), np.asarray(y, float)
    step = abs(z[1] - z[0])
    w, s = int(round(window / step)), int(round(side_min / step))
    depth = np.full(len(y), -np.inf)
    for i in range(s, len(y) - s):
        below, above = y[max(0, i - w):i], y[i + 1:i + w + 1]
        depth[i] = y[i] - max(below.min(), above.min())
    i = int(np.argmax(depth))
    if depth[i] < minimum:
        raise ValueError("no pit of %.1f mm or more in the front profile" % (minimum * 1000))
    return i, float(depth[i])


def front_profile(topology, verts, z_lo, z_hi, step=PROFILE_STEP_M):
    """The skin cut by the sagittal plane just off the midline, its front half, as y every `step` from z_lo to z_hi."""
    v = verts[:tape.N_BODY]
    band = v[(v[:, 2] > z_lo) & (v[:, 2] < z_hi)]
    xc = float((band[:, 0].min() + band[:, 0].max()) / 2)
    pts = np.concatenate(tape.section(topology, verts, np.array((xc + MIDLINE_OFFSET_M, 0.0, 0.0)), np.array((1.0, 0.0, 0.0))))
    sb = pts[(pts[:, 2] > z_lo) & (pts[:, 2] < z_hi)]
    yc = float((sb[:, 1].min() + sb[:, 1].max()) / 2)   # the cut's own middle: the hands at hip level would pull a vertex median
    front = pts[(pts[:, 1] < yc) & (pts[:, 2] > z_lo - 0.02) & (pts[:, 2] < z_hi + 0.02)]
    front = front[np.argsort(front[:, 2])]
    z = np.arange(z_lo, z_hi, step)
    return z, np.interp(z, front[:, 2], front[:, 1])


def girth_at(topology, verts, z):
    return tape.length_of(tape._girth_loop(topology, verts, z))


def linha_do_quadril(topology, verts, m, regra=None):
    """Waist, navel, glutes and the hip line: each level's height (m, world) and girth (m), the navel's pit depth,
    and the profile it was found on. regra: {"regra": "meio_umbigo_gluteos"} (default) or {"abaixo_da_cintura_cm": X}."""
    regra = regra or {"regra": "meio_umbigo_gluteos"}
    z, y = front_profile(topology, verts, m["hip"], m["waist"] + 0.10)
    i, depth = pit(z, y)
    navel = float(z[i])
    if "abaixo_da_cintura_cm" in regra:
        hip_line = m["waist"] - regra["abaixo_da_cintura_cm"] / 100.0
    elif regra.get("regra") == "meio_umbigo_gluteos":
        hip_line = (navel + m["hip"]) / 2
    else:
        raise ValueError("unknown hip line rule %r" % (regra,))
    level = lambda zz: {"z": float(zz), "contorno": girth_at(topology, verts, zz)}
    return {"cintura": level(m["waist"]), "umbigo": dict(level(navel), profundidade=depth), "gluteos": level(m["hip"]),
            "linha_do_quadril": level(hip_line), "regra": regra, "perfil": {"z": z, "y": y}}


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
