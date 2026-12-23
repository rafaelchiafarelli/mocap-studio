"""A shot's parameters read and changed for the panel (storyboarder-ui panel/1)."""
import os
import subprocess
import sys

import pytest
from qt_ajuda import HERE  # noqa: F401  (the paths)

import filme_neutro
import mocap_contracts as mc
import planos
from mocap_contracts import db
from storyboarder import film as films
from storyboarder import shot


@pytest.fixture
def film(tmp_path):
    return films.open_film(filme_neutro.make(tmp_path / "f", three=True))


def picture(film, sid="annotation-w-1"):
    with db.open(film.database, program="storyboarder") as d:
        return d.shot_pictures.read(sid)


def resolved(film, sid="annotation-w-1"):
    again = films.open_film(film.root)
    return next(s for s in planos.shots(again) if s["id"] == sid)


def test_the_fields_are_what_the_engine_draws_from():
    names = [f.name for f in shot.FIELDS]
    assert "framing.size" in names and "side" in names and "lens.focal_length" in names
    assert "framing.grouping" not in names and "lens.type" not in names  # drawn from nothing
    assert shot.BY_NAME["lens.focal_length"].unit == "mm"


def test_choices(film):
    c = shot.choices(film, "annotation-w-1")
    assert ("long", "long") in c["framing.size"] and ("three_quarter", "three_quarter") in c["side"]
    assert c["framing.characters"] == [("character-w-1", "ANA")]
    assert c["framing.props"] == [("prop-w-1", "LANTERNA")]
    assert c["subject"] == [("character-w-1", "ANA"), ("prop-w-1", "LANTERNA")]
    assert c["light_state"] == [] and c["variation"] == {"character-w-1": []}


def test_choices_of_the_set_and_variations(film, monkeypatch):
    piece = {"marcas": {"porta": {}}, "luzes": {"normal": {}, "apagada": {}}}
    monkeypatch.setattr(film, "set_of", lambda scene: ("set-w-1", piece))
    film.pieces["variacoes"] = {"character-w-1": {"chapéu": {}}}
    c = shot.choices(film, "annotation-w-1")
    assert ("mark:porta", "porta") in c["subject"]
    assert c["light_state"] == [("normal", "normal"), ("apagada", "apagada")]
    assert c["variation"] == {"character-w-1": [("chapéu", "chapéu")]}


def test_values(film):
    v = shot.values(picture(film))
    assert v["framing.size"] == "medium" and v["framing.characters"] == ["character-w-1"]
    assert v["framing.props"] == ["prop-w-1"] and v["side"] is None and v["variation"] == {}
    assert shot.values(None)["framing.size"] is None


def test_a_choice_drops_its_origin_and_is_drawn(film):
    shot.change(film, "annotation-w-1", {"framing.size": "long", "framing.angle": "low"})
    p = picture(film)
    assert p.framing_size == "long" and p.framing_angle == "low"
    assert "framing.size" not in [o.field for o in p.origins] and "framing.props" in [o.field for o in p.origins]
    s = resolved(film)
    assert s["tamanho"] == "long" and s["angulo"] == "low"


def test_a_number_as_the_writer_writes_it(film):
    shot.change(film, "annotation-w-1", {"lens.focal_length": "50,0"})
    assert picture(film).lens_focal_length == "50"
    shot.change(film, "annotation-w-1", {"lens.focal_length": "27.5"})
    assert picture(film).lens_focal_length == "27.5" and resolved(film)["lente"] == 27.5


def test_side_subject_and_clearing(film):
    shot.change(film, "annotation-w-1", {"side": "three_quarter", "subject": "prop-w-1"})
    s = resolved(film)
    assert s["posicao"] == "tres_quartos" and s["referencia"] == "prop-w-1"
    shot.change(film, "annotation-w-1", {"side": None, "subject": ""})
    p = picture(film)
    assert not p.HasField("side") and not p.HasField("subject")


def test_characters_keep_their_look(film):
    shot.change(film, "annotation-w-1", {"variation": {"character-w-1": "chapéu"}})
    shot.change(film, "annotation-w-1", {"framing.props": []})
    assert picture(film).people[0].variation == "chapéu" and list(picture(film).framing_props) == []
    shot.change(film, "annotation-w-1", {"framing.characters": []})
    assert list(picture(film).people) == []
    shot.change(film, "annotation-w-1", {"framing.characters": ["character-w-1"], "variation": {"character-w-1": "chapéu"}})
    assert picture(film).people[0].variation == "chapéu"


def test_a_shot_with_no_picture_gets_one(film):
    with db.open(film.database, program="writer") as d, d.group():
        d.shot_pictures.delete("annotation-w-3", seen=d.shot_pictures.read("annotation-w-3"))
    shot.change(film, "annotation-w-3", {"framing.size": "insert"})
    assert picture(film, "annotation-w-3").framing_size == "insert"


@pytest.mark.parametrize("name,value,said", [
    ("framing.size", "huge", "Size: 'huge' is not one of"),
    ("lens.focal_length", "wide", "Lens: 'wide' is not a number"),
    ("side", "under", "Camera side"),
    ("framing.grouping", "single", "not a field the panel changes"),
])
def test_a_bad_value_writes_nothing(film, name, value, said):
    before = picture(film)
    with pytest.raises(ValueError, match=said):
        shot.change(film, "annotation-w-1", {"framing.size": "long", name: value})
    assert picture(film) == before


WRITER = """
import sys
import mocap_contracts as mc
from mocap_contracts import db
d = db.open(sys.argv[1], program="writer")
with d.group(by="creator"):
    seen = d.shot_pictures.read("annotation-w-1"); new = mc.ShotPicture(); new.CopyFrom(seen)
    new.general_description = "a lanterna acende"; new.lens_focal_length = "85"
    d.shot_pictures.update(new, seen=seen)
"""


def test_what_the_writer_saved_meanwhile_stays(film, monkeypatch):
    before = picture(film)  # what the storyboarder read
    subprocess.run([sys.executable, "-c", WRITER, str(film.database)], check=True,
                   env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    real, reads = db.open, []

    def stale_first(path, program):
        d = real(path, program=program)
        read = d.shot_pictures.read
        d.shot_pictures.read = lambda key: before if not reads.append(key) and len(reads) == 1 else read(key)
        return d

    monkeypatch.setattr(shot.db, "open", stale_first)
    shot.change(film, "annotation-w-1", {"framing.size": "long"})
    monkeypatch.undo()
    p = picture(film)
    assert len(reads) == 2  # refused once, then read again
    assert p.framing_size == "long" and p.general_description == "a lanterna acende" and p.lens_focal_length == "85"
