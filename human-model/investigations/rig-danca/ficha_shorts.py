"""The ARD-031 shorts made to a character's measure and drawn as a technical sheet (Rafael 2026-12-07, answers to
draft 1 of montagem_shorts_ARD031.md). Plain Python, no Blender, no plotting library: the sheet is HTML with SVG.

    python3 human-model/investigations/rig-danca/ficha_shorts.py SHORTS_ZIP MEDIDAS.json LINHA_COS.json QUADRIL.json OUT_DIR
        [--cos-abaixo CM] [--barra CM] [--amarracao CM] [--tamanho P|M|G|GG] [--linhas NAME_linhas_shorts.json]

MEDIDAS.json is medir_extra.py's output, LINHA_COS.json medir_linha_cos.py's (the body measured from a lowered line),
QUADRIL.json medir_quadril.py's (the hip line, where the hip difference is shared among the pieces), --linhas
medir_linhas_shorts.py's (the largest girth, when fichas_ard.json picks the size by it: sheet v4,
Rafael 2026-12-08; measured only down to the hip: sheet v5).
Writes OUT_DIR/ficha_tecnica_shorts.html (front, back and side flats, the source pattern and the altered one, one
colour per piece) and OUT_DIR/molde_shorts.json (every piece, original and altered, with its notches).

Rafael's rules applied here (2026-12-07):
- the pattern's size and its alteration follow molde_ajuste.py (size by the fullest glute girth, fichas_ard.json's
  rules); the hip difference is shared by every piece, by its width at the hip line (sheet v3);
- low rise: the waistband's top sits --cos-abaixo cm under the natural waist; the body's crotch lengths and the
  seated rise are measured from that line;
- the crotch is altered to fit (molde_ajuste.py lengthens where short; here the rise also shortens where long);
- the waistband is invented from the body: the elastic at the body's girth on the waistband line + 1 mm (no
  squeeze), the rib band as long as the shell's finished waist, so the rib gathers on the elastic (more fabric than
  waist, never less waist);
- one waistband seam, at the centre front for this garment (a parameter);
- a folded hem (two layers) added under every leg piece;
- a bias tie over the waistband at the centre front, ends of --amarracao cm;
- every ease at least 1 mm; the check table flags ease under 1 cm unless the garment is `justa` (fichas_ard.json),
  and checks that every seam keeps the source pattern's difference and the notches meet (sheet v3).
"""
import argparse, copy, html, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import molde_ard as A
import molde_ajuste as J

L = A.length
# Notches of ARD-031.plt, by path index per size (read 2026-12-07: 0.5 cm strokes on the outline; the four sizes are
# nested in the file, so the side strip's four notches lie on one shared edge and are told apart by size order).
NOTCH_PATHS = {"Traseiro": ("side", {"P": 26, "M": 49, "G": 27, "GG": 28}),
               "Lateral": ("back", {"P": 53, "M": 75, "G": 54, "GG": 55})}
PT = {"side": "lateral", "waist": "cintura", "crotch": "gancho", "inseam": "entreperna", "hem": "barra",
      "back": "costas", "front": "frente", "waist_back": "cintura (costas)", "waist_front": "cintura (frente)"}
NAMES = {"Dianteiro_R": "Dianteiro D", "Dianteiro_L": "Dianteiro E", "Traseiro_R": "Traseiro D",
         "Traseiro_L": "Traseiro E", "Lateral_R": "Lateral D", "Lateral_L": "Lateral E", "Cos": "Cós (ribana)",
         "Elastico": "Elástico 4 cm", "Amarracao": "Amarração (viés)"}
COLOR = {"Dianteiro_R": "#2f6fd6", "Dianteiro_L": "#33b3a6", "Traseiro_R": "#d6532f", "Traseiro_L": "#e0a31f",
         "Lateral_R": "#8e44c9", "Lateral_L": "#d23f93", "Cos": "#5c8a2e", "Elastico": "#777777", "Amarracao": "#222222"}


# ---------------------------------------------------------------- geometry helpers

def arc_point(pts, s):
    """Point and unit tangent at arc length s along pts."""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        if acc + seg >= s or b is pts[-1]:
            t = 0.0 if seg == 0 else max(0.0, min(1.0, (s - acc) / seg))
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((b[0] - a[0]) / (seg or 1), (b[1] - a[1]) / (seg or 1))
        acc += seg
    return pts[-1], (0.0, 1.0)


def arc_of(pts, q):
    """Arc length along pts of the point nearest q, and its distance."""
    best, acc = None, 0.0
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2)) if l2 else 0.0
        d = math.dist(q, (a[0] + dx * t, a[1] + dy * t))
        if best is None or d < best[0]:
            best = (d, acc + t * math.sqrt(l2))
        acc += math.sqrt(l2)
    return best[1], best[0]


def area_sign(piece):
    p = A.outline(piece)
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


width_at = J.width_at


# ---------------------------------------------------------------- the notches

def read_notches(plt_paths, specs, size):
    """{piece: [(edge, arc length from the edge's start)]} for this size, in the built (upright) frame."""
    out = {}
    for kind, (edge, by_size) in NOTCH_PATHS.items():
        for name, spec in specs.items():
            if not name.startswith(kind):
                continue
            poly = plt_paths[spec["poly"][A.SIZES.index(size)]]
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            tf = A.TF[spec["tf"]]
            q = tf(plt_paths[by_size[size]][0][0] - cx, plt_paths[by_size[size]][0][1] - cy)
            piece = A.build(plt_paths, spec, size)
            s, d = arc_of(A.edge(piece, edge), q)
            if d > 0.05:
                raise RuntimeError("notch of %s %s is %.2f cm off its edge" % (name, size, d))
            out.setdefault(name, []).append((edge, s))
    return out


def notches_from_waist(piece, notches):
    """Each notch as its distance from the waist end of its edge (what survives the alteration: the rise is
    changed on a line under the notches)."""
    res = []
    for edge, s in notches:
        pts = A.edge(piece, edge)
        w = J.top_y(piece)
        from_start = abs(pts[0][1] - w) < abs(pts[-1][1] - w)
        res.append((edge, s if from_start else L(pts) - s, from_start))
    return res


def place_notch(piece, edge, d_waist, from_start):
    pts = A.edge(piece, edge)
    s = d_waist if from_start else L(pts) - d_waist
    return arc_point(pts, s)


