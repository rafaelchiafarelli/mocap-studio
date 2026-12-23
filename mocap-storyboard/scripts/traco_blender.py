"""Blender side of the line engine: a panel's .blend -> what the ink needs.

blender -b <panel.blend> --factory-startup --python traco_blender.py -- <out folder>

The panel's .blend: a camera, lights, and one top-level collection per drawing
layer. Pieces may be linked from other .blend files as collection instances;
they are made real in memory only, no .blend is ever written.
A material's viewport colour (diffuse_color) is its flat ink colour. A
material whose name ends in "_luz" is lit by itself and gets no shading.

Writes strokes.json (Line Art strokes in pixels) and passes.npz (material ids
and the light on a white surface).
"""
import json
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
cam = scene.camera
W, H = scene.render.resolution_x, scene.render.resolution_y
layers = [c for c in scene.collection.children if c.all_objects]


def realize_instances():
    for coll in layers:
        for empty in [o for o in coll.all_objects if o.instance_type == "COLLECTION"]:
            bpy.ops.object.select_all(action="DESELECT")
            before = set(bpy.data.objects)
            empty.select_set(True)
            bpy.context.view_layer.objects.active = empty
            bpy.ops.object.duplicates_make_real()
            for o in set(bpy.data.objects) - before:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                coll.objects.link(o)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.make_local(type="ALL")


def strokes():
    gp_data = bpy.data.grease_pencils.new("traco")
    gp = bpy.data.objects.new("traco", gp_data)
    scene.collection.objects.link(gp)
    mat = bpy.data.materials.new("traco")
    bpy.data.materials.create_gpencil_data(mat)
    gp_data.materials.append(mat)
    for coll in layers:
        for kind in ("contour", "inner"):
            name = f"{coll.name}|{kind}"
            gp_data.layers.new(name)
            m = gp.modifiers.new(name, "LINEART")
            m.source_type = "COLLECTION"
            m.source_collection = coll
            m.target_layer = name
            m.target_material = mat
            m.use_contour = kind == "contour"
            m.use_crease = m.use_material = m.use_intersection = kind == "inner"
            m.use_loose = m.use_edge_mark = False
            m.crease_threshold = 2.44  # 140 degrees
            m.chaining_image_threshold = 0.004
            m.smooth_tolerance = 0.0
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = gp
    gp.select_set(True)
    scene.frame_start = scene.frame_end = scene.frame_current  # the bake covers the whole range
    bpy.ops.object.lineart_bake_strokes()
    out = []
    for layer in gp_data.layers:
        name, kind = layer.name.split("|")
        for frame in layer.frames:
            for s in frame.drawing.strokes:
                pts = []
                for p in s.points:
                    v = world_to_camera_view(scene, cam, gp.matrix_world @ p.position)
                    pts.append([round(v.x * W, 2), round((1 - v.y) * H, 2)])
                if len(pts) > 1:
                    out.append({"layer": name, "kind": kind, "points": pts})
    bpy.data.objects.remove(gp)
    return out


def render(name, samples):
    path = os.path.join(OUT, name + ".exr")
    r = scene.render
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_depth = "32"
    r.filepath = path
    scene.cycles.samples = samples
    scene.cycles.use_denoising = samples > 1
    scene.cycles.denoising_use_gpu = True  # on the CPU it was 2.5 s of a panel (fast-preview/1)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    a = np.empty(W * H * img.channels, np.float32)
    img.pixels.foreach_get(a)
    os.remove(path)
    return a.reshape(H, W, img.channels)[::-1, :, :3]


def use_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return kind
    return "CPU"


def emission(m, value):
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (value, value, value, 1)
    o = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])


realize_instances()
lines = strokes()
scene.render.engine = "CYCLES"
scene.render.resolution_percentage = 100
device = use_gpu()
white = bpy.data.materials.new("branco")
white.use_nodes = True
white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
bpy.context.view_layer.material_override = white
light = render("light", 96)
bpy.context.view_layer.material_override = None

mats = [m for m in bpy.data.materials if m.users and m.name not in ("branco", "traco")]
table = []
for i, m in enumerate(mats, 1):
    table.append({"name": m.name, "layers": [c.name for c in layers if any(m.name in o.data.materials for o in c.all_objects if o.type == "MESH")], "color": list(m.diffuse_color)[:3], "lit": m.name.endswith("_luz")})
    emission(m, float(i))
scene.render.filter_size = 0.01
if scene.world:
    scene.world.use_nodes = True
    for n in scene.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[1].default_value = 0
ids = np.rint(render("ids", 1)[:, :, 0]).astype(np.int16)
np.savez(os.path.join(OUT, "passes.npz"), ids=ids, light=light)  # a temporary file: compressing it was 0.5 s
json.dump({"width": W, "height": H, "blender": bpy.app.version_string, "source": os.environ.get("TRACO_FONTE") or os.path.basename(bpy.data.filepath),
           "camera": cam.name, "layers": [c.name for c in layers], "materials": table, "strokes": lines},
          open(os.path.join(OUT, "strokes.json"), "w"))
print("TRACO", device, len(lines), "strokes", len(table), "materials")
