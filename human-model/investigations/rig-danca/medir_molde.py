"""Finished-garment measurements of the ARADEFE patterns (ARD-030 jacket, ARD-031 shorts) for every size P/M/G/GG,
read from the Audaces .plt in the zips, to compare with the MPFB body (medir_corpo.py) and see the ease per size
(Rafael 2026-11-29: was size M ever right for the MPFB woman? The tech sheets have no body-size table).

    python3 human-model/investigations/rig-danca/medir_molde.py SHORTS_ZIP JACKET_ZIP OUT.json [--margem 1.0]

Plain Python, no Blender. The .plt reading, the corner split and the piece orientation are opensew_ard.py's (same
polyline indices, transforms and edge names). The lines are cut lines: seam allowance included and not stated in the
files, so every girth is given gross and net of --margem cm per seamed edge (default 1.0, an assumption).

What is measured (cm, upright piece, +y up):
- jacket chest: front + back width at the underarm corner (side seam top); hem: front + back width at the hem;
  length: front, from the high shoulder point (shoulder/neck corner) to the hem; sleeve: width across the cap's ends
  (biceps) and length from the cap top to the cuff edge.
- shorts girth(d): front + back + side strip widths at d cm below each piece's top (the waist line), both halves,
  d = 0, 5, 10, ... down to the crotch point; the side strips' width is measured the same way.
"""
import json, math, sys, zipfile

argv = sys.argv[1:]
SHORTS_ZIP, JACKET_ZIP, OUT = argv[0], argv[1], argv[2]
MARGIN = float(argv[argv.index("--margem") + 1]) if "--margem" in argv else 1.0
SIZES = ["P", "M", "G", "GG"]
CORNER_DEG = 28.0   # opensew_ard.py's


def read_plt(zpath, member_suffix):
    z = zipfile.ZipFile(zpath)
    name = [n for n in z.namelist() if n.lower().endswith(member_suffix)][0]
    paths, cur = [], None
    for cmd in z.read(name).decode("latin-1").replace("\n", "").replace("\r", "").split(";"):
        cmd = cmd.strip()
        if not cmd:
            continue
        op, args = cmd[:2], cmd[2:]
        nums = [float(v) for v in args.split(",") if v.strip()] if args else []
        pts = [(nums[i] / 400.0, nums[i + 1] / 400.0) for i in range(0, len(nums) - 1, 2)]
        if op == "PU":
            if cur and len(cur) > 1:
                paths.append(cur)
            cur = pts[-1:] if pts else None
        elif op == "PD" and cur is not None:
            cur.extend(pts)
    if cur and len(cur) > 1:
        paths.append(cur)
    return paths


def split_edges(p):
    q = p[:-1] if math.dist(p[0], p[-1]) < 0.05 else p
    n, idx = len(q), []
    for i in range(n):
        a, b, c = q[i - 1], q[i], q[(i + 1) % n]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
        if math.degrees(math.acos(max(-1.0, min(1.0, cosang)))) > CORNER_DEG:
            idx.append(i)
    return [[q[(idx[k] + t) % n] for t in range(((idx[(k + 1) % len(idx)] - idx[k]) % n) + 1)]
            for k in range(len(idx))]


TF = {"rot_ccw": lambda x, y: (-y, x), "rot_ccw_mirror": lambda x, y: (y, x),
      "rot_cw": lambda x, y: (y, -x), "rot_cw_mirror": lambda x, y: (-y, -x)}

# opensew_ard.py's pieces (polyline index per size P, M, G, GG; transform; edges in outline order), one of each pair
JACKET = {
    "Frente": ([59, 83, 60, 61], "rot_ccw", ["side_R", "arm_R", "shoulder_R", "neck", "shoulder_L", "arm_L", "side_L", "hem"]),
    "Costas": ([36, 57, 37, 38], "rot_ccw_mirror", ["side_L", "arm_L", "shoulder_L", "neck", "shoulder_R", "arm_R", "side_R", "hem"]),
    "Manga": ([0, 19, 1, 2], "rot_ccw", ["under_front", "cap", "under_back", "cuff"]),
}
SHORTS = {
    "Dianteiro": ([0, 22, 1, 2], "rot_cw", ["side", "waist", "crotch", "inseam", "hem"]),
    "Traseiro": ([23, 48, 24, 25], "rot_cw", ["inseam", "crotch", "waist", "side", "hem"]),
    "Lateral": ([50, 74, 51, 52], "rot_cw", ["back", "waist", "front", "hem"]),
}


def piece(paths, spec, size):
    polys, tf, names = spec
    p = paths[polys[SIZES.index(size)]]
    xs, ys = [a for a, _ in p], [b for _, b in p]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    up = [TF[tf](x - cx, y - cy) for x, y in p]
    edges = split_edges(up)
    if len(edges) != len(names):
        raise RuntimeError("%s %s: %d edges, %d named" % (spec, size, len(edges), len(names)))
    return up, dict(zip(names, edges))


