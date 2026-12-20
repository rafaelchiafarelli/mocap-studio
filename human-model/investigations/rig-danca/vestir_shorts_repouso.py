"""The ARD-031 shorts on a body at rest, sewn and laid on the body's lines, nothing simulated (Rafael 2026-12-08,
roupas-parametricas vestir-no-repouso task 2).

    ~/apps/garmentcode/venv/bin/python vestir_shorts_repouso.py LINHAS_DIR NAME MOLDE.json OUT_DIR [--folga-mm MM] [--entreperna gancho_solto|barra_sobe] [--barra livre|espalhada]

LINHAS_DIR is medir_linhas_shorts.py's output (NAME_linhas_shorts.json, NAME_corpo.npz); MOLDE.json is the sheet's
(v5) molde_shorts.json for that body. The garment's `vestir` in fichas_ard.json gives the clearance off the skin (--folga-mm
overrides it, to compare) and what
happens when the inside leg is short (--entreperna gancho_solto|barra_sobe overrides it, to compare):
- "gancho_solto": the centre seams held on the centre lines by arc length; what they have past the crotch point hangs
  loose, so the crotch drops and the hem stays level;
- "barra_sobe" (the default, Rafael 2026-12-08): each centre seam held along its whole centre line, the seam's extra
  length eased in evenly, so the crotch corner sits on the body's crotch point and the short inside leg pulls the hem
  up toward the inseam.

Steps (costura_shorts.py does the flat work and the solve):
1. each altered piece finished (allowance off every sewn edge), its edges sampled: sewn edges in pairs with the same
   number of points, notch to notch, so an edge's extra length is spread evenly over its stretch;
2. each piece triangulated flat (~1 cm) and the seams welded into one mesh;
3. held, the clearance off the skin: the six waist edges on the band seam ring, each half (centre front to centre
   back) in proportion to their lengths; the centre front and back seams on the centre lines by arc length down to
   the crotch point (gancho_solto) or along the whole line (barra_sobe), the rest loose. The strips are not held (Rafael 2026-12-08): they land where the pattern's
   balance puts them;
4. the wrapped start: each side's flat rows (front, strip, back), at their depth under the waist edge, wrapped round
   that side's half of the body section where the side line reaches that depth (trunk: centre front to centre
   back; legs: from the inner point round), in proportion to the pieces' widths, the path scaled out when the
   cloth is wider; the welded points averaged, the held points put on their places, then as-rigid-as-possible;
   then RODADAS rounds of: the free points nearer the skin than the clearance moved out to it along the normal, one
   ARAP round (the skin as a projection, never as held points), and a last move out;
4b. with `barra_na_perna: espalhada` (the default, task 7; --barra to compare): each leg's hem, a closed loop from
   the inseam corner (front, strip, back), laid round the leg's section at its mean height, the clearance off the
   skin, scaled out to the hem's cloth length, each point at its own height smoothed over 5 cm, turned round the leg
   where it moves least (costura_shorts.na_volta); held with the lines, ARAP and RODADAS more rounds;
5. the band: the rib as a ring between the band seam and band top rings, the clearance off the skin.
Writes OUT_DIR/NAME_shorts.npz (V, F, peca per triangle, nomes; and for roupa-na-armadura's contact: rest, the shell
triangles' flat shapes in metres, the first len(rest) of F; n_pano, the shell's points, the band's after them;
cintura, the waist edges' points; presos, every point held at the end: the waist, the centre seams and, with the
hem spread, the hems) and OUT_DIR/NAME_shorts.json (the checks).
"""
import json, math, os, sys
import igl
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import molde_ard as A
import costura_shorts as C
import linhas_corpo as LC

LINHAS, NAME, MOLDE, OUT = sys.argv[1:5]
FICHA = json.load(open(os.path.join(HERE, "fichas_ard.json"), encoding="utf-8"))["shorts_ARD031"]
CFG = FICHA["vestir"]
ENTREPERNA = sys.argv[sys.argv.index("--entreperna") + 1] if "--entreperna" in sys.argv else CFG["entreperna_curta"]
if ENTREPERNA not in ("gancho_solto", "barra_sobe"):
    raise SystemExit("entreperna_curta = %r is not built (gancho_solto or barra_sobe)" % ENTREPERNA)
