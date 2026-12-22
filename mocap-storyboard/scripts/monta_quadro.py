"""One resolved shot (planos.py) -> the panel's .blend, for traco_blender.py.

blender -b --factory-startup --python monta_quadro.py -- <shot.json> <storyboard folder> <out.blend>

Pieces are linked, never copied. What has no piece yet enters as a plain
volume: a mannequin for a character, a labelled box for a prop. Writes the
warnings it had beside shot.json, as <shot>.avisos.json.
Units: metres, z up; a set's front faces -y.
"""
import json
import math
import os
import sys
import types

import bpy
from mathutils import Vector as V

SPEC, ROOT, OUT = sys.argv[sys.argv.index("--") + 1:]
# a mannequin's shape by where it stands and looks, its height and reach: kept
# between panels while Blender stays open (blender_vivo.py, fast-preview/3);
# making one is 0.9 s, alone it is always made
SHAPES = sys.modules.setdefault("monta_quadro_formas", types.ModuleType("monta_quadro_formas")).__dict__.setdefault("shapes", {})
shot = json.load(open(SPEC, encoding="utf-8"))
warn = []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
LAYERS = {}
for n in ("cenario", "objetos", "personagens"):
    LAYERS[n] = bpy.data.collections.new(n)
    sc.collection.children.link(LAYERS[n])

# height of the picture at the subject, for a person 1.70 m tall
PERSON = {"extreme close-up": .17, "close-up": .36, "medium close-up": .60, "medium": .90, "cowboy": 1.25,
          "medium long": 1.60, "long": 2.3, "extreme long": 6.0, "insert": .36}
# the same for a thing, times its own size
THING = {"extreme close-up": 1.1, "insert": 2.2, "close-up": 2.2, "medium close-up": 3, "medium": 4, "cowboy": 5,
         "medium long": 6, "long": 9, "extreme long": 20}
RISE = {"eye level": 0, "high": 35, "low": -20, "overhead": 84, "worm's eye": -55, "dutch": 0}
TURN = {"frente": 0, "tres_quartos": 40, "direita": 90, "lado": 90, "esquerda": -90, "tras": 180}


def mat(name, c):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*c, 1)
    return m


def bring(path, layer, loc=(0, 0, 0)):
    full = os.path.join(ROOT, *path.split("/"))
    if not os.path.exists(full):
        warn.append(f"peça {path} não existe na pasta do filme")
        return None
    name = os.path.splitext(os.path.basename(full))[0]
    with bpy.data.libraries.load(full, link=True) as (src, dst):
        if name not in src.collections:
            warn.append(f"{path} não tem a coleção {name}")
            return None
        dst.collections = [name]
    e = bpy.data.objects.new(name, None)
    e.instance_type, e.instance_collection = "COLLECTION", dst.collections[0]
    e.location = loc
    LAYERS[layer].objects.link(e)
    return e


def add(layer, name, me, m):
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    LAYERS[layer].objects.link(o)
    return o


def bounds(e):
    bpy.context.view_layer.update()
    obs = [(e.matrix_world @ o.matrix_world, o) for o in e.instance_collection.all_objects] if e.instance_collection else [(e.matrix_world, e)]
    pts = [w @ V(c) for w, o in obs if o.type == "MESH" for c in o.bound_box]
    lo, hi = V(map(min, zip(*pts))), V(map(max, zip(*pts)))
    return (lo + hi) / 2, hi - lo


def flat(v):
    v = V((v[0], v[1], 0))
    return v.normalized() if v.length > 1e-5 else V((0, 1, 0))


