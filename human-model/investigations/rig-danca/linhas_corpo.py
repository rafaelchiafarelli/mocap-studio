"""The lines a garment is sewn on, traced on a section of the body (Rafael 2026-12-08, roupas-parametricas
vestir-no-repouso task 1). No bpy, so it can be tested.

A section is a closed loop of points (N x 3, in order round the loop, as tape.hull_loop gives it). Model frame:
metres, the body faces -Y, its left is +X, up is +Z.
"""
import numpy as np


def comprimento(pts, fechado=False):
    """A polyline's length; fechado adds the closing segment."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 2:
        return 0.0
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    return float(seg + (np.linalg.norm(p[0] - p[-1]) if fechado else 0.0))


def _arcos(loop):
    """Arc length of each point from point 0, going round in the loop's order, and the loop's length."""
    seg = np.linalg.norm(np.roll(loop, -1, axis=0) - loop, axis=1)
    return np.concatenate([[0.0], np.cumsum(seg)[:-1]]), float(seg.sum())


def ponto_no_arco(loop, inicio, s):
    """The point at arc length s round the loop from point index inicio, in the loop's order (s may be negative)."""
    loop = np.asarray(loop, dtype=float)
    p = np.roll(loop, -inicio, axis=0)
    arc, total = _arcos(p)
    s = s % total
    i = int(np.searchsorted(arc, s, side="right") - 1)
    a, b = p[i], p[(i + 1) % len(p)]
    seg = np.linalg.norm(b - a)
    t = 0.0 if seg == 0 else (s - arc[i]) / seg
    return a + (b - a) * t


def mais_proximo(loop, q):
    """Index of the loop point nearest q (only the coordinates q gives: pass (x, y) to ignore z)."""
    loop = np.asarray(loop, dtype=float)
    q = np.asarray(q, dtype=float)
    return int(np.argmin(np.linalg.norm(loop[:, :len(q)] - q, axis=1)))


def com_meio(loop, meio_x=0.0):
    """The loop with a point inserted wherever it crosses the midline plane x = meio_x, and the indices of the
    front crossing (the body faces -Y: lowest y) and the back one (highest y). A hull's nearest vertex can sit a few
    cm off the midline on a flat belly, which moves the side line by as much."""
    loop = np.asarray(loop, dtype=float)
    out, cruz = [], []
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        out.append(a)
        da, db = a[0] - meio_x, b[0] - meio_x
        if da == 0:
            cruz.append(len(out) - 1)
        elif da * db < 0:
            out.append(a + (b - a) * (da / (da - db)))
            cruz.append(len(out) - 1)
    out = np.array(out)
    if len(cruz) < 2:
        raise ValueError("the section does not cross the midline twice")
    return out, min(cruz, key=lambda i: out[i, 1]), max(cruz, key=lambda i: out[i, 1])


def ponto_lateral(loop, frente, costas, lado):
    """The side point of a trunk section: on the half of the loop between the centre front and the centre back
    (point indices) that lies on the lado side (+1 the body's left, +X; -1 its right), the point at equal arc
    length from both (Rafael 2026-12-07, 1a: the side line in the middle)."""
    loop = np.asarray(loop, dtype=float)
    arc, total = _arcos(np.roll(loop, -frente, axis=0))
    d = (costas - frente) % len(loop)
    s_cb = arc[d]
    # the half going forward in the loop's order from the front to the back, and the other half
    meio_a = ponto_no_arco(loop, frente, s_cb / 2)
    meio_b = ponto_no_arco(loop, frente, -(total - s_cb) / 2)
    return meio_a if meio_a[0] * lado > meio_b[0] * lado else meio_b


def lados_da_perna(loop, meio_x=0.0):
    """A leg section's inner point and the point opposite it, at half the loop's length: the inseam and the side,
    splitting the leg into equal front and back halves. The inner point is where the loop crosses the line through
    its centroid parallel to x (y = the centroid's), on the side facing the body's midline plane x = meio_x. The
    vertex nearest the midline jumps front to back from one level to the next, because the inner thigh is flat."""
    loop = np.asarray(loop, dtype=float)
    x, y = loop[:, 0], loop[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    a = x * yn - xn * y
    area = a.sum() / 2
    cy = ((y + yn) * a).sum() / (6 * area) if abs(area) > 1e-12 else y.mean()
    cx = ((x + xn) * a).sum() / (6 * area) if abs(area) > 1e-12 else x.mean()
    lado = 1.0 if cx > meio_x else -1.0
    melhor = None
    for i in range(len(loop)):
        da, db = y[i] - cy, yn[i] - cy
        if da * db <= 0 and da != db:
            t = da / (da - db)
            q = loop[i] + (loop[(i + 1) % len(loop)] - loop[i]) * t
            if melhor is None or q[0] * lado < melhor[1][0] * lado:
                melhor = (i, q)
    i, q = melhor
    novo = np.insert(loop, i + 1, q, axis=0)
    _, total = _arcos(novo)
    return q, ponto_no_arco(novo, i + 1, total / 2)


def suaviza(pts, meia_janela):
    """x and y of a line sampled at even steps of z, averaged over meia_janela samples each side (fewer at the
    ends), z kept: a modelista's side seam runs smooth where the trunk's section gives way to the leg's."""
    p = np.asarray(pts, dtype=float)
    out = p.copy()
    for i in range(len(p)):
        a, b = max(0, i - meia_janela), min(len(p), i + meia_janela + 1)
        out[i, :2] = p[a:b, :2].mean(0)
    return out


def ate_comprimento(pts, s):
    """The polyline cut at arc length s from its start (the last point interpolated); the whole line if shorter."""
    p = np.asarray(pts, dtype=float)
    out, acc = [p[0]], 0.0
    for a, b in zip(p, p[1:]):
        seg = float(np.linalg.norm(b - a))
        if acc + seg >= s:
            t = 0.0 if seg == 0 else (s - acc) / seg
            out.append(a + (b - a) * t)
            return np.array(out)
        out.append(b)
        acc += seg
    return np.array(out)