BARRA = sys.argv[sys.argv.index("--barra") + 1] if "--barra" in sys.argv else CFG.get("barra_na_perna", "livre")
if BARRA not in ("livre", "espalhada"):
    raise SystemExit("barra_na_perna = %r is not built (livre or espalhada)" % BARRA)
SUAVE_BARRA_CM = 5.0
FOLGA_MM = float(sys.argv[sys.argv.index("--folga-mm") + 1]) if "--folga-mm" in sys.argv else CFG["folga_pele_mm"]
CLEAR = FOLGA_MM / 1000.0
MARGEM = FICHA["margem_de_costura_cm"]
ITER = 60
RODADAS = int(sys.argv[sys.argv.index("--rodadas") + 1]) if "--rodadas" in sys.argv else 200
PIECES = ("Dianteiro_L", "Dianteiro_R", "Traseiro_L", "Traseiro_R", "Lateral_L", "Lateral_R")

lin = json.load(open(os.path.join(LINHAS, NAME + "_linhas_shorts.json"), encoding="utf-8"))
L_ = {k: np.asarray(v["pontos_m"]) for k, v in lin["linhas"].items()}
body = np.load(os.path.join(LINHAS, NAME + "_corpo.npz"))
BV, BF = body["V"].astype(np.float64), body["F"].astype(np.int64)
molde = json.load(open(MOLDE, encoding="utf-8"))


