"""A film's shots -> resolved shots, on a neutral film made here, from its files and from its database."""
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(HERE / "tests"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
from mocap_contracts import annotation as ca  # noqa: E402

if not hasattr(mc, "film_tables"):
    pytest.skip("needs a mocap-contracts with the film's tables", allow_module_level=True)
from para_o_banco import to_database  # noqa: E402
from mocap_contracts import db  # noqa: E402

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


@pytest.fixture(params=["files", "database"])
def shots(request):
    """The film's shots, read from the files or, after moving them there, from the database."""
    def read(root):
        found = planos.shots(planos.open_film(root))
        if request.param == "database":
            before = found
            to_database(root)
            film = planos.open_film(root)
            assert film.database
            found = planos.shots(film)
            assert found == before
        return found
    return read


def test_no_shots(film, shots):
    assert shots(film[0]) == []


def test_shots_follow_the_story_not_the_order_they_were_marked(film, shots):
    root, mark = film
    mark("shot", "2", 1, "Ana corre", framing__size="long")
    mark("shot", "1", 1, "procura a lanterna", framing__size="close-up")
    mark("shot", "1", 1, "Ana entra", framing__size="medium")
    assert [s["nome"] for s in shots(root)] == ["1 S2", "1 S1", "2 S1"]


def test_the_light_changes_where_the_set_direction_is(film, shots):
    root, mark = film
    mark("shot", "1", 1, "Ana entra", framing__size="medium")
    mark("shot", "1", 1, "procura a lanterna", framing__size="medium")
    mark("set_direction", "1", 1, "As luzes apagam", direction__change="as luzes apagam")
    assert [s["luz"] for s in shots(root)] == ["normal", "apagada"]


@pytest.mark.parametrize("text, side, ref", [
    ("em frente à Ana", "frente", "character-w-1"), ("atrás da lanterna", "tras", "prop-w-1"),
    ("à esquerda da bancada", "esquerda", "marca:bancada"), ("de perfil", "lado", None)])
def test_position_is_a_side_and_a_reference(film, shots, text, side, ref):
    root, mark = film
    mark("shot", "1", 1, framing__size="medium", previz__position=text)
    (s,) = shots(root)
    assert (s["posicao"], s["referencia"], s["avisos"]) == (side, ref, [])


def test_what_is_missing_or_not_understood_is_said(film, shots):
    root, mark = film
    mark("shot", "2", 1, framing__props="prop-w-1", previz__position="xyz", framing__pov="POV", timing__aspect_ratio="larga")
    (s,) = shots(root)
    told = " | ".join(s["avisos"])
    for part in ("não tem cenário", "LANTERNA ainda não tem peça", "sem tamanho", "'xyz' não entendida", "sem dizer de quem", "'larga' não entendida"):
        assert part in told
    assert s["tamanho"] == "insert" and s["pov"] == "neutral"


def test_number_and_ratio(film, shots):
    root, mark = film
    mark("shot", "1", 1, framing__size="medium", lens__focal_length=50, timing__aspect_ratio="2.39:1")
    (s,) = shots(root)
    assert s["lente"] == 50 and s["proporcao"] == pytest.approx(2.39)


# --- what only the database has
@pytest.fixture
def board(film):
    root, mark = film
    mark("shot", "1", 1, "Ana entra", framing__size="medium", framing__characters="character-w-1", previz__position="de perfil")
    mark("shot", "1", 1, "procura a lanterna", framing__size="medium")
    mark("shot", "1", 1, "a lanterna", framing__size="insert")
    mark("shot", "2", 1, "Ana corre", framing__size="long")
    path = to_database(root)

    def change(shot, **fields):
        with db.open(path, program="storyboarder") as d:
            seen = d.shot_pictures.read(shot)
            new = mc.ShotPicture()
            new.CopyFrom(seen)
            for k, v in fields.items():
                new.people[0].__setattr__(k, v) if k in ("pose", "variation") else setattr(new, k, v)
            d.shot_pictures.update(new, seen=seen)

    return root, change, lambda: planos.shots(planos.open_film(root))


def test_the_order_of_the_storyboard(board):
    _, change, shots = board
    names = lambda: [s["nome"] for s in shots()]
    assert names() == ["1 S1", "1 S2", "1 S3", "2 S1"]
    change("annotation-w-3", order=1)
    change("annotation-w-1", order=2)
    assert names() == ["1 S3", "1 S1", "1 S2", "2 S1"]  # S2 has no place yet: after S1, as in the text


def test_the_camera_and_the_light_chosen_in_the_storyboard(board):
    _, change, shots = board
    assert (shots()[0]["posicao"], shots()[0]["luz"]) == ("lado", "normal")
    change("annotation-w-1", side=mc.CameraSide.Value("CAMERA_SIDE_BEHIND"), subject="mark:bancada", light_state="apagada")
    first, second = shots()[:2]
    assert (first["posicao"], first["referencia"], first["luz"], second["luz"]) == ("tras", "marca:bancada", "apagada", "normal")
    change("annotation-w-1", light_state="azul")
    assert any("'azul'" in w for w in shots()[0]["avisos"])


def test_a_variation_of_a_piece(board):
    root, change, shots = board
    change("annotation-w-1", variation="chapéu", pose="sentada")
    told = " | ".join(shots()[0]["avisos"])
    assert "não tem a variação 'chapéu'" in told and "pose de ANA (sentada)" in told
    with db.open(root / "workflow.sqlite", program="storyboarder") as d:
        d.pieces.create(mc.BoardPiece(id="character-w-1:chapéu", item="character-w-1", variation="chapéu", height=1.9))
    s = shots()[0]
    assert s["personagens"][0]["peca"]["altura"] == 1.9 and "variação" not in " ".join(s["avisos"])


def test_the_text_that_changed_is_said(board):
    _, change, shots = board
    change("annotation-w-1", text_hash="0" * 64)
    assert "texto" not in " ".join(shots()[0]["avisos"])
    change("annotation-w-1", text_hash="1" * 64)
    assert "o texto da cena mudou" in " ".join(shots()[0]["avisos"])


def test_reading_changes_no_record(board):
    root, _, shots = board
    with db.open(root / "workflow.sqlite") as d:
        tables = [t for t in vars(d).values() if isinstance(t, db.Table)]
        before = [t.list() for t in tables]
        shots()
        assert [t.list() for t in tables] == before


def test_a_database_that_is_not_the_films_yet(film):
    """The agents' tables alone: the film is still in its files."""
    db.open(film[0] / "workflow.sqlite").close()
    assert planos.open_film(film[0]).database is None


@pytest.mark.skipif(os.name == "nt", reason="about WSL")
def test_a_film_on_a_windows_drive_is_not_opened_from_wsl(board, monkeypatch):
    monkeypatch.setattr(planos, "windows_drive_in_wsl", lambda root: True)
    with pytest.raises(SystemExit, match="Windows"):
        board[2]()
