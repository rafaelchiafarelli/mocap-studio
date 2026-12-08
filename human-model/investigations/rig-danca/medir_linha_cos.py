"""The body at a low waistband line (Rafael 2026-12-07: the ARD-031 shorts are low-rise): for each depth X under
the natural waist (the tape's narrowest girth), the girth there and the crotch length (front, back, total) measured
from that line instead of from the waist, with the editor's tape and fita_extra.py's crotch path.

    BLENDER -b BODY.blend --python human-model/investigations/rig-danca/medir_linha_cos.py -- OUT.json NAME [MAX_CM]

Rest pose, shape keys mixed as medir_extra.py does. Writes, per whole cm from 0 to MAX_CM (default 10):
{"X": {"contorno": cm, "gancho_frente": cm, "gancho_costas": cm, "gancho_total": cm, "altura_do_chao": cm}}.
"""
import json, os, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import tape, fita_extra

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, NAME = argv[0], argv[1]
MAX_CM = int(argv[2]) if len(argv) > 2 else 10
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
cm = lambda x: round(float(x) * 100, 2)

rows = {}
for X in range(0, MAX_CM + 1):
    z = m["waist"] - X / 100.0
    girth = tape.length_of(tape._girth_loop(topo, verts, z))
    try:
        g = fita_extra.gancho(topo, verts, dict(m, waist=z))
    except ValueError as e:                 # the hull walk missed the lowest point
        rows[str(X)] = {"contorno": cm(girth), "erro_gancho": str(e), "altura_do_chao": cm(z - m["floor"])}
        continue
    rows[str(X)] = {"contorno": cm(girth), "gancho_frente": cm(g["gancho_frente"]), "gancho_costas": cm(g["gancho_costas"]),
                    "gancho_total": cm(g["gancho_total"]), "altura_do_chao": cm(z - m["floor"])}
out = {"personagem": NAME, "arquivo": bpy.data.filepath, "cintura_do_chao_cm": cm(m["waist"] - m["floor"]),
       "gancho_do_chao_cm": cm(m["crotch"] - m["floor"]), "por_cm_abaixo_da_cintura": rows}
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps(out, ensure_ascii=False))
