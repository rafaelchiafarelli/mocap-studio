"""Made-to-measure: the ARADEFE patterns altered to a character's body by pattern-making rules, not by scaling
(Rafael 2026-11-29, from G:\\mocap-studio-downloads\\models\\como_redimensionar_molde.md). Plain Python, no Blender.

    python3 human-model/investigations/rig-danca/molde_ajuste.py SHORTS_ZIP JACKET_ZIP MEDIDAS.json QUADRIL.json OUT.json

MEDIDAS.json is medir_extra.py's output for one character, QUADRIL.json medir_quadril.py's (the hip line, where the
shorts' hip difference is shared among the pieces; since 2026-12-07). The layers:
1. the body's measures (the editor's tape + fita_extra.py);
2. general operations, here: lengthen (cut on a horizontal line and spread or overlap, the top or the bottom kept),
   move (each edge's start point displaced, the points between two of them following along the edge), true-up
   (a 1-D solve so two seamed edges keep the original pattern's difference);
3. the base body of each size, ABNT NBR 16933 (abnt_base.json); the base size is the nearest by the garment's
   governing measure (bust for the jacket, hip for the shorts);
4. the garment's own rules and design values (fichas_ard.json).
Order, as the guide says: lengths first, then widths, then the seams matched. Every change is logged in cm.
"""
import copy, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import molde_ard as A

L = A.length


# ---------------------------------------------------------------- operations (layer 2)

def lengthen(piece, y_line, d, keep="top"):
    """Cut on y = y_line and spread by d (d < 0 overlaps). keep="top": what is under the line moves; "bottom":
    what is over it."""
    if abs(d) < 1e-6:
        return
    s = 1.0 if keep == "top" else -1.0      # work as if keeping the top, y flipped otherwise
    Ln = s * y_line
    straight = {name: straightness(pts) < 0.01 for name, pts in piece["edges"]}
    for k, (name, pts) in enumerate(piece["edges"]):
        q = [(x, s * y) for x, y in pts]
        levels = [Ln] + ([Ln - abs(d)] if d < 0 else [])
        out = [(q[0], None)]
        for a, b in zip(q, q[1:]):
            cross = []
            for lv in levels:
                if (a[1] - lv) * (b[1] - lv) < 0:
                    t = (lv - a[1]) / (b[1] - a[1])
                    cross.append((t, (a[0] + (b[0] - a[0]) * t, lv)))
            for t, c in sorted(cross):
                if d > 0 and abs(c[1] - Ln) < 1e-9:      # the cut: one copy stays, one moves
                    first, second = ("stay", "move") if a[1] > b[1] else ("move", "stay")
                    out.append((c, first))
                    out.append((c, second))
                else:
                    out.append((c, None))
            out.append((b, None))
        res = []
        for (x, y), tag in out:
            if d > 0:
                if tag == "stay" or (tag is None and y >= Ln - 1e-9):
                    ny = y
                else:
                    ny = y - d
            else:
                e = abs(d)
                ny = y if y >= Ln else (Ln if y >= Ln - e else y + e)
            p = (x, s * ny)
            if not res or math.dist(res[-1], p) > 1e-6:
                res.append(p)
        crossed = any((a[1] - Ln) * (b[1] - Ln) < 0 for a, b in zip(q, q[1:]))
        if crossed:
            res = true_up(res, straight[name], y_line, abs(d))
        piece["edges"][k] = (name, res)


def straightness(pts):
    """Largest distance from the chord, over the edge's length."""
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    c = math.dist(pts[0], pts[-1]) or 1e-9
    return max(abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / c for x, y in pts) / max(A.length(pts), 1e-9)


def true_up(pts, was_straight, y_line, d):
    """The guide's "ligue os pontos suavemente": a straight edge stays a straight line between its new ends; on a
    curved one the points near the cut are dropped and the gap is bridged by a cubic (Hermite) curve that leaves the
    points on either side in their own direction, as a tailor's curve would."""
    if was_straight:
        return [pts[0], pts[-1]]
    w = 2.0 + 0.5 * d
    inside = [i for i in range(1, len(pts) - 1) if abs(pts[i][1] - y_line) <= w]
    if not inside:
        return pts
    a, b = max(inside[0] - 1, 0), min(inside[-1] + 1, len(pts) - 1)
    pa, pb = pts[a], pts[b]
    ta = (pa[0] - pts[max(a - 1, 0)][0], pa[1] - pts[max(a - 1, 0)][1]) if a > 0 else (pb[0] - pa[0], pb[1] - pa[1])
    tb = (pts[min(b + 1, len(pts) - 1)][0] - pb[0], pts[min(b + 1, len(pts) - 1)][1] - pb[1]) if b < len(pts) - 1 else (pb[0] - pa[0], pb[1] - pa[1])
    span = math.dist(pa, pb)
    na, nb = math.hypot(*ta) or 1.0, math.hypot(*tb) or 1.0
    ta, tb = (ta[0] / na * span, ta[1] / na * span), (tb[0] / nb * span, tb[1] / nb * span)
    fill = []
    for k in range(1, 8):
        t = k / 8
        h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
        fill.append((h00 * pa[0] + h10 * ta[0] + h01 * pb[0] + h11 * tb[0], h00 * pa[1] + h10 * ta[1] + h01 * pb[1] + h11 * tb[1]))
    return pts[:a + 1] + fill + pts[b:]