def pele(P):
    S, _, Cp, N = igl.signed_distance(np.ascontiguousarray(P, dtype=np.float64), BV, BF,
                                      sign_type=igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
    return S, Cp, N


def fora(P, folga=CLEAR):
    """Each point moved out along the skin's normal until it is folga off the skin (points already further stay)."""
    P = np.asarray(P, dtype=np.float64)
    S, Cp, N = pele(P)
    d = P - Cp
    nd = np.linalg.norm(d, axis=1)
    n = np.where((nd > 1e-4)[:, None] & (S > 0)[:, None], d / np.maximum(nd, 1e-12)[:, None], N)
    return P + n * np.maximum(folga - S, 0.0)[:, None]


# ---------------------------------------------------------------- 1. the pieces, finished, edges sampled

pieces = {k: C.acabada(molde["ajustado"][k], MARGEM) for k in PIECES}
names = {k: [n for n, _ in p["edges"]] for k, p in pieces.items()}
edge = lambda k, e: np.asarray(dict(pieces[k]["edges"])[e], dtype=float)
elen = lambda k, e: C.comprimento(edge(k, e))


def ends_at(k, e, other):
    """True when edge e of piece k ends where edge `other` starts (outline order)."""
    ns = names[k]
    return ns[(ns.index(e) + 1) % len(ns)] == other


# notches: molde_shorts.json gives them as cm from the hem end of each edge
notch = {}
for row in molde["conferencia_piques"]:
    (pa, ea), (pb, eb) = [s.strip().split(".") for s in row["costura"].split("+")]
    for (p, e), d in zip(((pa, ea), (pb, eb)), row["da_barra_cm"]):
        Ln = elen(p, e)
        notch[(p, e)] = [Ln - d] if ends_at(p, e, "hem") else [d]

specs, seams = A.shorts_specs()
seams = [s for s in seams if s[0] in PIECES and s[2] in PIECES]
samp = {}
for a, ea, b, eb, same in seams:
    La, Lb = elen(a, ea), elen(b, eb)
    na, nb = notch.get((a, ea), []), notch.get((b, eb), [])
    if same:      # a's start meets b's end: b is walked from its end
        sa, sb = C.amostra_par(La, Lb, na, [Lb - x for x in nb])
        sb = Lb - sb[::-1]
        samp[(a, ea)], samp[(b, eb)] = sa, sb
        pairs = [(k, len(sb) - 1 - k) for k in range(len(sa))]
    else:
        sa, sb = C.amostra_par(La, Lb, na, nb)
        samp[(a, ea)], samp[(b, eb)] = sa, sb
        pairs = [(k, k) for k in range(len(sa))]
    samp.setdefault(("_pares", a, ea, b, eb), pairs)
for k in PIECES:
    for e in names[k]:
        samp.setdefault((k, e), C.amostra(elen(k, e)))

# ---------------------------------------------------------------- 2. flat meshes, welded

flat, tris, start = {}, {}, {}
for k in PIECES:
    out, st = [], {}
    for e in names[k]:
        st[e] = len(out)
        pts = edge(k, e)
        out += [C.no_arco(pts, s) for s in samp[(k, e)][:-1]]
    start[k] = st
    p2, t2 = C.triangula(np.array(out))
    flat[k], tris[k] = p2, t2


def local(k, e, i):
    """Local index of sample i of edge e of piece k (its last sample is the next edge's first)."""
    n = len(samp[(k, e)]) - 1
    if i < n:
        return start[k][e] + i
    ns = names[k]
    return start[k][ns[(ns.index(e) + 1) % len(ns)]]


offset, total = {}, 0
for k in PIECES:
    offset[k] = total
    total += len(flat[k])
parent = list(range(total))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


for key, pairs in samp.items():
    if key[0] != "_pares":
        continue
    _, a, ea, b, eb = key
    for i, j in pairs:
        ra, rb = find(offset[a] + local(a, ea, i)), find(offset[b] + local(b, eb, j))
        if ra != rb:
            parent[ra] = rb
roots = np.array([find(i) for i in range(total)])
uniq, gid = np.unique(roots, return_inverse=True)
G = lambda k, i: int(gid[offset[k] + i])
nV = len(uniq)
F_all, rest_all, peca = [], [], []
for pi, k in enumerate(PIECES):
    F_all.append(gid[offset[k] + tris[k]])
    rest_all.append(flat[k][tris[k]] / 100.0)
    peca += [pi] * len(tris[k])
F_all, rest_all, peca = np.vstack(F_all), np.vstack(rest_all), np.array(peca)

# ---------------------------------------------------------------- 3. held points

held = {}


def hold(k, i, p):
    held[G(k, i)] = np.asarray(p, dtype=float)


def anel_do_meio(anel, ponto_lado_E, ponto_lado_D):
    """The ring as a closed polyline from the centre front, going to the body's left (+x), with the indices of the
    two side points and the centre back."""
    loop, f, b = LC.com_meio(anel)
    loop = np.roll(loop, -f, axis=0)
    b = (b - f) % len(loop)
    if loop[1, 0] < 0:          # going right: turn round
        loop = np.vstack([loop[:1], loop[1:][::-1]])
        b = len(loop) - b
    loop = np.vstack([loop, loop[:1]])
    iE = int(np.argmin(np.linalg.norm(loop[:b] - ponto_lado_E, axis=1)))
    iD = b + int(np.argmin(np.linalg.norm(loop[b:] - ponto_lado_D, axis=1)))
    loop[iE], loop[iD] = ponto_lado_E, ponto_lado_D
    return loop, iE, b, iD


anel, iE, iB, iD = anel_do_meio(L_["costura_do_cos"], L_["lateral_E"][0], L_["lateral_D"][0])
anel = fora(anel)
arcs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(anel, axis=0), axis=1))])
# the strip is loose (Rafael 2026-12-08): each half of the waist, centre front to centre back, gets its three
# pieces' waist edges in proportion to their lengths, so the strip lands where the pattern's balance puts it (held on
# the body's middle side line, the front stretched 10 %: v1_folga8_lateral_no_meio)
metades = [(0, iB), (iB, len(anel) - 1)]
cintura = [[("Dianteiro_L", "waist"), ("Lateral_L", "waist_front"), ("Lateral_L", "waist_back"), ("Traseiro_L", "waist")],
           [("Traseiro_R", "waist"), ("Lateral_R", "waist_back"), ("Lateral_R", "waist_front"), ("Dianteiro_R", "waist")]]