# ---------------------------------------------------------------- alterations not in molde_ajuste.py

def fit_rise(pieces, body, ficha, margin, log):
    """molde_ajuste.alter_shorts lengthens the crotch where short only; for a low rise the pattern can be long.
    Shorten (or lengthen) every piece on the line halfway to the crotch so the seated rise from the waistband line
    is the body's + folga_gancho_cm."""
    g = ficha["gancho"]["folga_gancho_cm"]
    have = J.garment_rise(pieces, margin)
    d = body["gancho_sentado"] + g - have
    drop = J.top_y(pieces["Dianteiro_L"]) - J.crotch_point(pieces, "Dianteiro_L")[1]
    for p in pieces.values():
        J.lengthen(p, J.top_y(p) - drop / 2, d, keep="top")
    log.append("Altura do gancho (sentado, da linha do cós): corpo %.1f + folga %.1f; molde tinha %.1f -> %+.1f cm numa linha %.1f cm abaixo da cintura das peças"
               % (body["gancho_sentado"], g, have, d, drop / 2))
    return d


def crotch_seams(pieces, margin):
    cf = L(A.edge(pieces["Dianteiro_L"], "crotch")) + A.BAND_HEIGHT_CM - 2 * margin
    cb = L(A.edge(pieces["Traseiro_L"], "crotch")) + A.BAND_HEIGHT_CM - 2 * margin
    return cf, cb


def add_hem(piece, d):
    """Fold-up hem: the hem edge moved d cm out (away from the waist), its neighbours extended straight."""
    names = [n for n, _ in piece["edges"]]
    k = names.index("hem")
    hem = piece["edges"][k][1]
    (x0, y0), (x1, y1) = hem[0], hem[-1]
    c = math.dist(hem[0], hem[-1])
    nx, ny = (y1 - y0) / c, -(x1 - x0) / c          # a normal of the chord
    mid = ((x0 + x1) / 2, (y0 + y1) / 2)
    cen = A.outline(piece)
    cx, cy = sum(p[0] for p in cen) / len(cen), sum(p[1] for p in cen) / len(cen)
    if (mid[0] - cx) * nx + (mid[1] - cy) * ny < 0:
        nx, ny = -nx, -ny
    new = [(x + nx * d, y + ny * d) for x, y in hem]
    prev_name, prev = piece["edges"][k - 1]
    nxt_name, nxt = piece["edges"][(k + 1) % len(names)]
    piece["edges"][k - 1] = (prev_name, prev + [new[0]])
    piece["edges"][k] = ("hem", new)
    piece["edges"][(k + 1) % len(names)] = (nxt_name, [new[-1]] + nxt)
    return hem       # the fold line


# ---------------------------------------------------------------- run

def medida_do_tamanho(fs, body, linhas):
    """The measure that picks the size and gives the hip difference (fichas_ard.json medida_que_escolhe_o_tamanho):
    "hip", the glute girth (sheet v3), or "maior_volta_com_folga" (Rafael 2026-12-08), the largest trunk girth from
    the band seam down to the hip (medir_linhas_shorts.py; sheet v5, down to where the legs part in v4) plus the
    clearance round it. Returns (cm, label, depth under the band
    seam or None)."""
    rule = fs.get("medida_que_escolhe_o_tamanho", "hip")
    if rule == "hip":
        return body["hip"], "quadril (volta dos glúteos)", None
    if rule != "maior_volta_com_folga":
        raise SystemExit("medida_que_escolhe_o_tamanho = %r is not known" % rule)
    if linhas is None:
        raise SystemExit("the size rule maior_volta_com_folga needs --linhas (medir_linhas_shorts.py's NAME_linhas_shorts.json)")
    folga = 2 * math.pi * fs["vestir"]["folga_pele_mm"] / 10.0
    ate = " até o quadril" if linhas.get("maior_volta_ate") == "quadril" else ""
    return (linhas["maior_volta_cm"] + folga, "maior volta%s %.1f + folga da pele %.1f" % (ate, linhas["maior_volta_cm"], folga),
            linhas["maior_volta_abaixo_da_costura_do_cos_cm"])