def move(piece, disp):
    """disp: {edge name: (dx, dy)} for the edge's start point (a corner or a split point). Each edge's points follow
    its two ends by arc length. Points of edges whose ends don't move stay."""
    names = [n for n, _ in piece["edges"]]
    for k, (name, pts) in enumerate(piece["edges"]):
        d0 = disp.get(name, (0.0, 0.0))
        d1 = disp.get(names[(k + 1) % len(names)], (0.0, 0.0))
        total = L(pts) or 1.0
        acc, res = 0.0, []
        for i, (x, y) in enumerate(pts):
            if i:
                acc += math.dist(pts[i - 1], pts[i])
            t = acc / total
            res.append((x + (1 - t) * d0[0] + t * d1[0], y + (1 - t) * d0[1] + t * d1[1]))
        piece["edges"][k] = (name, res)


def start(piece, name):
    return A.edge(piece, name)[0]


def outward(piece, name):
    """+1 or -1: the side of the piece the edge's start point is on (x against the piece's middle)."""
    xs = [p[0] for p in A.outline(piece)]
    mid = (min(xs) + max(xs)) / 2
    return 1.0 if start(piece, name)[0] >= mid else -1.0


def top_y(piece):
    return max(p[1] for p in A.outline(piece))


def bisect(f, lo, hi, n=40):
    """f increasing; the x in [lo, hi] where f(x) = 0."""
    for _ in range(n):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------- base body (layer 3)

def base_body(abnt, size):
    b = dict(abnt["tamanho_40_M"])
    k = abnt["indice_do_tamanho"][size]
    for key, step in abnt["passo_por_tamanho"].items():
        b[key] = b[key] + k * step
    return b


def nearest_size(abnt, key, value):
    return min(A.SIZES, key=lambda s: abs(base_body(abnt, s)[key] - value))


# ---------------------------------------------------------------- the jacket (layer 4: fichas_ard.json)

FRONT_ROLES = {"side_R": "hem_corner", "arm_R": "underarm", "shoulder_R": "tip", "neck_R": "hps", "neck_L": "centre",
               "shoulder_L": "hps", "arm_L": "tip", "side_L": "underarm", "hem": "hem_corner"}
BACK_ROLES = {"side_L": "hem_corner", "arm_L": "underarm", "shoulder_L": "tip", "neck_L": "hps", "neck_R": "centre",
              "shoulder_R": "hps", "arm_R": "tip", "side_R": "underarm", "hem": "hem_corner"}


def neckline(pieces):
    return sum(L(A.edge(pieces[p], e)) for p in ("Frente", "Costas") for e in ("neck_L", "neck_R"))


def armhole(pieces, side):
    return L(A.edge(pieces["Frente"], "arm_" + side)) + L(A.edge(pieces["Costas"], "arm_" + side))


def cap(pieces, side):
    m = pieces["Manga_" + side]
    return L(A.edge(m, "cap_front")) + L(A.edge(m, "cap_back"))


def sleeve_length(m):
    """Cap top to the cuff edge, vertical (the sleeve is drawn upright)."""
    return top_y(m) - max(p[1] for p in A.edge(m, "cuff"))


def front_length(f):
    """High shoulder point to the hem, vertical."""
    return start(f, "neck_R")[1] - min(p[1] for p in A.edge(f, "hem"))


def shoulder_span(f):
    return math.dist(start(f, "shoulder_R"), start(f, "arm_L"))


