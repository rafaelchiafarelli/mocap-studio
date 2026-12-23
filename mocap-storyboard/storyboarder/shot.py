"""A shot's parameters, as the panel reads and changes them (storyboarder-ui panel/1).

Every value lives in the shot's ShotPicture (mocap-contracts storyboard.harpia),
which the writer writes too. Only what the engine draws from is here
(planos.shots): a control that changes nothing in the drawing is not shown.
No Qt.
"""
from dataclasses import dataclass

import mocap_contracts as mc
from mocap_contracts import annotation as ca
from mocap_contracts import db, storyboard
from mocap_contracts.errors import StaleRecord

TRIES = 3  # a record the writer changed meanwhile is read again and changed again


@dataclass(frozen=True)
class Field:
    name: str     # the catalog's name (framing.size), or the picture's own (side)
    column: str   # its ShotPicture column
    kind: str     # choice, number, text, characters, props, link, side, subject, light, variation
    group: str    # Framing, Camera, Light, Who
    label: str    # English; the panel translates it
    unit: str = ""
    options: tuple = ()


def _catalog(name, kind, group, label):
    f = ca.fields("shot")[name]
    return Field(name, storyboard.column(name), kind, group, label, f.unit or "", tuple(f.options or ()))


SIDES = tuple(mc.CameraSide.Name(v).removeprefix("CAMERA_SIDE_").lower() for v in mc.CameraSide.values() if v)

FIELDS = (
    _catalog("framing.size", "choice", "Framing", "Size"),
    _catalog("framing.angle", "choice", "Framing", "Angle"),
    _catalog("framing.dutch_tilt", "number", "Framing", "Dutch tilt"),
    _catalog("framing.pov", "choice", "Framing", "Point of view"),
    _catalog("framing.pov_of", "link", "Framing", "Seen by"),
    Field("side", "side", "side", "Camera", "Camera side", options=SIDES),
    Field("subject", "subject", "subject", "Camera", "Looking at"),
    _catalog("lens.focal_length", "number", "Camera", "Lens"),
    _catalog("timing.aspect_ratio", "text", "Camera", "Aspect ratio"),
    _catalog("movement.movement", "choice", "Camera", "Movement"),
    Field("light_state", "light_state", "light", "Light", "Set's light"),
    _catalog("lighting.key", "choice", "Light", "Key"),
    _catalog("framing.characters", "characters", "Who", "Characters"),
    Field("variation", "people", "variation", "Who", "Variation"),
    _catalog("framing.props", "props", "Who", "Props"),
)
BY_NAME = {f.name: f for f in FIELDS}


def kind_of(item_id):
    """character, prop, set... from a bible id (<kind>-<space>-<n>)."""
    return item_id.split("-", 1)[0]


def items(film, kind):
    """[(id, name)] of the film's bible items of a kind, by name."""
    return sorted(((i, e.name) for i, e in film.items.items() if kind_of(i) == kind), key=lambda x: x[1].lower())


def scene_of(film, sid):
    return next((a.anchor.scene for a in film.annotations if a.id == sid), None)


def choices(film, sid):
    """Per field name, what it may take for this shot: [(value, shown)].
    variation: {character id: [(variation, shown)]}. A number or text field: []."""
    _key, piece = film.set_of(scene_of(film, sid))
    people, props = items(film, "character"), items(film, "prop")
    out = {}
    for f in FIELDS:
        if f.kind in ("choice", "side"):
            out[f.name] = [(o, o) for o in f.options]
        elif f.kind in ("characters", "link"):
            out[f.name] = people
        elif f.kind == "props":
            out[f.name] = props
        elif f.kind == "subject":
            out[f.name] = people + props + [(storyboard.MARK + m, m) for m in piece.get("marcas", {})]
        elif f.kind == "light":
            out[f.name] = [(s, s) for s in piece.get("luzes", {})]
        elif f.kind == "variation":
            found = film.pieces.get("variacoes", {})
            out[f.name] = {c: [(v, v) for v in sorted(found.get(c, {}))] for c, _n in people}
        else:
            out[f.name] = []
    return out


