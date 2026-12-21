"""pecas.json -> the film database -> pecas.json, with nothing lost."""
import copy
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parent / "mocap-contracts"))
sys.path[:0] = [str(HERE / "scripts"), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
mc = pytest.importorskip("mocap_contracts")
if not hasattr(mc, "storyboard"):
    pytest.skip("needs a mocap-contracts with the storyboard's tables", allow_module_level=True)
from mocap_contracts import db  # noqa: E402

import pecas_banco  # noqa: E402

LAMP = {"nome": "teto", "em": [0.6, -1.3, 1.5], "para": [0, -0.4, 0], "forca": 45, "cor": [1, 0.95, 0.88], "tamanho": 0.4}
PIECES = {
    "padroes": {"lente": 31, "proporcao": "16:9"},
    "cenarios": {
        "set-w-1": {"arquivo": "pecas/oficina.blend", "locais": ["OFICINA", "ATELIÊ"], "luz_padrao": "normal", "luz_da_cena": {"1": "apagada"},
                    "marcas": {"porta": {"em": [1, 0, 0], "olha": [0, 0, 1.1]}, "bancada": {"em": [-0.1, -0.8, 0], "olha": [0, 0, 0]}},
                    "luzes": {"normal": {"luzes": [LAMP, LAMP | {"nome": "janela", "forca": 3.2}]},
                              "apagada": {"palavras": ["apagam", "às escuras"], "luzes": []}}},
        "set-w-2": {}},
    "objetos": {"prop-w-1": {"arquivo": "pecas/lanterna.blend", "em": [0, -0.01, 0]}},
    "personagens": {"character-w-1": {"marca": "bancada", "altura": 1.68, "cor": [0.4, 0.52, 0.7],
                                      "mao_apontando": {"arquivo": "pecas/luva.blend", "ponta": [-0.03, -0.096, -0.004]}}},
}


def test_through_the_database_and_back(tmp_path):
    with db.open(tmp_path / "film.sqlite", program="storyboarder") as d:
        tables = {mc.StoryboardSettings: d.storyboard_settings, mc.BoardPiece: d.pieces, mc.LightState: d.light_states}
        with d.group():
            for m in pecas_banco.records(PIECES):
                tables[type(m)].create(m)
        back = pecas_banco.data([m for t in tables.values() for m in t.list()])
    assert back == PIECES
    # the first mark is where a character with none goes: the order counts
    assert list(back["cenarios"]["set-w-1"]["marcas"]) == ["porta", "bancada"]


@pytest.mark.parametrize("path", [(), ("padroes",), ("cenarios", "set-w-1"), ("objetos", "prop-w-1"), ("personagens", "character-w-1"),
                                  ("cenarios", "set-w-1", "marcas", "porta"), ("cenarios", "set-w-1", "luzes", "normal", "luzes", 0)])
def test_a_key_it_does_not_know_is_not_dropped(path):
    d = copy.deepcopy(PIECES)
    at = d
    for p in path:
        at = at[p]
    at["novidade"] = 1
    with pytest.raises(ValueError, match="novidade"):
        pecas_banco.records(d)
