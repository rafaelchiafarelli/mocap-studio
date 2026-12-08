"""Twist bones on MPFB's rigify.human metarig (corpo-molas, limites-torcao task 1), shared by rig_body.py and
../rig-danca/caminhada_cmu.py. Blender only.

MPFB weights the distal half of each limb segment to a twist group, DEF-<segment>.<side>.001, for a bone the metarig
lacks. Each segment gets that bone here: a child of the segment from its middle to its tail (the segment itself keeps
its full length, since Rigify's limbs need the upper_arm-forearm-hand chain whole; Rafael, 2026-12-07), named as the
group so MPFB's weights bind as they are. A Transformation constraint (TWIST_CONSTRAINT) turns it about the segment's
length by SHARES of the distal bone's own twist (swing-twist about its Y), in local space. With the constraint off the
bone moves exactly as its parent: the old merge of the group into the parent.
"""
import math
import bpy
import numpy as np
from mathutils import Quaternion, Vector

TWIST_CONSTRAINT = "torcao"
# twist bone segment <- distal bone whose twist it shares, and the share (one table, Rafael's contract)
SHARES = {"forearm": ("hand", 0.5), "upper_arm": ("forearm", 0.5), "thigh": ("shin", 0.5), "shin": ("foot", 0.5)}
EYE_TARGET = "spine.006"


def twist_name(segment, side):
    return f"DEF-{segment}.{side}.001"


def add_twist_bones(rig):
    """Adds the eight twist bones and their constraints; returns their names."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    mode = rig.mode
    bpy.ops.object.mode_set(mode="EDIT")
    E = rig.data.edit_bones
    names = []
    for s in "LR":
        for seg in SHARES:
            p = E[f"{seg}.{s}"]
            b = E.new(twist_name(seg, s))
            b.head, b.tail, b.roll = (p.head + p.tail) / 2, p.tail.copy(), p.roll
            b.parent, b.use_connect, b.use_deform = p, False, True
            names.append(b.name)
    bpy.ops.object.mode_set(mode="OBJECT")
    for s in "LR":
        for seg, (distal, share) in SHARES.items():
            pb = rig.pose.bones[twist_name(seg, s)]
            c = pb.constraints.new("TRANSFORM")
            c.name, c.target, c.subtarget = TWIST_CONSTRAINT, rig, f"{distal}.{s}"
            c.owner_space = c.target_space = "LOCAL"
            c.map_from, c.from_rotation_mode = "ROTATION", "SWING_TWIST_Y"
            c.from_min_y_rot, c.from_max_y_rot = -math.pi, math.pi
            # every output axis reads the twist, so no ratio divides by an empty source range; X and Z map to nothing
            c.map_to, c.map_to_x_from, c.map_to_y_from, c.map_to_z_from = "ROTATION", "Y", "Y", "Y"
            c.to_min_y_rot, c.to_max_y_rot = -math.pi * share, math.pi * share
            c.mix_mode_rot = "REPLACE"
    bpy.ops.object.mode_set(mode=mode if mode in ("OBJECT", "POSE") else "OBJECT")
    return names


def merge_eye_weights(body, rig):
    """The eyeballs' DEF-eye_master.* groups name bones rigify.human lacks: their weights go to the head."""
    merged = {}
    sink = body.vertex_groups.get(EYE_TARGET) or body.vertex_groups.new(name=EYE_TARGET)
    for name in [g.name for g in body.vertex_groups if g.name.startswith("DEF-eye_master")]:
        source, count = body.vertex_groups[name], 0
        for v in body.data.vertices:
            for g in v.groups:
                if g.group == source.index and g.weight > 0:
                    sink.add([v.index], g.weight, "ADD")
                    count += 1
        body.vertex_groups.remove(source)
        merged[name] = (EYE_TARGET, count)
    return merged


def twist_vertex_counts(body, names):
    idx = {body.vertex_groups[n].index: n for n in names if n in body.vertex_groups}
    counts = dict.fromkeys(names, 0)
    for v in body.data.vertices:
        for g in v.groups:
            if g.group in idx and g.weight > 0:
                counts[idx[g.group]] += 1
    return counts


