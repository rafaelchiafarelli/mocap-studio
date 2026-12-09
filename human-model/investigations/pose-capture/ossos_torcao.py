"""Twist bones on MPFB's rigify.human metarig (corpo-molas, limites-torcao task 1), shared by rig_body.py and
../rig-danca/caminhada_cmu.py. Blender only.

MPFB weights the distal half of each limb segment to a twist group, DEF-<segment>.<side>.001, for a bone the metarig
lacks. Each segment gets that bone here: a child of the segment from its middle to its tail (the segment itself keeps
its full length, since Rigify's limbs need the upper_arm-forearm-hand chain whole; Rafael, 2026-12-07), named as the
group so MPFB's weights bind as they are. A Transformation constraint (TWIST_CONSTRAINT) turns it about the segment's
length by SHARES of the distal bone's turn about that length (swing-twist about Y, the distal bone's local rotation
read in the twist bone's axes: LOCAL_OWNER_ORIENT). With the constraint off the
bone moves exactly as its parent: the old merge of the group into the parent.

Pronation spread along the forearm, and the foot's turn along the shin (Rafael, 2026-12-08: "espalha a torção ao longo
do antebraço e ao longo da perna"; it replaced the same day's wrist/ankle lock, which put the whole twist at the elbow):
the hand's turn about the forearm's length, counted from the elbow, is shared as SPREAD says. The forearm bone (its
upper half's skin) takes the first share, its twist bone (the lower half) the second, the hand all of it; likewise shin and
foot. Turning forearm or shin about its own length leaves wrist and ankle where they are, so the hand and foot keep
their place in the world (`spread_twist`, applied to the keys by ../rig-danca/bake_rig.py and
../rig-danca/caminhada_cmu.py, and to the test poses here). The thigh and upper arm take part only through their twist
bones (skin): turning the thigh bone about its length would swing a bent knee's shin and move the foot.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

TWIST_CONSTRAINT = "torcao"
# hand or foot -> (segment, share of its turn about the segment, counted from the segment's start, that the segment
# bone takes, and that the segment's twist bone takes): linear along the forearm or shin, a quarter per half-segment
# centre (Rafael, 2026-12-08)
SPREAD = {"hand": ("forearm", 0.25, 0.75), "foot": ("shin", 0.25, 0.75)}
# twist bone segment <- bone whose turn (in the twist bone's axes) it shares, and the share. The forearm's and shin's
# follow from SPREAD: their twist bone adds (0.75 - 0.25) of the whole on top of the segment's 0.25, and the hand's
# turn against the segment is the remaining 0.75 of the whole. Upper arm and thigh: half the next segment's twist.
SHARES = {"forearm": ("hand", (0.75 - 0.25) / (1 - 0.25)), "upper_arm": ("forearm", 0.5),
          "thigh": ("shin", 0.5), "shin": ("foot", (0.75 - 0.25) / (1 - 0.25))}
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
            # the distal bone's turn read along the twist bone's (the segment's) axes: the foot lies across the shin, so
            # its own Y twist would be the sole's roll, not the foot turning about the leg
            c.owner_space, c.target_space = "LOCAL", "LOCAL_OWNER_ORIENT"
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


def twist_deg(q):
    """Twist of a rotation about its own Y (swing-twist), degrees in (-180, 180]."""
    t = math.degrees(2.0 * math.atan2(q.y, q.w))
    return (t + 180.0) % 360.0 - 180.0


def twist_about_parent(rel, distal_basis):
    """The distal bone's twist about its parent's length, degrees: its pose rotation turned into the parent's axes."""
    r = rel.to_3x3()
    return twist_deg((r @ distal_basis.to_3x3() @ r.inverted()).to_quaternion())


def spread_twist(rest, basis, sides="LR"):
    """Shares the hand's and foot's turn about the forearm's or shin's length, counted from the segment's start, as
    SPREAD says: the segment bone turns about its own length to its share of the whole (0.25), and the hand or foot
    turns the rest against it.
    rest: {bone: Matrix armature-space rest}; basis: {bone: Matrix local pose, as matrix_basis}; changed in place.
    The distal bone keeps its pose in the world. Returns {distal: (whole turn, segment's turn)} in degrees."""
    out = {}
    for s in sides:
        for distal, (seg, seg_share, _) in SPREAD.items():
            d, g = f"{distal}.{s}", f"{seg}.{s}"
            if d not in basis or g not in basis:
                continue
            rel = rest[g].inverted() @ rest[d]
            for _ in range(4):  # swing and twist don't commute: a few passes settle it
                tg, td = twist_deg(basis[g].to_quaternion()), twist_about_parent(rel, basis[d])
                e = seg_share * (tg + td) - tg
                if abs(e) < 0.01:
                    break
                r = Matrix.Rotation(math.radians(e), 4, "Y")
                basis[g] = basis[g] @ r
                basis[d] = rel.inverted() @ r.inverted() @ rel @ basis[d]
            tg, td = twist_deg(basis[g].to_quaternion()), twist_about_parent(rel, basis[d])
            out[d] = (round(tg + td, 1), round(tg, 1))
    return out


