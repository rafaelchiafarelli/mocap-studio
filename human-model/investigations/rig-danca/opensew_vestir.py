"""opensew-2 garments (T-shirt over trousers) on the rig-danca dance (Rafael, 2026-11-24: see the test dance on the opensew
spike's MPFB woman; the spike is mocap-blender branch fixes/0000fb/opensew-mpfb-link). Needs the patched clothing_design.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py --blend IN.blend \
        human-model/investigations/rig-danca/opensew_vestir.py MODE OUT.blend REPORT.json

MODE
- costurar (IN = 03_maos_pendulo.blend): the dance switched off (rest = MPFB's A pose), HM_body set as opensew's avatar,
  TROUSERS then TSHIRT drafted (ease 0.10, as the spike's test), sewn by opensew (`cd.sew`, every garment, inside out),
  then frozen (the solver dropped, the shape kept): opensew's own drape, nothing of ours. The dance is switched back on.
- rig (IN = the costurar file): opensew's own way to animate: `cd.finalize` per garment (weld, subdivision, thickness,
  weights from the body, Armature modifier). No physics: the garment moves as the skin around it.
- tecido (IN = the costurar file): opensew's cloth settings (`sim.setup_cloth`, layers: the T-shirt collides with the body and
  the trousers, the trousers with the body) run over the whole scene, pre-roll included. Kept as OUT_<garment>.pc2 played
  by Mesh Cache (Blender's cloth cache lives in memory only: rig-danca gotcha), then opensew's thickness and a Subsurf.
REPORT: per garment, vertices more than 2 mm inside the skin (all, and over the left / right arm) at rest, and every 10th
frame for rig and tecido.
"""
import json, os, sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
MODE, out, report_path = argv[:3]
for m in ("bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=m)
from clothing_design import build, sim

ctx, scene = bpy.context, bpy.context.scene
rig, body = bpy.data.objects["HM_rig"], bpy.data.objects["HM_body"]
TOL = 0.002
rep = {"mode": MODE, "frames": [scene.frame_start, scene.frame_end]}


def garments():
    return sim.garment_layers(ctx)


def body_tree():
    """The evaluated body (helpers masked) with, per face, whether it lies on each arm (weighted over 0.5 to upper_arm or
    forearm, Rigify metarig names; L = the body's left)."""
    dg = ctx.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    # the Mask modifier (helpers) renumbers the vertices: read the arm weights off the evaluated mesh itself
    face_arm = {}
    for s in "LR":
        idx = {body.vertex_groups[n].index for n in (f"upper_arm.{s}", f"forearm.{s}") if n in body.vertex_groups}
        on = [sum(g.weight for g in v.groups if g.group in idx) > 0.5 for v in me.vertices]
        face_arm[s] = [all(on[i] for i in p) for p in polys]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys), face_arm


def garment_world(g):
    dg = ctx.evaluated_depsgraph_get()
    ev = g.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def inside(g, tree_arm):
    tree, face_arm = tree_arm
    n = {"total": 0, "L": 0, "R": 0}
    pts = garment_world(g)
    for p in pts:
        loc, nrm, fi, _ = tree.find_nearest(p)
        if loc is not None and (p - loc).dot(nrm) < -TOL:
            n["total"] += 1
            for s in "LR":
                if face_arm[s] is not None and face_arm[s][fi]:
                    n[s] += 1
    n["verts"] = len(pts)
    return n


def measure(label):
    ta = body_tree()
    return {g.cd.garment: dict(inside(g, ta), frame=scene.frame_current) for g in garments()}


def save():
    scene.frame_set(scene.frame_start)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if MODE == "costurar":
    action = rig.animation_data.action
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    scene.frame_set(scene.frame_start)
    for o in ctx.selected_objects:
        o.select_set(False)
    body.select_set(True)
    ctx.view_layer.objects.active = body
    bpy.ops.cd.set_avatar()
    for preset in ("TROUSERS", "TSHIRT"):
        bpy.ops.cd.add_garment(preset=preset, fit=0.10)
    bpy.ops.cd.sew(all_garments=True)
    for g in garments():
        sim.freeze_garment(ctx, g)
    rep["rest"] = measure("rest")
    rig.animation_data.action = action
    save()

