"""film-migration converter/2: the storyboard's own files into the database, once."""
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(HERE / "tests"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
pytest.importorskip("mocap_contracts.film_convert", reason="needs a mocap-contracts with the converter")
from mocap_contracts import db, film_convert  # noqa: E402
from test_planos import film  # noqa: E402,F401  (fixture)

import migrar  # noqa: E402
import planos  # noqa: E402
import storyboard as engine  # noqa: E402


@pytest.fixture
def converted(film):  # noqa: F811
    root, mark = film
    mark("shot", "1", 1, "Ana entra", framing__size="medium", framing__characters="character-w-1")
    drawing = mc.Drawing(shot="annotation-w-1", blend="storyboard/cenas/1_S1.blend", inputs={"shot": "a" * 64})
    (root / "storyboard" / "estado.json").write_text(json.dumps({"annotation-w-1": json.loads(mc.to_json(drawing))}), encoding="utf-8")
    before = planos.shots(planos.open_film(root))
    film_convert.convert(root)
    return root, before, drawing


def test_once_into_empty_tables(converted):
    root, before, drawing = converted
    assert "pecas.json ainda não está no banco" in " ".join(planos.open_film(root).problems)
    said = migrar.migrate(root, do=False)
    assert dict(said)["pieces"] >= 1 and dict(said)["drawings"] == 1
    assert (root / "storyboard" / "pecas.json").exists()
    assert migrar.migrate(root) == said
    assert not (root / "storyboard" / "pecas.json").exists() and (root / "storyboard" / "pecas.json.migrado").exists()
    film = planos.open_film(root)
    assert film.database and film.problems == []
    assert planos.shots(film) == before  # the same shots as from the files
    assert engine.StateTable(film.database).read("annotation-w-1") == drawing
    assert migrar.migrate(root) == []  # nothing left to bring


def test_never_over_the_storyboarders_records(converted):
    root, _, _ = converted
    with db.open(root / "workflow.sqlite", program="storyboarder") as d:
        d.pieces.create(mc.BoardPiece(id="prop-w-9", item="prop-w-9"))
    with pytest.raises(migrar.Recusa, match="já tem peças"):
        migrar.migrate(root)
    with db.snapshot(root / "workflow.sqlite") as d:
        assert [p.id for p in d.pieces.list()] == ["prop-w-9"] and not d.drawings.list()
    assert (root / "storyboard" / "pecas.json").exists()


def test_the_writer_first(film):  # noqa: F811
    with pytest.raises(migrar.Recusa, match="converta antes"):
        migrar.migrate(film[0])
    db.open(film[0] / "workflow.sqlite").close()
    with pytest.raises(migrar.Recusa, match="converta antes"):
        migrar.migrate(film[0])