def spread_pose(rig):
    """spread_twist on the rig's pose as it is."""
    P = rig.pose.bones
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    basis = {n: P[n].matrix_basis.copy() for d, (g, _, _) in SPREAD.items() for n in (d + ".L", d + ".R", g + ".L", g + ".R")}
    spread_twist(rest, basis)
    for n, m in basis.items():
        P[n].rotation_mode = "QUATERNION"
        P[n].matrix_basis = m
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- the check (task 1's contract)
# Each test turns the hand or the foot about the forearm's or shin's length (the foot turning out or in); with the twist
# bones spread_twist then spreads it along the segment (Rafael, 2026-12-08). Today's merge has neither: the hand or foot
# turns alone at the joint.
TEST_POSES = [("mao_+90", "hand", 90.0), ("mao_-90", "hand", -90.0), ("pe_+45", "foot", 45.0), ("pe_-45", "foot", -45.0)]
# a section across each joint, keyed by the bone that starts there: plane through its head; normal the bisector of
# the bone and its parent, or the parent's direction (ankle: the foot is across the shin). Skin that belongs to the
# limb (strongest bone weight on these groups, that side) within RADIUS_M of the joint at rest.
ARM = ("upper_arm", "DEF-upper_arm", "forearm", "DEF-forearm", "hand", "palm", "thumb", "f_")
LEG = ("thigh", "DEF-thigh", "shin", "DEF-shin", "foot", "toe", "heel")
LIMB_GROUPS = {"forearm": ARM, "hand": ARM, "shin": LEG, "foot": LEG}
RADIUS_M = {"forearm": 0.10, "hand": 0.08, "shin": 0.13, "foot": 0.10}
NORMAL = {"forearm": "bisector", "hand": "bisector", "shin": "bisector", "foot": "parent"}
JOINT_NAME = {"forearm": "cotovelo", "hand": "punho", "shin": "joelho", "foot": "tornozelo"}
JOINTS_OF_TEST = {"hand": ("hand", "forearm"), "foot": ("foot", "shin")}


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion, pb.location, pb.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


def pose_test(rig, distal, degrees, spread):
    """The hand or foot turned `degrees` about its parent's length (pronation; the foot turning out or in), both sides; with `spread`, spread_twist shares it along
    the parent. Returns the local quaternions of the bones it sets, {bone: q}, so a caller can key them."""
    reset_pose(rig)
    P, B = rig.pose.bones, rig.data.bones
    seg = SPREAD[distal][0]
    for s in "LR":
        rel = (B[f"{seg}.{s}"].matrix_local.inverted() @ B[f"{distal}.{s}"].matrix_local).to_3x3()
        turn = Matrix.Rotation(math.radians(degrees), 3, "Y")  # about the parent's length
        P[f"{distal}.{s}"].rotation_quaternion = (rel.inverted() @ turn @ rel).to_quaternion()
    bpy.context.view_layer.update()
    if spread:
        spread_pose(rig)
    return {n: P[n].rotation_quaternion.copy() for s in "LR" for n in (f"{seg}.{s}", f"{distal}.{s}")}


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
    """Centre and normal of the section across the joint where `distal` starts, world space, from the pose as it is."""
    P, W = rig.pose.bones, rig.matrix_world
    prox = P[f"{distal}.{side}"].parent
    a = (W.to_3x3() @ prox.matrix.col[1].to_3d()).normalized()
    b = (W.to_3x3() @ P[f"{distal}.{side}"].matrix.col[1].to_3d()).normalized()
    n = a if NORMAL[distal] == "parent" else (a + b).normalized()
    return np.array(W @ P[f"{distal}.{side}"].head), np.array(n)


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
    """Elbow and wrist, knee and ankle sections in every test pose against rest: today's merge (twist off, nothing
    spread) against twist bones with the spread, with and without Preserve Volume. Leaves the rig at rest, twist on, dq as it
    found it."""
    dq_was = main_armature_modifier(body, rig).use_deform_preserve_volume
    reset_pose(rig)
    rest_co, tri = evaluated_mesh(body)
    members = {(d, s): tri[limb_members(body, rig, d, s, rest_co, tri)] for d in LIMB_GROUPS for s in "LR"}
    out = {"how": "hand or foot twisted against its parent; twist bones with the twist spread (SPREAD) against "
                  "today's merge; section across each joint through the head of the bone starting there (normal: "
                  "bisector of the two bones, the shin's direction at the ankle); ratio = posed area / rest area",
           "spread": {d: {"segment": g, "segment_bone": a, "twist_bone": b} for d, (g, a, b) in SPREAD.items()},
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
            for pname, distal, deg in TEST_POSES:
                pose_test(rig, distal, deg, spread=tw)
                co, _ = evaluated_mesh(body)
                for s in "LR":
                    for j in JOINTS_OF_TEST[distal]:
                        c, n = joint_frame(rig, j, s)
                        a, per = section(co, members[(j, s)], c, n)
                        rest_a = out["rest_area_cm2"][f"{JOINT_NAME[j]}.{s}"][variant_name(tw, dq)]
                        out["poses"].setdefault(pname, {}).setdefault(f"{JOINT_NAME[j]}.{s}", {})[variant_name(tw, dq)] = {
                            "area_cm2": round(a * 1e4, 2), "ratio": round(a * 1e4 / rest_a, 3) if rest_a else None,
                            "perimeter_cm": round(per * 100, 1)}
                if tw:
                    P, B = rig.pose.bones, rig.data.bones
                    g = SPREAD[distal][0]
                    rel = B[f"{g}.L"].matrix_local.inverted() @ B[f"{distal}.L"].matrix_local
                    out.setdefault("twist_after_spread_deg", {})[pname] = {
                        f"{g}.L": round(twist_deg(P[f"{g}.L"].rotation_quaternion), 1),
                        f"{distal}.L about {g}": round(twist_about_parent(rel, P[f"{distal}.L"].matrix_basis), 1)}
    set_twist(rig, True)
    set_dq(body, rig, dq_was)
    reset_pose(rig)
    return out


def variant_name(twist, dq):
    return ("torcao" if twist else "fusao") + ("_dq" if dq else "_lbs")