def alter_jacket(pieces, body, base, ficha, log):
    ft = ficha
    dB = body["bust"] - base["bust"]
    dS = body["shoulder_width"] - base["shoulder_width"]
    dN = body["neck"] - base["neck"]
    dA = body["upper_arm"] - base["upper_arm"]
    log.append("Diferencas corpo - base: busto %+.1f, ombro a ombro %+.1f, pescoco %+.1f, braco %+.1f" % (dB, dS, dN, dA))
    ease_cap = {s: cap(pieces, s) - armhole(pieces, s) for s in ("L", "R")}
    neck0 = neckline(pieces)

    # 1. length of the body (Rafael's design parameter), on a line halfway between the underarm and the hem
    below = ft["comprimento_do_corpo"]["barra_abaixo_da_cintura_cm"]
    if below is None:
        below = front_length(pieces["Frente"]) - base["comprimento_corpo_frente"]
    target = body["comprimento_corpo"] + below
    dL = target - front_length(pieces["Frente"])
    for name in ("Frente", "Costas"):
        p = pieces[name]
        ua = start(p, "arm_R" if name == "Frente" else "arm_L")[1]
        hem = min(q[1] for q in A.edge(p, "hem"))
        lengthen(p, (ua + hem) / 2, dL, keep="top")
    log.append("Comprimento do corpo: barra %.1f cm abaixo da cintura -> frente %.1f cm (%+.1f), linha entre a cava e a barra"
               % (below, target, dL))

    # 2. widths: sides straight (1/4 of the bust), shoulder tips (1/2 of the shoulder width), neck (1/6 of the neck)
    for name, roles in (("Frente", FRONT_ROLES), ("Costas", BACK_ROLES)):
        p = pieces[name]
        disp = {}
        for edge_name, role in roles.items():
            sx = outward(p, edge_name)
            if role in ("hem_corner", "underarm"):
                disp[edge_name] = (sx * dB / 4, 0.0)
            elif role == "tip":
                disp[edge_name] = (sx * dS / 2, 0.0)
            elif role == "hps":
                disp[edge_name] = (sx * dN / 6, 0.0)
            elif role == "centre" and name == "Frente":
                disp[edge_name] = (0.0, -dN / 6)
        move(p, disp)
    log.append("Laterais retas: %+.2f cm em cada uma das 4 (1/4 do busto); pontas do ombro %+.2f cm cada (1/2); "
               "pontos altos do ombro %+.2f cm cada e centro da frente %+.2f cm (1/6 do pescoco)" % (dB / 4, dS / 2, dN / 6, -dN / 6))
    for s in ("L", "R"):
        m = pieces["Manga_" + s]
        move(m, {"cap_front": (outward(m, "cap_front") * dA / 2, 0.0), "under_back": (outward(m, "under_back") * dA / 2, 0.0)})
    log.append("Manga: %+.2f cm de cada lado na cava (1/2 do braco), punho sem mudar" % (dA / 2))

    # 3. the cap matched to the armhole with the original difference, by the height of the cap
    for s in ("L", "R"):
        m0 = pieces["Manga_" + s]
        y_cap = start(m0, "cap_front")[1]
        line = (y_cap + top_y(m0)) / 2
        want = armhole(pieces, s) + ease_cap[s]

        def f(d):
            m = copy.deepcopy(m0)
            lengthen(m, line, d, keep="bottom")
            return L(A.edge(m, "cap_front")) + L(A.edge(m, "cap_back")) - want
        d = bisect(f, -10.0, 10.0)
        lengthen(m0, line, d, keep="bottom")
        if s == "L":
            log.append("Cabeca da manga: altura %+.2f cm para casar com a cava (cava %.1f, cabeca %.1f, folga %.1f como no original)"
                       % (d, armhole(pieces, s), cap(pieces, s), ease_cap[s]))

    # 4. sleeve length: the cuff where the wrist is, from the shoulder's drop
    drop = (shoulder_span(pieces["Frente"]) - body["shoulder_width"]) / 2
    ms = ft["comprimento_da_manga"]
    want = body["arm_length"] - drop + ms["sobra_no_punho_cm"] - ms["punho_cm"]
    for s in ("L", "R"):
        m = pieces["Manga_" + s]
        dl = want - sleeve_length(m)
        y_cap = start(m, "cap_front")[1]
        cuff = max(p[1] for p in A.edge(m, "cuff"))
        lengthen(m, (y_cap + cuff) / 2, dl, keep="top")
        if s == "L":
            log.append("Comprimento da manga: queda do ombro %.1f cm; manga %.1f + punho %.0f = braco %.1f - queda + %.0f de sobra (%+.1f)"
                       % (drop, want, ms["punho_cm"], body["arm_length"], ms["sobra_no_punho_cm"], dl))

    # 5. the hood's base matched to the neckline: widened along its neck, from the back corner
    dneck = neckline(pieces) - neck0
    for s in ("L", "R"):
        h = pieces["Capuz_" + s]
        x0 = start(h, "neck_back")[0]
        n0 = L(A.edge(h, "neck_back")) + L(A.edge(h, "neck_front"))
        k = 1 + (dneck / 2) / n0
        h["edges"] = [(n, [(x0 + (x - x0) * k, y) for x, y in pts]) for n, pts in h["edges"]]
    log.append("Capuz: base %+.2f cm em cada metade (o decote mudou %+.2f cm)" % (dneck / 2, dneck))
    return {"tamanho_base": None, "diferencas": {"busto": dB, "ombro_a_ombro": dS, "pescoco": dN, "braco": dA}}


# ---------------------------------------------------------------- the shorts

def crotch_point(pieces, name):
    p = pieces[name]
    return start(p, "inseam") if name.startswith("Dianteiro") else start(p, "crotch")