DE = [("centro", "canto", "meio", "lado"), ("centro", "canto", "meio", "lado")]


def sentido(k, e, de_onde):
    """+1 when edge e starts at the end the ring's walk comes from (`de_onde`: "centro" or "lado" for a front or back
    piece's waist, "meio" or "canto" for a strip's waist half), else -1."""
    ns = names[k]
    if k.startswith("Lateral"):     # outline back, waist_back, waist_front, front: waist_back starts at the back corner
        inicio = "canto" if e == "waist_back" else "meio"
    else:
        inicio = "centro" if ns[ns.index(e) - 1] == "crotch" else "lado"
    return 1 if inicio == de_onde else -1


relat = {"cintura": []}
na_cintura = set()      # the waist edges' points, held on the band seam ring (roupa-na-armadura: held to the pelvis)
for q, ((a, b), lst) in enumerate(zip(metades, cintura)):
    walk = []
    froms = DE[q]
    for (k, e), de in zip(lst, froms):
        s = samp[(k, e)]
        Le = s[-1]
        idx = list(range(len(s)))
        if sentido(k, e, de) < 0:
            idx, s = idx[::-1], Le - s[::-1]
        walk.append((k, e, idx, s))
    Ltot = sum(w[3][-1] for w in walk)
    Lring = arcs[b] - arcs[a]
    base = 0.0
    for k, e, idx, s in walk:
        for i, si in zip(idx, s):
            hold(k, local(k, e, i), C.no_arco(anel[a:b + 1], (base + si) / Ltot * Lring))
            na_cintura.add(G(k, local(k, e, i)))
        base += s[-1]
    relat["cintura"].append({"metade": "esquerda" if q == 0 else "direita", "molde_cm": round(Ltot, 2), "anel_cm": round(Lring * 100, 2),
                             "molde_sobre_anel": round(Ltot / (Lring * 100), 3)})

solto = {}
for k, linha_nome in (("Dianteiro_L", "centro_frente"), ("Traseiro_L", "centro_costas")):
    linha = fora(L_[linha_nome])
    Ll = C.comprimento(linha) * 100
    s = samp[(k, "crotch")]
    Lc = s[-1]
    ns = names[k]
    desde_cintura = s if ns[ns.index("crotch") - 1] == "waist" else Lc - s    # Dianteiro runs waist -> crotch
    for i, d in C.centro_preso(desde_cintura, Lc, Ll, ENTREPERNA):
        hold(k, local(k, "crotch", i), C.no_arco(linha, d / 100.0))
    escala = min(1.0, Ll / Lc) if ENTREPERNA == "barra_sobe" else 1.0
    solto[linha_nome] = {"costura_pronta_cm": round(Lc, 2), "linha_no_corpo_cm": round(Ll, 2),
                         "solta_cm": round(max(0.0, Lc * escala - Ll), 2),
                         "franzida_cm": round(Lc * (1 - escala), 2)}

# ---------------------------------------------------------------- 4. placed, then as-rigid-as-possible

from scipy.spatial import ConvexHull