def main_armature_modifier(body, rig):
    """MPFB's own Armature modifier (the whole body); its second one, 'Armature PV', blends Preserve Volume in on the
    fingers only (group mhmask-preserve-volume) and is left as it is."""
    return next(m for m in body.modifiers if m.type == "ARMATURE" and m.object == rig and not m.use_multi_modifier)


def set_dq(body, rig, on):
    main_armature_modifier(body, rig).use_deform_preserve_volume = bool(on)


def set_twist(rig, on):
    for pb in rig.pose.bones:
        c = pb.constraints.get(TWIST_CONSTRAINT)
        if c:
            c.influence = 1.0 if on else 0.0


# ---------------------------------------------------------------- the check (task 1's contract)
# Each test turns a segment about its own length with the distal bone held still in the world, as in pronation or a
# thigh turning over a planted shin (Rafael, 2026-12-07): degrees about the segment's local Y, the same number each side.
TEST_POSES = [("antebraco_+90", "forearm", "hand", 90.0), ("antebraco_-90", "forearm", "hand", -90.0),
              ("coxa_+45", "thigh", "shin", 45.0), ("coxa_-45", "thigh", "shin", -45.0)]
# a section: joint at the distal bone's head, across the bisector of the two bones; skin that belongs to the limb
# (its strongest weight on these groups, that side) within RADIUS_M of the joint at rest
LIMB_GROUPS = {"hand": ("upper_arm", "DEF-upper_arm", "forearm", "DEF-forearm", "hand", "palm", "thumb", "f_"),
               "shin": ("thigh", "DEF-thigh", "shin", "DEF-shin", "foot", "toe", "heel")}
RADIUS_M = {"hand": 0.08, "shin": 0.13}
JOINT_NAME = {"hand": "punho", "shin": "joelho"}


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion, pb.location, pb.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


def pose_test(rig, segment, distal, degrees, sides="LR"):
    """The segment turned `degrees` about its length; the distal bone keeps its world place. Returns the local
    quaternions set, {bone: q}, so a caller can key them."""
    reset_pose(rig)
    P = rig.pose.bones
    held = {s: P[f"{distal}.{s}"].matrix.copy() for s in sides}
    for s in sides:
        P[f"{segment}.{s}"].rotation_quaternion = Quaternion((0.0, 1.0, 0.0), math.radians(degrees))
    bpy.context.view_layer.update()
    for s in sides:
        P[f"{distal}.{s}"].matrix = held[s]
    bpy.context.view_layer.update()
    return {n: P[n].rotation_quaternion.copy() for s in sides for n in (f"{segment}.{s}", f"{distal}.{s}")}


def evaluated_mesh(body):
    """World coordinates and triangles of the deformed body, the helper mask off so indices are the mesh's."""
    masks = [m for m in body.modifiers if m.type == "MASK" and m.show_viewport]
    for m in masks:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ob = body.evaluated_get(dg)
    me = ob.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tri)
    ob.to_mesh_clear()
    for m in masks:
        m.show_viewport = True
    M = np.array(body.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], tri.reshape(-1, 3)


def joint_frame(rig, distal, side):
    """Centre and normal of a joint's section, world space, from the pose as it is."""
    P, W = rig.pose.bones, rig.matrix_world
    prox = P[f"{distal}.{side}"].parent
    a = (W.to_3x3() @ prox.matrix.col[1].to_3d()).normalized()
    b = (W.to_3x3() @ P[f"{distal}.{side}"].matrix.col[1].to_3d()).normalized()
    return np.array(W @ P[f"{distal}.{side}"].head), np.array((a + b).normalized())


