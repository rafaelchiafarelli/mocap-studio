"""The neutral film of fast-preview/1: the engine reads one shot of a character with a prop from its database."""
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
if not hasattr(mc, "film_tables"):
    pytest.skip("needs a mocap-contracts with the film's tables", allow_module_level=True)

import filme_neutro  # noqa: E402
import planos  # noqa: E402


def test_one_shot_of_a_character_with_a_prop(tmp_path):
    film = planos.open_film(filme_neutro.make(tmp_path / "f"))
    [shot] = planos.shots(film)

    assert film.database and shot["nome"] == "1 S1" and shot["tamanho"] == "medium"
    assert [p["id"] for p in shot["personagens"]] == ["character-w-1"]
    assert [o["id"] for o in shot["objetos"]] == ["prop-w-1"]


def test_never_over_a_folder_with_something_in_it(tmp_path):
    (tmp_path / "x").write_text("")
    with pytest.raises(SystemExit):
        filme_neutro.make(tmp_path)