def garment_rise(pieces, margin):
    """Front rise of the shorts: the piece's top to its crotch point, plus the waistband, less the two seam margins."""
    p = pieces["Dianteiro_L"]
    return top_y(p) - crotch_point(pieces, "Dianteiro_L")[1] + A.BAND_HEIGHT_CM - 2 * margin


def leg_opening(pieces, side):
    return sum(L(A.edge(pieces[n + side], "hem")) for n in ("Dianteiro_", "Traseiro_", "Lateral_"))


def width_at(piece, y):
    """The piece's width across its own drawing (x) at height y."""
    xs = []
    p = A.outline(piece)
    for a, b in zip(p, p[1:] + p[:1]):
        if min(a[1], b[1]) <= y < max(a[1], b[1]):  # half-open: a vertex on the line counts once (a seam's taper
            xs.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))  # puts one there)
    return (max(xs) - min(xs)) if len(xs) >= 2 else 0.0


def hip_line_on_pieces(below_waist_cm, cos_abaixo_cm, margin):
    """The body's hip line as cm under the shell pieces' top edge: the waistband's top sits cos_abaixo_cm under the
    natural waist, the shell starts (band height - margin) under that, and the piece has its own top margin."""
    return below_waist_cm - cos_abaixo_cm - (A.BAND_HEIGHT_CM - margin) + margin


SHORTS_PIECES = ("Dianteiro_", "Lateral_", "Traseiro_")


def side_top_y(piece, name):
    """Where the hip line is measured from on a shorts piece: the top of its side seam(s), where the waist meets
    them. Not the piece's highest point: the back's waist rises to the centre back, and a line taken from there
    cut only its tip (Carla, 2026-12-07)."""
    if name.startswith("Dianteiro"):
        return start(piece, "waist")[1]
    if name.startswith("Traseiro"):
        return start(piece, "side")[1]
    return (start(piece, "waist_back")[1] + start(piece, "front")[1]) / 2


def width_under_side_top(piece, name, below_cm):
    return width_at(piece, side_top_y(piece, name) - below_cm)


def hip_shares(pieces, hip_line_cm, side):
    """Each piece's share of one side's hip difference, by its width at the hip line (Rafael 2026-12-07: a little
    from each piece)."""
    w = {n: width_under_side_top(pieces[n + side], n, hip_line_cm) for n in SHORTS_PIECES}
    total = sum(w.values())
    if total <= 0:
        raise ValueError("the hip line (%.1f cm under the top) misses the pieces of side %s" % (hip_line_cm, side))
    return {n: w[n] / total for n in SHORTS_PIECES}, w


# each piece's side seams for the hip difference: (edge, its top end is its start?, the other edge whose start is its bottom
# or top end), as the pieces' edge order runs (molde_ard.shorts_specs)
SIDE_SEAMS = {"Dianteiro_": [("side", False)], "Traseiro_": [("side", True)], "Lateral_": [("back", False), ("front", True)]}


def taper_side(piece, edge, top_is_start, d, hip_line_cm, side_top, keep=0.0):
    """The side seam moved out by d at and under the hip line, by keep * d at the waist, linearly between (Rafael
    2026-12-08: "afunilar ate a cintura"): the hip gets the whole difference, the waist only what the body needs."""
    for k, (name, pts) in enumerate(piece["edges"]):
        if name != edge:
            continue
        sgn = outward(piece, edge)
        y_hip = side_top - hip_line_cm
        cut = [pts[0]]
        for a, b in zip(pts, pts[1:]):  # a point on the hip line, where the taper ends
            if (a[1] - y_hip) * (b[1] - y_hip) < 0:
                t = (y_hip - a[1]) / (b[1] - a[1])
                cut.append((a[0] + (b[0] - a[0]) * t, y_hip))
            cut.append(b)
        out = []
        for x, y in cut:
            f = min(1.0, max(0.0, (side_top - y) / hip_line_cm)) if hip_line_cm > 0 else 1.0
            out.append((x + sgn * d * (keep + (1 - keep) * f), y))
        piece["edges"][k] = (name, out)
    if keep > 0:  # the top end moves by keep * d: the waist edge's end on this seam follows it
        names = [n for n, _ in piece["edges"]]
        i = names.index(edge)
        top_neighbour = names[i - 1] if top_is_start else names[(i + 1) % len(names)]
        for k, (name, pts) in enumerate(piece["edges"]):
            if name != top_neighbour:
                continue
            sgn = outward(piece, edge)
            total = L(pts) or 1.0
            acc, res = 0.0, []
            for j, (x, y) in enumerate(pts):
                if j:
                    acc += math.dist(pts[j - 1], pts[j])
                t = acc / total
                w = t if top_is_start else (1 - t)
                res.append((x + sgn * d * keep * w, y))
            piece["edges"][k] = (name, res)
    # the neighbours' ends on this seam follow it: the hem's (or the next edge's) end at the bottom moves by d
    names = [n for n, _ in piece["edges"]]
    i = names.index(edge)
    nxt = names[(i + 1) % len(names)]
    prv = names[i - 1]
    bottom_neighbour, bottom_at_start = (nxt, True) if top_is_start else (prv, False)
    for k, (name, pts) in enumerate(piece["edges"]):
        if name != bottom_neighbour:
            continue
        sgn = outward(piece, edge)
        total = L(pts) or 1.0
        acc, res = 0.0, []
        for j, (x, y) in enumerate(pts):
            if j:
                acc += math.dist(pts[j - 1], pts[j])
            t = acc / total
            w = (1 - t) if bottom_at_start else t
            res.append((x + sgn * d * w, y))
        piece["edges"][k] = (name, res)