def limb_members(body, rig, distal, side, rest_co, ntri):
    """Triangles of the limb's skin near the joint, chosen at rest (the same triangles in every pose)."""
    prefixes = LIMB_GROUPS[distal]
    bones = rig.data.bones
    group_ok = {g.index: g.name.startswith(prefixes) and g.name.endswith("." + side) or
                g.name.startswith(prefixes) and g.name.endswith("." + side + ".001") for g in body.vertex_groups}
    is_bone = {g.index for g in body.vertex_groups if g.name in bones}  # MPFB's `body`, masks and helpers are not
    centre, _ = joint_frame(rig, distal, side)
    ok = np.zeros(len(rest_co), bool)
    near = np.linalg.norm(rest_co - centre, axis=1) < RADIUS_M[distal]
    for i in np.nonzero(near)[0]:
        gs = [g for g in body.data.vertices[int(i)].groups if g.group in is_bone]
        best = max(gs, key=lambda g: g.weight, default=None)
        ok[i] = best is not None and group_ok.get(best.group, False)
    return ok[ntri].all(axis=1)


def section(co, tri, centre, normal):
    """Area (m2) and perimeter (m) of the skin's cut by a plane, segments oriented by each face's normal."""
    d = (co - centre) @ normal
    area, perim = 0.0, 0.0
    for t in tri:
        dt = d[t]
        if dt.min() >= 0 or dt.max() <= 0:
            continue
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (dt[i] < 0) != (dt[j] < 0):
                pts.append(co[t[i]] + (co[t[j]] - co[t[i]]) * dt[i] / (dt[i] - dt[j]))
        if len(pts) != 2:
            continue
        p, q = pts
        fn = np.cross(co[t[1]] - co[t[0]], co[t[2]] - co[t[0]])
        if np.dot(q - p, np.cross(normal, fn)) < 0:
            p, q = q, p
        area += 0.5 * np.dot(np.cross(p - centre, q - centre), normal)
        perim += np.linalg.norm(q - p)
    return abs(area), perim


def cross_sections(body, rig, dq_states=(False, True)):
    """Wrist and knee sections in every test pose against rest, today's merge (twist off) against twist bones, with
    and without Preserve Volume. Leaves the rig at rest, twist on, dq as it found it."""
    dq_was = main_armature_modifier(body, rig).use_deform_preserve_volume
    reset_pose(rig)
    rest_co, tri = evaluated_mesh(body)
    members = {(d, s): tri[limb_members(body, rig, d, s, rest_co, tri)] for d in LIMB_GROUPS for s in "LR"}
    out = {"how": "segment turned about its own length, distal bone held in the world; section across the joint "
                  "(bisector of the two bones, through the distal bone's head); ratio = posed area / rest area",
           "rest_area_cm2": {}, "poses": {}}
    for dq in dq_states:
        set_dq(body, rig, dq)
        for tw in (False, True):
            set_twist(rig, tw)
            reset_pose(rig)
            co, _ = evaluated_mesh(body)
            for (d, s), T in members.items():
                c, n = joint_frame(rig, d, s)
                out["rest_area_cm2"].setdefault(f"{JOINT_NAME[d]}.{s}", {})[variant_name(tw, dq)] = round(section(co, T, c, n)[0] * 1e4, 2)
            for pname, seg, distal, deg in TEST_POSES:
                pose_test(rig, seg, distal, deg)
                co, _ = evaluated_mesh(body)
                for s in "LR":
                    c, n = joint_frame(rig, distal, s)
                    a, per = section(co, members[(distal, s)], c, n)
                    rest_a = out["rest_area_cm2"][f"{JOINT_NAME[distal]}.{s}"][variant_name(tw, dq)]
                    out["poses"].setdefault(pname, {}).setdefault(f"{JOINT_NAME[distal]}.{s}", {})[variant_name(tw, dq)] = {
                        "area_cm2": round(a * 1e4, 2), "ratio": round(a * 1e4 / rest_a, 3) if rest_a else None,
                        "perimeter_cm": round(per * 100, 1)}
    set_twist(rig, True)
    set_dq(body, rig, dq_was)
    reset_pose(rig)
    return out


def variant_name(twist, dq):
    return ("torcao" if twist else "fusao") + ("_dq" if dq else "_lbs")
