"""The dressed shorts into one .blend with every body (Rafael 2026-12-08, roupas-parametricas vestir-no-repouso task 2).

    BLENDER -b linhas_do_shorts.blend --python human-model/investigations/rig-danca/importar_shorts.py -- \
        LINHAS_DIR SHORTS_DIR OUT_DIR NAME [NAME ...]

Opens medir_linhas_shorts.py's .blend (all bodies side by side, their lines), adds each body's shorts from
vestir_shorts_repouso.py (NAME_shorts.npz), moved by the body's own offset (NAME_linhas_shorts.json), one material per
piece in the sheet's colours (ficha_shorts.COLOR), and saves OUT_DIR/shorts_no_corpo.blend with its .bat.
"""
import json, os, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ficha_shorts import COLOR

argv = sys.argv[sys.argv.index("--") + 1:]
LINHAS, SHORTS, OUT = argv[:3]
NOMES = argv[3:]
BLENDER_BAT = r"G:\mocap-studio-downloads\apps\blender\5.2.2\blender-5.2.2-windows-x64\blender.exe"
COR = dict(COLOR, Cos=COLOR["Cos"])


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


for nome in NOMES:
    lin = json.load(open(os.path.join(LINHAS, nome + "_linhas_shorts.json"), encoding="utf-8"))
    d = np.load(os.path.join(SHORTS, nome + "_shorts.npz"))
    V = d["V"] + np.array((lin["deslocamento_x_m"], 0.0, 0.0))
    me = bpy.data.meshes.new(nome + "_shorts")
    me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in d["F"]])
    pecas = [str(n) for n in d["nomes"]]
    for p in pecas:
        mat = bpy.data.materials.new("%s_%s" % (nome, p))
        mat.diffuse_color = hexrgb(COR[p])
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", d["peca"].astype(np.int32))
    me.update()
    ob = bpy.data.objects.new(nome + "_shorts", me)
    coll = bpy.data.collections.new("shorts_" + nome)
    bpy.context.scene.collection.children.link(coll)
    coll.objects.link(ob)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "shorts_no_corpo.blend"), copy=True)
with open(os.path.join(OUT, "abrir_shorts_no_corpo.bat"), "w", newline="\r\n") as f:
    f.write('@echo off\nstart "" "%s" "%%~dp0shorts_no_corpo.blend"\n' % BLENDER_BAT)
print("RESULT", os.path.join(OUT, "shorts_no_corpo.blend"))