def run(shorts_zip, medidas, linha, quadril, cos_abaixo, barra, amarracao, tamanho=None, linhas=None):
    abnt = json.load(open(os.path.join(HERE, "abnt_base.json")))
    fs = json.load(open(os.path.join(HERE, "fichas_ard.json")))["shorts_ARD031"]
    m = fs["margem_de_costura_cm"]
    body = dict(medidas["medidas_cm"])
    body.update(medidas["novas_cm"])
    row = linha["por_cm_abaixo_da_cintura"][str(int(cos_abaixo))]
    if "erro_gancho" in row:
        raise SystemExit("medir_linha_cos.py could not measure the crotch %d cm under the waist" % cos_abaixo)
    line = dict(body, gancho_frente=row["gancho_frente"], gancho_costas=row["gancho_costas"],
                gancho_sentado=body["gancho_sentado"] - cos_abaixo)
    medida, rotulo, prof = medida_do_tamanho(fs, body, linhas)
    size = tamanho or J.nearest_size(abnt, "hip", medida)
    base = J.base_body(abnt, size)
    paths = A.read_plt(shorts_zip)
    specs, seams = A.shorts_specs()
    orig = {k: A.build(paths, v, size) for k, v in specs.items()}
    notch_src = read_notches(paths, specs, size)
    notch_w = {k: notches_from_waist(orig[k], v) for k, v in notch_src.items()}
    sh = copy.deepcopy(orig)
    log = ["Tamanho base %s pela %s = %.1f (corpo base ABNT do %s: quadril %.1f)%s"
           % (size, rotulo, medida, size, base["hip"], " (escolhido à mão)" if tamanho else "")]
    hip_line = J.hip_line_on_pieces(quadril["linha_do_quadril"]["abaixo_da_cintura_cm"], cos_abaixo, m)
    floor = None
    if linhas and fs.get("quadril_na_cintura") == "afunila":  # the taper stops where the body would be squeezed
        floor = (linhas["linhas"]["costura_do_cos"]["comprimento_cm"] + 2 * math.pi * fs["vestir"]["folga_pele_mm"] / 10.0
                 + J.MIN_EASE_CM)
    J.alter_shorts(sh, line, base, fs, log, m, hip_line, medida=medida, waist_floor_cm=floor)
    # molde_ajuste's rise rule reads the seated rise against the base body's; with the waistband lowered it is
    # read again against this body from the waistband line, both ways
    fit_rise(sh, line, fs, m, log)
    # the crotch seams: at least the body's + ease (the push in molde_ajuste step 4 again, after the rise moved)
    gt = fs["gancho_total"]
    for which, pname, key, ease in (("frente", "Dianteiro_", "gancho_frente", gt["folga_frente_cm"]),
                                    ("costas", "Traseiro_", "gancho_costas", gt["folga_costas_cm"])):
        want = line[key] + ease - (A.BAND_HEIGHT_CM - 2 * m)
        for s in ("L", "R"):
            p = sh[pname + s]
            short = want - L(A.edge(p, "crotch"))
            if short <= 0.05:
                continue
            ce = "inseam" if pname == "Dianteiro_" else "crotch"
            other = "hem" if pname == "Dianteiro_" else "inseam"
            def f(e, p0=p):
                q = copy.deepcopy(p0)
                J.move(q, {ce: (J.outward(q, ce) * e, 0.0), other: (J.outward(q, other) * e, 0.0)})
                return L(A.edge(q, "crotch")) - want
            e = J.bisect(f, 0.0, 15.0)
            J.move(p, {ce: (J.outward(p, ce) * e, 0.0), other: (J.outward(p, other) * e, 0.0)})
            if s == "L":
                log.append("Gancho %s depois da altura: faltavam %.1f cm (corpo %.1f + folga %.0f); bico do gancho %+.2f cm"
                           % (which, short, line[key], ease, e))
    cf, cb = crotch_seams(sh, m)
    # finished measures, before the hem is added
    hem_open = {s: sum(L(A.edge(sh[n + s], "hem")) - 2 * m for n in ("Dianteiro_", "Traseiro_", "Lateral_")) for s in ("L", "R")}
    hem_open_orig = sum(L(A.edge(orig[n + "L"], "hem")) - 2 * m for n in ("Dianteiro_", "Traseiro_", "Lateral_"))
    # hip of the shorts at the body's hip line: hip_height under the waist = (hip_height - cos_abaixo) under the
    # waistband's top; the shell starts (band - margin) under that, plus its own top margin
    y_down = body["hip_height"] - cos_abaixo - (A.BAND_HEIGHT_CM - m) + m
    # measured from the top of each piece's side seam (molde_ajuste.side_top_y), not its highest point
    hip_g = 2 * sum(J.width_under_side_top(sh[k], k, y_down) - 2 * m for k in ("Dianteiro_L", "Traseiro_L", "Lateral_L"))
    hip_line_g = 2 * sum(J.width_under_side_top(sh[k], k, hip_line) - 2 * m for k in ("Dianteiro_L", "Traseiro_L", "Lateral_L"))
    seam_rows = J.seam_match(orig, sh, seams)
    notch_rows = J.notch_match(orig, sh, notch_w, [("Traseiro_L", "Lateral_L"), ("Traseiro_R", "Lateral_R")])
    side_len = L(A.edge(sh["Dianteiro_L"], "side")) - m
    inseam_len = L(A.edge(sh["Dianteiro_L"], "inseam")) - m
    fold = {k: add_hem(p, barra) for k, p in sh.items()}
    # waistband (a fixed step of the alteration: molde_ajuste.fit_waistband), elastic, tie
    wb = J.fit_waistband(sh, row["contorno"], m)
    elastic, rib, band_cut, gather, band_marks, shell_waist = (wb["elastico"], wb["ribana"], wb["cos"], wb["franzido"],
                                                               wb["piques_cos"], wb["cintura_pecas"])
    tie = {"comprimento": 2 * amarracao + 12.0, "largura_pronta": 1.0, "largura_corte": 4.0}
    # notches on the altered pieces, and on the waistband where each shell seam meets it (from the centre front)
    notch_pts = {}
    for k, lst in notch_w.items():
        notch_pts[k] = [(e, place_notch(sh[k], e, d, fs_)) for e, d, fs_ in lst]
    notch_orig = {k: [(e, place_notch(orig[k], e, d, fs_)) for e, d, fs_ in lst] for k, lst in notch_w.items()}
    log.append("Cós de ribana: %.1f cm pronto (= cintura pronta das peças), corte %.1f x %.0f; elástico %.1f cm (contorno do corpo %.1f na linha do cós + 1 mm); a ribana franze %.2fx sobre o elástico"
               % (rib, band_cut["comprimento"], band_cut["altura"], elastic, row["contorno"], gather))
    log.append("Barra dobrada: +%.1f cm em todas as peças da perna (duas camadas)" % barra)
    log.append("Amarração: viés de %.0f cm (pontas de %.0f cm + nó)" % (tie["comprimento"], amarracao))
    check = {
        "linha_do_cos_cm_abaixo_da_cintura": cos_abaixo,
        "contorno_na_linha_do_cos": [row["contorno"], round(elastic, 2)],
        "gancho_frente": [row["gancho_frente"], round(cf, 1)],
        "gancho_costas": [row["gancho_costas"], round(cb, 1)],
        "gancho_total": [round(row["gancho_frente"] + row["gancho_costas"], 1), round(cf + cb, 1)],
        "quadril": [body["hip"], round(hip_g, 1)],
        **({"maior_volta_com_folga": [round(medida, 1), round(2 * sum(J.width_under_side_top(sh[k], k, prof + m) - 2 * m
                                                                      for k in ("Dianteiro_L", "Traseiro_L", "Lateral_L")), 1)]}
           if prof is not None else {}),
        "linha_do_quadril": [quadril["linha_do_quadril"]["contorno_cm"], round(hip_line_g, 1)],
        "boca_da_perna_coxa": [body["thigh"], round(hem_open["L"], 1)],
    }
    tight = bool(fs.get("justa", False))
    ease = {k: J.ease_flag(a, b, tight, rule=(k == "contorno_na_linha_do_cos"))
            for k, v in check.items() if isinstance(v, list) for a, b in [v]}
    return {"personagem": medidas["personagem"], "justa": tight, "folgas": ease, "conferencia_costuras": seam_rows,
            "conferencia_piques": notch_rows, "linha_do_quadril_cm_abaixo_da_cintura": quadril["linha_do_quadril"]["abaixo_da_cintura_cm"],
            "maior_volta_ate": (linhas or {}).get("maior_volta_ate"), "quadril_na_cintura": fs.get("quadril_na_cintura"),
            "tamanho": size, "corpo": body, "linha": row, "log": log, "original": orig, "ajustado": sh, "dobra_da_barra": fold,
            "piques_ajustado": notch_pts, "piques_original": notch_orig, "piques_cos": band_marks, "costuras": seams,
            "cos": band_cut, "elastico": elastic, "ribana": rib, "franzido": gather, "amarracao": tie,
            "conferencia": check, "comprimento_lateral_pronto": side_len, "entreperna_pronta": inseam_len,
            "boca_original": hem_open_orig, "cintura_pecas": shell_waist,
            "parametros": {"cos_abaixo_da_cintura_cm": cos_abaixo, "barra_cm": barra, "amarracao_ponta_cm": amarracao,
                           "costura_do_cos": "centro da frente", "margem_cm": m, "altura_cos_visivel_cm": A.BAND_HEIGHT_CM - m}}


