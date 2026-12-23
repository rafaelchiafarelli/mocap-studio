"""Ink side of the line engine: traco_blender.py's output -> layered SVG.

python3 traco_svg.py <folder> <out.svg> [--tremor <layer>] [--camera <movement>]

Layers (Inkscape): cores, sombras, luzes, hachura, one line layer per
collection of the scene, movimento with --tremor, câmera (arrows) with
--camera. Nothing here knows the scene.
"""
import argparse
import json
import os

import cv2
import numpy as np

INK = "#0e0f14"
SHADOW, LIGHT = 0.16, 0.62  # luminance limits of the three tones
rng = np.random.default_rng(4)


def hexa(rgb):
    s = np.clip(rgb, 0, 1)
    s = np.where(s <= 0.0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - 0.055)
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in s)


def region(mask, color, eps=0.7, min_area=30):
    """One mask -> one path; the thin stroke closes the gap between neighbours."""
    m = cv2.resize(mask.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    m = (cv2.GaussianBlur(m, (0, 0), 1.6) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = ""
    for c in cs:
        if cv2.contourArea(c) < min_area * 4:
            continue
        p = cv2.approxPolyDP(c, eps, True)[:, 0] / 2
        if len(p) > 2:
            d += "M" + "L".join(f"{x:.1f},{y:.1f} " for x, y in p) + "Z"
    return f'<path d="{d}" fill="{color}" stroke="{color}" stroke-width="1.2" fill-rule="evenodd"/>' if d else ""


def resample(p, step):
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < 1e-6:
        return None, 0
    t = np.linspace(0, s[-1], max(3, int(s[-1] / step) + 1))
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], s[-1]


def brush(p, width, color=INK, opacity=1):
    """A line of varying width, as a closed shape."""
    t = np.gradient(p, axis=0)
    n = np.c_[-t[:, 1], t[:, 0]] / np.maximum(np.hypot(*t.T), 1e-6)[:, None]
    w = np.asarray(width)[:, None] / 2
    q = np.r_[p + n * w, (p - n * w)[::-1]]
    d = "M" + "L".join(f"{x:.1f},{y:.1f} " for x, y in q) + "Z"
    return f'<path d="{d}" fill="{color}"' + (f' opacity="{opacity}"' if opacity < 1 else "") + "/>"


def noise(n, scale):
    k = np.interp(np.arange(n) / scale, np.arange(int(n / scale) + 2), rng.normal(size=int(n / scale) + 2))
    return k


def arrow(a, b, k, both=False):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.hypot(*(b - a))
    n, h, w = np.array([-d[1], d[0]]), 46 * k, 9 * k
    s = a + d * h if both else a
    p = [s + n * w, b - d * h + n * w, b - d * h + n * 3 * w, b, b - d * h - n * 3 * w, b - d * h - n * w, s - n * w]
    p += [s - n * 3 * w, a, s + n * 3 * w] if both else []
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
    return f'<polygon points="{pts}" fill="#f4f6fa" stroke="{INK}" stroke-width="{4 * k:.1f}" stroke-linejoin="round"/>'


def camera_marks(move, W, H, k):
    """Storyboard signs; the shot doesn't say which way a pan or a tilt goes, so those point both ways."""
    if move in ("pan", "truck"):
        return [arrow((W * .38, H * .92), (W * .62, H * .92), k, True)]
    if move in ("tilt", "pedestal", "crane"):
        return [arrow((W * .955, H * .68), (W * .955, H * .32), k, True)]
    if move in ("dolly in", "dolly out", "zoom", "dolly zoom"):
        x, y = W * .2, H * .2
        out = [f'<rect x="{x:.0f}" y="{y:.0f}" width="{W - 2 * x:.0f}" height="{H - 2 * y:.0f}" fill="none" stroke="{c}" '
               f'stroke-width="{w * k:.1f}" stroke-dasharray="{26 * k:.0f} {16 * k:.0f}"/>' for c, w in ((INK, 10), ("#f4f6fa", 5))]
        for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
            far = (abs(cx - W * .03), abs(cy - H * .04))
            near = (abs(cx - x * .92), abs(cy - y * .9))
            out.append(arrow(near, far, k) if move == "dolly out" else arrow(far, near, k, "zoom" in move))
        return out
    return []


def main(argv=None):
    """argv None: the command line, and the layers' counts printed."""
    global rng
    rng = np.random.default_rng(4)  # each drawing from the same start, in a new process or not
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("out")
    a.add_argument("--tremor")
    a.add_argument("--camera", default="static")
    a = a.parse_args(argv)
    info = json.load(open(os.path.join(a.folder, "strokes.json")))
    z = np.load(os.path.join(a.folder, "passes.npz"))
    W, H = info["width"], info["height"]
    k = W / 1920
    ids = z["ids"]
    light = cv2.bilateralFilter(np.ascontiguousarray(z["light"]).astype(np.float32), 9, 0.15, 5)
    lum = cv2.GaussianBlur(light @ np.float32([0.2126, 0.7152, 0.0722]) + light.max(2) * 0.35, (0, 0), 2.2 * k)
    warm = cv2.GaussianBlur(light[:, :, 0] - 1.35 * light[:, :, 2], (0, 0), 2.2 * k) > 0
    base, shade, high = [], [], []
    lit = np.zeros(ids.shape, bool)
    for i, m in enumerate(info["materials"], 1):
        r = ids == i
        if r.sum() < 20:
            continue
        c = np.array(m["color"])
        if m["lit"]:
            lit |= r
            base.append(region(r, hexa(c), min_area=4))
            continue
        tones = [r & (lum < SHADOW), r & (lum >= SHADOW) & (lum < LIGHT), r & (lum >= LIGHT)]

        def tint(mask, gain):
            col = light[mask].mean(0) if mask.any() else np.ones(3)
            hue = 0.72 if col[0] > 1.35 * col[2] else 0.5
            return hexa(c * (1 - hue + hue * col / max(col.max(), 1e-4)) * gain)

        # each tone is split by the light that rules it, so a red lamp and a cold one paint apart
        cold = tones[1] & ~warm
        base.append(region(r, tint(cold if cold.any() else tones[1], 0.62), min_area=4))
        base.append(region(tones[1] & warm, tint(tones[1] & warm, 0.62)))
        shade.append(region(tones[0], hexa(c * np.array([0.16, 0.17, 0.26]) + np.array([0.002, 0.003, 0.008]))))
        high += [region(t, tint(t, 1.15)) for t in (tones[2] & ~warm, tones[2] & warm)]

    hatch = []
    ang = np.deg2rad(-52)
    d, nrm = np.array([np.cos(ang), np.sin(ang)]), np.array([-np.sin(ang), np.cos(ang)])
    R = np.hypot(W, H) / 2
    gap = 11 * k
    for off in np.arange(-R, R, gap):
        t = np.arange(-R, R, 4 * k)
        p = np.array([W / 2, H / 2]) + nrm * (off + rng.normal() * gap * 0.12) + d * t[:, None]
        p = p + nrm * (noise(len(p), 40) * 1.3 * k)[:, None]
        ok = (p[:, 0] >= 0) & (p[:, 0] < W - 1) & (p[:, 1] >= 0) & (p[:, 1] < H - 1)
        p = p[ok]
        if len(p) < 4:
            continue
        x, y = p.astype(int).T
        v = lum[y, x]
        # half tone just above the shadow limit; the shadow itself is a flat shape
        w = np.clip((SHADOW * 2.1 - v) / (SHADOW * 1.1), 0, 1) * (v > SHADOW * 0.55) * ~lit[y, x] * (ids[y, x] > 0)
        run = np.flatnonzero(np.diff(np.r_[0, w > 0.08, 0]))
        for s, e in zip(run[::2], run[1::2]):
            if e - s < 5:
                continue
            taper = np.minimum(1, np.minimum(np.arange(e - s), np.arange(e - s)[::-1]) / 5)
            hatch.append(brush(p[s:e], (0.5 + 2.4 * w[s:e]) * taper * k))

    drawn = {n: [] for n in info["layers"]}
    moving = []
    own = np.isin(ids, [i for i, m in enumerate(info["materials"], 1) if a.tremor in m["layers"]])
    for s in info["strokes"]:
        p, length = resample(s["points"], 5 * k)
        if p is None or length < 7 * k:
            continue
        n = len(p)
        if n > 6:
            q = p.copy()
            q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            p = q
        p = p + np.c_[noise(n, 12), noise(n, 12)] * 0.55 * k
        x = np.clip(p[:, 0], 0, W - 1).astype(int)
        y = np.clip(p[:, 1], 0, H - 1).astype(int)
        full = 2.7 if s["kind"] == "inner" else np.interp(length, [60 * k, 400 * k], [3.0, 5.8])
        press = 1 + 0.45 * np.clip(1 - lum[y, x] / LIGHT, 0, 1) + 0.12 * noise(n, 18)
        ends = np.minimum(np.arange(n), np.arange(n)[::-1]) / 7
        closed = np.hypot(*(p[0] - p[-1])) < 8 * k
        w = full * press * (1 if closed else 0.3 + 0.7 * np.minimum(1, ends)) * k
        drawn[s["layer"]].append(brush(p, np.maximum(w, 0.8 * k)))
        if s["layer"] == a.tremor and s["kind"] == "contour" and length > 90 * k:
            for shift in (15, 27):
                for b in range(int(rng.integers(0, 20)), n - 14, 46):
                    c = p[b:b + int(rng.integers(12, 24))]
                    for sign in (-1, 1):
                        u = c + np.array([0.35, 1]) * shift * sign * k
                        ux = np.clip(u[:, 0], 0, W - 1).astype(int)
                        uy = np.clip(u[:, 1], 0, H - 1).astype(int)
                        if not own[uy, ux].any():
                            moving.append(u)
    layers = [("cores", base), ("sombras", shade), ("luzes", high), ("hachura", hatch)]
    layers += [("traço " + n, v) for n, v in drawn.items()]
    if moving:
        layers.append(("movimento", [brush(u, np.sin(np.linspace(0, np.pi, len(u))) * 2.6 * k, "#d9e2ef", 0.75)
                                     for u in moving]))
    if marks := camera_marks(a.camera, W, H, k):
        layers.append(("câmera", marks))
    meta = json.dumps({x: info[x] for x in ("source", "camera", "blender")})
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
           f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">', f"<metadata>{meta}</metadata>",
           f'<rect width="{W}" height="{H}" fill="{INK}"/>']
    for name, shapes in layers:
        out.append(f'<g inkscape:groupmode="layer" inkscape:label="{name}">' + "\n".join(s for s in shapes if s) + "</g>")
    open(a.out, "w", encoding="utf-8").write("\n".join(out) + "</svg>\n")
    if argv is None:
        print({n: len(v) for n, v in layers})


if __name__ == "__main__":
    main()