def mannequin(name, at, look, height, color, reach=None):
    import bmesh
    k, f = height / 1.70, flat(V(look) - V(at))
    r = V((f.y, -f.x, 0))
    p = lambda s, d, z: V(at) + (r * s + f * d + V((0, 0, z))) * k
    key = (tuple(at), tuple(look), height, tuple(reach) if reach else None)
    if key in SHAPES:
        me = bpy.data.meshes.new(name)
        me.from_pydata(*SHAPES[key])
        o = add("personagens", name, me, mat("boneco_" + name, color))
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        return eyes(name, p, f, at, k)
    bm = bmesh.new()

    def limb(a, b, ra, rb):
        n = max(2, int((b - a).length / .012))
        for i in range(n + 1):
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=(ra + (rb - ra) * i / n) * k,
                                       matrix=__import__("mathutils").Matrix.Translation(a.lerp(b, i / n)))

    limb(p(0, .015, 1.57), p(0, 0, 1.615), .078, .092)
    limb(p(0, .075, 1.53), p(0, .06, 1.55), .040, .050)      # jaw
    limb(p(0, .106, 1.565), p(0, .092, 1.60), .013, .010)    # nose
    limb(p(0, -.01, 1.42), p(0, 0, 1.52), .052, .050)
    for s in (-1, 1):
        limb(p(s * .06, 0, 1.36), p(s * .165, 0, 1.385), .075, .058)
        limb(p(s * .07, 0, 1.33), p(s * .055, 0, 1.02), .105, .098)
        limb(p(s * .09, 0, .93), p(s * .10, .01, .50), .088, .058)
        limb(p(s * .10, .01, .50), p(s * .10, -.01, .09), .056, .042)
        limb(p(s * .10, -.01, .05), p(s * .11, .14, .035), .045, .034)
        a = p(s * .19, 0, 1.375)
        b, c = p(s * .235, -.02, 1.10), p(s * .235, .06, .87)
        if reach and s == (1 if (V(reach) - V(at)).dot(r) >= 0 else -1):
            t = V(reach) - (V(reach) - a).normalized() * .05
            c = a + (t - a).normalized() * min((t - a).length, .53 * k)
            bend = math.sqrt(max(0, (.27 * k) ** 2 - ((c - a).length / 2) ** 2))
            b = (a + c) / 2 + (V((0, 0, -1)) + r * s * .4).normalized() * bend
        limb(a, b, .050, .042)
        limb(b, c, .041, .032)
        limb(c, c + (c - b).normalized() * .075 * k, .036, .030)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = add("personagens", name, me, mat("boneco_" + name, color))
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", .009 * k
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, 6
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    SHAPES[key] = ([tuple(v.co) for v in o.data.vertices], [], [tuple(q.vertices) for q in o.data.polygons])
    return eyes(name, p, f, at, k)


def eyes(name, p, f, at, k):
    dark = mat("olhos", (.012, .012, .016))
    for s in (-1, 1):  # eyes: where the character looks must read at once
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0095 * k, segments=20, ring_count=12, location=p(s * .034, .083, 1.605))
        e = bpy.context.object
        e.users_collection[0].objects.unlink(e)
        LAYERS["personagens"].objects.link(e)
        e.data.materials.append(dark)
    return {"head": p(0, .02, 1.59), "eyes": p(0, .12, 1.605), "front": f, "at": V(at), "k": k, "name": name}


# --- the scene
place = shot["cenario"] or {}
the_set = bring(place["arquivo"], "cenario") if place.get("arquivo") else None
marks = place.get("marcas") or {}
if the_set is None:
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -1.1))
    o = bpy.context.object
    o.users_collection[0].objects.unlink(o)
    LAYERS["cenario"].objects.link(o)
    o.data.materials.append(mat("chao", (.10, .12, .17)))

things = []
for i, it in enumerate(shot["objetos"]):
    p = it["peca"] or {}
    at = V(p.get("em", (.35 * i, -.08, 0)))
    e = bring(p["arquivo"], "objetos", at) if p.get("arquivo") else None
    if e is None:
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        e = bpy.context.object
        e.name, e.scale = it["nome"], (.22, .06, .12)
        e.users_collection[0].objects.unlink(e)
        LAYERS["objetos"].objects.link(e)
        e.data.materials.append(mat("volume", (.42, .40, .33)))
        bpy.ops.object.text_add(location=at + V((0, -.0305, 0)), rotation=(math.pi / 2, 0, 0))
        t = bpy.context.object
        t.data.body, t.data.align_x, t.data.align_y = it["nome"], "CENTER", "CENTER"
        t.data.size = min(.05, .30 / max(1, len(it["nome"])))
        bpy.ops.object.convert(target="MESH")
        t.users_collection[0].objects.unlink(t)
        LAYERS["objetos"].objects.link(t)
        t.data.materials.append(mat("letra", (.05, .05, .06)))
    c, size = bounds(e)
    things.append({"id": it["id"], "centre": c, "size": size, "at": at})