# ---------------------------------------------------------------- drawing

def svg_poly(pts, fill, stroke, sw=1.2, op=0.45, dash=None, sc=1.0, ox=0.0, oy=0.0):
    d = " ".join("%.1f,%.1f" % (ox + x * sc, oy - y * sc) for x, y in pts)
    da = ' stroke-dasharray="%s"' % dash if dash else ""
    return '<polygon points="%s" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-width="%.1f"%s/>' % (d, fill, op, stroke, sw, da)


def svg_line(pts, stroke, sw=1.0, dash=None, sc=1.0, ox=0.0, oy=0.0):
    d = " ".join("%.1f,%.1f" % (ox + x * sc, oy - y * sc) for x, y in pts)
    da = ' stroke-dasharray="%s"' % dash if dash else ""
    return '<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"%s/>' % (d, stroke, sw, da)


def svg_text(x, y, s, size=11, anchor="middle", color="#111", weight="normal"):
    return '<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" fill="%s" font-weight="%s" font-family="Arial, sans-serif">%s</text>' % (
        x, y, size, anchor, color, weight, html.escape(s))


def circle_meet(c0, r0, c1, r1, pick_right=True):
    d = math.dist(c0, c1)
    if d > r0 + r1 or d < abs(r0 - r1) or d == 0:
        return None
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    xm, ym = c0[0] + a * (c1[0] - c0[0]) / d, c0[1] + a * (c1[1] - c0[1]) / d
    p1 = (xm + h * (c1[1] - c0[1]) / d, ym - h * (c1[0] - c0[0]) / d)
    p2 = (xm - h * (c1[1] - c0[1]) / d, ym + h * (c1[0] - c0[0]) / d)
    return max((p1, p2), key=lambda p: p[0]) if pick_right else min((p1, p2), key=lambda p: p[0])


def flat_leg(r, front):
    """One leg of a flat (schematic) view, the leg to +x, centre at x = 0, waistband top at y = 0, in cm.
    Returns the piece polygon, the strip polygon, the hem line and helpers."""
    m = r["parametros"]["margem_cm"]
    sh = r["ajustado"]
    bh = r["parametros"]["altura_cos_visivel_cm"]
    Wc = r["elastico"] / 4                     # half the front (or back) at the gathered waistband, per leg
    k = "Dianteiro_L" if front else "Traseiro_L"
    lat = sh["Lateral_L"]
    lat_top = (L(A.edge(lat, "waist_front")) if front else L(A.edge(lat, "waist_back"))) - m
    own_top = L(A.edge(sh[k], "waist")) - 2 * m
    strip_top = Wc * lat_top / (lat_top + own_top)
    rise_v = J.top_y(sh["Dianteiro_L"]) - J.crotch_point(sh, "Dianteiro_L")[1] - m
    fold = r["dobra_da_barra"]
    hem_own = L(fold[k]) - 2 * m
    hem_strip = (L(fold["Lateral_L"]) - 2 * m) / 2
    Hw = hem_own + hem_strip
    Ls = r["comprimento_lateral_pronto"]
    li = r["entreperna_pronta"]
    T = (Wc, -bh)
    C = (0.0, -bh - rise_v)
    th = math.radians(22)
    I = (li * math.sin(th), C[1] - li * math.cos(th))
    O = circle_meet(T, Ls, I, Hw) or (T[0] + 4, T[1] - Ls)
    t = hem_strip / Hw
    Hs = (O[0] + (I[0] - O[0]) * t, O[1] + (I[1] - O[1]) * t)
    S0 = (T[0] - strip_top, T[1])
    piece = [(0.0, -bh), S0, Hs, I, C]
    strip = [S0, T, O, Hs]
    return {"piece": piece, "strip": strip, "hem": (I, O), "T": T, "C": C, "Wc": Wc, "bh": bh, "S0": S0, "Hs": Hs, "O": O, "I": I}


