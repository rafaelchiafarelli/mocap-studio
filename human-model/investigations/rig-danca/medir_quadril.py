"""The hip line on an MPFB body (Rafael 2026-12-07): the waist, the navel, the glutes and the hip line, with their
girths, and a .blend with each section drawn on the body to check by eye.

    BLENDER -b BODY.blend --python human-model/investigations/rig-danca/medir_quadril.py -- OUT_DIR NAME [PIECE]

PIECE is a garment of fichas_ard.json (default shorts_ARD031); its `linha_do_quadril` is the rule: by default halfway
between the navel's and the glutes' sections (fita_extra.linha_do_quadril), or a declared depth under the waist.
Rest pose, shape keys mixed as medir_linha_cos.py does. Writes OUT_DIR/NAME_linha_do_quadril.json, the body file
saved as OUT_DIR/NAME_linha_do_quadril.blend (rig in rest position; curves `secao_*` and an empty `umbigo` in the
collection `linha_do_quadril`) and its abrir_NAME_linha_do_quadril.bat.
"""
import json, os, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import tape, fita_extra

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_DIR, NAME = argv[0], argv[1]
PIECE = argv[2] if len(argv) > 2 else "shorts_ARD031"
BLENDER_BAT = r"G:\mocap-studio-downloads\apps\blender\5.2.2\blender-5.2.2-windows-x64\blender.exe"
COLOURS = {"cintura": (0.2, 0.4, 1.0, 1), "umbigo": (0.1, 0.8, 0.3, 1), "linha_do_quadril": (1.0, 0.1, 0.1, 1),
           "gluteos": (1.0, 0.7, 0.0, 1)}

body = [o for o in bpy.data.objects if o.type == "MESH" and any(m.name == "Hide helpers" for m in o.modifiers)][0]
keys = body.data.shape_keys.key_blocks
n = len(body.data.vertices)


def read(k):
    c = np.empty(n * 3)
    k.data.foreach_get("co", c)
    return c


basis = read(keys[0])
mix = basis.copy()
for k in keys[1:]:
    if k.value != 0:
        mix += k.value * (read(k) - basis)
M = np.array(body.matrix_world)
verts = mix.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
index = {g.index: g.name for g in body.vertex_groups}
groups = {nm: [] for nm in index.values()}
for v in body.data.vertices:
    for e in v.groups:
        if e.weight > 0:
            groups[index[e.group]].append(v.index)
topo = tape.Topology([list(p.vertices) for p in body.data.polygons], groups)
m = tape.landmarks(topo, verts)
regra = json.load(open(os.path.join(HERE, "fichas_ard.json"), encoding="utf-8"))[PIECE]["linha_do_quadril"]
r = fita_extra.linha_do_quadril(topo, verts, m, regra)

cm = lambda x: round(float(x) * 100, 2)
out = {"personagem": NAME, "arquivo": bpy.data.filepath, "peca": PIECE, "regra": regra}
for k in ("cintura", "umbigo", "gluteos", "linha_do_quadril"):
    row = {"do_chao_cm": cm(r[k]["z"] - m["floor"]), "abaixo_da_cintura_cm": cm(m["waist"] - r[k]["z"]),
           "contorno_cm": cm(r[k]["contorno"])}
    if k == "umbigo":
        row["profundidade_mm"] = round(r[k]["profundidade"] * 1000, 1)
    out[k] = row
out["perfil_frente"] = {"do_chao_cm": [cm(z - m["floor"]) for z in r["perfil"]["z"]], "y_cm": [cm(y) for y in r["perfil"]["y"]]}
os.makedirs(OUT_DIR, exist_ok=True)
base = os.path.join(OUT_DIR, NAME + "_linha_do_quadril")
json.dump(out, open(base + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# the sections on the body, at rest
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        ob.data.pose_position = "REST"
coll = bpy.data.collections.new("linha_do_quadril")
bpy.context.scene.collection.children.link(coll)
for k, colour in COLOURS.items():
    loop = tape._girth_loop(topo, verts, r[k]["z"])
    cu = bpy.data.curves.new("secao_" + k, "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", 0.003
    sp = cu.splines.new("POLY")
    sp.points.add(len(loop) - 1)
    for p, q in zip(sp.points, loop):
        p.co = (q[0], q[1], q[2], 1.0)
    sp.use_cyclic_u = True
    mat = bpy.data.materials.new("secao_" + k)
    mat.diffuse_color = colour
    cu.materials.append(mat)
    ob = bpy.data.objects.new("secao_%s_%.1fcm" % (k, cm(r[k]["contorno"])), cu)
    coll.objects.link(ob)
front = r["perfil"]
i = int(np.argmin(np.abs(front["z"] - r["umbigo"]["z"])))
e = bpy.data.objects.new("umbigo", None)
e.empty_display_type, e.empty_display_size = "SPHERE", 0.01
e.location = (float((verts[:tape.N_BODY, 0].min() + verts[:tape.N_BODY, 0].max()) / 2), float(front["y"][i]), float(front["z"][i]))
coll.objects.link(e)
bpy.ops.wm.save_as_mainfile(filepath=base + ".blend", copy=True)
with open(os.path.join(OUT_DIR, "abrir_%s_linha_do_quadril.bat" % NAME), "w", newline="\r\n") as f:
    f.write('@echo off\nstart "" "%s" "%%~dp0%s_linha_do_quadril.blend"\n' % (BLENDER_BAT, NAME))
print("RESULT", json.dumps({k: out[k] for k in ("cintura", "umbigo", "gluteos", "linha_do_quadril")}, ensure_ascii=False))