def secao(z):
    """The skin's section at height z: one convex loop per connected piece of the cut (trunk, a leg, a hand)."""
    zs = BV[:, 2]
    up = zs[BF] > z
    cut = BF[(up.sum(1) == 1) | (up.sum(1) == 2)]
    key, pts, par = {}, [], []

    def no(a, b):
        k = (min(a, b), max(a, b))
        if k not in key:
            key[k] = len(pts)
            w = (z - zs[k[0]]) / (zs[k[1]] - zs[k[0]])
            pts.append(BV[k[0]] + (BV[k[1]] - BV[k[0]]) * w)
            par.append(len(par))
        return key[k]

    def raiz(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    for t in cut:
        ks = [no(a, b) for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if (zs[a] > z) != (zs[b] > z)]
        par[raiz(ks[0])] = raiz(ks[1])
    pts = np.array(pts)
    r = np.array([raiz(i) for i in range(len(pts))])
    out = []
    for g in np.unique(r):
        q = pts[r == g]
        if len(q) >= 4:
            h = ConvexHull(q[:, :2])
            out.append(q[h.vertices])          # counter-clockwise seen from above
    return out


def meia_volta(z, lado, alvo):
    """The path one side's pieces wrap round at height z, the clearance off the skin: on the trunk from the centre
    front round that side to the centre back; once the legs part, round that leg from its inner point through the
    front, the side and the back, back to the inner point. Returns the path and its section's centre."""
    loops = secao(z)
    tr = [q for q in loops if q[:, 0].min() < -0.02 and q[:, 0].max() > 0.02]
    if tr:
        loop, f, b = LC.com_meio(max(tr, key=lambda q: LC.comprimento(q, True)))
        n = len(loop)
        idx = [(f + i) % n for i in range(n)]
        if loop[idx[1], 0] * lado < 0:
            idx = [(f - i) % n for i in range(n)]
        path = loop[idx[:idx.index(b) + 1]]
    else:
        pernas = [q for q in loops if np.sign(q[:, 0].mean()) == lado]
        loop = min(pernas, key=lambda q: np.linalg.norm(q[:, :2].mean(0) - alvo[:2]))
        n = len(loop)
        i0 = int(np.argmin(loop[:, 0] * lado))                  # innermost point
        idx = [(i0 + i) % n for i in range(n + 1)]
        if loop[idx[1], 1] > loop[idx[-2], 1]:                   # go to the front (-y) first
            idx = [(i0 - i) % n for i in range(n + 1)]
        path = loop[idx]
    c = loop.mean(0)
    return fora(path), c


def extensao(k, y):
    """Where the horizontal line at flat height y crosses piece k's finished outline: (x min, x max) or None."""
    P = np.vstack([np.asarray(e, dtype=float)[:-1] for _, e in pieces[k]["edges"]])
    Q = np.roll(P, -1, axis=0)
    m = (P[:, 1] - y) * (Q[:, 1] - y) <= 0
    m &= P[:, 1] != Q[:, 1]
    if not m.any():
        return None
    x = P[m, 0] + (y - P[m, 1]) / (Q[m, 1] - P[m, 1]) * (Q[m, 0] - P[m, 0])
    return float(x.min()), float(x.max())


# the wrapped start (Rafael 2026-12-08: "segue com o inicio enrolado"; the Kabsch start of v2 crossed the fronts over
# the backs and crumpled the strips between them): every flat row of a side's three pieces, at its depth under the
# waist edge, wrapped round that side's half of the body section at the height the side line reaches that depth,
# the pieces one after the other (front, strip, back) in proportion to their widths there; the path is scaled out
# from the section's centre when the cloth is wider than it, so the rows start unstretched
PASSO_D = 0.5
zc = float(np.mean(L_["costura_do_cos"][:, 2]))
ordem = {+1: ("Dianteiro_L", "Lateral_L", "Traseiro_L"), -1: ("Dianteiro_R", "Lateral_R", "Traseiro_R")}
topo = {k: float(np.mean(np.vstack([edge(k, e) for e in names[k] if e.startswith("waist")])[:, 1])) for k in PIECES}


def comeca_em_xmin(k):
    """True when the walk (centre front, side, centre back) enters piece k at its smaller flat x."""
    mx = lambda e: float(edge(k, e)[:, 0].mean())
    if k.startswith("Dianteiro"):
        return mx("crotch") < mx("side")
    if k.startswith("Traseiro"):
        return mx("side") < mx("crotch")
    return mx("front") < mx("back")


def z_da_profundidade(lado, d_cm):
    lat = L_["lateral_E" if lado > 0 else "lateral_D"]
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(lat, axis=0), axis=1))]) * 100
    if d_cm <= s[-1]:
        return float(np.interp(max(d_cm, 0.0), s, lat[:, 2])) + min(d_cm, 0.0) / 100
    return float(lat[-1, 2]) - (d_cm - s[-1]) / 100


