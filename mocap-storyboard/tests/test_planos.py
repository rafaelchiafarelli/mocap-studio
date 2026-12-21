"""The writer's shots -> resolved shots, on a neutral film made here."""
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
from mocap_contracts import annotation as ca  # noqa: E402

import planos  # noqa: E402

SCRIPT = """INT. OFICINA #1#

Ana entra. As luzes apagam. Ana procura a lanterna.

EXT. RUA #2#

Ana corre.
"""


@pytest.fixture
def film(tmp_path):
    def write(rel, text):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    f = mc.Film(format_version=1)
    f.origin.program, f.origin.version = "test", "1"
    f.spaces.add(code="w", owner="writer")
    for name, path in (("script", "script.fountain"), ("bible", "bible/"), ("annotations", "annotations/")):
        f.parts.add(name=name, path=path, owner="writer")
    write("film.json", mc.to_json(f))
    write("script.fountain", SCRIPT)
    (tmp_path / "annotations").mkdir()
    for folder, rid, name in (("characters", "character-w-1", "ANA"), ("props", "prop-w-1", "LANTERNA")):
        write(f"bible/{folder}/{name.lower()}/item.json", mc.to_json(mc.BibleItem(id=rid, name=name)))
    index = mc.SceneIndex(script_hash="0" * 64)
    for n, (ie, loc) in enumerate((("INT.", "OFICINA"), ("EXT.", "RUA")), 1):
        index.scenes.add(scene=str(n), order=n, int_ext=ie, location=loc, first_page=1, last_page=1,
                         first_line=n, last_line=n, text_hash="0" * 64)
    write("bible/scene-index.json", mc.to_json(index))
    write("storyboard/pecas.json", json.dumps({
        "cenarios": {"set-w-9": {"arquivo": "pecas/x.blend", "locais": ["oficina"], "luz_padrao": "normal",
                                 "marcas": {"bancada": {"em": [0, 0, 0], "olha": [0, 1, 0]}},
                                 "luzes": {"normal": {"luzes": []}, "apagada": {"palavras": ["apagam"], "luzes": []}}}},
        "personagens": {"character-w-1": {"altura": 1.6}}}))
    count = [0, {}]

    def mark(kind, scene, element, quote=None, **vals):
        count[0] += 1
        a = mc.Annotation(id=f"annotation-w-{count[0]}", kind=ca.kind_value(kind), by="creator")
        a.anchor.scene, a.anchor.element = scene, element
        if quote:
            a.anchor.quote, a.anchor.occurrence = quote, 1
        if kind == "shot":
            a.shot = count[1][scene] = count[1].get(scene, 0) + 1
        for k, v in vals.items():
            fld = ca.fields(kind)[k.replace("__", ".")]
            x = a.values.add(field=fld.name, state=1, source="creator 2026-01-01", department=fld.department, by="creator")
            if fld.type == "number":
                x.number, x.unit = str(v), fld.unit
            else:
                x.text = v
        write(f"annotations/{a.id}.json", mc.to_json(a))

    return tmp_path, mark


def test_no_shots(film):
    assert planos.shots(planos.Film(film[0])) == []


def test_shots_follow_the_story_not_the_order_they_were_marked(film):
    root, mark = film
    mark("shot", "2", 1, "Ana corre", framing__size="long")
    mark("shot", "1", 1, "procura a lanterna", framing__size="close-up")
    mark("shot", "1", 1, "Ana entra", framing__size="medium")
    assert [s["nome"] for s in planos.shots(planos.Film(root))] == ["1 S2", "1 S1", "2 S1"]


def test_the_light_changes_where_the_set_direction_is(film):
    root, mark = film
    mark("shot", "1", 1, "Ana entra", framing__size="medium")
    mark("shot", "1", 1, "procura a lanterna", framing__size="medium")
    mark("set_direction", "1", 1, "As luzes apagam", direction__change="as luzes apagam")
    assert [s["luz"] for s in planos.shots(planos.Film(root))] == ["normal", "apagada"]


@pytest.mark.parametrize("text, side, ref", [
    ("em frente à Ana", "frente", "character-w-1"), ("atrás da lanterna", "tras", "prop-w-1"),
    ("à esquerda da bancada", "esquerda", "marca:bancada"), ("de perfil", "lado", None)])
def test_position_is_a_side_and_a_reference(film, text, side, ref):
    root, mark = film
    mark("shot", "1", 1, framing__size="medium", previz__position=text)
    (s,) = planos.shots(planos.Film(root))
    assert (s["posicao"], s["referencia"], s["avisos"]) == (side, ref, [])


def test_what_is_missing_or_not_understood_is_said(film):
    root, mark = film
    mark("shot", "2", 1, framing__props="prop-w-1", previz__position="xyz", framing__pov="POV", timing__aspect_ratio="larga")
    (s,) = planos.shots(planos.Film(root))
    told = " | ".join(s["avisos"])
    for part in ("não tem cenário", "LANTERNA ainda não tem peça", "sem tamanho", "'xyz' não entendida", "sem dizer de quem", "'larga' não entendida"):
        assert part in told
    assert s["tamanho"] == "insert" and s["pov"] == "neutral"


def test_number_and_ratio(film):
    root, mark = film
    mark("shot", "1", 1, framing__size="medium", lens__focal_length=50, timing__aspect_ratio="2.39:1")
    (s,) = planos.shots(planos.Film(root))
    assert s["lente"] == 50 and s["proporcao"] == pytest.approx(2.39)