def flat_view(r, front, ox, oy, sc, title):
    out = []
    g = flat_leg(r, True)          # a flat's back has the front's outline; only the seams and pieces differ
    if not front:
        gb = flat_leg(r, False)
        t = (gb["S0"][0] - gb["T"][0]) / (g["S0"][0] - g["T"][0]) if g["S0"][0] != g["T"][0] else 1.0
        strip_w = (g["T"][0] - g["S0"][0]) * t
        hem_t = math.dist(gb["O"], gb["Hs"]) / math.dist(gb["O"], gb["I"]) * math.dist(g["O"], g["I"])
        S0 = (g["T"][0] - strip_w, g["T"][1])
        u = ((g["I"][0] - g["O"][0]) / math.dist(g["O"], g["I"]), (g["I"][1] - g["O"][1]) / math.dist(g["O"], g["I"]))
        Hs = (g["O"][0] + u[0] * hem_t, g["O"][1] + u[1] * hem_t)
        g = dict(g, S0=S0, Hs=Hs, piece=[(0.0, -g["bh"]), S0, Hs, g["I"], g["C"]], strip=[S0, g["T"], g["O"], Hs])
    bh = g["bh"]
    barra = r["parametros"]["barra_cm"]
    # character's left is +x of the body; seen from the front it is on the viewer's right, from the back on the left
    legs = [("L", 1), ("R", -1)] if front else [("L", -1), ("R", 1)]
    for side, sx in legs:
        k = ("Dianteiro_" if front else "Traseiro_") + side
        f = lambda pts: [(sx * x, y) for x, y in pts]
        out.append(svg_poly(f(g["piece"]), COLOR[k], COLOR[k], 1.4, 0.55, sc=sc, ox=ox, oy=oy))
        out.append(svg_poly(f(g["strip"]), COLOR["Lateral_" + side], COLOR["Lateral_" + side], 1.4, 0.6, sc=sc, ox=ox, oy=oy))
        I, O = g["I"], g["O"]
        along = lambda a, b, d: (a[0] + (b[0] - a[0]) * d / math.dist(a, b), a[1] + (b[1] - a[1]) * d / math.dist(a, b))
        out.append(svg_line(f([along(I, g["C"], barra), along(O, g["T"], barra)]), "#111", 0.9, "3,2", sc=sc, ox=ox, oy=oy))  # hem stitch
        for a, b in ((g["S0"], g["Hs"]), (g["T"], g["O"])):                                       # bias on the strip seams
            out.append(svg_line(f([(a[0] - 0.35, a[1]), (b[0] - 0.35, b[1])]), "#111", 0.7, "2,2", sc=sc, ox=ox, oy=oy))
        cx = sum(p[0] for p in g["piece"]) / 5
        cy = sum(p[1] for p in g["piece"]) / 5
        out.append(svg_text(ox + sx * cx * sc, oy - cy * sc, NAMES[k], 11, "middle", "#000", "bold"))
    # waistband, gathered
    W = g["Wc"]
    out.append(svg_poly([(-W, 0), (W, 0), (W, -bh), (-W, -bh)], COLOR["Cos"], COLOR["Cos"], 1.4, 0.6, sc=sc, ox=ox, oy=oy))
    n = 36
    for i in range(1, n):
        x = -W + 2 * W * i / n
        out.append(svg_line([(x, -0.3), (x, -bh + 0.3)], "#2d4a14", 0.6, sc=sc, ox=ox, oy=oy))
    for i in range(1, 18):                                                                       # gathers under the band
        x = -W + 2 * W * i / 18
        out.append(svg_line([(x, -bh), (x + 0.2, -bh - 1.6)], "#333", 0.6, sc=sc, ox=ox, oy=oy))
    out.append(svg_text(ox, oy - (-bh / 2) * sc + 4, "Cós", 10, "middle", "#fff", "bold"))
    if front:
        out.append(svg_line([(0, 0), (0, -bh)], "#000", 1.6, sc=sc, ox=ox, oy=oy))            # the band's seam
        ends = r["parametros"]["amarracao_ponta_cm"]
        knot = (0.0, -bh / 2)
        for dx in (-1.6, 1.4):
            out.append(svg_line([knot, (dx * 0.6, -bh - ends * 0.5), (dx, -bh / 2 - ends)], COLOR["Amarracao"], 2.2, sc=sc, ox=ox, oy=oy))
        for dx in (-1, 1):
            out.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="#222" stroke-width="2"/>' % (
                ox + dx * 1.6 * sc, oy + bh / 2 * sc, 1.6 * sc, 1.0 * sc))
    else:
        out.append(svg_line([(0, 0.4), (0, -0.4)], "#000", 1.6, sc=sc, ox=ox, oy=oy))          # centre back notch
    out.append(svg_line([(0, -bh), g["C"]], "#000", 1.2, sc=sc, ox=ox, oy=oy))
    low = max(-p[1] for p in g["piece"] + g["strip"])
    out.append(svg_text(ox, oy + (low + 4) * sc + 6, title, 14, "middle", "#000", "bold"))
    return "\n".join(out)


def side_view(r, ox, oy, sc):
    out = []
    m = r["parametros"]["margem_cm"]
    sh = r["ajustado"]
    bh = r["parametros"]["altura_cos_visivel_cm"]
    fold = r["dobra_da_barra"]
    Ls = r["comprimento_lateral_pronto"]
    lat_top = L(A.edge(sh["Lateral_R"], "waist_front")) + L(A.edge(sh["Lateral_R"], "waist_back")) - 2 * m
    st = lat_top / r["franzido"] / 2
    sb = (L(fold["Lateral_R"]) - 2 * m) / 2
    D = r["elastico"] / 2 * 0.32          # depth of the body seen from the side: schematic
    flare = 3.0
    # the character's right side: front to the viewer's right
    T0, T1 = (-st, -bh), (st, -bh)
    B0, B1 = (-sb - 0.0, -bh - Ls), (sb, -bh - Ls)
    front = [(st, -bh), (D, -bh), (D + flare, -bh - Ls - 1.5), (sb, -bh - Ls)]
    back = [(-st, -bh), (-D, -bh), (-D - flare - 1.0, -bh - Ls - 2.0), (-sb, -bh - Ls)]
    out.append(svg_poly(front, COLOR["Dianteiro_R"], COLOR["Dianteiro_R"], 1.4, 0.55, sc=sc, ox=ox, oy=oy))
    out.append(svg_poly(back, COLOR["Traseiro_R"], COLOR["Traseiro_R"], 1.4, 0.55, sc=sc, ox=ox, oy=oy))
    out.append(svg_poly([T0, T1, B1, B0], COLOR["Lateral_R"], COLOR["Lateral_R"], 1.4, 0.6, sc=sc, ox=ox, oy=oy))
    for a, b in ((T0, B0), (T1, B1)):
        for dd in (-0.35, 0.35):
            out.append(svg_line([(a[0] + dd, a[1]), (b[0] + dd, b[1])], "#111", 0.7, "2,2", sc=sc, ox=ox, oy=oy))
    out.append(svg_poly([(-D, 0), (D, 0), (D, -bh), (-D, -bh)], COLOR["Cos"], COLOR["Cos"], 1.4, 0.6, sc=sc, ox=ox, oy=oy))
    for i in range(1, 16):
        x = -D + 2 * D * i / 16
        out.append(svg_line([(x, -0.3), (x, -bh + 0.3)], "#2d4a14", 0.6, sc=sc, ox=ox, oy=oy))
    barra = r["parametros"]["barra_cm"]
    out.append(svg_line([(back[2][0], back[2][1] + barra), (B0[0], B0[1] + barra), (B1[0], B1[1] + barra), (front[2][0], front[2][1] + barra)],
                        "#111", 0.9, "3,2", sc=sc, ox=ox, oy=oy))
    ends = r["parametros"]["amarracao_ponta_cm"]
    out.append(svg_line([(D, -bh / 2), (D + 1.2, -bh / 2 - ends)], COLOR["Amarracao"], 2.2, sc=sc, ox=ox, oy=oy))
    out.append(svg_text(ox + D * 0.55 * sc, oy + (bh + Ls * 0.5) * sc, "Dianteiro D", 10, "middle", "#000", "bold"))
    out.append(svg_text(ox - D * 0.55 * sc, oy + (bh + Ls * 0.5) * sc, "Traseiro D", 10, "middle", "#000", "bold"))
    out.append(svg_text(ox, oy - 20, "Lateral D (no meio, centrada na linha lateral do corpo)", 10, "middle", COLOR["Lateral_R"], "bold"))
    out.append(svg_text(ox - D * sc, oy - 8, "costas", 10, "middle", "#555"))
    out.append(svg_text(ox + D * sc, oy - 8, "frente", 10, "middle", "#555"))
    out.append(svg_text(ox, oy + (bh + Ls + 6) * sc + 6, "LADO (direito)", 14, "middle", "#000", "bold"))
    return "\n".join(out)