def alvo_da_perna(lado, z):
    lat = L_["lateral_E" if lado > 0 else "lateral_D"]
    ent = L_["entreperna_E" if lado > 0 else "entreperna_D"]
    pt = lambda L: L[int(np.argmin(np.abs(L[:, 2] - z)))]
    return (pt(lat) + pt(ent)) / 2


X0 = np.zeros((nV, 3))
cnt = np.zeros(nV)
inicio = {}
for lado, trio in ordem.items():
    prof = {k: topo[k] - flat[k][:, 1] for k in trio}
    dmin = min(float(v.min()) for v in prof.values())
    dmax = max(float(v.max()) for v in prof.values())
    linhas_d = {}
    for j in range(int(math.floor(dmin / PASSO_D)), int(math.ceil(dmax / PASSO_D)) + 1):
        d = j * PASSO_D
        ext = {k: extensao(k, topo[k] - d) for k in trio}
        w = {k: (e[1] - e[0]) if e else 0.0 for k, e in ext.items()}
        W = sum(w.values())
        if W <= 0:
            continue
        z = z_da_profundidade(lado, d)
        path, c = meia_volta(z, lado, alvo_da_perna(lado, z))
        Lp = LC.comprimento(path) * 100
        if W > Lp:
            path = c + (path - c) * np.array([W / Lp, W / Lp, 1.0])
        linhas_d[j] = (ext, w, W, path)
    for pos, k in enumerate(trio):
        ids = np.array([G(k, i) for i in range(len(flat[k]))])
        Q = np.zeros((len(ids), 3))
        for i, (x, d) in enumerate(zip(flat[k][:, 0], prof[k])):
            j = int(round(d / PASSO_D))
            j = min(max(j, min(linhas_d)), max(linhas_d))
            ext, w, W, path = linhas_d[j]
            e = ext[k] or (float(flat[k][:, 0].min()), float(flat[k][:, 0].max()))
            f = (x - e[0]) if comeca_em_xmin(k) else (e[1] - x)
            f = min(max(f, 0.0), max(w[k], 1e-6))
            arco = sum(w[q] for q in trio[:pos]) + f
            Q[i] = C.no_arco(path, arco / W * LC.comprimento(path))
        np.add.at(X0, ids, Q)
        np.add.at(cnt, ids, 1)
        inicio[k] = {"inicio": "enrolado", "fileiras": len(linhas_d)}
X0 /= cnt[:, None]
for i, p in held.items():
    X0[i] = p

linhas_ids = np.array(sorted(held), dtype=np.int64)
alvos = np.array([held[i] for i in linhas_ids])
ar = C.Arap(nV, F_all, rest_all)
X = ar.resolve(X0, linhas_ids, alvos, iter=ITER)
# the skin as a projection, not as held points: after each ARAP round, the free points nearer the skin than the
# clearance are moved out to it and the next round starts from there (2026-12-08: holding each pushed point, 2268
# of Cibele's 3375 after the first round, stretched the fronts 100 % at p95)
livres = np.setdiff1d(np.arange(nV), linhas_ids)
empurrados = []
for r in range(RODADAS):
    S, _, _ = pele(X[livres])
    bad = livres[S < CLEAR - 0.0005]
    if r % 20 == 0:
        empurrados.append(int(len(bad)))
    if len(bad):
        X[bad] = fora(X[bad])
    X = ar.resolve(X, linhas_ids, alvos, iter=1, harmonico=False)
S, _, _ = pele(X[livres])
bad = livres[S < CLEAR - 0.0005]
X[bad] = fora(X[bad])            # the last round's few points, out without a solve after
empurrados.append(int(len(bad)))

# ---------------------------------------------------------------- 4b. the hem spread round the leg (task 7)

