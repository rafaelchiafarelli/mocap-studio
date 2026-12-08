"""Sew, then inflate, with no body (Rafael 2026-11-29, second try: "modelo original da cibele em pose A; molde da
roupa toda costurada; aplicar a pressão nessa roupa; mover o molde para encaixar no modelo"). Export for
inflar_zozo_rodar.py:

    BLENDER -b --python human-model/investigations/rig-danca/inflar_exportar.py -- OUT_DIR NAME BODY.blend MOLDE.json [--roupa casaco]

The body: BODY.blend's "corpo" on frame 1 (MPFB's A pose, as it is: nothing thinned), without MPFB's helpers; kept
only to place the pieces and to show and check the fit. The pieces: molde_aproximar.py's placement round that body
(each piece rolled onto a cylinder: no stretch, ZOZO takes the start as the rest shape; each sleeve at its own width,
its underarm seam 1.5 cm open, as no arm is in the way), faces turned away from the
body (vestir_exportar.orient_pieces). Every opening of trunk + sleeves (hem, cuffs, neck) closed by a flat lid: with
no body inside nothing crosses them, and ZOZO's pressure needs a closed surface. The hood has no pressure (its halves
cross at the front neck). Blender coordinates, the body at x = 0.
"""
import json, os, sys
import bpy, bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import molde_em_volta as EV
import molde_aproximar as MA
import vestir_exportar as VX


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, name, blend, molde_path = argv[:4]
    garment = VX.opt(argv, "--roupa", "casaco")
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = ["corpo", "rig"]
    sc = bpy.context.scene
    for o in dst.objects:
        sc.collection.objects.link(o)
    body, rig = bpy.data.objects["corpo"], bpy.data.objects["rig"]
    sc.frame_set(1)
    rig.location.x -= (rig.matrix_world @ rig.pose.bones["spine"].head).x
    bpy.context.view_layer.update()
    col = body.copy()
    col.data = body.data.copy()
    sc.collection.objects.link(col)
    hidx = {g.index for g in col.vertex_groups if g.name.startswith(VX.HELPER_PREFIXES)}
    bodyg = col.vertex_groups.get("body")
    drop = [v.index for v in col.data.vertices if any(e.group in hidx and e.weight > 0 for e in v.groups)
            and not (bodyg and any(e.group == bodyg.index and e.weight > 0 for e in v.groups))]
    bm = bmesh.new()
    bm.from_mesh(col.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(col.data)
    bm.free()
    for mo in list(col.modifiers):
        if mo.type != "ARMATURE":
            col.modifiers.remove(mo)
    for mo in body.modifiers:
        if mo.type == "MASK":
            mo.show_viewport = False
    Vb = VX.evaluated(col)
    Fb = np.array([p.vertices[:] for p in col.data.polygons], dtype=np.int32)
    V_full = VX.evaluated(body)
    MA.EV.rest_verts = lambda ob: V_full
    MA.SLEEVE_OWN_WIDTH = True
    B = MA.body_data(body, 0.0)
    molde = json.load(open(molde_path))
    pieces = molde[garment]["ajustado"]
    seams_def = [tuple(s) for s in molde[garment]["costuras"]]
    report = []
    place = (MA.jacket if garment == "casaco" else MA.shorts)(pieces, B, report)
    cols = {pn: EV.material(pn, (0.8, 0.6, 0.7)) for pn in pieces}
    info = {}
    ob, pairs, stretch, vpiece = MA.garment_mesh("%s_%s" % (name, garment), pieces, seams_def, place, sc.collection, cols, info)
    me = ob.data
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    F = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int32)
    names = list(pieces)
    piece = np.array([names.index(p) for p in info["piece"]], dtype=np.int32)
    seam_names = ["%s.%s + %s.%s" % k for k, _ in info["seams"]]
    seam_rows = [np.array(v, dtype=np.int32).reshape(-1, 2) for _, v in info["seams"]]
    F, flips = VX.orient_pieces(V, F, piece, names, B)
    # each sleeve slid out along its arm (moved whole: no stretch) until it crosses neither trunk piece; in the A pose
    # its cylinder entered the trunk's at the shoulder (94 crossing triangles, refused by the solver)
    from mathutils.bvhtree import BVHTree
    tree = lambda sel: BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, f)) for f in F[sel]])
    fp = piece[F[:, 0]]
    trunk = tree(np.isin(fp, [names.index("Frente"), names.index("Costas")]))
    slid = {}
    for s_, side in (("L", "l"), ("R", "r")):
        k = names.index("Manga_" + s_)
        ax = B["j"]["%s-hand" % side] - B["j"]["%s-shoulder" % side]
        ax /= np.linalg.norm(ax)
        vs = piece == k
        moved = 0.0
        while trunk.overlap(tree(fp == k)) and moved < 0.3:
            V[vs] += 0.005 * ax
            moved += 0.005
        slid["Manga_" + s_] = round(moved * 100, 1)
    report.append("mangas deslizadas pelo braco ate nao cruzar o tronco (cm): %s" % slid)
    unpress = np.array([names[p].startswith("Capuz") for p in piece])
    F_p = F[~unpress[F[:, 0]]]
    seams_p = [r for r in seam_rows if not unpress[r[0, 0]] and not unpress[r[0, 1]]]
    loops = [L for L in VX.openings(F_p, seams_p, V) if len(L) >= 3]
    loops.sort(key=lambda L: -len(L))
    ctr = V[~unpress].mean(0)
    lids, desc = [], []
    for L in loops:
        idx = np.array([a for a, _ in L])
        Vl, Fl = VX.lid(V[idx], ctr)
        Fl = Fl[:, [0, 2, 1]]      # against the garment's boundary half-edges (vestir_exportar.py)
        lids.append({"V": Vl, "F": Fl, "aro": idx})
        desc.append({"pontos": len(idx), "centro": V[idx].mean(0).round(3).tolist()})
    np.savez(os.path.join(out_dir, "%s_%s.npz" % (name, garment)), V=V, F=F, flat_cm=np.array(info["flat_cm"]), piece=piece,
             piece_names=np.array(names), seam_names=np.array(seam_names), sem_pressao=unpress,
             **{"seam_%d" % i: r for i, r in enumerate(seam_rows)},
             **{"tampa_%d_V" % i: l["V"] for i, l in enumerate(lids)}, **{"tampa_%d_F" % i: l["F"] for i, l in enumerate(lids)},
             **{"tampa_%d_aro" % i: l["aro"] for i, l in enumerate(lids)})
    np.savez(os.path.join(out_dir, "%s_corpo_pose_a.npz" % name), V=Vb, F=Fb)
    plan = {"roupa": garment, "molde": os.path.basename(molde_path), "tamanho": molde.get("tamanho"), "bocas_tampadas": desc,
            "pecas_viradas": flips, "posicionamento": report, "vertices": len(V), "triangulos": len(F)}
    json.dump(plan, open(os.path.join(out_dir, "%s_%s_plano.json" % (name, garment)), "w"), indent=1, ensure_ascii=False)
    print("RESULT", json.dumps(plan, ensure_ascii=False)[:2500])


if __name__ == "__main__":
    main()
