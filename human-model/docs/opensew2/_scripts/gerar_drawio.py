"""Gera os três diagramas draw.io de human-model/docs/opensew2/ (rodar de novo depois de editar as listas abaixo).

    python3 human-model/docs/opensew2/_scripts/gerar_drawio.py

01_armaduras_de_para.drawio, 02_fluxo_opensew2.drawio, 03_sequencia_opensew2.drawio. Só nomes de módulos e funções;
notas ⚠ apenas onde há defeito. As explicações ficam nos .md ao lado de cada .drawio.
Nomes conferidos contra opensew-2 86b4322 + patches 0001/0002 (mocap-blender, spikes/opensew_mpfb) em 2026-11-26.
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

BOX = "rounded=1;whiteSpace=wrap;html=1;arcSize=10;fontSize=11;fontFamily=Courier New;"
BLUE = BOX + "fillColor=#dae8fc;strokeColor=#6c8ebf;"
GREEN = BOX + "fillColor=#d5e8d4;strokeColor=#82b366;"
GREY = BOX + "fillColor=#f5f5f5;strokeColor=#999999;"
ORANGE = BOX + "fillColor=#ffe6cc;strokeColor=#d79b00;"
PURPLE = BOX + "fillColor=#e1d5e7;strokeColor=#9673a6;"
HEAD = "text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontSize=12;fontStyle=1;"
TITLE = "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=16;fontStyle=1;"
ALERT = ("shape=note;whiteSpace=wrap;html=1;size=10;fontSize=10;align=left;spacingLeft=4;"
         "fillColor=#fff2cc;strokeColor=#d6b656;fontColor=#7f6000;")
EDGE = "endArrow=block;endFill=1;html=1;rounded=0;strokeColor=#666666;"
EDGE_DASH = EDGE + "dashed=1;"
LANE = ("swimlane;html=1;startSize=28;rounded=1;arcSize=2;fontSize=12;fontStyle=1;fillColor=#f5f5f5;"
        "strokeColor=#999999;swimlaneFillColor=none;")


class Diagram:
    def __init__(self, did, name, w, h):
        self.did, self.name, self.w, self.h = did, name, w, h
        self.cells, self.n = [], 0

    def _id(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def box(self, x, y, w, h, text, style=BLUE, cid=None):
        cid = cid or self._id("v")
        self.cells.append(f'<mxCell id="{cid}" value="{escape(text, {chr(34): "&quot;"})}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" /></mxCell>')
        return cid

    def edge(self, a, b, style=EDGE, label=""):
        cid = self._id("e")
        self.cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}">'
                          f'<mxGeometry relative="1" as="geometry" /></mxCell>')

    def arrow(self, x1, y1, x2, y2, label="", style=EDGE, points=()):
        """A free arrow between two points (sequence messages)."""
        cid = self._id("m")
        pts = "".join(f'<mxPoint x="{px}" y="{py}" />' for px, py in points)
        pts = f'<Array as="points">{pts}</Array>' if points else ""
        lab = "verticalAlign=bottom;labelBackgroundColor=#ffffff;fontSize=10;fontFamily=Courier New;"
        self.cells.append(f'<mxCell id="{cid}" value="{escape(label)}" style="{style}{lab}" edge="1" parent="1">'
                          f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint" />'
                          f'<mxPoint x="{x2}" y="{y2}" as="targetPoint" />{pts}</mxGeometry></mxCell>')

    def xml(self):
        body = "\n        ".join(self.cells)
        return (f'<mxfile host="mocap-studio">\n  <diagram id="{self.did}" name="{escape(self.name)}">\n'
                f'    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
                f'fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">\n'
                f'      <root>\n        <mxCell id="0" />\n        <mxCell id="1" parent="0" />\n        {body}\n'
                f'      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n')

    def save(self, fname):
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            f.write(self.xml())


# ------------------------------------------------------------------ 01 de-para das armaduras
LANDMARKS = [  # papel, Nora/Theo (Mixamo), HM_rig (MPFB Rigify metarig), MPFB default
    ("neck", "mixamorig:Neck", "spine.005", "neck01"),
    ("chest", "mixamorig:Spine2", "spine.004", "spine01"),
    ("waist", "mixamorig:Spine", "spine.002", "spine03"),
    ("hip", "mixamorig:Hips", "spine", "spine05"),
]
LIMBS = [
    ("arm_l", "mixamorig:LeftArm → LeftForeArm", "upper_arm.L → forearm.L", "upperarm01.L → lowerarm01.L"),
    ("farm_l", "mixamorig:LeftForeArm → LeftHand", "forearm.L → hand.L", "lowerarm01.L → wrist.L"),
    ("arm_r", "mixamorig:RightArm → RightForeArm", "upper_arm.R → forearm.R", "upperarm01.R → lowerarm01.R"),
    ("farm_r", "mixamorig:RightForeArm → RightHand", "forearm.R → hand.R", "lowerarm01.R → wrist.R"),
    ("thigh_l", "mixamorig:LeftUpLeg → LeftLeg", "thigh.L → shin.L", "upperleg01.L → lowerleg01.L"),
    ("calf_l", "mixamorig:LeftLeg → LeftFoot", "shin.L → foot.L", "lowerleg01.L → foot.L"),
    ("thigh_r", "mixamorig:RightUpLeg → RightLeg", "thigh.R → shin.R", "upperleg01.R → lowerleg01.R"),
    ("calf_r", "mixamorig:RightLeg → RightFoot", "shin.R → foot.R", "lowerleg01.R → foot.R"),
]


def de_para():
    d = Diagram("de_para", "Armaduras: de-para", 1500, 1180)
    d.box(40, 15, 1200, 30, "opensew-2 · armaduras: de-para", TITLE)
    X = {"nora": 40, "papel": 400, "rigify": 560, "default": 910}
    W = {"nora": 330, "papel": 130, "rigify": 320, "default": 320}
    d.box(X["nora"], 55, W["nora"], 40, "Nora / Theo<br>CD_Woman_Rig · CD_Man_Rig (Mixamo)", HEAD)
    d.box(X["papel"], 55, W["papel"], 40, "papel", HEAD)
    d.box(X["rigify"], 55, W["rigify"], 40, "HM_rig<br>Human.metarig (MPFB rigify.human)", HEAD)
    d.box(X["default"], 55, W["default"], 40, "MPFB default<br>Human.rig (teste do spike)", HEAD)
    d.box(X["nora"], 100, W["nora"], 26, "avatar.BONE_TABLE", GREY)
    d.box(X["rigify"], 100, W["rigify"], 26, 'avatar.RIG_DIALECTS["mpfb_rigify"]  (0001)', GREY)
    d.box(X["default"], 100, W["default"], 26, 'avatar.RIG_DIALECTS["mpfb_default"]  (0001)', GREY)
    d.box(X["papel"], 100, W["papel"], 26, "avatar.rig_dialect", GREY)
    y = 140
    d.box(40, y, 1190, 22, "avatar.bone_table · avatar._find_bone → measure()['landmarks']", HEAD.replace("center", "left"))
    y += 28
    for role, a, b, c in LANDMARKS:
        ia = d.box(X["nora"], y, W["nora"], 30, a, GREEN)
        ip = d.box(X["papel"], y, W["papel"], 30, role, ORANGE)
        ib = d.box(X["rigify"], y, W["rigify"], 30, b, BLUE)
        ic = d.box(X["default"], y, W["default"], 30, c, PURPLE)
        d.edge(ia, ip); d.edge(ip, ib); d.edge(ib, ic, EDGE_DASH)
        if role == "neck":
            d.box(1250, y - 8, 220, 46, "⚠ homem MPFB: neck 45–47 cm (ref. 38,5)", ALERT)
        y += 40
    y += 10
    d.box(40, y, 1190, 22, "avatar.LIMB_CHAINS (início → fim) → measure()['limbs'] → build.LimbChain", HEAD.replace("center", "left"))
    y += 28
    for role, a, b, c in LIMBS:
        ia = d.box(X["nora"], y, W["nora"], 30, a, GREEN)
        ip = d.box(X["papel"], y, W["papel"], 30, role, ORANGE)
        ib = d.box(X["rigify"], y, W["rigify"], 30, b, BLUE)
        ic = d.box(X["default"], y, W["default"], 30, c, PURPLE)
        d.edge(ia, ip); d.edge(ip, ib); d.edge(ib, ic, EDGE_DASH)
        if role == "arm_l":
            d.box(1250, y - 8, 220, 46, "⚠ homem MPFB: braço esq. fura a manga", ALERT)
        y += 40
    y += 10
    d.box(40, y, 1190, 22, "grupos de vértices", HEAD.replace("center", "left"))
    y += 28
    d.box(X["nora"], y, W["nora"], 64, "avatar.LIMB_GROUPS<br>leftarm · leftforearm · leftupleg · leftleg …", GREEN)
    d.box(X["papel"], y, W["papel"], 64, "limb_profile", ORANGE)
    d.box(X["rigify"], y, W["rigify"] + 360, 64,
          "upper_arm.l · forearm.l · thigh.l · shin.l …  |  upperarm01.l/02.l · lowerarm01.l/02.l · upperleg01.l/02.l · lowerleg01.l/02.l …  (0001)",
          BLUE)
    y += 72
    d.box(X["nora"], y, W["nora"], 64, "avatar.EXCLUDE_TORSO<br>leftarm · rightarm · hand · head · index · mid …", GREEN)
    d.box(X["papel"], y, W["papel"], 64, "build_profile", ORANGE)
    d.box(X["rigify"], y, W["rigify"] + 360, 64,
          "+ upper_arm · lowerarm · finger · metacarpal · shoulder-helper  (0001)", BLUE)
    y += 72
    d.box(X["nora"], y, W["nora"], 46, "—", GREEN)
    d.box(X["papel"], y, W["papel"], 46, "sample_body", ORANGE)
    d.box(X["rigify"], y, W["rigify"] + 360, 46,
          "avatar._non_skin_group: body · *-side · helper-* · joint-* · mhmask-*  (0001)", BLUE)
    y += 54
    d.box(X["nora"], y, W["nora"], 46, "*toe*", GREEN)
    d.box(X["papel"], y, W["papel"], 46, "auto_facing", ORANGE)
    d.box(X["rigify"], y, W["rigify"] + 360, 46, "toe.L · toe.R  |  toe1-1.L … (MPFB default)", BLUE)
    y += 54
    d.box(X["nora"], y, W["nora"], 46, "vertex groups (Mixamo)", GREEN)
    d.box(X["papel"], y, W["papel"], 46, "bind_to_armature", ORANGE)
    d.box(X["rigify"], y, W["rigify"] + 360, 46, "data_transfer VGROUP_WEIGHTS (nomes do rig) · smooth_skin_weights", BLUE)
    y += 70
    c1 = d.box(X["rigify"], y, 200, 40, "HM_controles (Rigify)", BLUE)
    c2 = d.box(X["rigify"] + 320, y, 200, 40, "HM_rig", BLUE)
    d.edge(c1, c2, EDGE, "ORG-* · COPY_TRANSFORMS")
    d.box(X["rigify"] + 560, y, 230, 40, "opensew_pose.py · bake_rig.py", GREY)
    d.h = y + 80
    d.save("01_armaduras_de_para.drawio")


# ------------------------------------------------------------------ 02 fluxo
def fluxo():
    d = Diagram("fluxo", "Fluxo opensew-2", 2700, 1150)
    d.box(40, 15, 1200, 30, "opensew-2 · fluxo", TITLE)
    lanes = [
        ("Avatar", ["cd.import_character<br>cd.set_avatar", "avatar.auto_facing", "avatar.measure",
                    "sample_body<br>build_profile", "bone_table · _find_bone<br>limb_profile · neck_girth",
                    "avatar.figure", "sim.ensure_collider"]),
        ("Molde", ["cd.add_garment<br>cd.add_outfit", "library.PRESETS[preset]", "library.preset_*",
                   "_draft_top · _bodice<br>_sleeve · _solve", "patterns.create_panel", "scene.cd.seams"]),
        ("Montagem", ["build.sync_garment", "piece_transform<br>ArcMap · LimbChain", "build.under_bvh<br>avatar.push_out",
                      "_chain_bmverts<br>molas de costura", "sim.add_subdivision", "sim.setup_cloth<br>sim.setup_layers"]),
        ("Costura · cd.sew", ["sim.setup_cloth<br>sim.sew_force_for", "sim.kick_solver", "sim.pin_shoulders",
                              "frame_set × sim.stitch_frames_for", "sim.close_seams<br>bake_shape · weld_seams",
                              "sim.unpin_shoulders<br>sim.set_gravity", "frame_set × settle_frames", "cd.relax<br>sim.relax_garment"]),
        ("Acabamento · cd.finalize", ["sim.bake_shape", "sim.weld_seams", "sim.add_subdivision<br>sim.close_stray_holes",
                                      "sim.add_thickness", "sim.bind_to_armature<br>smooth_skin_weights", "cd.animate<br>sim.walk_cycle"]),
        ("mocap-studio · rig-danca", ["opensew_corpo.py", "rig_body.py · rig_controls.py<br>drive_controls.py · hand_pendulum.py",
                                      "opensew_vestir.py costurar<br>cd.sew · sim.freeze_garment", "opensew_vestir.py rig<br>cd.finalize",
                                      "opensew_vestir.py tecido<br>sim.setup_cloth · .pc2", "opensew_pose.py"]),
    ]
    LW, GAP, BH, BG = 240, 190, 50, 26
    ids = {}
    for i, (name, steps) in enumerate(lanes):
        x = 40 + i * (LW + GAP)
        h = 40 + len(steps) * (BH + BG) + 10
        d.box(x, 60, LW, h, name, LANE)
        prev = None
        for j, s in enumerate(steps):
            style = GREY if i == 5 else (GREEN if j == 0 else BLUE)
            cid = d.box(x + 15, 100 + j * (BH + BG), LW - 30, BH, s, style)
            ids[(i, j)] = cid
            if prev:
                d.edge(prev, cid)
            prev = cid
    d.edge(ids[(0, 6)], ids[(1, 0)])
    d.edge(ids[(1, 5)], ids[(2, 0)])
    d.edge(ids[(2, 5)], ids[(3, 0)])
    d.edge(ids[(3, 6)], ids[(4, 0)])
    d.edge(ids[(5, 2)], ids[(3, 0)], EDGE_DASH)
    d.edge(ids[(5, 3)], ids[(4, 0)], EDGE_DASH)
    d.edge(ids[(5, 0)], ids[(0, 0)], EDGE_DASH)

    def alert(lane, step, text, dy=0):
        x = 40 + lane * (LW + GAP) + LW + 12
        y = 100 + step * (BH + BG) + dy - 4
        d.box(x, y, 166, 58, text, ALERT)

    alert(0, 4, "⚠ homem MPFB: neck 45–47 cm")
    alert(3, 0, "⚠ sew_force 0 = ilimitada → manga atravessa o braço (0002)")
    alert(3, 3, "⚠ gola sobe 4–8 cm no pescoço")
    alert(3, 6, "⚠ homem MPFB: braço esq. fura a manga")
    alert(4, 4, "⚠ sem colisão: axila · ombro · cotovelo")
    alert(5, 4, "⚠ salto de quadro → cache em memória errado")
    alert(5, 5, "⚠ Solidify + Subsurf no tecido vivo: camiseta cede 13 cm")
    y = 100 + 8 * (BH + BG) + 40
    d.box(40, y, 300, 40, "tests/test_fit.py · tests/test_presets.py", GREY)
    d.box(350, y - 4, 220, 48, "⚠ não detecta braço fora da manga", ALERT)
    d.box(600, y, 480, 40, "spikes/opensew_mpfb/test_mpfb_opensew.py · sleeves_round_arms", GREY)
    d.save("02_fluxo_opensew2.drawio")


# ------------------------------------------------------------------ 03 sequência
def sequencia():
    actors = ["UI · usuário", "ops", "avatar", "library", "patterns", "build", "sim", "Blender · Cloth"]
    X0, DX, TOP = 60, 175, 70
    xs = {a: X0 + i * DX + 70 for i, a in enumerate(actors)}
    msgs = [
        ("sec", "Avatar"),
        ("UI · usuário", "ops", "cd.import_character · cd.set_avatar"),
        ("ops", "avatar", "auto_facing"),
        ("ops", "avatar", "measure"),
        ("avatar", "avatar", "sample_body · build_profile"),
        ("avatar", "avatar", "bone_table · _find_bone"),
        ("avatar", "avatar", "limb_profile · neck_girth"),
        ("ops", "sim", "ensure_collider"),
        ("sim", "Blender · Cloth", "COLLISION"),
        ("sec", "Molde e montagem"),
        ("UI · usuário", "ops", "cd.add_garment(preset, fit)"),
        ("ops", "avatar", "measure · figure"),
        ("ops", "library", "PRESETS[preset](m, fit)"),
        ("library", "library", "_draft_top · _bodice · _sleeve · _solve"),
        ("ops", "patterns", "create_panel × peças"),
        ("ops", "build", "sync_garment"),
        ("build", "build", "piece_transform · ArcMap · LimbChain"),
        ("build", "avatar", "push_out"),
        ("build", "build", "_chain_bmverts → molas"),
        ("build", "sim", "add_subdivision"),
        ("ops", "sim", "setup_cloth · ensure_collider · setup_layers"),
        ("sim", "Blender · Cloth", "CLOTH"),
        ("sec", "Costura · cd.sew"),
        ("UI · usuário", "ops", "cd.sew"),
        ("ops", "sim", "ensure_collider · setup_layers"),
        ("ops", "sim", "setup_cloth · sew_force_for"),
        ("ops", "sim", "kick_solver · pin_shoulders"),
        ("loop", "stitch_frames_for"),
        ("ops", "Blender · Cloth", "scene.frame_set(+1)"),
        ("Blender · Cloth", "Blender · Cloth", "molas · colisão"),
        ("end",),
        ("ops", "sim", "close_seams"),
        ("sim", "sim", "bake_shape · weld_seams"),
        ("sim", "avatar", "body_bvh"),
        ("sim", "sim", "setup_cloth"),
        ("ops", "sim", "unpin_shoulders · set_gravity(1.0)"),
        ("loop", "settle_frames"),
        ("ops", "Blender · Cloth", "scene.frame_set(+1)"),
        ("end",),
        ("sec", "Acabamento · cd.finalize"),
        ("UI · usuário", "ops", "cd.finalize"),
        ("ops", "sim", "bake_shape · weld_seams"),
        ("ops", "sim", "add_subdivision · close_stray_holes · add_thickness"),
        ("ops", "sim", "bind_to_armature"),
        ("sim", "Blender · Cloth", "data_transfer · ARMATURE"),
        ("sim", "sim", "smooth_skin_weights"),
    ]
    STEP = 30
    rows = sum(1 for m in msgs if m[0] not in ("end",)) + 4
    H = TOP + 60 + rows * STEP + 40
    d = Diagram("sequencia", "Sequência opensew-2", X0 + len(actors) * DX + 260, H + 40)
    d.box(40, 15, 1200, 30, "opensew-2 · sequência", TITLE)
    life = ("shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;"
            "recursiveResize=0;outlineConnect=0;portConstraint=eastwest;newEdgeStyle={};size=40;fontSize=11;"
            "fontFamily=Courier New;fillColor=#dae8fc;strokeColor=#6c8ebf;")
    for a in actors:
        d.box(xs[a] - 70, TOP, 140, H - TOP, a, life)
    y = TOP + 60
    loops = []
    alerts = {"setup_cloth · sew_force_for": "⚠ 0 = ilimitada → manga atravessa (0002)",
              "molas · colisão": "⚠ gola sobe · homem: braço esq. fura a manga",
              "data_transfer · ARMATURE": "⚠ sem colisão depois do bind"}
    for m in msgs:
        if m[0] == "sec":
            d.box(20, y - 6, xs[actors[-1]] + 90, 22, m[1], HEAD.replace("center", "left") + "fillColor=#f5f5f5;")
            y += STEP
            continue
        if m[0] == "loop":
            loops.append((y - 8, m[1]))
            y += 8
            continue
        if m[0] == "end":
            y0, lab = loops.pop()
            d.box(xs["ops"] - 20, y0, xs["Blender · Cloth"] - xs["ops"] + 110, y - y0 - 6, "loop [" + lab + "]",
                  "shape=umlFrame;whiteSpace=wrap;html=1;width=150;height=20;fontSize=10;fontFamily=Courier New;"
                  "fillColor=none;strokeColor=#82b366;")
            y += 8
            continue
        a, b, lab = m
        if a == b:
            x = xs[a]
            d.arrow(x, y, x, y + 12, lab, EDGE + "align=left;spacingLeft=6;", points=[(x + 40, y), (x + 40, y + 12)])
            y += STEP + 4
        else:
            d.arrow(xs[a], y, xs[b], y, lab)
            y += STEP
        if lab in alerts:
            d.box(xs[actors[-1]] + 80, y - STEP - 18, 230, 44, alerts[lab], ALERT)
    d.save("03_sequencia_opensew2.drawio")


if __name__ == "__main__":
    de_para()
    fluxo()
    sequencia()
    print("ok:", sorted(f for f in os.listdir(OUT) if f.endswith(".drawio")))