# the seams between the shorts' pieces that a taper can make unequal: (piece, edge, its top corner as the edge whose start
# it is), (partner piece, edge); the first is the wider-moving one, whose top corner drops to true the seam up
TAPER_SEAMS = [(("Dianteiro_", "side", "waist"), ("Lateral_", "front")), (("Traseiro_", "side", "side"), ("Lateral_", "back"))]


def true_up_seams(pieces, before, s, log):
    """After a taper the piece that moved more has the longer side seam: its top corner drops along y until the seam
    keeps the source's difference (a tailor's true-up of the waistline)."""
    out = {}
    for (pa, ea, corner), (pb, eb) in TAPER_SEAMS:
        a, b = pieces[pa + s], pieces[pb + s]
        want = L(A.edge(b, eb)) + (L(A.edge(before[pa + s], ea)) - L(A.edge(before[pb + s], eb)))

        def excess(e, p0=a):
            q = copy.deepcopy(p0)
            move(q, {corner: (0.0, -e)})
            return L(A.edge(q, ea)) - want
        if excess(0.0) <= 1e-6:
            out[pa] = 0.0
            continue
        e = bisect(lambda x: -excess(x), 0.0, 5.0)
        move(a, {corner: (0.0, -e)})
        out[pa] = e
    if s == "L":
        log.append("Costuras laterais acertadas depois do afunilamento: canto da cintura baixado %s cm"
                   % ", ".join("%s %.2f" % (k.rstrip("_").lower(), v) for k, v in out.items()))
    return out


def share_hip(pieces, dH, hip_line_cm, log, taper=False, waist_floor_cm=None, margin=1.0):
    """alter_shorts step 2 (Rafael 2026-12-07: size differences spread over all pieces, a little from each): each side
    takes half the hip difference, shared by the pieces' widths at the hip line; each piece widens at its side seams.
    taper=False: the edges moved whole, so the seams keep their lengths and the waist widens by the whole difference;
    taper=True (Rafael 2026-12-08, for Carla's 1.39x gather): the side seams take the whole difference from the hip line
    down and, at the waist, only what keeps the shell's finished waist at waist_floor_cm (the body's girth at the band
    seam with its clearance and the minimum ease: the garment never squeezes, his rule of 2026-12-07), linearly between
    (taper_side); then the seams are trued up (true_up_seams)."""
    out = {}
    keep = 0.0
    before = copy.deepcopy(pieces)
    if taper and waist_floor_cm is not None and dH > 0:
        base = shell_waist(pieces, margin)
        keep = min(1.0, max(0.0, (waist_floor_cm - base) / dH))
        log.append("Cintura das pecas: base %.1f cm; o corpo pede pelo menos %.1f (costura do cos + folga da pele + 1 mm): "
                   "a cintura fica com %.0f%% da diferenca de quadril" % (base, waist_floor_cm, keep * 100))
    for s in ("L", "R"):
        share, w = hip_shares(pieces, hip_line_cm, s)
        d = {n: dH / 2 * share[n] for n in SHORTS_PIECES}
        lat, fr, bk = pieces["Lateral_" + s], pieces["Dianteiro_" + s], pieces["Traseiro_" + s]
        if taper:
            for n, p in (("Dianteiro_", fr), ("Traseiro_", bk), ("Lateral_", lat)):
                top = side_top_y(p, n)
                dd = d[n] / 2 if n == "Lateral_" else d[n]
                for edge, top_is_start in SIDE_SEAMS[n]:
                    taper_side(p, edge, top_is_start, dd, hip_line_cm, top, keep)
            true_up_seams(pieces, before, s, log)
        else:
            move(lat, {e: (outward(lat, e) * d["Lateral_"] / 2, 0.0) for e in ("back", "waist_back", "front", "hem")})
            move(fr, {e: (outward(fr, "side") * d["Dianteiro_"], 0.0) for e in ("side", "waist")})
            move(bk, {e: (outward(bk, "side") * d["Traseiro_"], 0.0) for e in ("side", "hem")})
        out[s] = d
        if s == "L":
            log.append("Quadril: %+.1f cm repartidos entre as pecas pela largura na linha do quadril (%.1f cm abaixo do alto da lateral): "
                       "dianteiro %.1f cm de largura -> %+.2f, lateral %.1f -> %+.2f, traseiro %.1f -> %+.2f, de cada lado"
                       % (dH, hip_line_cm, w["Dianteiro_"], d["Dianteiro_"], w["Lateral_"], d["Lateral_"], w["Traseiro_"], d["Traseiro_"]))
    return out


