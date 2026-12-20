import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_depth_compositor(output_path: str, width: int, height: int):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.view_layers[0].use_pass_z = True

    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    rl = tree.nodes.new("CompositorNodeRLayers")
    norm = tree.nodes.new("CompositorNodeNormalize")
    invert = tree.nodes.new("CompositorNodeInvert")
    comp = tree.nodes.new("CompositorNodeComposite")

    # ControlNet Depth espera branco = perto, preto = longe
    tree.links.new(rl.outputs["Depth"], norm.inputs["Value"])
    tree.links.new(norm.outputs["Value"], invert.inputs["Color"])
    tree.links.new(invert.outputs["Color"], comp.inputs["Image"])

    scene.render.filepath = output_path
    scene.render.image_settings.file_format = "PNG"


def create_camera(cam_data: dict):
    cam_obj_data = bpy.data.cameras.new("ShotCam")
    cam_obj_data.lens = cam_data["lens_mm"]
    cam_obj = bpy.data.objects.new("ShotCam", cam_obj_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    pos = Vector(cam_data["blender_pos"])
    target = Vector(cam_data["blender_target"])
    cam_obj.location = pos

    direction = target - pos
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()


def create_proxy_stage(cast_list: list):
    # Chão de referência
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    # Manequins proporcionais (1.75m altura) para guiar escala e profundidade
    for idx, actor in enumerate(cast_list):
        x, y, z = actor.get("position_xyz", [idx * 1.2, 0.0, 0.0])
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z + 0.85))
        body = bpy.context.active_object
        body.scale = (0.45, 0.25, 1.35)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x, y, z + 1.68))


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :]
    shot_json_path = Path(argv[0])
    out_dir = Path(argv[1])

    data = json.loads(shot_json_path.read_text(encoding="utf-8"))
    scene_num = data["scene_number"]

    aspect_map = {
        "16:9": (1344, 768),
        "4:3": (1152, 896),
        "1:1": (1024, 1024),
        "2:3": (832, 1216),
        "9:16": (768, 1344),
    }

    for shot in data["shots"]:
        clear_scene()
        w, h = aspect_map.get(shot["comic_panel"]["aspect_ratio"], (1344, 768))
        out_file = out_dir / f"scene-{scene_num}-{shot['shot_id']}-depth.png"

        create_proxy_stage(shot.get("cast", []))
        create_camera(shot["camera"])
        setup_depth_compositor(str(out_file), w, h)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
