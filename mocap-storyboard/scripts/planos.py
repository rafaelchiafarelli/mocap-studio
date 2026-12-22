"""The film's shots -> what the panel builder needs. Pure Python, no Blender.

`open_film(root)` reads, through mocap_contracts and never changing a record,
from the film's database once the film was moved to it, and before that from
the writer's files: annotations/ (the shots and the set directions), bible/
(names, scene index) and storyboard/pecas.json (which .blend is which bible
item, the light states of each set, the film's defaults). script.fountain is a
file in both: it gives the order of two quotes in one element.
"""
import json
import os
import re
import unicodedata
from pathlib import Path

import mocap_contracts as mc
from mocap_contracts import annotation as ca
from mocap_contracts import db, film_tables, storyboard
from mocap_contracts import film as cf

import pecas_banco


def plain(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


def words_in(text, options):
    """The keys of options one of whose words is in text, whole words only."""
    t = plain(text)
    return [k for k, ws in options.items() if any(re.search(rf"\b{re.escape(w)}\b", t) for w in ws)]


SIDES = {
    "tras": ("atras", "de costas", "behind", "back"),
    "esquerda": ("esquerda", "left"),
    "direita": ("direita", "right"),
    "tres_quartos": ("tres quartos", "3/4", "three quarter", "three-quarter"),
    "lado": ("ao lado", "de lado", "de perfil", "perfil", "side", "profile"),
    "cima": ("em cima", "acima", "above", "over"),
    "baixo": ("embaixo", "em baixo", "abaixo", "below", "under"),
    "frente": ("em frente", "de frente", "na frente", "diante", "front", "facing"),
}

CAMERA_SIDES = {"FRONT": "frente", "BEHIND": "tras", "LEFT": "esquerda", "RIGHT": "direita", "SIDE": "lado",
                "THREE_QUARTER": "tres_quartos", "ABOVE": "cima", "BELOW": "baixo"}


def side_of(text):
    found = words_in(text, SIDES)
    return found[0] if found else None


def scene_texts(fountain):
    """{scene number: its text}, for scenes numbered as Fountain does (#12#)."""
    out, cur = {}, None
    for line in fountain.splitlines():
        m = re.search(r"#([^#\s]+)#\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = ""
        if cur:
            out[cur] += line + "\n"
    return out


def windows_drive_in_wsl(root):
    return os.name == "posix" and re.match(r"/mnt/[a-z]/", str(Path(root).resolve()) + "/") is not None


def open_film(root):
    """The film from its database, or from the files while it has none."""
    film = Film(root)
    path = film.parts.get(cf.WORKFLOW_PART, film.root / cf.WORKFLOW_FILE)
    if path.exists():
        if windows_drive_in_wsl(root):
            raise SystemExit("O banco deste filme está num disco do Windows: rode o motor pelo Windows, não pelo WSL.")
        with db.open(path, program="storyboarder") as d, d.group():  # one moment of the film, nobody saving in between
            if d.script_state.read(film_tables.SCRIPT):
                film.from_database(d)
                film.database = path
                return film
    film.from_files()
    return film


class Film:
    def __init__(self, root):
        self.root = Path(root)
        film = mc.from_json(mc.Film, (self.root / "film.json").read_text(encoding="utf-8"))
        self.parts = {p.name: self.root / p.path for p in film.parts}
        self.texts = scene_texts(self.parts["script"].read_text(encoding="utf-8"))
        self.database = None
        self.problems = []
        self.items, self.scenes, self.annotations, self.pieces = {}, {}, [], {}
        self.pictures = {}  # by shot id, only from the database: what the shot form has no field for

    def from_files(self):
        for path in sorted(self.parts["bible"].glob("*/*/item.json")):
            it = self.read(mc.BibleItem, path)
            if it:
                self.items[it.id] = it
        index = self.read(mc.SceneIndex, self.parts["bible"] / "scene-index.json")
        self.scenes = {s.scene: s for s in index.scenes} if index else {}
        self.annotations = [a for a in (self.read(mc.Annotation, p) for p in
                            sorted(self.parts["annotations"].glob("annotation-*.json"))) if a]
        p = self.root / "storyboard" / "pecas.json"
        self.pieces = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def from_database(self, d):
        self.items = {e.id: e for e in d.bible_entries.list()}
        self.scenes = {s.scene: s for s in d.scenes.list()}
        self.pictures = {p.shot: p for p in d.shot_pictures.list()}
        self.annotations = [film_tables.join_annotation(m, self.pictures.get(m.id)) for m in d.shot_marks.list()]
        self.annotations += [film_tables.join_annotation(n) for n in d.notes.list()]
        # the files' order, which decides between two in the same place
        self.annotations.sort(key=lambda a: ca.file_name(a.id))
        self.pieces = pecas_banco.data(d.storyboard_settings.list() + d.pieces.list() + d.light_states.list(), everything=True)
        if not self.pieces and (self.root / "storyboard" / "pecas.json").exists():
            self.problems.append("pecas.json ainda não está no banco: rode migrar.py, ou os quadros saem sem as peças")

    def read(self, kind, path):
        try:
            return mc.from_json(kind, path.read_text(encoding="utf-8"))
        except (OSError, mc.ContractError) as e:
            self.problems.append(f"{path.name}: {e}")
            return None

    def place(self, a):
        """Sort key: where the annotation is in the story."""
        anc = a.anchor
        order = self.scenes[anc.scene].order if anc.scene in self.scenes else 10**6
        at = -1
        if anc.HasField("quote"):
            text = self.texts.get(anc.scene, "")
            at = text.find(anc.quote)
        return (order, anc.element if anc.HasField("element") else -1, at, a.shot if a.HasField("shot") else 0)

    def set_of(self, scene):
        """(piece key, piece) of the scene's set: by bible id, else by its location."""
        sets = self.pieces.get("cenarios", {})
        s = self.scenes.get(scene)
        if s is None:
            return None, {}
        if s.HasField("set_id") and s.set_id in sets:
            return s.set_id, sets[s.set_id]
        for k, v in sets.items():
            if any(re.match(rf"{re.escape(plain(loc))}\b", plain(s.location)) for loc in v.get("locais", [])):
                return k, v
        return None, {}


def values(a):
    out = {}
    for v in a.values:
        out.setdefault(v.field, []).append(float(v.number) if v.HasField("number") else v.text)
    return out


def in_board_order(found, film):
    """The storyboard's order inside each scene; a shot it hasn't placed stays after the one before it in the text."""
    out, scene = [], None
    for s in found:
        if s["cena"] != scene:
            scene, start = s["cena"], len(out)
            mine = [x for x in found if x["cena"] == scene]
            order = {x["id"]: film.pictures[x["id"]].order for x in mine
                     if x["id"] in film.pictures and film.pictures[x["id"]].HasField("order")}
            out += sorted((x for x in mine if x["id"] in order), key=lambda x: order[x["id"]])
            for before, x in zip([None, *mine], mine):
                if x["id"] not in order:
                    out.insert(out.index(before) + 1 if before else start, x)
    return out


def shots(film):
    """Every shot in story order, resolved, each with its own warnings."""
    state, out = {}, []
    defaults = {"lente": 35.0, "proporcao": "16:9"} | film.pieces.get("padroes", {})
    for a in sorted(film.annotations, key=film.place):
        kind, v, pic = ca.kind_word(a.kind), values(a), film.pictures.get(a.id, mc.ShotPicture())
        one = lambda name, d=None: v[name][0] if name in v else d
        scene = a.anchor.scene
        key, piece = film.set_of(scene)
        if kind == "set_direction":
            text = " ".join([x for xs in v.values() for x in xs if isinstance(x, str)] + [a.text if a.HasField("text") else ""])
            named = words_in(text, {n: [plain(n)] + [plain(w) for w in st.get("palavras", [])] for n, st in piece.get("luzes", {}).items()})
            if named:
                state[key, scene] = named[0]
            continue
        if kind != "shot":
            continue
        warn = []
        if key is None:
            warn.append(f"a cena {scene} não tem cenário em pecas.json: fundo vazio")
        light = state.get((key, scene)) or piece.get("luz_da_cena", {}).get(scene) or piece.get("luz_padrao")
        if pic.HasField("light_state"):
            light = pic.light_state
            if light not in piece.get("luzes", {}):
                warn.append(f"o cenário não tem o estado de luz {light!r}")
        look = {p.character: p for p in pic.people}
        people, props = [], []
        for ids, into, table, what in ((v.get("framing.characters", []), people, "personagens", "personagem"),
                                       (v.get("framing.props", []), props, "objetos", "objeto")):
            for rid in ids:
                item = film.items.get(rid)
                p = film.pieces.get(table, {}).get(rid)
                name = item.name if item else rid
                if p is None and table == "objetos":
                    warn.append(f"{what} {name} ainda não tem peça: entra como volume simples")
                if rid in look:
                    x = look[rid]
                    if x.HasField("variation"):
                        other = film.pieces.get("variacoes", {}).get(rid, {}).get(x.variation)
                        if other is None:
                            warn.append(f"{name} não tem a variação {x.variation!r}: usei a peça normal")
                        p = other or p
                    for word, what_ in ((x.pose, "pose"), (x.emotion, "emoção")):
                        if word:
                            warn.append(f"{what_} de {name} ({word}) ainda não é desenhada")
                for extra in (p or {}).get("acessorios", {}):
                    warn.append(f"{extra} de {name} ainda não é desenhado")
                into.append({"id": rid, "nome": name, "peca": p})
        size = one("framing.size")
        if size is None:
            size = "insert" if props and not people else "medium"
            warn.append(f"plano sem tamanho: usei {size}")
        ratio = one("timing.aspect_ratio", defaults["proporcao"])
        m = re.match(r"\s*([\d.,]+)\s*(?:[:x/]\s*([\d.,]+))?\s*$", str(ratio))
        r = float(m[1].replace(",", ".")) / float((m[2] or "1").replace(",", ".")) if m else 16 / 9
        if not m:
            warn.append(f"proporção {ratio!r} não entendida: usei 16:9")
        position = one("previz.position")
        side = side_of(position)
        ref = None
        if position:
            t = plain(position)
            # the longest name wins; a character, a prop or a mark of the set
            names = [(plain(i.name), i.id) for i in film.items.values()] + [(plain(n), "marca:" + n) for n in piece.get("marcas", {})]
            hits = [(len(n), i) for n, i in names if n and re.search(rf"\b{re.escape(n)}\b", t)]
            ref = max(hits)[1] if hits else None
            if side is None and not pic.HasField("side"):
                warn.append(f"posição {position!r} não entendida: usei a posição padrão")
        if pic.HasField("side"):
            side = CAMERA_SIDES[mc.CameraSide.Name(pic.side).removeprefix("CAMERA_SIDE_")]
        if pic.HasField("subject"):
            ref = pic.subject.replace(storyboard.MARK, "marca:", 1) if pic.subject.startswith(storyboard.MARK) else pic.subject
        if pic.HasField("text_hash") and scene in film.scenes and pic.text_hash != film.scenes[scene].text_hash:
            warn.append("o texto da cena mudou depois que este plano foi conferido")
        pov = one("framing.pov", "neutral")
        pov_of = one("framing.pov_of")
        if pov in ("POV", "over the shoulder") and not pov_of:
            warn.append(f"{pov} sem dizer de quem: usei câmera neutra")
            pov = "neutral"
        extras = [x for x in (one("general.description"), a.text if a.HasField("text") else None) if x]
        out.append({
            "id": a.id, "nome": ca.shot_name(scene, a.shot), "arquivo": ca.shot_file_name(scene, a.shot), "cena": scene,
            "trecho": a.anchor.quote if a.anchor.HasField("quote") else "", "descricao": " — ".join(extras),
            "cenario": {"id": key, **{x: piece.get(x) for x in ("arquivo", "marcas")}} if key else None,
            "luz": light, "luzes": piece.get("luzes", {}).get(light, {}).get("luzes", []) if light else [],
            "personagens": people, "objetos": props, "tamanho": size, "angulo": one("framing.angle", "eye level"),
            "inclinacao": one("framing.dutch_tilt", 15.0 if one("framing.angle") == "dutch" else 0.0),
            "pov": pov, "pov_de": pov_of, "pov_nome": film.items[pov_of].name if pov_of in film.items else pov_of,
            "pov_peca": film.pieces.get("personagens", {}).get(pov_of), "posicao": side, "referencia": ref,
            "lente": one("lens.focal_length", defaults["lente"]), "clima": one("lighting.key"),
            "movimento": one("movement.movement", "static"), "proporcao": r, "avisos": warn,
        })
    return in_board_order(out, film)