def alter_shorts(pieces, body, base, ficha, log, margin, hip_line_cm, medida=None, waist_floor_cm=None):
    """medida: the size measure when it is not the glute girth (ficha_shorts.medida_do_tamanho, Rafael 2026-12-08).
    waist_floor_cm: the least finished waist the body takes (the taper's floor; ficha_shorts.py gives it from the band seam
    ring of medir_linhas_shorts.py)."""
    dH = (body["hip"] if medida is None else medida) - base["hip"]
    g = ficha["gancho"]
    base_rise = garment_rise(pieces, margin) - g["folga_gancho_cm"]
    dR = body["gancho_sentado"] - base_rise
    log.append("Diferenca corpo - base: quadril %+.1f; gancho sentado %.1f contra %.1f do corpo base (altura do shorts %.1f - folga %.1f) = %+.1f"
               % (dH, body["gancho_sentado"], base_rise, garment_rise(pieces, margin), g["folga_gancho_cm"], dR))
    # 1. rise, on a line halfway down from the waist to the crotch, every piece, waist kept
    drop = top_y(pieces["Dianteiro_L"]) - crotch_point(pieces, "Dianteiro_L")[1]
    for name, p in pieces.items():
        lengthen(p, top_y(p) - drop / 2, dR, keep="top")
    log.append("Gancho: %+.1f cm numa linha %.1f cm abaixo da cintura, em todas as pecas" % (dR, drop / 2))
    # 2. hip, over every piece (Rafael 2026-12-07)
    share_hip(pieces, dH, hip_line_cm, log, taper=ficha.get("quadril_na_cintura") == "afunila", waist_floor_cm=waist_floor_cm,
              margin=margin)
    if ficha.get("quadril_na_cintura") == "afunila":
        log.append("Quadril afunilado ate a cintura (Rafael 2026-12-08): a cintura das pecas so alarga o que o corpo pede")
    # 3. crotch extensions, the inseam parallel
    ext = ficha["extensao_do_gancho"]
    for s in ("L", "R"):
        f, b = pieces["Dianteiro_" + s], pieces["Traseiro_" + s]
        ef, eb = dH * ext["frente"], dH * ext["costas"]
        move(f, {"inseam": (outward(f, "inseam") * ef, 0.0), "hem": (outward(f, "hem") * ef, 0.0)})
        move(b, {"crotch": (outward(b, "crotch") * eb, 0.0), "inseam": (outward(b, "inseam") * eb, 0.0)})
    log.append("Bico do gancho: frente %+.2f, costas %+.2f cm (1/16 e 1/8 do quadril), entreperna paralela" % (ef, eb))
    # 4. crotch seams at least the body's crotch (front, back) + ease: the crotch point pushed out where short
    gt, m = ficha["gancho_total"], margin
    for which, pname, key, ease in (("frente", "Dianteiro_", "gancho_frente", gt["folga_frente_cm"]),
                                    ("costas", "Traseiro_", "gancho_costas", gt["folga_costas_cm"])):
        for s in ("L", "R"):
            p = pieces[pname + s]
            ce = "inseam" if pname == "Dianteiro_" else "crotch"
            other = "hem" if pname == "Dianteiro_" else "inseam"
            want = body[key] + ease - (A.BAND_HEIGHT_CM - 2 * m)
            short = want - L(A.edge(p, "crotch"))
            if short <= 0:
                continue
            def f(e, p0=p):
                q = copy.deepcopy(p0)
                move(q, {ce: (outward(q, ce) * e, 0.0), other: (outward(q, other) * e, 0.0)})
                return L(A.edge(q, "crotch")) - want
            e = bisect(f, 0.0, 15.0)
            move(p, {ce: (outward(p, ce) * e, 0.0), other: (outward(p, other) * e, 0.0)})
            if s == "L":
                log.append("Gancho %s: faltavam %.1f cm para o corpo (%.1f) + folga %.0f; bico do gancho %+.2f cm"
                           % (which, short, body[key], ease, e))
    # 5. thigh
    need = body["thigh"] + ficha["coxa"]["folga_minima_cm"]
    for s in ("L", "R"):
        short = need - leg_opening(pieces, s)
        if short > 0:
            f, b = pieces["Dianteiro_" + s], pieces["Traseiro_" + s]
            move(f, {"hem": (outward(f, "hem") * short / 2, 0.0)})
            move(b, {"inseam": (outward(b, "inseam") * short / 2, 0.0)})
        if s == "L":
            log.append("Coxa %.1f + folga %.0f = %.1f; boca da perna %.1f -> %s"
                       % (body["thigh"], ficha["coxa"]["folga_minima_cm"], need, leg_opening(pieces, s) - max(short, 0),
                          ("alargada %+.1f na entreperna" % short) if short > 0 else "basta"))
    return {"diferencas": {"quadril": dH, "gancho": dR}}


