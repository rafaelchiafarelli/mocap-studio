"""Posing by hand with opensew-2 garments (Rafael, 2026-11-25): the body follows the controls live, and the garments follow
the body two ways, side by side, to switch on and off.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        --blend 04_roupa_costurada_repouso.blend human-model/investigations/rig-danca/opensew_pose.py OUT.blend REPORT.json

- HM_rig follows HM_controles live: each bone keeps a Copy Transforms to its `ORG-` twin (what bake_rig.py does while
  baking, kept here, nothing baked). The dance's keys are taken off both rigs.
- Controls keyed at rest on frame 1 (where the garments were sewn; the cloth starts from there); no example pose
  (Rafael, 2026-11-26: the dance's pose at frame 200 turned and moved the whole body). The scene runs 1..FRAMES.
- `--fixar K` (default 5): the live cloth pinned by how tight it fits at rest, goal carried by the rig; 0 = no pin.
- Saved in Pose Mode on HM_controles, drawn in front of the body.
- Collection `roupa_tecido`: the sewn garments with opensew's cloth (sim.setup_cloth, layers: the T-shirt over the
  trousers), live, cache from frame 1. Blender simulates only while frames advance from 1.
- Collection `roupa_presa_ao_rig`: copies of them bound to HM_rig as opensew's Finalize does (weights from the body,
  Armature), no physics, follows at once. Hidden at start (both at once overlap).
"""
import json, sys
import bpy
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
out, report_path = argv[:2]
# pin stiffness of the live cloth held by how tight it fits at rest (0 = no pin, as the first 06)
PIN_K = float(argv[argv.index("--fixar") + 1]) if "--fixar" in argv else 5.0
PIN_TIGHT, PIN_LOOSE, PIN_W = 0.006, 0.03, 0.8
for m in ("bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=m)
from clothing_design import sim

FRAMES = 60
ctx, scene = bpy.context, bpy.context.scene
rig, ctl, body = bpy.data.objects["HM_rig"], bpy.data.objects["HM_controles"], bpy.data.objects["HM_body"]
rep = {}

# no dance: both rigs at rest, HM_rig copying the controls live
for o in (rig, ctl):
    if o.animation_data:
        o.animation_data.action = None
    for pb in o.pose.bones:
        pb.matrix_basis.identity()
names = [pb.name for pb in rig.pose.bones if "ORG-" + pb.name in ctl.pose.bones]
for n in names:
    c = rig.pose.bones[n].constraints.new("COPY_TRANSFORMS")
    c.name, c.target, c.subtarget = "segue_controles", ctl, "ORG-" + n
rep["bones_following_controls"] = len(names)

scene.frame_start, scene.frame_end = 1, FRAMES
scene.frame_set(1)


def key_controls(frame):
    for pb in ctl.pose.bones:
        pb.keyframe_insert("location", frame=frame)
        rot = "rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler"
        pb.keyframe_insert(rot, frame=frame)
        pb.keyframe_insert("scale", frame=frame)


key_controls(1)
scene.frame_set(1)
# arms and legs run in IK (IK_FK 0): the FK controls show but move nothing, so they are hidden (Rafael, 2026-11-26)
for bc in ctl.data.collections_all:
    if bc.name.endswith("(FK)"):
        bc.is_visible = False

# the two sets of garments
garments = sim.garment_layers(ctx)


def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if name not in scene.collection.children:
        scene.collection.children.link(c)
    return c


tecido, presa = collection("roupa_tecido"), collection("roupa_presa_ao_rig")
for g in garments:
    copy = g.copy()
    copy.data = g.data.copy()
    copy.name = g.name.replace("CD_Garment_", "presa_ao_rig_")
    copy.cd.is_garment = False  # not one of opensew's layers: the cloth must not collide with it
    presa.objects.link(copy)
    for m in [m for m in copy.modifiers if m.type in ("COLLISION", "CLOTH")]:
        copy.modifiers.remove(m)
    ok, msg = sim.bind_to_armature(ctx, copy, body)
    sim.add_thickness(copy, scene.cd.thickness)
    rep[copy.name] = msg
    for c in list(g.users_collection):
        if c is not tecido:
            if c.name.startswith("CD_Colliders"):
                continue  # opensew's collider sets keep the inner garment
            c.objects.unlink(g)
    if g.name not in tecido.objects:
        tecido.objects.link(g)

sim.ensure_collider(ctx, body)
for g in garments:
    sim.setup_cloth(ctx, g)
sim.setup_layers(ctx)
if PIN_K > 0:
    # Rafael 2026-11-27: the T-shirt never stopped moving with the body still. It was not a swing that damping cuts
    # (air damping 5-10 and spring damping x2-3 left it the same or worse) but the collar fighting the neck. Held by
    # how tight it fits at rest, as rig-danca's dress: 0.8 within 6 mm of the skin, free from 3 cm, the goal carried
    # by the rig (Armature before Cloth). Still body, frames 31-60: T-shirt 0.35 -> 0.14 mm/frame, trousers 0.10 -> 0.005.
    e = body.evaluated_get(ctx.evaluated_depsgraph_get())
    me = e.to_mesh()
    tree = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
    for g in garments:
        sim.bind_to_armature(ctx, g, body)
        vg = g.vertex_groups.get("fixar") or g.vertex_groups.new(name="fixar")
        for v in g.data.vertices:
            dist = tree.find_nearest(g.matrix_world @ v.co)[3]
            w = PIN_W if dist <= PIN_TIGHT else (0.0 if dist >= PIN_LOOSE else PIN_W * (PIN_LOOSE - dist) / (PIN_LOOSE - PIN_TIGHT))
            vg.add([v.index], w, "REPLACE")
        for m in g.modifiers:
            if m.type == "CLOTH":
                m.settings.vertex_group_mass, m.settings.pin_stiffness = "fixar", PIN_K
rep["pin_stiffness"] = PIN_K
for g in garments:
    for m in g.modifiers:
        if m.type == "CLOTH":
            m.point_cache.frame_start, m.point_cache.frame_end = 1, FRAMES
    # no Solidify on the live cloth (opensew sews with the Subsurf only): with it the T-shirt sagged 13 cm by frame 60,
    # without it 2 cm (2026-11-25 runs)
    rep[g.name] = [m.type for m in g.modifiers]
ctx.view_layer.layer_collection.children[presa.name].hide_viewport = True
# the controls drawn in front of the body, and the file opening in Pose Mode on them (Rafael, 2026-11-27)
ctl.show_in_front = True
for o in ctx.selected_objects:
    o.select_set(False)
ctl.select_set(True)
ctx.view_layer.objects.active = ctl
with ctx.temp_override(active_object=ctl, object=ctl):
    bpy.ops.object.mode_set(mode="POSE")
for g in garments:  # mark the caches outdated: the file opens with nothing simulated yet
    for m in g.modifiers:
        if m.type == "CLOTH":
            m.settings.quality = m.settings.quality

bpy.ops.wm.save_as_mainfile(filepath=out)
json.dump(rep, open(report_path, "w"), indent=1)
print("REPORT", json.dumps(rep))