def piece_svg(r, k, ox, oy, sc):
    out = []
    orig, sh = r["original"][k], r["ajustado"][k]
    cx = lambda pc: (min(p[0] for p in A.outline(pc)) + max(p[0] for p in A.outline(pc))) / 2
    # align both on their waist's highest point and centre
    dx0, dy0 = -cx(orig), -J.top_y(orig)
    dx1, dy1 = -cx(sh), -J.top_y(sh)
    T = lambda pts, dx, dy: [(x + dx, y + dy) for x, y in pts]
    out.append(svg_poly(T(A.outline(sh), dx1, dy1), COLOR[k], COLOR[k], 1.6, 0.4, sc=sc, ox=ox, oy=oy))
    out.append(svg_poly(T(A.outline(orig), dx0, dy0), "none", "#555", 1.0, 0.0, "5,3", sc=sc, ox=ox, oy=oy))
    out.append(svg_line(T(r["dobra_da_barra"][k], dx1, dy1), "#111", 0.9, "6,3", sc=sc, ox=ox, oy=oy))
    c = A.outline(sh)
    mx, my = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
    short_edges = []
    for name, pts in sh["edges"]:
        if L(pts) < 4.0:
            short_edges.append("%s %.1f" % (PT.get(name, name), L(pts)))
            continue
        (x, y), tg = arc_point(pts, L(pts) / 2)
        n = (-tg[1], tg[0])
        if (x - mx) * n[0] + (y - my) * n[1] < 0:
            n = (-n[0], -n[1])
        horiz = abs(tg[0]) > abs(tg[1])
        lx, ly = x + n[0] * (1.6 if horiz else 0.8), y + n[1] * (1.6 if horiz else 0.8)
        anchor = "middle" if horiz else ("start" if n[0] > 0 else "end")
        out.append(svg_text(ox + (lx + dx1) * sc, oy - (ly + dy1) * sc + 3, "%s %.1f" % (PT.get(name, name), L(pts)), 9, anchor, "#000"))
    for edge, (pt, tg) in r["piques_ajustado"].get(k, []):
        n = (-tg[1], tg[0])
        c = A.outline(sh)
        mx, my = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
        if (mx - pt[0]) * n[0] + (my - pt[1]) * n[1] < 0:
            n = (-n[0], -n[1])
        out.append(svg_line(T([pt, (pt[0] + n[0] * 0.8, pt[1] + n[1] * 0.8)], dx1, dy1), "#000", 2.2, sc=sc, ox=ox, oy=oy))
    ys = [p[1] + dy1 for p in A.outline(sh)]
    yb = min(ys)
    # grain line
    out.append(svg_line([(0, -6), (0, yb + 6)], "#000", 0.8, sc=sc, ox=ox, oy=oy))
    out.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#000"/>' % (ox - 3, oy + 6 * sc + 6, ox + 3, oy + 6 * sc + 6, ox, oy + 6 * sc))
    out.append(svg_text(ox + 4, oy + (-(yb + 6) - 2) * sc, "fio", 9, "start", "#000"))
    out.append(svg_text(ox, oy - 16 - (12 if short_edges else 0), NAMES[k], 13, "middle", COLOR[k], "bold"))
    if short_edges:
        out.append(svg_text(ox, oy - 14, " + ".join(short_edges), 9, "middle", "#000"))
    return "\n".join(out), -yb