def width_at(poly, y):
    """Horizontal extent of the outline at height y (outermost crossings)."""
    xs = []
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 - y) * (y2 - y) <= 0 and y1 != y2:
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return (max(xs) - min(xs)) if len(xs) >= 2 else 0.0


def r1(v):
    return round(v, 1)


sh_paths, jk_paths = read_plt(SHORTS_ZIP, ".plt"), read_plt(JACKET_ZIP, ".plt")
out = {"margem_por_borda_cm": MARGIN, "tamanhos": {}}
for size in SIZES:
    res = {}
    # jacket
    fp, fe = piece(jk_paths, JACKET["Frente"], size)
    bp, be = piece(jk_paths, JACKET["Costas"], size)
    sp, se = piece(jk_paths, JACKET["Manga"], size)
    y_arm_f, y_arm_b = fe["side_R"][-1][1], be["side_L"][-1][1]
    chest = width_at(fp, y_arm_f - 0.01) + width_at(bp, y_arm_b - 0.01)
    y_hem_f, y_hem_b = max(y for _, y in fe["hem"]), max(y for _, y in be["hem"])
    hem = width_at(fp, y_hem_f + 0.5) + width_at(bp, y_hem_b + 0.5)
    hps = fe["shoulder_R"][-1]
    cap = se["cap"]
    res["casaco"] = {
        "busto_peito_bruto": r1(chest), "busto_peito_liquido": r1(chest - 4 * MARGIN),
        "barra_bruta": r1(hem), "barra_liquida": r1(hem - 4 * MARGIN),
        "comprimento_frente_ombro_a_barra": r1(hps[1] - min(y for _, y in fe["hem"])),
        "largura_ombro_a_ombro_frente": r1(math.dist(fe["shoulder_R"][0], fe["shoulder_L"][-1])),
        "manga_biceps_bruta": r1(math.dist(cap[0], cap[-1])), "manga_biceps_liquida": r1(math.dist(cap[0], cap[-1]) - 2 * MARGIN),
        "manga_comprimento": r1(max(y for _, y in cap) - min(y for _, y in se["cuff"])),
        "manga_punho_bruto": r1(math.dist(se["cuff"][0], se["cuff"][-1])),
    }
    # shorts: each piece hung from its top (waist), widths at d below it, both halves
    pcs = {k: piece(sh_paths, v, size) for k, v in SHORTS.items()}
    tops = {k: max(y for _, y in pcs[k][1]["waist"]) for k in pcs}
    crotch_pt = {k: pcs[k][1]["crotch"][-1] if k == "Dianteiro" else pcs[k][1]["crotch"][0] for k in ("Dianteiro", "Traseiro")}
    drop_crotch = {k: tops[k] - crotch_pt[k][1] for k in crotch_pt}
    dmax = min(drop_crotch.values())
    girth = {}
    d = 5.0   # at 0 the curved waist edges touch only some pieces
    while d <= dmax + 1e-6:
        w = sum(width_at(pcs[k][0], tops[k] - d) for k in pcs)
        girth[str(int(d))] = {"bruta": r1(2 * w), "liquida": r1(2 * w - 12 * MARGIN)}
        d += 5.0
    waist_edge = 2 * sum(sum(math.dist(e[i], e[i + 1]) for i in range(len(e) - 1)) for e in (pcs[k][1]["waist"] for k in pcs))
    leg = sum(sum(math.dist(e[i], e[i + 1]) for i in range(len(e) - 1)) for e in (pcs[k][1]["hem"] for k in pcs))
    res["shorts"] = {
        "cintura_borda_dos_moldes_bruta": r1(waist_edge),
        "gancho_frente_cm_abaixo_da_cintura": r1(drop_crotch["Dianteiro"]),
        "gancho_costas_cm_abaixo_da_cintura": r1(drop_crotch["Traseiro"]),
        "contorno_por_queda_cm": girth,
        "boca_da_perna_bruta": r1(leg), "boca_da_perna_liquida": r1(leg - 2 * 2 * MARGIN - 2 * MARGIN),
        "comprimento_lateral": r1(max(y for _, y in pcs["Lateral"][0]) - min(y for _, y in pcs["Lateral"][0])),
    }
    out["tamanhos"][size] = res
# Seams crossing the shorts' girth line, both halves: centre front, centre back (1 each, 2 edges) and, per side,
# front|strip and strip|back (2 seams, 4 edges): 12 seamed edges in all -> 2 x 6 x MARGIN.
out["nota"] = ("Liquido = bruto menos a margem de costura em cada borda costurada que a linha cruza (casaco: 2 laterais "
               "= 4 bordas; shorts: centro frente, centro costas e 2 recortes laterais por lado = 12 bordas; manga: "
               "1 costura = 2 bordas). Shorts: contorno a d cm abaixo da cintura dos moldes, ate o gancho.")
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
