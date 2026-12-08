"""A phone video (PNG frames; join them with ffmpeg) of a review .blend (Rafael 2026-11-30, "gere a versão de vídeo para mim"): Workbench, vertical
720x1280, 24 fps, a camera following the body's middle, from the front 3/4 and then the back 3/4, as two MP4s.

    BLENDER -b REVIEW.blend --python video_revisao.py -- CORPO.npz OUT_PREFIX [--quadros N]
"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
CORPO, OUT = argv[:2]
sc = bpy.context.scene
frames = np.load(CORPO)["frames"]
n = min(len(frames), sc.frame_end, int(argv[argv.index("--quadros") + 1]) if "--quadros" in argv else 10**6)
sc.frame_start, sc.frame_end = 1, n
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "MATERIAL"
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.render.fps = 24
sc.render.image_settings.file_format = "PNG"     # this Blender has no FFMPEG output here: frames, then ffmpeg
cam = bpy.data.objects.new("camera_video", bpy.data.cameras.new("camera_video"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 75     # 50 mm left the body small on a phone
mid = np.array([f.mean(0) for f in frames[:n]])
# smooth the path so the camera does not shake with the steps
k = 12
mid = np.array([mid[max(0, i - k):i + k + 1].mean(0) for i in range(n)])
for view, (ox, oy) in (("frente", (1.5, -3.2)), ("costas", (-1.5, 3.2))):
    if cam.animation_data:
        cam.animation_data_clear()
    for i in range(n):
        t = Vector((mid[i][0], mid[i][1], 1.05))
        cam.location = t + Vector((ox, oy, 0.25))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=i + 1)
        cam.keyframe_insert("rotation_euler", frame=i + 1)
    d = "%s_%s_quadros" % (OUT, view)
    os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "q_")
    bpy.ops.render.render(animation=True)
    print("FRAMES", d)
