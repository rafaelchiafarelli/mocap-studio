"""The flat pieces of a garment sewn into one mesh, and an as-rigid-as-possible solve against their flat shapes
(Rafael 2026-12-08, roupas-parametricas vestir-no-repouso task 2). numpy + scipy, no bpy, no libigl, so it can be
tested; vestir_shorts_repouso.py lays the result on the body.

A piece is molde_ard's {"edges": [(name, [(x, y), ...]), ...]} in cm, outline order, each edge's last point the next
one's first.
"""
import math
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.spatial import Delaunay

PASSO_CM = 1.0


def comprimento(pts):
    p = np.asarray(pts, dtype=float)
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0


def no_arco(pts, s):
    """The point at arc length s along the polyline (clamped to its ends)."""
    p = np.asarray(pts, dtype=float)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    acc = np.concatenate([[0.0], np.cumsum(seg)])
    s = min(max(s, 0.0), acc[-1])
    i = min(int(np.searchsorted(acc, s, side="right") - 1), len(seg) - 1)
    t = 0.0 if seg[i] == 0 else (s - acc[i]) / seg[i]
    return p[i] + (p[i + 1] - p[i]) * t


def _area(outline):
    p = np.asarray(outline)
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def _linha(a, b, c, d):
    """Where line a-b meets line c-d (or b when parallel)."""
    r, s = b - a, d - c
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return b
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
    return a + r * t


def acabada(piece, margem, sem=("hem",)):
    """The piece with the seam allowance taken off: every edge but those in sem moved margem inward, each corner where
    two moved edges' end segments meet."""
    names = [n for n, _ in piece["edges"]]
    edges = [np.asarray(e, dtype=float) for _, e in piece["edges"]]
    outline = np.concatenate([e[:-1] for e in edges])
    dentro = 1.0 if _area(outline) > 0 else -1.0          # counter-clockwise: the inside is on the left
    moved = []
    for n, e in zip(names, edges):
        d = 0.0 if n in sem else margem
        seg = np.diff(e, axis=0)
        nrm = np.column_stack([-seg[:, 1], seg[:, 0]]) / np.linalg.norm(seg, axis=1)[:, None] * dentro
        pn = np.zeros_like(e)
        pn[0], pn[-1] = nrm[0], nrm[-1]
        if len(e) > 2:
            m = nrm[:-1] + nrm[1:]
            m /= np.linalg.norm(m, axis=1)[:, None]
            cosh = np.sum(m * nrm[1:], axis=1)
            pn[1:-1] = m / np.maximum(cosh, 0.5)[:, None]
        moved.append(e + pn * d)
    k = len(moved)
    for i in range(k):
        a, b = moved[i], moved[(i + 1) % k]
        q = _linha(a[-2], a[-1], b[0], b[1])
        a[-1], b[0] = q, q.copy()
    return {"edges": [(n, [tuple(p) for p in e]) for n, e in zip(names, moved)]}


def amostra_par(La, Lb, pa=(), pb=(), passo=PASSO_CM):
    """Arc positions on two edges sewn together, start to start: the same number of points on each, stretch by
    stretch between their notches (pa, pb: notch arc positions from the start, as many on each), each stretch
    sampled evenly on both sides, so a side's extra length is spread evenly over its stretch."""
    ma, mb = [0.0] + sorted(pa) + [La], [0.0] + sorted(pb) + [Lb]
    if len(ma) != len(mb):
        raise ValueError("the two edges have %d and %d notches" % (len(pa), len(pb)))
    sa, sb = [0.0], [0.0]
    for i in range(len(ma) - 1):
        n = max(1, int(math.ceil(max(ma[i + 1] - ma[i], mb[i + 1] - mb[i]) / passo)))
        t = np.arange(1, n + 1) / n
        sa += list(ma[i] + (ma[i + 1] - ma[i]) * t)
        sb += list(mb[i] + (mb[i + 1] - mb[i]) * t)
    return np.array(sa), np.array(sb)