people, hands = {}, []
wanted = list(shot["personagens"])
close = shot["tamanho"] in ("insert", "extreme close-up")
if shot["pov_de"] and shot["pov_de"] not in [w["id"] for w in wanted]:
    wanted.append({"id": shot["pov_de"], "nome": shot["pov_nome"], "peca": shot["pov_peca"]})
for i, it in enumerate(wanted):
    p = it["peca"] or {}
    hand = p.get("mao_apontando")
    if close and things and hand:
        tip = things[0]["at"] + V(hand["ponta"])
        if bring(hand["arquivo"], "personagens", tip):
            hands.append(tip)
            continue
    m = marks.get(p.get("marca")) or next(iter(marks.values()), {"em": (0, -.75, -1.1), "olha": (0, 0, 0)})
    at = V(m["em"]) + V((.65 * i, 0, 0)) if not p.get("marca") else V(m["em"])
    look = V(m["olha"])
    warn.append(f"personagem {it['nome']} ainda não tem corpo: entra como boneco")
    if len(wanted) == 2 and not things and not p.get("marca"):
        look = at + V((1 if i == 0 else -1, .35, 0))
    people[it["id"]] = mannequin(it["nome"], at, look, p.get("altura", 1.70), p.get("cor", (.45, .47, .52)),
                                 things[0]["centre"] if things else None)

# --- the camera
ratio, lens = shot["proporcao"], shot["lente"]
tall = 36 / ratio  # height of the picture on a 36 mm wide sensor
framed = [people[w["id"]] for w in shot["personagens"] if w["id"] in people]
if things and (close or not framed):
    centre = sum((t["centre"] for t in things), V()) / len(things)
    size = max(max(t["size"].z, t["size"].x / ratio) for t in things) * THING[shot["tamanho"]]
    if len(things) > 1:
        size += max((a["centre"] - b["centre"]).length for a in things for b in things)
    aim, front = centre.copy(), V((0, -1, 0))
    if hands:
        aim = aim.lerp(hands[0] + V((-.115, -.075, -.015)), .5)
    turn = 45
elif framed:
    size = PERSON[shot["tamanho"]] * framed[0]["k"]
    front = framed[0]["front"]
    head = sum((x["head"] for x in framed), V()) / len(framed)
    # the head stays near the upper third; close shots aim at the eyes
    drop = {"extreme close-up": 0, "close-up": .06, "insert": .06}.get(shot["tamanho"], max(0, size / 2 - .24))
    if shot["tamanho"] in ("long", "extreme long"):
        drop = .72
    aim = head - V((0, 0, drop))
    if len(framed) > 1:
        size = max(size, ((framed[0]["head"] - framed[-1]["head"]).length + .7) / ratio)
    turn = 35
    if things:  # a character and a thing: from the side, both in the picture
        far = max(things, key=lambda t: (t["centre"] - head).length)["centre"]
        size = max(size, abs(far.z - head.z) + .45, (V((far.x, far.y, 0)) - V((head.x, head.y, 0))).length / ratio + .45)
        aim, turn = (head + far) / 2 + V((0, 0, .04)), 105
else:
    aim, box = bounds(the_set) if the_set else (V((0, 0, 0)), V((2, 1, 1)))
    size = max(box.z, box.x / ratio) * {"long": 1.1, "extreme long": 1.6}.get(shot["tamanho"], .7)
    front, turn = V((0, -1, 0)), 25

ref = shot["referencia"]
if ref in people:
    front = people[ref]["front"]
elif ref and ref.startswith("marca:"):
    m = marks[ref[6:]]
    front = flat(V(m["olha"]) - V(m["em"]))
elif ref and (ref in [t["id"] for t in things] or ref == place.get("id")):
    front = V((0, -1, 0))
elif ref:
    warn.append("a referência da posição não está neste quadro: usei a frente do que está enquadrado")