def values(picture):
    """The panel's values of a ShotPicture (None for a shot with none yet):
    a single value or None, a list for characters / props / seen by,
    {character: variation} for variation."""
    p = picture if picture is not None else mc.ShotPicture()
    out = {}
    for f in FIELDS:
        if f.kind == "characters":
            out[f.name] = [x.character for x in p.people]
        elif f.kind == "variation":
            out[f.name] = {x.character: x.variation for x in p.people if x.HasField("variation")}
        elif f.kind in ("props", "link"):
            out[f.name] = list(getattr(p, f.column))
        elif f.kind == "side":
            out[f.name] = mc.CameraSide.Name(p.side).removeprefix("CAMERA_SIDE_").lower() if p.HasField("side") else None
        else:
            out[f.name] = getattr(p, f.column) if p.HasField(f.column) else None
    return out


def checked(name, value):
    """The value as it is written, or ValueError naming the field."""
    f = BY_NAME.get(name)
    if f is None:
        raise ValueError(f"{name}: not a field the panel changes")
    if value in (None, "", [], {}):
        return None
    if f.kind in ("choice", "side") and value not in f.options:
        raise ValueError(f"{f.label}: {value!r} is not one of {', '.join(f.options)}")
    if f.kind == "number":
        text = str(value).strip().replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            raise ValueError(f"{f.label}: {value!r} is not a number") from None
        if number != number or number in (float("inf"), float("-inf")):
            raise ValueError(f"{f.label}: {value!r} is not a number")
        return format(number, "g") if number == int(number) and abs(number) < 1e15 else text
    if f.kind in ("characters", "props", "link"):
        return [str(x) for x in value]
    if f.kind == "variation":
        return {str(c): str(v) for c, v in value.items() if v}
    return str(value).strip() or None


def put(picture, name, value):
    """Puts one checked value on the picture and drops the field's origin."""
    f = BY_NAME[name]
    if f.kind == "characters":
        old = {x.character: x for x in picture.people}
        kept = []
        for c in value or []:
            x = mc.ShotPerson(character=c)
            if c in old:
                x.CopyFrom(old[c])
            kept.append(x)
        del picture.people[:]
        picture.people.extend(kept)
    elif f.kind == "variation":
        for x in picture.people:
            if (value or {}).get(x.character):
                x.variation = value[x.character]
            else:
                x.ClearField("variation")
    elif f.kind in ("props", "link"):
        del getattr(picture, f.column)[:]
        getattr(picture, f.column).extend(value or [])
    elif value is None:
        picture.ClearField(f.column)
    elif f.kind == "side":
        picture.side = mc.CameraSide.Value("CAMERA_SIDE_" + value.upper())
    else:
        setattr(picture, f.column, value)
    if f.name in ca.fields("shot"):
        kept = [o for o in picture.origins if o.field != f.name]
        del picture.origins[:]
        picture.origins.extend(kept)


def change(film, sid, new):
    """Writes {field name: value} on the shot's picture, in one group, as the
    storyboarder. Only these fields change: on a record the writer saved
    meanwhile they are put again on what it saved. Returns the picture written."""
    wanted = {name: checked(name, value) for name, value in new.items()}
    for attempt in range(TRIES):
        try:
            with db.open(film.database, program="storyboarder") as d, d.group():
                seen = d.shot_pictures.read(sid)
                picture = mc.ShotPicture(shot=sid)
                if seen is not None:
                    picture.CopyFrom(seen)
                for name in sorted(wanted, key=lambda n: n == "variation"):  # people first
                    put(picture, name, wanted[name])
                if seen is None:
                    d.shot_pictures.create(picture)
                elif picture != seen:
                    d.shot_pictures.update(picture, seen=seen)
                return picture
        except StaleRecord:
            if attempt == TRIES - 1:
                raise