def amostra(L, passo=PASSO_CM):
    n = max(1, int(math.ceil(L / passo)))
    return np.linspace(0.0, L, n + 1)


def centro_preso(desde_cintura, Lc, Ll, modo):
    """Where a centre seam's samples are held on its centre line (vestir_shorts_repouso.py step 3): a list of
    (sample index, cm along the line from the band seam). Lc is the finished seam's length, Ll the line's, both in cm.
    "gancho_solto": by arc length, the samples past the line's end loose (the crotch hangs lower);
    "barra_sobe": the whole seam on the whole line, a longer seam eased in evenly, so its crotch end sits on the
    crotch point (a shorter one is held by arc length, as gancho_solto)."""
    if modo not in ("gancho_solto", "barra_sobe"):
        raise ValueError("entreperna_curta %r" % modo)
    escala = min(1.0, Ll / Lc) if modo == "barra_sobe" else 1.0
    return [(i, d * escala) for i, d in enumerate(desde_cintura) if d * escala <= Ll + 1e-6]


def na_volta(volta, arcos, L, atual, passo=0.005):
    """A closed hem laid round a closed path (vestir_shorts_repouso.py step 4b): each point at its arc along the
    cloth (arcos, of L in all) as the same fraction of the path, the whole turned to where the points move least from
    `atual` (sideways only, z ignored). Returns (positions, turn in metres along the path)."""
    volta = np.asarray(volta, dtype=float)
    if np.linalg.norm(volta[-1] - volta[0]) > 1e-6:
        volta = np.vstack([volta, volta[:1]])
    Lf = comprimento(volta)
    melhor = None
    for giro in np.arange(0.0, Lf, passo):
        Q = np.array([no_arco(volta, (giro + a / L * Lf) % Lf) for a in arcos])
        m = float(np.linalg.norm((Q - atual)[:, :2], axis=1).mean())
        if melhor is None or m < melhor[0]:
            melhor = (m, giro, Q)
    return melhor[2], melhor[1]


def dentro_do_poligono(q, poly):
    """Even-odd test of points q (N x 2) against a closed polygon (M x 2)."""
    x, y = q[:, 0][:, None], q[:, 1][:, None]
    a, b = poly, np.roll(poly, -1, axis=0)
    cruza = ((a[:, 1] > y) != (b[:, 1] > y))
    xi = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])
    return (np.sum(cruza & (x < xi), axis=1) % 2) == 1


def triangula(contorno, extras=(), passo=PASSO_CM):
    """Triangles over a closed outline (its points in order, kept as the first vertices), extra interior points
    next (kept, in order), then an interior grid of about passo, points nearer than passo/2 to the others dropped.
    Returns (points N x 2, triangles T x 3), triangles whose centre falls outside dropped."""
    c = np.asarray(contorno, dtype=float)
    ex = np.asarray(extras, dtype=float).reshape(-1, 2)
    lo, hi = c.min(0), c.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0] + passo / 2, hi[0], passo), np.arange(lo[1] + passo / 2, hi[1], passo))
    g = np.column_stack([gx.ravel(), gy.ravel()])
    g = g[dentro_do_poligono(g, c)]
    fixos = np.vstack([c, ex]) if len(ex) else c
    if len(g):
        d = np.min(np.linalg.norm(g[:, None, :] - fixos[None, :, :], axis=2), axis=1)
        g = g[d > passo * 0.5]
    pts = np.vstack([fixos, g]) if len(g) else fixos
    tri = Delaunay(pts).simplices
    cen = pts[tri].mean(1)
    tri = tri[dentro_do_poligono(cen, c)]
    # a triangle with all three corners on the outline can still bridge a concave corner: its centre test caught it
    area = 0.5 * ((pts[tri[:, 1], 0] - pts[tri[:, 0], 0]) * (pts[tri[:, 2], 1] - pts[tri[:, 0], 1])
                  - (pts[tri[:, 2], 0] - pts[tri[:, 0], 0]) * (pts[tri[:, 1], 1] - pts[tri[:, 0], 1]))
    tri[area < 0] = tri[area < 0][:, [0, 2, 1]]
    return pts, tri[np.abs(area) > 1e-10]


