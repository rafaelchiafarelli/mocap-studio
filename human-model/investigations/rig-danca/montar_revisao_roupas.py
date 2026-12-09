"""One review file with every body and every variation (Rafael 2026-12-08: "um único arquivo com a carla, a cibele e
as possíveis variações"; all bodies in one .blend). Blender, from an empty file.

    python3 human-model/blender_run.py human-model/investigations/rig-danca/montar_revisao_roupas.py CONFIG.json OUT.blend

CONFIG.json:
  {"repouso": {"corpos": {NAME: CORPO.npz}, "variantes": [[LABEL, DIR], ...], "regioes": {NAME: REGIOES.npz}},
   "movimento": [{"cena": SCENE, "corpos": {NAME: MOTION.blend}, "shorts": {NAME: SHORTS.npz},
                  "variantes": [[LABEL, CACHE_PATTERN or null], ...]}, ...],
   "poses": {"cena": SCENE, "corpos": {NAME: FILE.blend}}}
- repouso: one scene, a row per body: the skin (CORPO.npz, medir_linhas_shorts.py) with each dressing variant
  (DIR/NAME_shorts.npz from vestir_shorts_repouso.py), and one more copy painted by the garment's skin regions
  (regioes_da_pele.py);
- movimento: per scene a row per body, one column per variant: the body and its deforming rig appended from
  MOTION.blend (a copy per column), the shorts (SHORTS.npz's mesh) carried by a Mesh Cache on CACHE_PATTERN with
  {nome} replaced (contato_pele_real.py's .pc2), or no shorts when null;
- poses: each body and rig of FILE.blend (maos_poses.py), in a row.
A label over every column. Nothing rendered.
"""
import json, os, sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
CFG = json.load(open(argv[0], encoding="utf-8"))


def w(p):
    """The config's WSL paths for Blender on Windows (blender_run.py turns only the arguments)."""
    return "G:/" + p[len("/mnt/g/"):] if p and p.startswith("/mnt/g/") else p


OUT = argv[1]
COL_M, ROW_M = 1.0, 1.6
COR = {"pele": (0.80, 0.62, 0.52, 1), "pano": (0.16, 0.28, 0.55, 1), "pano_sem": (0.55, 0.20, 0.20, 1),
       "tronco": (0.95, 0.75, 0.10, 1), "coxa_E": (0.15, 0.65, 0.25, 1), "coxa_D": (0.60, 0.20, 0.75, 1)}


def material(nome):
    m = bpy.data.materials.get(nome)
    if m is None:
        m = bpy.data.materials.new(nome)
        m.diffuse_color = COR[nome]
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = COR[nome]
    return m


def malha(nome, V, F, mat, coll):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    me.update()
    ob = bpy.data.objects.new(nome, me)
    ob.data.materials.append(material(mat))
    coll.objects.link(ob)
    return ob


def rotulo(texto, x, y, z, coll):
    c = bpy.data.curves.new("rotulo_" + texto, "FONT")
    c.body, c.size, c.align_x = texto, 0.06, "CENTER"
    t = bpy.data.objects.new("rotulo_" + texto, c)
    t.location, t.rotation_euler = (x, y, z), (1.5708, 0.0, 0.0)
    coll.objects.link(t)


def colecao(sc, nome):
    c = bpy.data.collections.new(nome)
    sc.collection.children.link(c)
    return c


def corpo_e_rig(path):
    """The rig deforming the MPFB body in path and that body, appended (a new copy each call)."""
    with bpy.data.libraries.load(w(path)) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    pares = []
    for o in objs:
        if o.type == "MESH" and any(m.name == "Hide helpers" for m in o.modifiers):
            rigs = {m.object for m in o.modifiers if m.type == "ARMATURE" and m.object}
            if len(rigs) == 1:
                pares.append((rigs.pop(), o))
    if len(pares) != 1:
        raise SystemExit("%s: expected one MPFB body with one rig, found %d" % (path, len(pares)))
    rig, body = pares[0]
    keep = {rig, body} | {o for o in objs if o.parent in (rig, body) and o.type == "EMPTY"}
    for o in objs:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    return rig, body


rel = {}
# ---------------------------------------------------------------- rest: the dressing variants and the regions
sc0 = bpy.context.scene
for o in list(sc0.objects):
    bpy.data.objects.remove(o, do_unlink=True)