def band_svg(r, ox, oy, sc):
    out = []
    Lc, H = r["cos"]["comprimento"], r["cos"]["altura"]
    m = r["parametros"]["margem_cm"]
    out.append(svg_poly([(0, 0), (Lc, 0), (Lc, -H), (0, -H)], COLOR["Cos"], COLOR["Cos"], 1.6, 0.4, sc=sc, ox=ox, oy=oy))
    out.append(svg_line([(0, -H / 2), (Lc, -H / 2)], "#2d4a14", 0.9, "6,3", sc=sc, ox=ox, oy=oy))
    out.append(svg_text(ox, oy - 10, "Cós de ribana %.1f x %.0f (corte; dobra no meio; costura no centro da frente, nas pontas)" % (Lc, H), 12, "start", COLOR["Cos"], "bold"))
    labels = ["recorte frente D", "lado D", "recorte costas D", "centro costas", "recorte costas E", "lado E",
              "recorte frente E", None]
    for i, ((k, e, s), lab) in enumerate(zip(r["piques_cos"], labels)):
        if lab is None:
            continue
        x = m + s
        row = (H + 2.2 + 2.4 * (i % 3)) if lab != "centro costas" else H + 2.2
        out.append(svg_line([(x, 0), (x, -0.8)], "#000", 2.2, sc=sc, ox=ox, oy=oy))
        out.append(svg_line([(x, -H), (x, -row + 1.6)], "#bbb", 0.6, "2,2", sc=sc, ox=ox, oy=oy))
        out.append(svg_text(ox + x * sc, oy + row * sc, lab, 9, "middle", "#333"))
    out.append(svg_text(ox + m * sc, oy + (H + 2.2) * sc, "centro frente", 9, "start", "#333"))
    out.append(svg_text(ox + (Lc - m) * sc, oy + (H + 2.2) * sc, "centro frente", 9, "end", "#333"))
    E = r["elastico"]
    y2 = H + 12
    out.append(svg_poly([(0, -y2), (E, -y2), (E, -y2 - 4), (0, -y2 - 4)], COLOR["Elastico"], COLOR["Elastico"], 1.2, 0.35, sc=sc, ox=ox, oy=oy))
    out.append(svg_text(ox + E / 2 * sc, oy + (y2 + 2) * sc + 4, "Elástico 4 cm x %.1f (contorno do corpo na linha do cós + 1 mm)" % E, 11, "middle", "#333", "bold"))
    tie = r["amarracao"]
    y3 = y2 + 10
    out.append(svg_poly([(0, -y3), (tie["comprimento"], -y3), (tie["comprimento"], -y3 - tie["largura_corte"]), (0, -y3 - tie["largura_corte"])],
                        COLOR["Amarracao"], COLOR["Amarracao"], 1.2, 0.25, sc=sc, ox=ox, oy=oy))
    out.append(svg_text(ox + tie["comprimento"] / 2 * sc, oy + (y3 + tie["largura_corte"] / 2) * sc + 4,
                        "Amarração: viés %.0f x %.0f corte (pontas de %.0f cm)" % (tie["comprimento"], tie["largura_corte"], r["parametros"]["amarracao_ponta_cm"]), 11, "middle", "#000", "bold"))
    return "\n".join(out), y3 + tie["largura_corte"]


def write_html(r, path):
    sc = 7.0
    flats = [flat_view(r, True, 260, 70, sc, "FRENTE"), flat_view(r, False, 760, 70, sc, "COSTAS"), side_view(r, 1160, 70, sc)]
    page1 = '<svg width="1320" height="%d" xmlns="http://www.w3.org/2000/svg">%s</svg>' % (int(70 + 32 * sc + 40), "\n".join(flats))
    sc2 = 5.0
    order = ["Dianteiro_R", "Lateral_R", "Traseiro_R", "Traseiro_L", "Lateral_L", "Dianteiro_L"]
    xs, x = [], 90
    widths = {}
    for k in order:
        o = A.outline(r["ajustado"][k])
        widths[k] = max(max(p[0] for p in o) - min(p[0] for p in o), max(p[0] for p in A.outline(r["original"][k])) - min(p[0] for p in A.outline(r["original"][k])))
    parts, depth = [], 0
    for k in order:
        cx = x + widths[k] / 2 * sc2
        s, d = piece_svg(r, k, cx, 50, sc2)
        parts.append(s)
        depth = max(depth, d)
        x += widths[k] * sc2 + 120
    bs, bd = band_svg(r, 30, 50 + depth * sc2 + 70, sc2)
    parts.append(bs)
    total_w = max(x, 30 + r["cos"]["comprimento"] * sc2 + 40)
    page2 = '<svg width="%d" height="%d" xmlns="http://www.w3.org/2000/svg">%s</svg>' % (int(total_w), int(50 + depth * sc2 + 70 + bd * sc2 + 60), "\n".join(parts))
    legend = "".join('<span class="sw" style="background:%s"></span>%s &nbsp; ' % (COLOR[k], NAMES[k]) for k in
                     ["Dianteiro_R", "Dianteiro_L", "Traseiro_R", "Traseiro_L", "Lateral_R", "Lateral_L", "Cos", "Elastico", "Amarracao"])
    c = r["conferencia"]
    rows = [("Contorno na linha do cós (elástico)", "contorno_na_linha_do_cos"), ("Gancho da frente", "gancho_frente"),
            ("Gancho das costas", "gancho_costas"), ("Gancho total", "gancho_total"), ("Quadril (glúteos)", "quadril"),
            ("Linha do quadril (%.1f cm abaixo da cintura)" % r["linha_do_quadril_cm_abaixo_da_cintura"], "linha_do_quadril"),
            ("Boca da perna × coxa", "boca_da_perna_coxa")]
    if "maior_volta_com_folga" in c:
        rows.insert(4, ("Maior volta + folga da pele (escolhe o tamanho)", "maior_volta_com_folga"))
    versao = ("v5" if r.get("maior_volta_ate") == "quadril" else "v4") if "maior_volta_com_folga" in c else "v3"
    if r.get("quadril_na_cintura") == "afunila":
        versao = "v6"  # the hip difference tapered to nothing at the waist (Rafael 2026-12-08)
    FLAG = {"erro": '<b style="color:#c00">ERRO: folga abaixo de 1 mm</b>', "aviso": '<b style="color:#c60">aviso: folga abaixo de 1 cm</b>', "": "ok"}
    table = "".join("<tr><td>%s</td><td>%.1f</td><td>%.1f</td><td>%+.1f</td><td>%s</td></tr>" % (n, c[k][0], c[k][1], r["folgas"][k][0], FLAG[r["folgas"][k][1]])
                    for n, k in rows)
    OK = {True: "ok", False: '<b style="color:#c00">não bate</b>'}
    seam_check = "".join("<tr><td>%s</td><td>%.1f · %.1f</td><td>%.1f · %.1f</td><td>%+.2f</td><td>%s</td></tr>"
                         % (html.escape(s["costura"]), *s["antes"], *s["depois"], s["mudou_a_diferenca_cm"], OK[s["ok"]]) for s in r["conferencia_costuras"])
    notch_check = "".join("<tr><td>%s</td><td>%.2f · %.2f</td><td>%+.2f</td><td>%+.2f</td><td>%s</td></tr>"
                          % (html.escape(s["costura"]), *s["da_barra_cm"], s["diferenca_na_origem_cm"], s["diferenca_cm"], OK[s["ok"]]) for s in r["conferencia_piques"])
    seams = "".join("<tr><td>%s · %s</td><td>%s · %s</td></tr>" % (NAMES.get(pa, pa), PT.get(ea, ea), NAMES.get(pb, pb), PT.get(eb, eb))
                    for pa, ea, pb, eb, _ in r["costuras"] if not pa.startswith("Cos"))
    log = "".join("<li>%s</li>" % html.escape(s) for s in r["log"])
    p = r["parametros"]
    doc = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Ficha técnica %s — ARD-031 — %s</title>