class Arap:
    """As-rigid-as-possible, each triangle against its own flat rest shape (2D), so a mesh sewn from several flat
    pieces needs no flat embedding of its own. Local step: the best 3x2 orthonormal map per triangle (polar
    decomposition); global step: the cotangent Laplacian with the held vertices eliminated."""

    def __init__(self, n, F, rest):
        """n vertices, F (T x 3) triangles, rest (T x 3 x 2) each triangle's corners in its flat piece (metres)."""
        self.n, self.F = n, np.asarray(F, dtype=np.int64)
        r = np.asarray(rest, dtype=float)
        self.e = []      # per triangle edge k (opposite corner k): (i, j, weight, rest vector r_i - r_j)
        I, J, W = [], [], []
        for k in range(3):
            i, j, o = self.F[:, (k + 1) % 3], self.F[:, (k + 2) % 3], self.F[:, k]
            ri, rj, ro = r[:, (k + 1) % 3], r[:, (k + 2) % 3], r[:, k]
            u, v = ri - ro, rj - ro
            cot = (u * v).sum(1) / np.maximum(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), 1e-12)
            w = np.maximum(cot, 1e-3) / 2
            self.e.append((i, j, w, ri - rj))
            I += [i, j, i, j]
            J += [i, j, j, i]
            W += [w, w, -w, -w]
        self.L = sp.csr_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n))
        self._fix = None

    def _rotacoes(self, X):
        M = np.zeros((len(self.F), 3, 2))
        for i, j, w, rr in self.e:
            M += w[:, None, None] * (X[i] - X[j])[:, :, None] * rr[:, None, :]
        U, _, Vt = np.linalg.svd(M, full_matrices=False)
        return U @ Vt

    def resolve(self, X0, fixos, alvos, iter=40, harmonico=True):
        """X0 (n x 3) the start; fixos the held vertex indices, alvos their positions. harmonico: the held points'
        moves first spread over the free ones by the Laplacian (from a flat start straight into ARAP, a square
        held on a cylinder stayed 10 % stretched after 200 rounds)."""
        fixos = np.asarray(fixos, dtype=np.int64)
        livres = np.setdiff1d(np.arange(self.n), fixos)
        if self._fix is None or not np.array_equal(self._fix, fixos):
            self._fix = fixos.copy()
            self._livres = livres
            self._Lff = self.L[livres][:, livres].tocsc()
            self._Lfb = self.L[livres][:, fixos]
            self._lu = spla.splu(self._Lff + sp.identity(len(livres)) * 1e-12)
        X = np.array(X0, dtype=float)
        if harmonico:
            D = np.asarray(alvos, dtype=float) - X[fixos]
            X[livres] += self._lu.solve(-(self._Lfb @ D))
        X[fixos] = alvos
        for _ in range(iter):
            R = self._rotacoes(X)
            b = np.zeros((self.n, 3))
            for i, j, w, rr in self.e:
                v = w[:, None] * np.einsum("tab,tb->ta", R, rr)
                np.add.at(b, i, v)
                np.add.at(b, j, -v)
            rhs = b[livres] - self._Lfb @ X[fixos]
            X[livres] = self._lu.solve(rhs)
        return X


def esticamento(X, F, rest):
    """Each triangle edge's length on the body against its flat length, minus 1 (positive: stretched)."""
    out = []
    for k in range(3):
        a, b = F[:, k], F[:, (k + 1) % 3]
        l3 = np.linalg.norm(X[a] - X[b], axis=1)
        l2 = np.linalg.norm(rest[:, k] - rest[:, (k + 1) % 3], axis=1)
        out.append(l3 / l2 - 1)
    return np.concatenate(out)
