"""The opensew-2 spike's MPFB woman (same macros as its test, the ones opensew-2's own Nora is built from), without a rig, as
object `Human`, so rig-danca's steps 0-3 put the captured dance on her (Rafael, 2026-11-24: see the test dance on this body).

    HM_BLENDER=<Blender with MPFB> python3 human-model/blender_run.py human-model/investigations/rig-danca/opensew_corpo.py OUT.blend

Macros from mocap-blender branch fixes/0000fb/opensew-mpfb-link, spikes/opensew_mpfb/test_mpfb_opensew.py (MACROS['WOMAN']).
"""
import sys
import bpy

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService

WOMAN = {"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.55,
         "height": 0.52, "cupsize": 0.55, "firmness": 0.6,
         "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                 feet_on_ground=True, scale=0.1, macro_detail_dict=WOMAN)
body.name = "Human"
bpy.ops.wm.save_as_mainfile(filepath=out)
print("CORPO", body.name, len(body.data.vertices), "vertices,", round(body.dimensions.z, 3), "m")
