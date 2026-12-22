"""storyboard/pecas.json <-> the storyboard's tables in the film database.

`records(data)` gives the messages, `data(records)` the file's content again.
Nothing is dropped in silence: a key this doesn't know raises. Numbers keep
seven digits (the database's floats). Opens no file and no database.
"""
import mocap_contracts as mc
from mocap_contracts import storyboard as sb

KINDS = ("cenarios", "personagens", "objetos")  # which one an item is in follows from its id
HAND = "pointing hand"


def take(d, where, *known):
    if unknown := sorted(set(d) - set(known)):
        raise ValueError(f"{where}: não sei guardar {unknown}")
    return d


def number(x):
    return float(f"{x:.7g}")


def spread(prefix, xyz):
    return {f"{prefix}_{a}": v for a, v in zip("xyz", xyz, strict=True)}


def gather(m, prefix):
    return [number(getattr(m, f"{prefix}_{a}")) for a in "xyz"]


def colour(rgb):
    return dict(zip(("red", "green", "blue"), rgb, strict=True))


def rgb(m):
    return [number(x) for x in (m.red, m.green, m.blue)]


def records(d):
    out = []
    take(d, "pecas.json", "padroes", *KINDS)
    if p := take(d.get("padroes", {}), "padroes", "lente", "proporcao"):
        s = mc.StoryboardSettings(id=sb.SETTINGS_ID)
        if "lente" in p:
            s.focal_length = f"{p['lente']:g}"
        if "proporcao" in p:
            s.aspect_ratio = p["proporcao"]
        out.append(s)
    for kind in KINDS:
        for item, v in d.get(kind, {}).items():
            take(v, item, "arquivo", "em", "altura", "cor", *{
                "cenarios": ("locais", "marcas", "luz_padrao", "luz_da_cena", "luzes"),
                "personagens": ("marca", "mao_apontando"), "objetos": ()}[kind])
            p = mc.BoardPiece(id=sb.piece_id(item), item=item, locations=v.get("locais", []), scene_lights=v.get("luz_da_cena", {}))
            for key, field in (("arquivo", "file"), ("altura", "height"), ("marca", "mark"), ("luz_padrao", "light_state")):
                if key in v:
                    setattr(p, field, v[key])
            if "em" in v:
                p.place.CopyFrom(mc.BoardPoint(**dict(zip("xyz", v["em"], strict=True))))
            if "cor" in v:
                p.colour.CopyFrom(mc.BoardColour(**colour(v["cor"])))
            for name, m in v.get("marcas", {}).items():
                take(m, f"{item}, marca {name}", "em", "olha")
                p.marks.add(name=name, **spread("at", m["em"]), **spread("look", m["olha"]))
            if h := v.get("mao_apontando"):
                take(h, f"{item}, mao_apontando", "arquivo", "ponta")
                p.attachments.add(name=HAND, file=h["arquivo"], **spread("tip", h["ponta"]))
            out.append(p)
            for name, state in v.get("luzes", {}).items():
                take(state, f"{item}, luz {name}", "palavras", "luzes")
                s = mc.LightState(id=sb.light_state_id(item, name), item=item, name=name, words=state.get("palavras", []))
                for x in state["luzes"]:
                    take(x, f"{item}, luz {name}", "nome", "em", "para", "forca", "cor", "tamanho")
                    s.lamps.add(name=x["nome"], power=x["forca"], size=x["tamanho"], **spread("at", x["em"]),
                                **spread("to", x["para"]), **colour(x["cor"]))
                out.append(s)
    return out


def data(found, everything=False):
    """The file's content. A variation or another attachment has no place in it:
    it raises, or with `everything` it comes under `variacoes` and `acessorios`."""
    d = {}
    for m in found:
        if isinstance(m, mc.StoryboardSettings):
            p = d["padroes"] = {}
            if m.HasField("focal_length"):
                p["lente"] = float(m.focal_length)
            if m.HasField("aspect_ratio"):
                p["proporcao"] = m.aspect_ratio
        elif isinstance(m, mc.BoardPiece):
            if not everything and (m.HasField("variation") or any(a.name != HAND for a in m.attachments)):
                raise ValueError(f"{m.id}: pecas.json não guarda variação nem acessório")
            kind = {"set": "cenarios", "character": "personagens"}.get(m.item.split("-")[0], "objetos")
            if m.HasField("variation"):
                v = d.setdefault("variacoes", {}).setdefault(m.item, {}).setdefault(m.variation, {})
            else:
                v = d.setdefault(kind, {}).setdefault(m.item, {})
            for key, field in (("arquivo", "file"), ("marca", "mark"), ("luz_padrao", "light_state")):
                if m.HasField(field):
                    v[key] = getattr(m, field)
            if m.HasField("height"):
                v["altura"] = number(m.height)
            if m.HasField("place"):
                v["em"] = [number(x) for x in (m.place.x, m.place.y, m.place.z)]
            if m.HasField("colour"):
                v["cor"] = rgb(m.colour)
            if m.locations:
                v["locais"] = list(m.locations)
            if m.scene_lights:
                v["luz_da_cena"] = dict(m.scene_lights)
            if m.marks:
                v["marcas"] = {x.name: {"em": gather(x, "at"), "olha": gather(x, "look")} for x in m.marks}
            for a in m.attachments:
                if a.name == HAND:
                    v["mao_apontando"] = {"arquivo": a.file, "ponta": gather(a, "tip")}
                else:
                    v.setdefault("acessorios", {})[a.name] = a.file
    for m in found:
        if isinstance(m, mc.LightState):
            state = {"palavras": list(m.words)} if m.words else {}
            state["luzes"] = [{"nome": x.name, "em": gather(x, "at"), "para": gather(x, "to"), "forca": number(x.power),
                               "cor": rgb(x), "tamanho": number(x.size)} for x in m.lamps]
            d.setdefault("cenarios", {}).setdefault(m.item, {}).setdefault("luzes", {})[m.name] = state
    return d
