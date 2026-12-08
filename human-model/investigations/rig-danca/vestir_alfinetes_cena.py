"""A Blender file where Rafael pins the jacket by hand in ZOZO's panel (2026-11-29: "the pins would work like buttons
or hand sewing").

The G jacket without hood as vestir_t_exportar.py rolled it round the T-posed Cibele (the start of the best result,
`vestir_no_corpo_T_sem_capuz_costura2s`), every seam a loose edge between its two points (ZOZO's own stitches, in the
same object), Cibele in T as a static collider with friction 0.5. ZOZO groups: SHELL "casaco" (the Wool values
vestir_zozo_rodar.py uses), STATIC "corpo". Gravity off until --gravidade-quadro, then on. The Windows Native
connection of moldes_em_volta_zozo.blend. No pins: Rafael makes them.

    BLENDER -b --python human-model/investigations/rig-danca/vestir_alfinetes_cena.py -- ENTRADA_DIR OUT.blend
        [--quadros 120] [--fps 24] [--gravidade-quadro 72] [--projeto casaco_alfinetes]
"""
import importlib, os, sys
import addon_utils
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=str: c(argv[argv.index(k) + 1]) if k in argv else d
N_FRAMES, FPS, G_FRAME = opt("--quadros", 120, int), opt("--fps", 24, int), opt("--gravidade-quadro", 72, int)
PROJECT = opt("--projeto", "casaco_alfinetes")

name = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith(".ppf_contact_solver"))
addon_utils.enable(name, default_set=True)
solver = importlib.import_module(name + ".ops.api").solver

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable(name, default_set=True)
solver.clear()

g = np.load(os.path.join(ENT, "cibele_casaco.npz"))
b = np.load(os.path.join(ENT, "cibele_corpo.npz"))
V, F = g["V"], g["F"]
seams = [g["seam_%d" % i] for i in range(len(g["seam_names"]))]
pairs = np.concatenate(seams)


def mesh_object(oname, V, F, E, rgb):
    me = bpy.data.meshes.new(oname)
    me.from_pydata(np.asarray(V).tolist(), [tuple(map(int, e)) for e in E], np.asarray(F).tolist())
    me.update()
    o = bpy.data.objects.new(oname, me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(oname)
    m.diffuse_color = (*rgb, 1.0)
    o.data.materials.append(m)
    return o


casaco = mesh_object("casaco", V, F, pairs, (0.45, 0.5, 0.75))
# each seam as a vertex group, so Rafael can select a seam's points (Edit Mode > Vertex Groups > Select)
for sn, s in zip(g["seam_names"], seams):
    vg = casaco.vertex_groups.new(name="costura " + str(sn))
    vg.add(sorted(set(s.ravel().tolist())), 1.0, "REPLACE")
corpo = mesh_object("cibele_T", b["frames"][0], b["F"], [], (0.8, 0.68, 0.6))

gc = solver.create_group("casaco", type="SHELL")
gc.add("casaco")
gc.param.shell_density = 1.0
gc.param.shell_young_modulus = 2000.0
gc.param.bend = 3.67
gc.param.friction = 0.4
for k, v in (("enable_strain_limit", True), ("strain_limit_percent", 8.0)):
    try:
        setattr(gc.param, k, v)
    except Exception as e:
        print("AVISO", k, e)
gb = solver.create_group("corpo", type="STATIC")
gb.add("cibele_T")
gb.param.friction = 0.5

solver.param.frame_count = N_FRAMES
solver.param.frame_rate = FPS
solver.param.gravity = (0.0, 0.0, 0.0)
solver.param.dyn("gravity").time(G_FRAME - 1).hold().time(G_FRAME).change((0.0, 0.0, -9.8))
for k, v in (("server_type", "WIN_NATIVE"), ("win_native_path", r"G:\mocap-studio-downloads\apps\zozo\solver-2026-11-25-15-15"),
             ("native_device", "GPU"), ("native_gpu_backend", "CUDA"), ("project_name", PROJECT)):
    setattr(solver.param, k, v)

sc = bpy.context.scene
sc.frame_start, sc.frame_end, sc.render.fps = 1, N_FRAMES, FPS
sc.frame_set(1)
bpy.context.view_layer.objects.active = casaco
casaco.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("OK", OUT, "casaco", len(V), "pontos,", len(pairs), "costuras (arestas soltas); corpo", len(b["frames"][0]), "pontos")
