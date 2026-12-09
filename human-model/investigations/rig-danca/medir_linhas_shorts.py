"""The lines the ARD-031 shorts are sewn on, traced on every test body, all bodies in one .blend (Rafael 2026-12-08,
roupas-parametricas vestir-no-repouso task 1). Pose A at rest, shape keys mixed as medir_linha_cos.py does; each
body measured in its own frame (the tape assumes it at x = 0), then moved sideways.

    BLENDER -b FIRST_BODY.blend --python human-model/investigations/rig-danca/medir_linhas_shorts.py -- \
        OUT_DIR NAME MOLDE.json [BODY.blend NAME MOLDE.json ...] [--cos-abaixo 5]

MOLDE.json is ficha_shorts.py's molde_shorts.json for that body (sheet v3): the finished side length comes from its
`ajustado` front side, and its `linha` (the waistband line it was cut for) is checked against the line drawn here.

Lines (linhas_corpo.py does the geometry):
- cos_topo: the ring --cos-abaixo cm under the tape's waist (where ficha_shorts.py measures the rise from);
- costura_do_cos: the ring where the shell meets the band, (band height - margin) under it (molde_ajuste.py:316);
- centro_frente / centro_costas: fita_extra.gancho's path (the tape bridging the cleft) from the band seam to its
  lowest point, the crotch point;
- lateral_E / lateral_D: every 5 mm down from the band seam, the point splitting the section into equal front and
  back halves; above the crotch level the trunk's section from the centre front and back, under it the leg's from
  its innermost point; down to the finished side length;
- entreperna_E / entreperna_D: from the crotch point, each leg section's innermost point, down to the hem;
- barra_E / barra_D: the leg's section where the side line reaches the finished side length.
Also the largest trunk girth from the band seam down to the tape's hip, the seat's fullest girth (maior_volta_cm,
its depth): the size measure of fichas_ard.json's maior_volta_com_folga (ficha_shorts.py, sheet v5; down to where
the legs part, sheet v4, it caught both thighs).
Writes OUT_DIR/NAME_linhas_shorts.json per body, OUT_DIR/NAME_corpo.npz (the skin at rest, helpers out, as
triangles, for vestir_shorts_repouso.py), OUT_DIR/linhas_do_shorts.blend (all bodies, lines as curves in
the collection `linhas_NAME`, rig in rest position) and abrir_linhas_do_shorts.bat.
"""
import json, math, os, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import tape, fita_extra
import linhas_corpo as LC
import corpos_juntos as CJ
import molde_ard as A

argv = sys.argv[sys.argv.index("--") + 1:]
COS_ABAIXO = 5.0
if "--cos-abaixo" in argv:
    i = argv.index("--cos-abaixo")
    COS_ABAIXO = float(argv[i + 1])
    del argv[i:i + 2]
OUT_DIR = argv[0]
FIRST = argv[1:3]
OTHERS = [argv[i:i + 3] for i in range(3, len(argv), 3)]
BLENDER_BAT = r"G:\mocap-studio-downloads\apps\blender\5.2.2\blender-5.2.2-windows-x64\blender.exe"
STEP = 0.005
SUAVE = 4          # samples each side (2 cm) when smoothing the side line
MAIS_M = 0.06      # the raw side line is traced this far past the side's length before smoothing
FICHA = json.load(open(os.path.join(HERE, "fichas_ard.json"), encoding="utf-8"))["shorts_ARD031"]
MARGEM = FICHA["margem_de_costura_cm"]
COLOURS = {"cos_topo": (0.2, 0.4, 1.0, 1), "costura_do_cos": (0.0, 0.8, 0.9, 1), "centro_frente": (1.0, 0.1, 0.1, 1),
           "centro_costas": (1.0, 0.5, 0.0, 1), "lateral": (0.1, 0.8, 0.2, 1), "entreperna": (0.8, 0.1, 0.9, 1),
           "barra": (1.0, 0.9, 0.0, 1)}


def ler_corpo(body):
    n = len(body.data.vertices)
    co = np.empty(n * 3)
    body.data.vertices.foreach_get("co", co)
    sk = body.data.shape_keys
    if sk:
        def read(k):
            c = np.empty(n * 3)
            k.data.foreach_get("co", c)
            return c
        basis = read(sk.key_blocks[0])
        co = basis.copy()
        for k in sk.key_blocks[1:]:
            if k.value != 0:
                co += k.value * (read(k) - basis)
    M = np.array(body.matrix_world)
    verts = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    index = {g.index: g.name for g in body.vertex_groups}
    groups = {nm: [] for nm in index.values()}
    for v in body.data.vertices:
        for e in v.groups:
            if e.weight > 0:
                groups[index[e.group]].append(v.index)
    return verts, tape.Topology([list(p.vertices) for p in body.data.polygons], groups)


def corta_em_z(chain, z):
    """A downward path (starting at its top) from the level z on: points above dropped, the crossing interpolated."""
    out = []
    for a, b in zip(chain, chain[1:]):
        if a[2] >= z > b[2]:
            t = (a[2] - z) / (a[2] - b[2])
            out.append(a + (b - a) * t)
        if b[2] <= z:
            out.append(b)
    return np.array(out)