R = CFG["repouso"]
sc0.name = "shorts_repouso"
for row, (nome, corpo_npz) in enumerate(R["corpos"].items()):
    c = np.load(w(corpo_npz))
    cols = [(lab, d) for lab, d in R["variantes"]] + [("regioes_da_pele", None)]
    for ci, (lab, d) in enumerate(cols):
        coll = colecao(sc0, "%s_%s" % (nome, lab))
        dx, dy = ci * COL_M, row * ROW_M
        pele = malha("pele_%s_%s" % (nome, lab), c["V"], c["F"], "pele", coll)
        pele.location = (dx, dy, 0)
        if d is None:
            sh = np.load(w(os.path.join(R["variantes"][0][1], nome + "_shorts.npz")))
            reg = np.load(w(R["regioes"][nome]))["regiao"]
            ob = malha("regioes_%s" % nome, sh["V"], sh["F"], "tronco", coll)
            for k in ("coxa_E", "coxa_D"):
                ob.data.materials.append(material(k))
            fr = reg[sh["F"]]
            maj = np.array([np.bincount(t, minlength=3).argmax() for t in fr])
            ob.data.polygons.foreach_set("material_index", maj.astype(np.int32))
            ob.data.update()
        else:
            sh = np.load(w(os.path.join(d, nome + "_shorts.npz")))
            ob = malha("shorts_%s_%s" % (nome, lab), sh["V"], sh["F"], "pano", coll)
        ob.location = (dx, dy, 0)
        top = float(c["V"][:, 2].max())
        rotulo("%s %s" % (nome, lab.replace("_", " ")), dx, dy, top + 0.15, coll)
rel["shorts_repouso"] = {n: [lab for lab, _ in R["variantes"]] + ["regioes_da_pele"] for n in R["corpos"]}

# ---------------------------------------------------------------- motion: body + rig + shorts on a Mesh Cache
for M in CFG["movimento"]:
    sc = bpy.data.scenes.new(M["cena"])
    last = 1
    for row, (nome, path) in enumerate(M["corpos"].items()):
        sh = np.load(w(M["shorts"][nome]))
        for ci, (lab, padrao) in enumerate(M["variantes"]):
            coll = colecao(sc, "%s_%s_%s" % (M["cena"], nome, lab))
            rig, body = corpo_e_rig(path)
            for o in (rig, body):
                coll.objects.link(o)
                o.hide_viewport = False
            rig.name, body.name = "rig_%s_%s" % (nome, lab), "corpo_%s_%s" % (nome, lab)
            if rig.animation_data and rig.animation_data.action:
                last = max(last, int(rig.animation_data.action.frame_range[1]))
            raiz = rig
            while raiz.parent is not None:
                raiz = raiz.parent
            W0 = raiz.matrix_world.copy()
            if padrao:
                ob = malha("shorts_%s_%s" % (nome, lab), sh["V"], sh["F"], "pano" if "sem" not in lab else "pano_sem", coll)
                mc = ob.modifiers.new("contato", "MESH_CACHE")
                mc.cache_format = "PC2"
                mc.filepath = w(padrao.format(nome=nome))
                mc.time_mode = "FRAME"
                mc.play_mode = "SCENE"
                mc.frame_start = 0.0
                ob.parent = raiz
                ob.matrix_parent_inverse = W0.inverted()
            raiz.location.x += ci * COL_M
            raiz.location.y += row * ROW_M
            rotulo("%s %s" % (nome, lab.replace("_", " ")), W0.translation.x + ci * COL_M, W0.translation.y + row * ROW_M,
                   2.0, coll)
    sc.frame_start, sc.frame_end = 1, last
    sc.render.fps = 24
    rel[M["cena"]] = {n: [lab for lab, _ in M["variantes"]] for n in M["corpos"]}

# ---------------------------------------------------------------- the hand poses
P = CFG.get("poses")
if P:
    sc = bpy.data.scenes.new(P["cena"])
    last = 1
    for ci, (nome, path) in enumerate(P["corpos"].items()):
        coll = colecao(sc, "%s_%s" % (P["cena"], nome))
        rig, body = corpo_e_rig(path)
        for o in (rig, body):
            coll.objects.link(o)
            o.hide_viewport = False
        rig.name, body.name = "rig_maos_%s" % nome, "corpo_maos_%s" % nome
        if rig.animation_data and rig.animation_data.action:
            last = max(last, int(rig.animation_data.action.frame_range[1]))
        raiz = rig
        while raiz.parent is not None:
            raiz = raiz.parent
        raiz.location.x += ci * COL_M
        rotulo("%s maos" % nome, raiz.location.x, 0, 2.0, coll)
    for m in CFG.get("poses_marcas", []):
        sc.timeline_markers.new(m[0], frame=int(m[1]))
    sc.frame_start, sc.frame_end = 1, last
    rel[P["cena"]] = list(P["corpos"])

if bpy.context.window:
    bpy.context.window.scene = sc0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("MONTAR", json.dumps(rel, ensure_ascii=False))
