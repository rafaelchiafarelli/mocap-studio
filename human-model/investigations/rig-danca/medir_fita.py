"""The editor's own tape (hm_editor/tape.py, the "Medidas de modelagem" panel) on any MPFB body in a .blend, headless,
with the same rest positions as human.all_verts (shape keys mixed, no armature). Supersedes medir_corpo.py's girths
(Rafael 2026-11-29: Cibele = caminhada_16_16.blend's "corpo", Carla = 2nd_test_female.blend's "Human").

    BLENDER -b BODY.blend --python human-model/investigations/rig-danca/medir_fita.py -- OUT.json
"""
import sys, json
import bpy, numpy as np
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hm_editor"))
import tape
argv = sys.argv[sys.argv.index("--") + 1:]
body = [o for o in bpy.data.objects if o.type == "MESH" and any(m.name == "Hide helpers" for m in o.modifiers)][0]
keys = body.data.shape_keys.key_blocks
n = len(body.data.vertices)
def read(k):
    c = np.empty(n * 3); k.data.foreach_get("co", c); return c
basis = read(keys[0]); mix = basis.copy()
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
values, lines, m = tape.measure(topo, verts)
out = {"corpo": body.name, "arquivo": bpy.data.filepath,
       "medidas_cm": {mm.label: round(values[mm.key] * 100, 1) for mm in tape.MEASURES}}
json.dump(out, open(argv[0], "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps(out, ensure_ascii=False))
