"""A file for Rafael to edit an opensew-2 pattern by hand and sew it himself (2026-11-28: "faça uma versão onde eu possa
mudar o molde"): the opensew spike's MPFB woman, set as opensew's avatar, one garment drafted and arranged on her, NOT
sewn. The flat pattern pieces stand beside the body (collection CD_Patterns); edit them, press Arrange on Body, then Sew.

    HM_BLENDER=<Blender with MPFB + clothing_design> python3 human-model/blender_run.py \
        human-model/investigations/rig-danca/opensew_molde.py PRESET OUT.blend

PRESET: an opensew preset (TSHIRT, DRESS, TANK, ...). Ease 0.10 as in the spike's test. No dance, no animation: the body
stands in MPFB's A pose. opensew's Clothing Design workspace tab is added when the file is opened in the GUI.
"""
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
preset, out = argv[:2]
bpy.ops.wm.read_homefile(use_empty=True)
for mod in ("rigify", "bl_ext.user_default.mpfb", "clothing_design"):
    bpy.ops.preferences.addon_enable(module=mod)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

WOMAN = {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.55,
         "height": 0.52, "cupsize": 0.55, "firmness": 0.6,
         "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
ctx = bpy.context
body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                 feet_on_ground=True, scale=0.1, macro_detail_dict=WOMAN)
rig = HumanService.add_builtin_rig(body, "rigify.human")
body.name, rig.name = "corpo", "rig"
ctx.scene.frame_start, ctx.scene.frame_end = 1, 250
ctx.scene.frame_set(1)
for o in ctx.selected_objects:
    o.select_set(False)
body.select_set(True)
ctx.view_layer.objects.active = body
bpy.ops.cd.set_avatar()
bpy.ops.cd.add_garment(preset=preset, fit=0.10)
ctx.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
pieces = [o.name for o in ctx.scene.objects if o.cd.is_pattern]
print("MOLDE", preset, "peças:", pieces, "costuras:", len(ctx.scene.cd.seams))