<style>body{font-family:Arial,sans-serif;margin:24px;color:#111}h1{background:#0b2f6b;color:#fff;padding:10px 14px;font-size:20px}
h2{border-bottom:2px solid #0b2f6b;padding-bottom:4px;margin-top:36px}table{border-collapse:collapse;margin:8px 0}
td,th{border:1px solid #999;padding:4px 10px;font-size:13px}th{background:#eef}.sw{display:inline-block;width:14px;height:14px;margin:0 4px -2px 0;border:1px solid #333}
.note{font-size:13px;color:#333;max-width:1100px}.box{border:1px solid #999;padding:8px 12px;display:inline-block;vertical-align:top;margin-right:16px}</style></head><body>
<h1>FICHA TÉCNICA — REF. ARD-031 · SHORTS MOLETOM ZIG ZAG · feito sob medida para %s (ficha %s)</h1>
<p class="note">Molde de origem: ARADEFE ARD-031, tamanho <b>%s</b>, ajustado pelas regras de <code>molde_ajuste.py</code> e <code>fichas_ard.json</code> com as respostas do Rafael (2026-12-07).
Cós baixo: topo do cós <b>%.0f cm abaixo da cintura</b>. Costura do cós no <b>centro da frente</b>. Barra dobrada de <b>%.1f cm</b> (duas camadas). Amarração com pontas de <b>%.0f cm</b>. Margem de costura de %.0f cm incluída em todas as bordas costuradas.</p>
<p>%s</p>
<h2>1. Shorts montado (desenho técnico esquemático, medidas do molde ajustado)</h2>
<p class="note">Larguras, comprimentos, gancho e boca da perna saem do molde ajustado; a forma do contorno é esquemática. Tracejado: pesponto da barra e viés aparente rebatido nos recortes laterais. Riscos no cós: franzido da ribana sobre o elástico.</p>
%s
<h2>2. Moldes (corte, com margem) — colorido = ajustado para %s, tracejado cinza = ARADEFE %s original</h2>
<p class="note">Cada peça alinhada pelo ponto mais alto da cintura. Números: nome da borda e comprimento de corte em cm. Traço preto curto: pique (lido do .plt da ARADEFE: traseiro e lateral, na costura de trás, perto da cintura). Linha tracejada preta perto da barra: dobra da barra. No cós: piques onde cada costura do shorts encontra o cós.</p>
%s
<h2>3. Conferência: corpo de %s × molde pronto (cm)</h2>
<table><tr><th>Medida</th><th>Corpo</th><th>Molde pronto</th><th>Folga</th><th>Folga mínima</th></tr>%s</table>
<p class="note">Folga mínima: 1 mm em tudo (erro abaixo disso); aviso abaixo de 1 cm, a não ser em roupa justa (esta: %s). O elástico tem folga de 1 mm por regra.</p>
<h3>Costuras: diferença entre as duas bordas, molde de origem × ajustado (cm)</h3>
<table><tr><th>Costura</th><th>Origem</th><th>Ajustado</th><th>Mudou a diferença</th><th></th></tr>%s</table>
<p class="note">A diferença de cada costura tem de continuar a do molde de origem (até 1 mm). No ARD-031 a borda de trás da lateral já é 0,6 cm mais longa que a lateral do traseiro: folga de fábrica para um leve franzido, mantida (Rafael, 2026-12-08).</p>
<h3>Piques: distância da barra nas duas bordas (cm)</h3>
<table><tr><th>Costura</th><th>Da barra</th><th>Diferença na origem</th><th>Diferença ajustada</th><th></th></tr>%s</table>
<p class="note">Os piques têm de continuar se encontrando como no molde de origem (até 1 mm). No ARD-031 eles já erram por 0,3 cm nos tamanhos M, G e GG (conferido no PDF: está no molde de origem); no P se encontram.</p>
<p class="note">Cós e elástico: o elástico tem a medida do corpo na linha do cós + 1 mm. A ribana tem %.1f cm (a cintura pronta das peças) e franze %.2f vezes sobre ele.</p>
<h2>4. Costuras</h2><table><tr><th>Borda</th><th>com a borda</th></tr>%s
<tr><td>Cós · borda de baixo</td><td>cintura de todas as peças, nos piques do cós</td></tr><tr><td>Cós · ponta</td><td>Cós · ponta (centro da frente)</td></tr></table>
<h2>5. O que o ajuste fez</h2><ul class="note">%s</ul>
</body></html>""" % (versao, r["personagem"], r["personagem"], versao, r["tamanho"], p["cos_abaixo_da_cintura_cm"], p["barra_cm"], p["amarracao_ponta_cm"], p["margem_cm"], legend,
                     page1, r["personagem"], r["tamanho"], page2, r["personagem"], table, "sim" if r["justa"] else "não",
                     seam_check, notch_check, r["ribana"], r["franzido"], seams, log)
    open(path, "w", encoding="utf-8").write(doc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("shorts_zip")
    ap.add_argument("medidas")
    ap.add_argument("linha")
    ap.add_argument("quadril")
    ap.add_argument("out_dir")
    ap.add_argument("--cos-abaixo", type=float, default=5.0)
    ap.add_argument("--barra", type=float, default=2.5)
    ap.add_argument("--amarracao", type=float, default=20.0)
    ap.add_argument("--tamanho")
    ap.add_argument("--linhas", help="medir_linhas_shorts.py's NAME_linhas_shorts.json (the size rule maior_volta_com_folga)")
    a = ap.parse_args()
    r = run(a.shorts_zip, json.load(open(a.medidas)), json.load(open(a.linha)), json.load(open(a.quadril)), a.cos_abaixo, a.barra, a.amarracao, a.tamanho,
            json.load(open(a.linhas)) if a.linhas else None)
    os.makedirs(a.out_dir, exist_ok=True)
    write_html(r, os.path.join(a.out_dir, "ficha_tecnica_shorts.html"))
    keep = {k: v for k, v in r.items() if k not in ("corpo",)}
    json.dump(keep, open(os.path.join(a.out_dir, "molde_shorts.json"), "w"), indent=1, ensure_ascii=False, default=list)
    print("\n".join(r["log"]))
    print(json.dumps(r["conferencia"], ensure_ascii=False))