rise = RISE[shot["angulo"]] if shot["angulo"] in RISE else 0
if shot["angulo"] not in RISE:
    warn.append(f"ângulo {shot['angulo']!r} não entendido: usei a altura dos olhos")
side = shot["posicao"]
if side == "cima":
    rise = max(rise, 45)
elif side == "baixo":
    rise = min(rise, -30)
elif side:
    turn = TURN[side]

cam = bpy.data.objects.new("cam_" + shot["arquivo"], bpy.data.cameras.new("cam_" + shot["arquivo"]))
sc.collection.objects.link(cam)
sc.camera, cam.data.clip_start = cam, .01
who = people.get(shot["pov_de"])
if shot["pov"] != "neutral" and who:
    others = [x for i, x in people.items() if i != shot["pov_de"]]
    aim = things[0]["centre"] if things else others[0]["head"] if others else V((0, 0, .1))
    tgt = max(things[0]["size"].z * 4, .3) if things else size if others else .8
    if shot["pov"] == "POV":
        cam.location = who["eyes"]
        for o in [o for o in LAYERS["personagens"].objects if (o.location - who["head"]).length < .15 or o.name.startswith(who["name"])]:
            bpy.data.objects.remove(o)
        lens = min(120, max(18, tall * (aim - cam.location).length / tgt))
    else:
        f, r = who["front"], V((who["front"].y, -who["front"].x, 0))
        cam.location = who["head"] - f * .62 + r * .30 + V((0, 0, .06))
else:
    if shot["pov"] != "neutral":
        warn.append("o personagem do ponto de vista não está na cena: usei câmera neutra")
    a, e = math.radians(turn), math.radians(rise)
    d = V((front.x * math.cos(a) - front.y * math.sin(a), front.x * math.sin(a) + front.y * math.cos(a), 0))
    d = d * math.cos(e) + V((0, 0, math.sin(e)))
    cam.location = aim + d * (size * lens / tall)
cam.data.lens = lens
q = (aim - cam.location).to_track_quat("-Z", "Y")
cam.rotation_euler = q.to_euler()
if shot["inclinacao"]:
    cam.rotation_euler.rotate_axis("Z", math.radians(shot["inclinacao"]))
sc.render.resolution_x, sc.render.resolution_y = 1920, 2 * round(960 / ratio)

# a wall between camera and subject leaves the set, as on a stage
if the_set:
    bpy.context.view_layer.update()
    to = aim - cam.location
    hit, _, _, _, o, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.location, to.normalized(), distance=max(.01, to.length - .12))
    if hit and o.name in the_set.instance_collection.all_objects:
        bpy.data.objects.remove(the_set)
        warn.append("o cenário ficou entre a câmera e o assunto: tirei o cenário deste quadro")

# --- light
lamps = shot["luzes"]
if not lamps:
    lamps = [{"nome": "neutra", "em": (.8, -1.6, 1.4), "para": (0, -.4, 0), "forca": 60, "cor": (1, .96, .9), "tamanho": .4}]
strong = max(x["forca"] for x in lamps)
low, high = shot["clima"] == "low-key", shot["clima"] == "high-key"
for x in lamps:
    d = bpy.data.lights.new(x["nome"], "AREA")
    d.energy, d.color, d.size = x["forca"] * (.35 if low and x["forca"] < strong else 1), x["cor"], x["tamanho"]
    o = bpy.data.objects.new(x["nome"], d)
    sc.collection.objects.link(o)
    o.location = x["em"]
    o.rotation_euler = (V(x["para"]) - V(x["em"])).to_track_quat("-Z", "Y").to_euler()
w = sc.world = bpy.data.worlds.new("mundo")
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value, bg.inputs[1].default_value = (.3, .4, .8, 1), .45 if high else .01 if low else .04
sc.render.engine = "CYCLES"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
if os.path.splitdrive(OUT)[0].lower() == os.path.splitdrive(ROOT)[0].lower():
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
json.dump(warn, open(os.path.splitext(SPEC)[0] + ".avisos.json", "w", encoding="utf-8"), ensure_ascii=False)
