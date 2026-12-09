"""All the test bodies in one .blend (Rafael 2026-12-08: "a partir de agora todos os modelos no mesmo blend").
Blender helper, imported by the scripts that write review files.

    import corpos_juntos as CJ
    objs = CJ.anexar(path, nome)        # every object of another .blend, in a new collection named nome
    corpo = CJ.corpo(objs)              # its MPFB body (the mesh with the "Hide helpers" modifier)
    CJ.repouso()                        # every armature in rest position
    CJ.deslocar(objs, dx)               # move the body sideways (only objects without a parent move)
    dx = CJ.proximo_x(xmax_anterior, xmin_deste)
"""
import bpy

GAP_M = 0.35   # between one body's right-most skin and the next one's left-most


def anexar(path, nome):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    coll = bpy.data.collections.new(nome)
    bpy.context.scene.collection.children.link(coll)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        coll.objects.link(o)
    return objs


def corpo(objs):
    found = [o for o in objs if o.type == "MESH" and any(m.name == "Hide helpers" for m in o.modifiers)]
    if len(found) != 1:
        raise RuntimeError("expected one MPFB body, found %d" % len(found))
    return found[0]


def repouso():
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"


def deslocar(objs, dx):
    for o in objs:
        if o.parent is None:
            o.location.x += dx


def proximo_x(xmax_anterior, xmin_deste):
    return xmax_anterior + GAP_M - xmin_deste
