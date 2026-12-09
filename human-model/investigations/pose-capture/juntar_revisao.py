"""One review file (Rafael, 2026-12-08: "tudo num arquivo"): comparar_torcao.py's file plus one scene per motion, each with
several animated bodies side by side.

    python3 human-model/blender_run.py --blend POSES.blend human-model/investigations/pose-capture/juntar_revisao.py OUT.blend
        --cena NAME LABEL FILE.blend [LABEL FILE.blend ...] [--cena NAME ...]

POSES.blend: comparar_torcao.py's output, kept as its scene. Each --cena adds a scene with every LABEL's deforming rig
and its body (with their keys: a rig_danca step file or a caminhada_cmu.py file), in a row along X, a label over each.
The garments and the stage are not brought: the skin is what is judged. Frame range: the longest action's.
"""
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
out, rest = argv[0], argv[1:]
SPACING_M = 1.1
scenes = []  # LABEL and FILE as separate words: blender_run.py turns only bare paths into Windows ones
for chunk in " ".join(rest).split("--cena")[1:]:
    words = chunk.split()
    scenes.append((words[0], list(zip(words[1::2], words[2::2]))))


def bodies_of(path):
    """Names of the rigs that deform a mesh in the file, with that mesh: read from the file, then appended."""
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    pairs = []
    for o in objs:
        if o.type == "MESH":
            rigs = {m.object for m in o.modifiers if m.type == "ARMATURE" and m.object}
            if len(rigs) == 1 and len(o.data.vertices) > 10000:
                pairs.append((rigs.pop(), o))
    keep = {x for p in pairs for x in p}
    for o in objs:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    return pairs


report = {}
for name, items in scenes:
    sc = bpy.data.scenes.new(name)
    last = 1
    for i, (lab, path) in enumerate(items):
        for rig, body in bodies_of(path):
            sc.collection.objects.link(rig)
            sc.collection.objects.link(body)
            rig.name, body.name = "rig_" + lab, "corpo_" + lab
            rig.location.x += (i - (len(items) - 1) / 2) * SPACING_M
            body.hide_set(False)
            body.hide_viewport = rig.hide_viewport = False
            if rig.animation_data and rig.animation_data.action:
                last = max(last, int(rig.animation_data.action.frame_range[1]))
            txt = bpy.data.curves.new("rotulo_" + lab, "FONT")
            txt.body, txt.size, txt.align_x = lab.replace("_", " "), 0.07, "CENTER"
            t = bpy.data.objects.new("rotulo_" + lab, txt)
            t.location, t.rotation_euler = (rig.location.x, rig.location.y, rig.location.z + 2.0), (1.5708, 0.0, 0.0)
            sc.collection.objects.link(t)
    sc.frame_start, sc.frame_end = 1, last
    sc.render.fps = 24 if name.startswith("caminhada") else bpy.context.scene.render.fps
    report[name] = [lab for lab, _ in items]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("JUNTAR", report)