def volta_da_barra(trio):
    """One leg's hem as a closed loop of point ids from the inseam corner, through the front, the strip and the
    back, with each point's arc along the cloth's finished hem (cm)."""
    tiras = []
    for k in trio:
        n = len(samp[(k, "hem")])
        tiras.append(([G(k, local(k, "hem", i)) for i in range(n)], list(samp[(k, "hem")])))
    ids, s = tiras[0]
    frente_lado = ids[-1] if ends_at(trio[0], "hem", "side") else ids[0]   # the front's hem end at the side seam
    if ids[-1] != frente_lado:
        ids, s = ids[::-1], [s[-1] - x for x in s[::-1]]
    out, arc = list(ids), list(s)
    for t_ids, t_s in tiras[1:]:
        if t_ids[0] != out[-1]:
            t_ids, t_s = t_ids[::-1], [t_s[-1] - x for x in t_s[::-1]]
        assert t_ids[0] == out[-1], "the hem edges do not chain"
        out += t_ids[1:]
        arc += [arc[-1] + x for x in t_s[1:]]
    assert out[-1] == out[0], "the hem loop does not close at the inseam"
    return np.array(out[:-1]), np.array(arc[:-1]), arc[-1]


barra_rel = {}
presos_final = linhas_ids
if BARRA == "espalhada":
    # Rafael 2026-12-08: the back hem crumpled near the thigh (40-60 % peaks, folded triangles), the dressing only
    # to fix, never the pattern. Nothing pulls the leg opening's ease down here, so it bunched where the rounds left
    # it; gravity would spread it round the leg. Each leg's hem points go on the leg's section at their hem height,
    # the clearance off the skin and scaled out to the hem's cloth length, in the cloth's order from the inseam
    # corner, each at its own height smoothed along the hem (barra_sobe's rise kept); held, more rounds.
    alvo_barra = {}
    for lado, trio in ordem.items():
        ids, arc, Lh = volta_da_barra(trio)
        z = X[ids, 2]
        k = max(1, int(round(SUAVE_BARRA_CM / C.PASSO_CM)))
        zz = np.concatenate([z[-k:], z, z[:k]])
        z_s = np.convolve(zz, np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
        zm = float(z.mean())
        path, c = meia_volta(zm, lado, alvo_da_perna(lado, zm))
        Lp = LC.comprimento(path) * 100
        if Lh > Lp:
            path = c + (path - c) * np.array([Lh / Lp, Lh / Lp, 1.0])
        # turned round the leg where the hem moves least (the cloth's inseam corner need not sit on the leg's
        # inner point: forcing it there twisted the backs, 2026-12-08)
        P, giro = C.na_volta(path, arc, Lh, X[ids])
        P[:, 2] = z_s
        P = fora(P)
        for i, q in zip(ids, P):
            alvo_barra[int(i)] = q
        barra_rel["E" if lado > 0 else "D"] = {"barra_cm": round(Lh, 2), "volta_da_perna_cm": round(Lp, 2), "giro_cm": round(giro * 100, 1),
                                               "mexida_media_cm": round(float(np.linalg.norm(P - X[ids], axis=1).mean() * 100), 2)}
    fixos2 = np.array(sorted(set(linhas_ids.tolist()) | set(alvo_barra)), dtype=np.int64)
    alvos2 = np.array([held[i] if i in held else alvo_barra[i] for i in fixos2])
    X[list(alvo_barra)] = np.array(list(alvo_barra.values()))
    X = ar.resolve(X, fixos2, alvos2, iter=ITER)
    livres2 = np.setdiff1d(np.arange(nV), fixos2)
    for r in range(RODADAS):
        S, _, _ = pele(X[livres2])
        bad = livres2[S < CLEAR - 0.0005]
        if len(bad):
            X[bad] = fora(X[bad])
        X = ar.resolve(X, fixos2, alvos2, iter=1, harmonico=False)
    S, _, _ = pele(X[livres2])
    bad = livres2[S < CLEAR - 0.0005]
    X[bad] = fora(X[bad])
    barra_rel["empurrados_no_fim"] = int(len(bad))
    presos_final = fixos2

# ---------------------------------------------------------------- 5. the band

def anel_desde_frente(nome):
    loop, f, _ = LC.com_meio(L_[nome])
    loop = np.roll(loop, -f, axis=0)
    if loop[1, 0] < 0:
        loop = np.vstack([loop[:1], loop[1:][::-1]])
    return fora(np.vstack([loop, loop[:1]]))


baixo, cima = anel_desde_frente("costura_do_cos"), anel_desde_frente("cos_topo")
nb = int(math.ceil(C.comprimento(baixo) * 100 / C.PASSO_CM))
lb, lc = C.comprimento(baixo), C.comprimento(cima)
Vb = np.array([C.no_arco(baixo, lb * i / nb) for i in range(nb)] + [C.no_arco(cima, lc * i / nb) for i in range(nb)])
Fb = []
for i in range(nb):
    j = (i + 1) % nb
    Fb += [(i, j, nb + j), (i, nb + j, nb + i)]
Fb = np.array(Fb) + nV

# ---------------------------------------------------------------- checks, out

st = C.esticamento(X, F_all, rest_all)
por_peca = {}
for pi, k in enumerate(PIECES):
    e = st.reshape(3, -1)[:, peca == pi].ravel()
    ten, com = e[e > 0], -e[e < 0]
    pc = lambda x, q: round(float(np.percentile(x, q) * 100), 2) if len(x) else 0.0
    por_peca[k] = {"esticamento_pct": {"p50": pc(ten, 50), "p95": pc(ten, 95), "max": round(float(e.max() * 100), 2)},
                   "compressao_pct": {"p50": pc(com, 50), "p95": pc(com, 95), "max": round(float(-e.min() * 100), 2)},
                   **inicio[k]}
S, _, _ = pele(X)
floor = float(BV[:, 2].min())
barra = {}
for k in ("Dianteiro_L", "Dianteiro_R"):
    lado_ = X[G(k, local(k, "hem", len(samp[(k, "hem")]) - 1))] if ends_at(k, "hem", "side") else X[G(k, local(k, "hem", 0))]
    dentro = X[G(k, local(k, "hem", 0))] if ends_at(k, "hem", "side") else X[G(k, local(k, "hem", len(samp[(k, "hem")]) - 1))]
    barra[k] = {"na_lateral_do_chao_cm": round((lado_[2] - floor) * 100, 2), "na_entreperna_do_chao_cm": round((dentro[2] - floor) * 100, 2)}
rec = {"personagem": NAME, "tamanho": molde["tamanho"], "folga_pele_mm": FOLGA_MM,
       "entreperna_curta": ENTREPERNA, "barra_na_perna": BARRA, "barra_espalhada": barra_rel, "pontos": int(nV), "triangulos": int(len(F_all)),
       "presos_nas_linhas": int(len(linhas_ids)), "empurrados_a_cada_20_rodadas": empurrados,
       "pecas": por_peca, "cintura_no_anel": relat["cintura"], "costuras_do_centro": solto, "barra": barra,
       "pele_cm": {"min": round(float(S.min() * 100), 2), "pontos_dentro": int((S < 0).sum()), "abaixo_de_5mm": int((S < 0.005).sum())}}
os.makedirs(OUT, exist_ok=True)
nomes = list(PIECES) + ["Cos"]
np.savez(os.path.join(OUT, NAME + "_shorts.npz"), V=np.vstack([X, Vb]), F=np.vstack([F_all, Fb]),
         peca=np.concatenate([peca, np.full(len(Fb), len(PIECES))]), nomes=np.array(nomes),
         rest=rest_all, n_pano=nV, cintura=np.array(sorted(na_cintura), dtype=np.int64), presos=presos_final,
         esticamento=np.concatenate([st.reshape(3, -1).T[np.arange(len(F_all)), np.argmax(np.abs(st.reshape(3, -1)).T, 1)],
                                     np.zeros(len(Fb))]))
json.dump(rec, open(os.path.join(OUT, NAME + "_shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(rec, indent=1, ensure_ascii=False))
