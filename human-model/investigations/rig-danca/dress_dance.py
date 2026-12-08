"""Step 5 of rig-danca: the body dressed at rest in an MPFB garment (the Sundress, long or short); all of it is Blender cloth
that the skin can't go through, held to the rig hardest at the straps.

    python3 human-model/blender_run.py --blend 04_ondas_pele.blend human-model/investigations/rig-danca/dress_dance.py \
        GARMENT_DIR TEXTURES_DIR OUT.blend REPORT.json [--peca NAME] [--cor PATTERN] [--normal PATTERN] [--sem-simular]

GARMENT_DIR holds NAME.mhclo and NAME.obj (default Sundress: SundressBundle/MH/Sundress, by WojackOWL, CC-BY, credit in
ATTRIBUTION.md; the short one is Sun_Dress_Short); TEXTURES_DIR the images matched by --cor and --normal (glob patterns).
- Dressed at rest (Rafael, 2026-11-15: the clothes must be on the model before the animation): fitted by its mhclo on HM_body
  in MPFB's A pose (pose-capture's mhclo_fit.py, MPFB's own fitting); any vertex nearer the skin than GAP_M pushed out to it.
- It is carried by the skin (Surface Deform on HM_body, bound at rest), so it follows the skin waves and the breast springs too,
  not only the rig (v3, carried by the rig: the breasts came up to 15 mm through the bodice).
- Cloth after it, the whole garment. Its pin group `fixar` is a goal towards where the skin carries it, set only by how tightly
  the garment fits at rest: PIN_TIGHT within TIGHT_M of the skin, free from LOOSE_M off it, a fade between; the same rule for
  any garment (a sleeve, a strap, a bikini follow the bone under them; a skirt hangs). Rafael (2026-11-15) rejected hiding
  the skin under a bodice held to the rig: it works for one dress only, and he wants cloth the skin never crosses.
  Blender's cotton preset, mass 0.3 kg per vertex (pose-capture: the fabric's real mass blew the cloth apart), self collision
  on. The body collides with it, arms and hands included (pose-capture found the arm going through cloth tested only against
  the trunk). The scene's hold and ramp frames (drive_controls.py) let it settle before the dance.
- Shown 2 mm thick by a Solidify, plain offset (even thickness shot needles at sharp folds in pose-capture), and subdivided once
  after the simulation.
After the run the cloth's result is written as OUT_tecido.pc2 next to OUT and played by a Mesh Cache modifier (Surface Deform
and Cloth removed), so the file opens on any frame.
--sem-simular saves the dressed file without running the cloth (for checking the fit).
REPORT.json: the fit (vertices pushed out, how deep), then every 10th frame the garment's vertices inside the skin and how
deep: the free (loose) vertices, and the pinned ones apart.
"""
import glob, json, os, shutil, sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1]))
sys.path.insert(0, os.path.join(HERE, "..", "pose-capture"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import mhclo_fit as mf
import posed_mesh as pm

argv = sys.argv[sys.argv.index("--") + 1:]
NO_SIM = "--sem-simular" in argv
argv = [a for a in argv if a != "--sem-simular"]


def opt(name, default):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


ASSET = opt("--peca", "Sundress")
COLOUR = opt("--cor", "Sundress_LQ_Sundress_Diffuse*")
NORMAL = opt("--normal", "Sundress_LQ_Sundress_NormalMap*")
cdir, tdir, out, report_path = argv[:4]
GAP_M = 0.004
TIGHT_M = 0.006
LOOSE_M = 0.03
PIN_TIGHT = 0.8

rig, body, scene = bpy.data.objects["HM_rig"], bpy.data.objects["HM_body"], bpy.context.scene
scene.frame_set(scene.frame_start)
rig.data.pose_position = "REST"
pm.set_display(body, False)
bpy.context.view_layer.update()
rest = pm.read(body)
scale, tri, w, dlt = mf.read_mhclo(os.path.join(cdir, ASSET + ".mhclo"))
faces, fuv, vt = mf.read_obj(os.path.join(cdir, ASSET + ".obj"))
X = mf.fit(rest, scale, tri, w, dlt)
pm.set_display(body, True)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
tree = BVHTree.FromObject(body, dg)


def signed(points, tree):
    out = np.empty(len(points))
    near, nrm = np.zeros((len(points), 3)), np.zeros((len(points), 3))
    for i, p in enumerate(points):
        loc, n, _, dist = tree.find_nearest(p)
        if loc is None:
            out[i] = 1.0
            continue
        out[i] = dist if np.dot(np.array(p) - np.array(loc), np.array(n)) >= 0 else -dist
        near[i], nrm[i] = loc, n
    return out, near, nrm


dist, near, nrm = signed(X, tree)
rest_gap = np.maximum(dist, 0.0).copy()  # how far each garment vertex hangs off the skin at rest, before the push
push = dist < GAP_M
rep = {"asset": f"SundressBundle/MH/{ASSET} (WojackOWL, CC-BY)", "vertices": len(X), "faces": len(faces),
       "fit": {"inside_skin": int((dist < 0).sum()), "deepest_mm": round(float(max(0.0, -dist.min())) * 1000, 1),
               "pushed_to_gap": int(push.sum()), "gap_mm": GAP_M * 1000}}
X[push] = near[push] + nrm[push] * GAP_M

me = bpy.data.meshes.new("HM_vestido")
me.from_pydata(X.tolist(), [], [list(map(int, f)) for f in faces])
uv = me.uv_layers.new(name="UVMap")
uv.data.foreach_set("uv", np.concatenate([vt[f] for f in fuv]).ravel())
for p in me.polygons:
    p.use_smooth = True
dress = bpy.data.objects.new("HM_vestido", me)
scene.collection.objects.link(dress)

# material from the bundle's textures, copied next to OUT
tex_out = os.path.join(os.path.dirname(out), os.path.splitext(os.path.basename(out))[0] + "_texturas")
os.makedirs(tex_out, exist_ok=True)


def image(pattern, colour):
    found = sorted(glob.glob(os.path.join(tdir, pattern)))
    if not found:
        return None
    dst = os.path.join(tex_out, os.path.basename(found[0]))
    shutil.copy(found[0], dst)
    img = bpy.data.images.load(dst)
    if not colour:
        img.colorspace_settings.name = "Non-Color"
    return img


mat = bpy.data.materials.new("HM_vestido")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes.get("Principled BSDF")
diffuse, normal = image(COLOUR, True), image(NORMAL, False)
if diffuse:
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = diffuse
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
if normal:
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = normal
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
bsdf.inputs["Roughness"].default_value = 0.8
mat.diffuse_color = (0.85, 0.75, 0.55, 1)
me.materials.append(mat)
rep["textures"] = [os.path.basename(i.filepath) for i in (diffuse, normal) if i]

# the garment is carried by the skin itself (Surface Deform on HM_body, bound at rest), not by the rig: the skin waves and the
# breast springs move the skin past where the rig alone puts it, and a garment carried by the rig was pulled back behind the
# breasts (v3: skin up to 15 mm inside the bodice, on the breasts). Carried by the skin it moves with them, any garment.
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
carry = dress.modifiers.new("pele", "SURFACE_DEFORM")
carry.target = body
bpy.context.view_layer.objects.active = dress
with bpy.context.temp_override(object=dress, active_object=dress):
    bpy.ops.object.surfacedeform_bind(modifier=carry.name)
if not carry.is_bound:
    # pose-capture: Surface Deform won't bind to concave quads; a Triangulate on the target fixes it
    tri_mod = body.modifiers.new("triangula_para_o_vestido", "TRIANGULATE")
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=dress, active_object=dress):
        bpy.ops.object.surfacedeform_bind(modifier=carry.name)
if not carry.is_bound:
    raise SystemExit("dress_dance: Surface Deform did not bind the garment to HM_body")
rep["carried_by"] = "HM_body (Surface Deform)"

# pin: how hard each vertex follows where the rig carries it, from how tightly the garment fits there at rest, nothing else
# (Rafael, 2026-11-15: the fix can't be made for one garment: what of a dress with no sleeves, or a bikini?). Tight (within
# TIGHT_M of the skin): PIN_TIGHT, so a sleeve, a strap, a waistband or a bikini follows the bone under it and still collides;
# loose (LOOSE_M or more off the skin): free, as a skirt or a flounce; between, a straight fade. A bodice held only softly
# (0.3) let the fast upper arm run through its puffed sleeve (v2, up to 48 mm, between armpit and shoulder).
pin = dress.vertex_groups.new(name="fixar")
wts = PIN_TIGHT * np.clip((LOOSE_M - rest_gap) / (LOOSE_M - TIGHT_M), 0.0, 1.0)
for i, wv in enumerate(wts):
    if wv > 0:
        pin.add([i], float(wv), "REPLACE")
z_waist = float((rig.matrix_world @ rig.data.bones["spine.001"].head_local).z)
rep["pin"] = {"tight_m": TIGHT_M, "loose_m": LOOSE_M, "pin_tight": PIN_TIGHT, "tight_vertices": int((wts >= PIN_TIGHT - 1e-6).sum()),
              "fading_vertices": int(((wts > 0) & (wts < PIN_TIGHT - 1e-6)).sum()), "free_vertices": int((wts <= 0).sum())}
rig.data.pose_position = "POSE"

cloth = dress.modifiers.new("tecido", "CLOTH")
st, cs = cloth.settings, cloth.collision_settings
st.quality = 10
st.mass = 0.3
st.tension_stiffness = st.compression_stiffness = 15
st.shear_stiffness = 5
st.bending_stiffness = 0.5
st.air_damping = 1.0
st.vertex_group_mass = "fixar"
st.pin_stiffness = 1.0
cs.use_collision, cs.distance_min, cs.collision_quality = True, 0.004, 4
cs.use_self_collision, cs.self_distance_min = True, 0.003
cloth.point_cache.frame_start, cloth.point_cache.frame_end = scene.frame_start, scene.frame_end
sol = dress.modifiers.new("espessura", "SOLIDIFY")
sol.thickness, sol.offset, sol.use_even_offset = 0.002, 0.0, False
sub = dress.modifiers.new("suave", "SUBSURF")
sub.levels = sub.render_levels = 1

col = body.modifiers.new("colisao", "COLLISION")
body.collision.thickness_outer, body.collision.thickness_inner = 0.004, 0.002
body.collision.cloth_friction = 5.0

rep["frames"] = [scene.frame_start, scene.frame_end]
if not NO_SIM:
    inside = []
    sol.show_viewport = sub.show_viewport = False
    played = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = dress.evaluated_get(dg).to_mesh()
        local = np.empty(len(ev.vertices) * 3, np.float32)
        ev.vertices.foreach_get("co", local)
        dress.evaluated_get(dg).to_mesh_clear()
        local = local.reshape(-1, 3)
        played.append(local)
        if (f - scene.frame_start) % 10 == 0 or f == scene.frame_end:
            btree = BVHTree.FromObject(body, dg)
            V = (np.array(dress.matrix_world) @ np.c_[local, np.ones(len(local))].T).T[:, :3]
            free = wts <= 0
            d, _, _ = signed(V, btree)
            inside.append({"frame": f, "inside": int((d[free] < 0).sum()), "deepest_mm": round(float(max(0.0, -d[free].min())) * 1000, 1),
                           "held_inside": int((d[~free] < 0).sum()),
                           "spread_m": round(float(np.ptp(V[free][:, :2], axis=0).max()), 3)})
            print("FRAME", inside[-1])
    # the simulated dress is kept as a point cache played by Mesh Cache: the cloth's own cache lived only in memory, and the
    # saved file opened on a dance frame showed the skirt as a sheet metres wide, or nothing (first run)
    pc2 = os.path.splitext(out)[0] + "_tecido.pc2"
    with open(pc2, "wb") as fh:
        fh.write(b"POINTCACHE2\0" + np.array([1, len(played[0])], "<i4").tobytes() + np.array([0.0, 1.0], "<f4").tobytes()
                 + np.array([len(played)], "<i4").tobytes())
        fh.write(np.stack(played).astype("<f4").tobytes())
    for m in [m for m in dress.modifiers if m.type in ("SURFACE_DEFORM", "CLOTH")]:
        dress.modifiers.remove(m)
    mc = dress.modifiers.new("tecido_simulado", "MESH_CACHE")
    mc.cache_format, mc.frame_start = "PC2", scene.frame_start
    bpy.context.view_layer.objects.active = dress
    with bpy.context.temp_override(object=dress):
        bpy.ops.object.modifier_move_to_index(modifier=mc.name, index=0)
    rep["point_cache"] = os.path.basename(pc2)
    sol.show_viewport = sub.show_viewport = True
    rep["skirt_inside_skin"] = inside
    rep["skirt_inside_frames"] = sum(1 for x in inside if x["inside"] > 0)
    rep["skirt_inside_max"] = max(x["inside"] for x in inside)
scene.frame_set(scene.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=out)
# paths relative to the saved file, set after saving (Blender rewrites them on save-as: pose-capture gotcha)
for m in dress.modifiers:
    if m.type == "MESH_CACHE":
        m.filepath = "//" + os.path.basename(os.path.splitext(out)[0] + "_tecido.pc2")
for img in bpy.data.images:
    if img.filepath and tex_out.replace("\\", "/") in bpy.path.abspath(img.filepath).replace("\\", "/"):
        img.filepath = bpy.path.relpath(bpy.path.abspath(img.filepath))
bpy.ops.wm.save_mainfile()
json.dump(rep, open(report_path, "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "skirt_inside_skin"}, indent=1))