def tronco(topo, verts, z):
    """The hull of the trunk's section at z, or None once the legs have parted: the longest loop that crosses the
    midline. Not tape._girth_loop (the loop whose centre is nearest the midline: just over Carla's crotch a 4-point
    loop at x = 0 won), and not the tape's crotch level either (on Carla the legs part 2 mm above it)."""
    loops = [tape.hull_loop(p, tape.UP) for p in tape._horizontal(topo, verts, z)
             if p[:, 0].min() < -0.02 and p[:, 0].max() > 0.02]
    return max(loops, key=tape.length_of) if loops else None


def perna(topo, verts, m, z, lado):
    """The hull of one leg's section at z: the loop nearest the hip-knee axis on that side (in pose A the hands
    hang near the thighs and cut their own loops)."""
    j = m["joint"]
    a, b = (j["l-upper-leg"], j["l-knee"]) if lado > 0 else (j["r-upper-leg"], j["r-knee"])
    t = (a[2] - z) / (a[2] - b[2])
    eixo = a + (b - a) * t
    loops = [p for p in tape._horizontal(topo, verts, z) if np.sign(p[:, 0].mean()) == lado]
    loop = tape._nearest_loop(loops, eixo)
    if loop is None:
        raise RuntimeError("no leg section at z=%.3f side %d; loops at x %s; crotch %.3f" % (z, lado, [round(float(p[:, 0].mean()), 3) for p in tape._horizontal(topo, verts, z)], m["crotch"]))
    return tape.hull_loop(loop, tape.UP)


def linhas(topo, verts, m, side_len_m):
    z_top = m["waist"] - COS_ABAIXO / 100
    z_seam = z_top - (A.BAND_HEIGHT_CM - MARGEM) / 100
    out = {"cos_topo": (tape._girth_loop(topo, verts, z_top), True),
           "costura_do_cos": (tape._girth_loop(topo, verts, z_seam), True)}
    g = fita_extra.gancho(topo, verts, dict(m, waist=z_top))
    yz = g["caminho_yz"]
    chain = np.column_stack([np.zeros(len(yz)), yz[:, 0], yz[:, 1]])
    k = int(np.argmin(chain[:, 2]))
    gancho = chain[k]
    out["centro_frente"] = (corta_em_z(chain[:k + 1], z_seam), False)
    out["centro_costas"] = (corta_em_z(chain[k:][::-1], z_seam), False)
    res = {"ponto_do_gancho": gancho}
    # the largest trunk girth from the band seam down to the tape's hip (the seat's fullest girth), that level
    # included: ficha_shorts.py's size measure (fichas_ard.json maior_volta_com_folga; down to where the legs part
    # it caught both thighs, Rafael 2026-12-08: "mede so ate o quadril")
    maior = (0.0, z_seam)
    for z in list(np.arange(z_seam, m["hip"], -STEP)) + [m["hip"]]:
        tr = tronco(topo, verts, z)
        if tr is None:
            raise RuntimeError("the legs part above the hip at z=%.3f" % z)
        maior = max(maior, (tape.length_of(tr), float(z)))
    res["maior_volta"] = maior
    for lado, s in ((+1, "E"), (-1, "D")):
        # the raw line a bit past the side's length, then smoothed (the trunk's halves give way to the leg's with a
        # step of up to 1-2 cm, Carla), then cut at the side's length
        lat, dentro, acc, z = [], [gancho], 0.0, z_seam
        while acc < side_len_m + MAIS_M:
            tr = tronco(topo, verts, z)
            if tr is not None:
                loop, frente, costas = LC.com_meio(tr)
                p = LC.ponto_lateral(loop, frente, costas, lado)
            else:
                loop = perna(topo, verts, m, z, lado)
                inner, p = LC.lados_da_perna(loop)
                if inner[2] < gancho[2]:
                    dentro.append(inner)
            if lat:
                acc += float(np.linalg.norm(p - lat[-1]))
            lat.append(p)
            z -= STEP
        lat = LC.ate_comprimento(LC.suaviza(lat, SUAVE), side_len_m)
        if LC.comprimento(lat) < side_len_m - 1e-4:
            raise RuntimeError("the smoothed side line is shorter than the side")
        z_hem = float(lat[-1][2])
        dentro = [q for q in dentro if q[2] > z_hem]
        hem = perna(topo, verts, m, z_hem, lado)
        dentro.append(LC.lados_da_perna(hem)[0])
        out["lateral_" + s] = (lat, False)
        out["entreperna_" + s] = (np.array(dentro), False)
        out["barra_" + s] = (hem, True)
    return out, res, z_top, z_seam


def desenha(coll, nome, pts, fechada, dx, cor):
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", 0.003
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0] + dx, q[1], q[2], 1.0)
    sp.use_cyclic_u = fechada
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = cor
    cu.materials.append(mat)
    ob = bpy.data.objects.new(nome, cu)
    coll.objects.link(ob)
    return ob


