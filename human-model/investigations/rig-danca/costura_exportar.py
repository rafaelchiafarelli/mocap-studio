"""Exports one character's garments for staged sewing in ZOZO's solver (costura_zozo_rodar.py), Rafael 2026-11-29:
the sewing order of a real garment, one stage per solve.

    BLENDER -b --python human-model/investigations/rig-danca/costura_exportar.py -- OUT_DIR NAME BODY.blend MOLDE.json

Writes OUT_DIR/<name>_<garment>.npz and OUT_DIR/<name>_plano.json. The start is molde_em_volta.py's flat stage
(each piece flat round the body, as Codim-IPC/ZOZO's fitting example lays a dress out), each piece now triangulated
(~2 cm, molde_aproximar.garment_mesh) so it is its own rest shape; the shorts' right-side pieces 1 cm further out than
the left (their crotch extensions pass the centre line). The collider: the body without MPFB's helpers, at rest.
Coordinates in Blender's (Z up, metres), the body at x = 0.
"""
import json, os, sys
import bpy, bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import molde_ard as A
import molde_em_volta as EV
import molde_aproximar as MA

HELPER_PREFIXES = ("helper-", "joint-", "HelperGeometry", "JointCubes")
LAYER = 0.01

# Rafael's order (2026-11-29). The waistband he did not name: sewn last, before settling.
PLAN = {
    "casaco": [
        ("1_frente_e_costas", [("Frente", "side_L", "Costas", "side_L"), ("Frente", "side_R", "Costas", "side_R"),
                               ("Frente", "shoulder_L", "Costas", "shoulder_L"), ("Frente", "shoulder_R", "Costas", "shoulder_R")]),
        ("2_mangas_na_cava", [("Manga_L", "cap_front", "Frente", "arm_L"), ("Manga_L", "cap_back", "Costas", "arm_L"),
                              ("Manga_R", "cap_front", "Frente", "arm_R"), ("Manga_R", "cap_back", "Costas", "arm_R")]),
        ("3_fechar_mangas", [("Manga_L", "under_front", "Manga_L", "under_back"), ("Manga_R", "under_front", "Manga_R", "under_back")]),
        ("4_capuz_esquerdo", [("Capuz_L", "neck_back", "Costas", "neck_L"), ("Capuz_L", "neck_front", "Frente", "neck_L"),
                              ("Capuz_L", "neck_over", "Frente", "neck_R")]),
        ("5_capuz_direito", [("Capuz_R", "neck_back", "Costas", "neck_R"), ("Capuz_R", "neck_front", "Frente", "neck_R"),
                             ("Capuz_R", "neck_over", "Frente", "neck_L")]),
        ("6_costurar_o_capuz", [("Capuz_L", "crown", "Capuz_R", "crown")]),
        ("7_assentar", []),
    ],
    "shorts": [
        ("1_frente_direita_com_esquerda", [("Dianteiro_L", "crotch", "Dianteiro_R", "crotch")]),
        ("2_laterais", [("Dianteiro_L", "side", "Lateral_L", "front"), ("Dianteiro_R", "side", "Lateral_R", "front"),
                        ("Traseiro_L", "side", "Lateral_L", "back"), ("Traseiro_R", "side", "Lateral_R", "back")]),
        ("3_traseiro_direito_com_esquerdo", [("Traseiro_L", "crotch", "Traseiro_R", "crotch")]),
        ("4_coxas_e_virilha", [("Dianteiro_L", "inseam", "Traseiro_L", "inseam"), ("Dianteiro_R", "inseam", "Traseiro_R", "inseam")]),
        ("5_cos", [("Cos_F", e, p, w) for e, p, w in (("b_dL", "Dianteiro_L", "waist"), ("b_dR", "Dianteiro_R", "waist"),
                                                       ("b_latL", "Lateral_L", "waist_front"), ("b_latR", "Lateral_R", "waist_front"))]
                  + [("Cos_B", e, p, w) for e, p, w in (("b_tL", "Traseiro_L", "waist"), ("b_tR", "Traseiro_R", "waist"),
                                                         ("b_latL", "Lateral_L", "waist_back"), ("b_latR", "Lateral_R", "waist_back"))]
                  + [("Cos_F", "side_L", "Cos_B", "side_L"), ("Cos_F", "side_R", "Cos_B", "side_R")]),
        ("6_assentar", []),
    ],
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, name, blend, molde_path = argv[:4]
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in ("corpo", "rig", "Human") if n in src.objects]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    body = next(o for o in dst.objects if o.type == "MESH")
    rig = next((o for o in dst.objects if o.type == "ARMATURE"), None)
    if rig:
        rig.data.pose_position = "REST"
    top = rig if (rig and body.parent is rig) else body
    top.location.x -= top.matrix_world.translation.x
    bpy.context.view_layer.update()
    L = EV.landmarks(body)
    molde = json.load(open(molde_path))
    coll = bpy.context.scene.collection
    plan_out = {}
    for g in ("casaco", "shorts"):
        pieces = molde[g]["ajustado"]
        seams = [tuple(s) for s in molde[g]["costuras"]]
        place = EV.placer(L, pieces, molde["corpo_cm"]["upper_arm"])
        if g == "shorts":
            # right side 1 cm out; the waistbands 3 cm out and 1 cm up, clear of every piece's top edge
            for n, dy, dz in (("Dianteiro_R", -LAYER, 0.0), ("Traseiro_R", LAYER, 0.0),
                              ("Cos_F", -3 * LAYER, LAYER), ("Cos_B", 3 * LAYER, LAYER)):
                f0 = place[n]
                place[n] = (lambda f0, dy, dz: lambda x, y: (lambda p: (p[0], p[1] + dy, p[2] + dz))(f0(x, y)))(f0, dy, dz)
        cols = {pn: EV.material(pn, (0.8, 0.6, 0.7)) for pn in pieces}
        info = {}
        ob, pairs, stretch, vpiece = MA.garment_mesh("%s_%s" % (name, g), pieces, seams, place, coll, cols, info)
        me = ob.data
        me.calc_loop_triangles()
        V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
        F = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
        names = list(pieces)
        seam_names = ["%s.%s + %s.%s" % k for k, _ in info["seams"]]
        seam_rows = [np.array(v, dtype=np.int32).reshape(-1, 2) for _, v in info["seams"]]
        np.savez(os.path.join(out_dir, "%s_%s.npz" % (name, g)), V=V, F=F, flat_cm=np.array(info["flat_cm"]),
                 piece=np.array([names.index(p) for p in info["piece"]], dtype=np.int32), piece_names=np.array(names),
                 seam_names=np.array(seam_names), **{"seam_%d" % i: r for i, r in enumerate(seam_rows)})
        stages = []
        for st, keys in PLAN[g]:
            idx = [seam_names.index("%s.%s + %s.%s" % k) for k in keys]
            stages.append({"etapa": st, "costuras": idx, "nomes": [seam_names[i] for i in idx]})
        plan_out[g] = {"etapas": stages, "vertices": len(V), "triangulos": len(F), "pecas": names}
    # collider: the body without MPFB's helpers, at rest, triangulated
    col = body.copy()
    col.data = body.data.copy()
    coll.objects.link(col)
    hidx = {gr.index for gr in col.vertex_groups if gr.name.startswith(HELPER_PREFIXES)}
    bodyg = col.vertex_groups.get("body")
    drop = [v.index for v in col.data.vertices if any(e.group in hidx and e.weight > 0 for e in v.groups)
            and not (bodyg and any(e.group == bodyg.index and e.weight > 0 for e in v.groups))]
    bm = bmesh.new()
    bm.from_mesh(col.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(col.data)
    bm.free()
    for mo in list(col.modifiers):
        if mo.type == "MASK":
            col.modifiers.remove(mo)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    em = col.evaluated_get(dg).to_mesh()
    em.calc_loop_triangles()
    M = np.array(col.matrix_world)
    Vb = np.array([v.co[:] for v in em.vertices]) @ M[:3, :3].T + M[:3, 3]
    Fb = np.array([t.vertices[:] for t in em.loop_triangles], dtype=np.int32)
    col.evaluated_get(dg).to_mesh_clear()
    np.savez(os.path.join(out_dir, "%s_colisor.npz" % name), V=Vb, F=Fb)
    json.dump(plan_out, open(os.path.join(out_dir, "%s_plano.json" % name), "w"), indent=1, ensure_ascii=False)
    print("RESULT", name, {g: (p["vertices"], p["triangulos"], [s["etapa"] for s in p["etapas"]]) for g, p in plan_out.items()}, "colisor", len(Vb), len(Fb))


if __name__ == "__main__":
    main()