elif MODE == "rig":
    for g in garments():
        scene.cd.garment_name = g.cd.garment
        scene.cd.bind_armature = True
        bpy.ops.cd.finalize()
    rep["frames_inside"] = []
    for f in range(scene.frame_start, scene.frame_end + 1, 10):
        scene.frame_set(f)
        rep["frames_inside"].append(measure(f))
        print("FRAME", f, rep["frames_inside"][-1])
    save()

elif MODE == "tecido":
    scene.frame_set(scene.frame_start)
    sim.ensure_collider(ctx, body)
    for g in garments():
        sim.setup_cloth(ctx, g)
    sim.setup_layers(ctx)
    for g in garments():
        for m in g.modifiers:
            if m.type == "CLOTH":
                m.point_cache.frame_start, m.point_cache.frame_end = scene.frame_start, scene.frame_end
        for m in g.modifiers:
            if m.type in sim.DISPLAY_MODS:
                m.show_viewport = False
    played = {g.name: [] for g in garments()}
    rep["frames_inside"] = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        dg = ctx.evaluated_depsgraph_get()
        for g in garments():
            me = g.evaluated_get(dg).to_mesh()
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            g.evaluated_get(dg).to_mesh_clear()
            played[g.name].append(co.reshape(-1, 3))
        if (f - scene.frame_start) % 10 == 0 or f == scene.frame_end:
            rep["frames_inside"].append(measure(f))
            print("FRAME", f, rep["frames_inside"][-1])
    base = os.path.splitext(out)[0]
    rep["point_caches"] = {}
    for g in garments():
        frames = played[g.name]
        assert len(frames[0]) == len(g.data.vertices), (g.name, len(frames[0]), len(g.data.vertices))
        pc2 = f"{base}_{g.cd.garment}.pc2"
        with open(pc2, "wb") as fh:
            fh.write(b"POINTCACHE2\0" + np.array([1, len(frames[0])], "<i4").tobytes() + np.array([0.0, 1.0], "<f4").tobytes()
                     + np.array([len(frames)], "<i4").tobytes())
            fh.write(np.stack(frames).astype("<f4").tobytes())
        for m in [m for m in g.modifiers if m.type == "CLOTH"]:
            g.modifiers.remove(m)
        mc = g.modifiers.new("tecido_simulado", "MESH_CACHE")
        mc.cache_format, mc.frame_start = "PC2", scene.frame_start
        sim.add_thickness(g, scene.cd.thickness if scene.cd.thickness > 0 else 0.002)
        # opensew's order_modifiers (inside add_thickness) puts its Subsurf/Solidify first; the cache holds the base mesh's
        # vertices, so it must come first or it does nothing (first run: the garments stood still)
        ctx.view_layer.objects.active = g
        with ctx.temp_override(object=g):
            bpy.ops.object.modifier_move_to_index(modifier=mc.name, index=0)
        for m in g.modifiers:
            if m.type in sim.DISPLAY_MODS:
                m.show_viewport = True
        rep["point_caches"][g.cd.garment] = os.path.basename(pc2)
    save()
    # paths relative to the saved file, set after saving (Blender rewrites them on save-as: pose-capture gotcha)
    for g in garments():
        for m in g.modifiers:
            if m.type == "MESH_CACHE":
                m.filepath = "//" + os.path.basename(f"{base}_{g.cd.garment}.pc2")
    bpy.ops.wm.save_mainfile()
else:
    raise SystemExit("MODE: costurar | rig | tecido")

json.dump(rep, open(report_path, "w"), indent=1)
print("REPORT", json.dumps(rep)[:2000])