def add_band(pieces, waist_cm):
    n = A.ELASTIC * waist_cm
    pieces["Cos_F"] = A.band(False, n, A.band_parts(pieces, False))
    pieces["Cos_B"] = A.band(True, n, A.band_parts(pieces, True))
    return n


MIN_EASE_CM = 0.1     # Rafael 2026-12-07: at least 1 mm of ease everywhere, the elastic included
EASE_CHECK_CM = 1.0   # under this, the sheet flags the ease, unless the garment is marked tight (`justa`)
BAND_SEQUENCE = [("Dianteiro_R", "waist"), ("Lateral_R", "waist_front"), ("Lateral_R", "waist_back"), ("Traseiro_R", "waist"),
                 ("Traseiro_L", "waist"), ("Lateral_L", "waist_back"), ("Lateral_L", "waist_front"), ("Dianteiro_L", "waist")]


def shell_waist(pieces, margin):
    """The shell's finished waist: every piece's waist edge less its seam allowances (the side strip's waist is two
    edges, an allowance at each end)."""
    w = sum(L(A.edge(pieces[k], e)) - 2 * margin for k, e in (("Dianteiro_L", "waist"), ("Dianteiro_R", "waist"),
                                                              ("Traseiro_L", "waist"), ("Traseiro_R", "waist")))
    return w + sum(L(A.edge(pieces[k], "waist_back")) + L(A.edge(pieces[k], "waist_front")) - 2 * margin
                   for k in ("Lateral_L", "Lateral_R"))


def fit_waistband(pieces, girth_cm, margin):
    """The waistband fitted to the body, always (Rafael 2026-12-07: "acertar o cos sempre"): the elastic at the body's
    girth on the waistband line + MIN_EASE_CM, never a squeeze; the rib band as long as the shell's finished waist,
    so gathers come from more band fabric than waist, never from a smaller waist; the marks on the band where each
    shell seam meets it, from the centre front."""
    shell = shell_waist(pieces, margin)
    elastic = girth_cm + MIN_EASE_CM
    rib = max(shell, elastic)
    acc, marks = 0.0, []
    for k, e in BAND_SEQUENCE:
        acc += (L(A.edge(pieces[k], e)) - (2 * margin if not k.startswith("Lateral") else margin)) * rib / shell
        marks.append((k, e, acc))
    return {"cintura_pecas": shell, "elastico": elastic, "ribana": rib, "franzido": rib / elastic, "piques_cos": marks,
            "cos": {"comprimento": rib + 2 * margin, "altura": 2 * A.BAND_HEIGHT_CM}}


def ease_flag(body_cm, garment_cm, tight=False, rule=False):
    """The ease of one measure and its flag: 'erro' under MIN_EASE_CM always; 'aviso' under EASE_CHECK_CM unless the
    garment is tight or the measure's ease is set by a rule (the elastic)."""
    ease = garment_cm - body_cm
    if ease < MIN_EASE_CM - 1e-9:
        return ease, "erro"
    if ease < EASE_CHECK_CM and not tight and not rule:
        return ease, "aviso"
    return ease, ""


def seam_match(before, after, seams, tol=0.1):
    """Each seam's two edges against the source pattern's: the difference between them must not change by more than
    tol cm (ARD-031's own back side seam is 0.6 cm longer on the strip, at the waist end)."""
    rows = []
    for r in seam_report(before, after, seams):
        r["ok"] = abs(r["mudou_a_diferenca_cm"]) <= tol
        rows.append(r)
    return rows


def notch_match(before, after, notches, pairs, tol=0.1):
    """Notches that must meet: [(piece_a, piece_b)], each with one notch on the seam's edge, given as
    {piece: [(edge, cm from the waist, from_start)]}; compared from the hem end, where the edges start together.
    Like seam_match, against the source pattern: the alteration must not move them apart by more than tol cm (in
    ARD-031 they already miss by 0.3 cm in sizes M, G and GG as read from the .plt; they meet in P)."""
    rows = []
    for a, b in pairs:
        (ea, da, _), (eb, db, _) = notches[a][0], notches[b][0]
        d0 = (L(A.edge(before[a], ea)) - da) - (L(A.edge(before[b], eb)) - db)
        ha, hb = L(A.edge(after[a], ea)) - da, L(A.edge(after[b], eb)) - db
        rows.append({"costura": "%s.%s + %s.%s" % (a, ea, b, eb), "da_barra_cm": [round(ha, 2), round(hb, 2)],
                     "diferenca_na_origem_cm": round(d0, 2), "diferenca_cm": round(ha - hb, 2),
                     "ok": abs((ha - hb) - d0) <= tol})
    return rows


