"""The skin and the carrier bones of a moving body, per frame, for the garment's contact outside Blender
(roupas-parametricas roupa-na-armadura tasks 1-2, Rafael 2026-12-08).

    python3 human-model/blender_run.py --blend MOTION.blend human-model/investigations/rig-danca/exportar_pele_quadros.py OUT.npz [--passo N]

MOTION.blend: a rig_danca step file (03_seios_mola.blend) or a caminhada_cmu.py file: one MPFB body (the mesh with
the "Hide helpers" modifier) deformed by one armature. Every frame of the scene, in order (the breast springs need the
frames in order), with --passo N every Nth frame kept.

Writes OUT.npz:
- F (T x 3): the skin's triangles, helpers out (vertices under tape.N_BODY, as medir_linhas_shorts.py);
- repouso (N x 3): the skin with the armature in rest position, world, metres;
- V (frames x N x 3, float32): the evaluated skin, world;
- quadros: the frame numbers;
- regioes ("tronco", "coxa_E", "coxa_D") and pesos (3 x N): each skin vertex's weight in each region, summed over its
  deform groups (tronco: spine to spine.003 and pelvis, its helpers included; coxa_E/D: the thigh and its twist bone,
  "DEF-" or not);
- ossos (the carrier bones: pelvis, left thigh, right thigh), ossos_repouso (3 x 4 x 4, world at rest),
  ossos_quadros (frames x 3 x 4 x 4, world).
"""
import os, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "hm_editor"))
import corpos_juntos as CJ
import tape

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
PASSO = int(argv[argv.index("--passo") + 1]) if "--passo" in argv else 1
NB = tape.N_BODY

body = CJ.corpo(list(bpy.context.scene.objects))
rigs = list({m.object for m in body.modifiers if m.type == "ARMATURE" and m.object})
if len(rigs) != 1:
    raise SystemExit("expected one deforming armature on %s, found %d" % (body.name, len(rigs)))
rig = rigs[0]

REGIOES = ("tronco", "coxa_E", "coxa_D")


def regiao_do_grupo(nome):
    n = nome[4:] if nome.startswith("DEF-") else nome
    if n in ("spine", "spine.001", "spine.002", "spine.003") or n.startswith("pelvis"):     # not neck and head
        return 0
    if n.startswith("thigh.L"):
        return 1
    if n.startswith("thigh.R"):
        return 2
    return None


reg_of = {g.index: regiao_do_grupo(g.name) for g in body.vertex_groups}
pesos = np.zeros((3, NB), dtype=np.float32)
for v in body.data.vertices[:NB]:
    for e in v.groups:
        r = reg_of.get(e.group)
        if r is not None:
            pesos[r, v.index] += e.weight
if (pesos.sum(1) == 0).any():
    raise SystemExit("a region has no weights: groups %s" % sorted(g.name for g in body.vertex_groups)[:80])


def osso(*nomes):
    for n in nomes:
        if n in rig.pose.bones:
            return n
    raise SystemExit("none of %s in %s" % (nomes, rig.name))


OSSOS = (osso("DEF-spine", "spine", "pelvis"), osso("DEF-thigh.L", "thigh.L", "thigh_l"), osso("DEF-thigh.R", "thigh.R", "thigh_r"))
tris = np.array([(p[0], p[k], p[k + 1]) for p in (list(q.vertices) for q in body.data.polygons) if max(p) < NB
                 for k in range(1, len(p) - 1)], dtype=np.int64)


def pele():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, dtype=np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)[:NB].astype(np.float64)
    M = np.array(ev.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def mats():
    W = np.array(rig.matrix_world)
    return np.array([W @ np.array(rig.pose.bones[n].matrix) for n in OSSOS])


sc = bpy.context.scene
sc.frame_set(sc.frame_start)
pose_position = rig.data.pose_position
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
repouso = pele()
W = np.array(rig.matrix_world)
ossos_repouso = np.array([W @ np.array(rig.data.bones[n].matrix_local) for n in OSSOS])
rig.data.pose_position = pose_position
bpy.context.view_layer.update()

quadros, Vs, Ms = [], [], []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f)
    if (f - sc.frame_start) % PASSO:
        continue
    quadros.append(f)
    Vs.append(pele().astype(np.float32))
    Ms.append(mats())
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
np.savez(OUT, F=tris, repouso=repouso, V=np.array(Vs), quadros=np.array(quadros), regioes=np.array(REGIOES),
         pesos=pesos, ossos=np.array(OSSOS), ossos_repouso=ossos_repouso, ossos_quadros=np.array(Ms),
         fps=sc.render.fps, arquivo=bpy.data.filepath)
print("exportar_pele_quadros: %d frames (%d-%d), %d vertices, %d triangles, bones %s, rig %s"
      % (len(quadros), quadros[0], quadros[-1], NB, len(tris), OSSOS, rig.name))
