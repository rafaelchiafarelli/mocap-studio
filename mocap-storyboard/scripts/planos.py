"""The writer's shots -> what the panel builder needs. Pure Python, no Blender.

Reads, through mocap_contracts and never writing: annotations/ (the shots and
the set directions), bible/ (names, scene index), script.fountain (order of two
quotes in one element). Reads the film's storyboard/pecas.json: which .blend is
which bible item, the light states of each set and the film's defaults.
"""
import json
import re
import unicodedata
from pathlib import Path

import mocap_contracts as mc
from mocap_contracts import annotation as ca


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


class Film:
    def __init__(self, root):
        self.root = Path(root)
        film = mc.from_json(mc.Film, (self.root / "film.json").read_text(encoding="utf-8"))
        self.parts = {p.name: self.root / p.path for p in film.parts}
        self.problems = []
        self.items = {}
        for path in sorted(self.parts["bible"].glob("*/*/item.json")):
            it = self.read(mc.BibleItem, path)
            if it:
                self.items[it.id] = it
        index = self.read(mc.SceneIndex, self.parts["bible"] / "scene-index.json")
        self.scenes = {s.scene: s for s in index.scenes} if index else {}
        self.texts = scene_texts(self.parts["script"].read_text(encoding="utf-8"))
        self.annotations = [a for a in (self.read(mc.Annotation, p) for p in
                            sorted(self.parts["annotations"].glob("annotation-*.json"))) if a]
        p = self.root / "storyboard" / "pecas.json"
        self.pieces = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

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


def shots(film):
    """Every shot in story order, resolved, each with its own warnings."""
    state, out = {}, []
    defaults = {"lente": 35.0, "proporcao": "16:9"} | film.pieces.get("padroes", {})
    for a in sorted(film.annotations, key=film.place):
        kind, v = ca.kind_word(a.kind), values(a)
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
        people, props = [], []
        for ids, into, table, what in ((v.get("framing.characters", []), people, "personagens", "personagem"),
                                       (v.get("framing.props", []), props, "objetos", "objeto")):
            for rid in ids:
                item = film.items.get(rid)
                p = film.pieces.get(table, {}).get(rid)
                name = item.name if item else rid
                if p is None and table == "objetos":
                    warn.append(f"{what} {name} ainda não tem peça: entra como volume simples")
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
            if side is None:
                warn.append(f"posição {position!r} não entendida: usei a posição padrão")
        pov = one("framing.pov", "neutral")
        pov_of = one("framing.pov_of")
        if pov in ("POV", "over the shoulder") and not pov_of:
            warn.append(f"{pov} sem dizer de quem: usei câmera neutra")
            pov = "neutral"
        extras = [x for x in (one("general.description"), a.text if a.HasField("text") else None) if x]
        out.append({
            "nome": ca.shot_name(scene, a.shot), "arquivo": ca.shot_file_name(scene, a.shot), "cena": scene,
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
    return out