# ---------------------------------------------------------------- checks

def seam_report(before, after, seams, gathered=()):
    rows = []
    for pa, ea, pb, eb, _ in seams:
        if pa not in after or pb not in after:
            continue
        a0, b0 = L(A.edge(before[pa], ea)), L(A.edge(before[pb], eb))
        a1, b1 = L(A.edge(after[pa], ea)), L(A.edge(after[pb], eb))
        rows.append({"costura": "%s.%s + %s.%s" % (pa, ea, pb, eb), "antes": [round(a0, 1), round(b0, 1)],
                     "depois": [round(a1, 1), round(b1, 1)], "mudou_a_diferenca_cm": round((a1 - b1) - (a0 - b0), 2),
                     "franzida": any(pa.startswith(g) or pb.startswith(g) for g in gathered)})
    return rows


def run(shorts_zip, jacket_zip, medidas, quadril):
    abnt = json.load(open(os.path.join(HERE, "abnt_base.json")))
    fichas = json.load(open(os.path.join(HERE, "fichas_ard.json")))
    body = dict(medidas["medidas_cm"])
    body.update(medidas["novas_cm"])
    out = {"personagem": medidas["personagem"], "corpo_cm": body}
    # jacket
    fj = fichas["casaco_ARD030"]
    sj = nearest_size(abnt, "bust", body["bust"])
    (jk, jseams), _ = A.load(shorts_zip, jacket_zip, sj)
    orig = copy.deepcopy(jk)
    log = ["Casaco: tamanho base %s pelo busto (corpo %.1f; base ABNT %.1f)" % (sj, body["bust"], base_body(abnt, sj)["bust"])]
    info = alter_jacket(jk, body, base_body(abnt, sj), fj, log)
    out["casaco"] = {"tamanho_base": sj, "corpo_base": base_body(abnt, sj), "log": log, "diferencas": info["diferencas"],
                     "original": orig, "ajustado": jk, "costuras": jseams, "conferencia_costuras": seam_report(orig, jk, jseams),
                     "folga_cava_cm": {"cava_do_molde": round(armhole(jk, "L"), 1), "contorno_de_cava_do_corpo": body["contorno_cava"]}}
    # shorts
    fs = fichas["shorts_ARD031"]
    ss = nearest_size(abnt, "hip", body["hip"])
    _, (sh, sseams) = A.load(shorts_zip, jacket_zip, ss)
    base = base_body(abnt, ss)
    orig = copy.deepcopy(sh)
    add_band(orig, base["waist"])
    log = ["Shorts: tamanho base %s pelo quadril (corpo %.1f; base ABNT %.1f)" % (ss, body["hip"], base["hip"])]
    hip_line = hip_line_on_pieces(quadril["linha_do_quadril"]["abaixo_da_cintura_cm"], 0.0, fs["margem_de_costura_cm"])
    info = alter_shorts(sh, body, base, fs, log, fs["margem_de_costura_cm"], hip_line)
    n = add_band(sh, body["waist"])
    log.append("Cos: %.1f cm (0.92 x cintura %.1f)" % (n, body["waist"]))
    m = fs["margem_de_costura_cm"]
    cf = L(A.edge(sh["Dianteiro_L"], "crotch")) + A.BAND_HEIGHT_CM - 2 * m
    cb = L(A.edge(sh["Traseiro_L"], "crotch")) + A.BAND_HEIGHT_CM - 2 * m
    out["shorts"] = {"tamanho_base": ss, "corpo_base": base, "log": log, "diferencas": info["diferencas"],
                     "original": orig, "ajustado": sh, "costuras": sseams, "conferencia_costuras": seam_report(orig, sh, sseams, fs["franzidas"]),
                     "gancho_do_shorts_contra_o_corpo_cm": {"frente": [round(cf, 1), body["gancho_frente"]],
                                                            "costas": [round(cb, 1), body["gancho_costas"]]}}
    return out


if __name__ == "__main__":
    shorts_zip, jacket_zip, medidas_path, quadril_path, out_path = sys.argv[1:6]
    res = run(shorts_zip, jacket_zip, json.load(open(medidas_path)), json.load(open(quadril_path)))
    json.dump(res, open(out_path, "w"), indent=1, ensure_ascii=False)
    for g in ("casaco", "shorts"):
        print("\n".join(res[g]["log"]))
        bad = [r for r in res[g]["conferencia_costuras"] if abs(r["mudou_a_diferenca_cm"]) > 0.3 and not r["franzida"]]
        print("costuras que mudaram a diferenca > 0.3 cm (fora as franzidas):", len(bad))
        for r in bad:
            print("   ", r["costura"], r["antes"], "->", r["depois"], r["mudou_a_diferenca_cm"])
    print("cava:", res["casaco"]["folga_cava_cm"], "| gancho:", res["shorts"]["gancho_do_shorts_contra_o_corpo_cm"])