cm = lambda x: round(float(x) * 100, 2)
bodies = [(None, FIRST[0], FIRST[1], list(bpy.data.objects))] + [(b, n, mj, None) for b, n, mj in OTHERS]
CJ.repouso()
os.makedirs(OUT_DIR, exist_ok=True)
xmax, resumo = None, {}
for path, nome, molde_path, objs in bodies:
    if path is not None:
        objs = CJ.anexar(path, nome)
        CJ.repouso()
    else:
        coll = bpy.data.collections.new(nome)
        bpy.context.scene.collection.children.link(coll)
        for o in objs:
            coll.objects.link(o)
            for c in list(o.users_collection):
                if c is not coll:
                    c.objects.unlink(o)
    body = CJ.corpo(objs)
    verts, topo = ler_corpo(body)
    m = tape.landmarks(topo, verts)
    molde = json.load(open(molde_path, encoding="utf-8"))
    side_cut = A.length(A.edge(molde["ajustado"]["Dianteiro_L"], "side"))
    side_len = side_cut - MARGEM
    ls, res, z_top, z_seam = linhas(topo, verts, m, side_len / 100)
    alvo = molde["linha"]["altura_do_chao"]
    if abs(cm(z_top - m["floor"]) - alvo) > 0.2:
        raise SystemExit("%s: waistband line %.2f cm from the floor, the sheet was cut for %.2f"
                         % (nome, cm(z_top - m["floor"]), alvo))
    xs = verts[:tape.N_BODY, 0]
    dx = 0.0 if xmax is None else CJ.proximo_x(xmax, float(xs.min()))
    CJ.deslocar(objs, dx)
    xmax = float(xs.max()) + dx
    coll = bpy.data.collections.new("linhas_" + nome)
    bpy.context.scene.collection.children.link(coll)
    data = {}
    for k, (pts, fechada) in ls.items():
        cor = COLOURS[k.rsplit("_", 1)[0] if k.split("_")[0] in ("lateral", "entreperna", "barra") else k]
        compr = LC.comprimento(pts, fechado=fechada)
        desenha(coll, "%s_%s_%.1fcm" % (nome, k, cm(compr)), pts, fechada, dx, cor)
        data[k] = {"fechada": fechada, "comprimento_cm": cm(compr), "pontos_m": np.round(pts, 5).tolist()}
    e = bpy.data.objects.new("%s_ponto_do_gancho" % nome, None)
    e.empty_display_type, e.empty_display_size = "SPHERE", 0.01
    e.location = (float(res["ponto_do_gancho"][0]) + dx, float(res["ponto_do_gancho"][1]), float(res["ponto_do_gancho"][2]))
    coll.objects.link(e)
    out = {"personagem": nome, "arquivo": path or bpy.data.filepath, "molde": molde_path, "tamanho": molde["tamanho"],
           "pose": "A, repouso", "referencial": "do proprio corpo (x = 0 no meio), metros; no .blend deslocado em x",
           "deslocamento_x_m": round(dx, 4),
           "cintura_do_chao_cm": cm(m["waist"] - m["floor"]), "cos_topo_do_chao_cm": cm(z_top - m["floor"]),
           "costura_do_cos_do_chao_cm": cm(z_seam - m["floor"]), "gancho_do_chao_cm": cm(res["ponto_do_gancho"][2] - m["floor"]),
           "lateral_pronta_cm": round(side_len, 2), "maior_volta_cm": cm(res["maior_volta"][0]), "maior_volta_ate": "quadril",
           "maior_volta_abaixo_da_costura_do_cos_cm": cm(z_seam - res["maior_volta"][1]),
           "maior_volta_do_chao_cm": cm(res["maior_volta"][1] - m["floor"]), "linhas": data}
    json.dump(out, open(os.path.join(OUT_DIR, nome + "_linhas_shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # the skin for vestir_shorts_repouso.py: rest, helpers out, triangles, the same frame as the lines
    tris = [(p[0], p[k], p[k + 1]) for p in (list(q.vertices) for q in body.data.polygons) if max(p) < tape.N_BODY
            for k in range(1, len(p) - 1)]
    np.savez(os.path.join(OUT_DIR, nome + "_corpo.npz"), V=verts[:tape.N_BODY], F=np.array(tris, dtype=np.int64))
    resumo[nome] = {k: data[k]["comprimento_cm"] for k in data}
    resumo[nome].update({k: out[k] for k in ("tamanho", "cintura_do_chao_cm", "cos_topo_do_chao_cm", "costura_do_cos_do_chao_cm", "gancho_do_chao_cm", "lateral_pronta_cm", "maior_volta_cm", "maior_volta_abaixo_da_costura_do_cos_cm")})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "linhas_do_shorts.blend"), copy=True)
with open(os.path.join(OUT_DIR, "abrir_linhas_do_shorts.bat"), "w", newline="\r\n") as f:
    f.write('@echo off\nstart "" "%s" "%%~dp0linhas_do_shorts.blend"\n' % BLENDER_BAT)
print("RESULT", json.dumps(resumo, ensure_ascii=False))
