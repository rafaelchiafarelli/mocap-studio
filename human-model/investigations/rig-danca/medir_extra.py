"""Every pattern-making measure of an MPFB body: the editor's tape (hm_editor/tape.py) plus fita_extra.py's
contorno de cava, gancho total/frente/costas, comprimento do corpo, and the gancho sentado with the body seated
(thighs turned 90 degrees forward, shins down) through its rig. A body without a rig gets MPFB's rigify.human for the
measure only (the file is not saved). Rafael 2026-11-29: Cibele and Carla.

    BLENDER -b BODY.blend --python human-model/investigations/rig-danca/medir_extra.py -- OUT.json NAME

Needs MPFB enabled in that Blender only when the body has no rig (the opensew test Blender has it).
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import tape, fita_extra

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, NAME = argv[0], argv[1]
body = [o for o in bpy.data.objects if o.type == "MESH" and any(m.name == "Hide helpers" for m in o.modifiers)][0]


def rest_verts():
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
    return mix.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


index = {g.index: g.name for g in body.vertex_groups}
groups = {nm: [] for nm in index.values()}
for v in body.data.vertices:
    for e in v.groups:
        if e.weight > 0:
            groups[index[e.group]].append(v.index)
topo = tape.Topology([list(p.vertices) for p in body.data.polygons], groups)
standing = rest_verts()
values, _, m = tape.measure(topo, standing)
extra, paths, _ = fita_extra.extra(topo, standing)

# ---- seated
rig = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
added_rig = rig is None
if added_rig:
    for mod in ("rigify", "bl_ext.user_default.mpfb"):
        bpy.ops.preferences.addon_enable(module=mod)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    rig = HumanService.add_builtin_rig(body, "rigify.human")
bones = {b.name for b in rig.data.bones}
merged = []
for vg in list(body.vertex_groups):      # rigify.human's orphan twist groups (see CLAUDE.md): merged into their bone
    nm = vg.name
    if nm in bones or not (nm.startswith("DEF-") and nm.endswith(".001")) or nm[4:-4] not in bones:
        continue
    base = body.vertex_groups.get(nm[4:-4]) or body.vertex_groups.new(name=nm[4:-4])
    for v in body.data.vertices:
        for e in v.groups:
            if e.group == vg.index and e.weight > 0:
                base.add([v.index], e.weight, "ADD")
    merged.append(nm)
rig.data.pose_position = "POSE"
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()


def turn(name, deg):
    pb = rig.pose.bones[name]
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


for side in ("L", "R"):
    turn("thigh." + side, -90.0)
    turn("shin." + side, 90.0)
for mo in body.modifiers:
    if mo.type == "MASK":
        mo.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me = ev.to_mesh()
seated = np.array([v.co for v in me.vertices])
ev.to_mesh_clear()
W = np.array(body.matrix_world)
seated = seated @ W[:3, :3].T + W[:3, 3]
extra["gancho_sentado"] = fita_extra.seated_rise(standing, seated, m, m["joint"])

cm = lambda x: round(float(x) * 100, 1)
out = {"personagem": NAME, "corpo": body.name, "arquivo": bpy.data.filepath,
       "rig_adicionado_so_para_medir": added_rig, "grupos_orfaos_juntados": merged,
       "medidas_cm": {mm.key: cm(values[mm.key]) for mm in tape.MEASURES},
       "rotulos": {mm.key: mm.label for mm in tape.MEASURES},
       "novas_cm": {k: cm(v) for k, v in extra.items()},
       "caminhos": {"contorno_cava": np.round(paths["contorno_cava"], 4).tolist(),
                    "gancho_yz": np.round(paths["gancho"], 4).tolist()}}
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print("RESULT", json.dumps({k: out[k] for k in ("personagem", "novas_cm", "rig_adicionado_so_para_medir")}, ensure_ascii=False))
print("RESULT2", json.dumps(out["medidas_cm"]))
