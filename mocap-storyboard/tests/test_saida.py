"""The board as pages and a PDF (storyboarder-ui output/1)."""
import re

import pytest
from qt_ajuda import qt  # noqa: F401

import filme_neutro
import planos
from storyboarder import film as films
from storyboarder import output


def shots_in(counts):
    """{scene: n} -> fake shots in board order."""
    return [{"id": f"{sc}-{i}", "cena": sc} for sc, n in counts.items() for i in range(n)]


def sizes(pages):
    return [len(p.slots) for p in pages]


@pytest.mark.parametrize("counts,per,scene_pages,want", [
    ({"1": 1}, 6, True, [1]),
    ({"1": 6}, 6, True, [6]),
    ({"1": 7}, 6, True, [6, 1]),
    ({"1": 4, "2": 3}, 6, True, [4, 3]),
    ({"1": 4, "2": 3}, 6, False, [6, 1]),
    ({"1": 5, "2": 5, "3": 3}, 4, True, [4, 1, 4, 1, 3]),
    ({"1": 5, "2": 5, "3": 3}, 4, False, [4, 4, 4, 1]),
    ({"1": 3, "2": 3}, 2, False, [2, 2, 2]),
])
def test_layout(counts, per, scene_pages, want):
    assert sizes(output.layout(shots_in(counts), per, scene_pages)) == want


def test_a_page_knows_its_scenes_and_places():
    pages = output.layout(shots_in({"1": 4, "2": 3}), 6, False)
    assert pages[0].scenes == ["1", "2"] and pages[1].scenes == []
    assert [(r, c) for _s, r, c in pages[0].slots] == [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]


def test_the_pdf_of_a_neutral_film(qt, tmp_path):
    film = films.open_film(filme_neutro.make(tmp_path / "f", three=True))
    shots = planos.shots(film)
    path = tmp_path / "out" / "f-storyboard.pdf"
    path.parent.mkdir()
    assert output.pdf(path, film, shots, film.root / "storyboard", per_page=2, scene_pages=True) == 2
    data = path.read_bytes()
    assert data.startswith(b"%PDF") and len(re.findall(rb"/Type\s*/Page[^s]", data)) == 2
    assert not list(path.parent.glob("*.novo"))


def test_an_empty_board_is_one_page(qt, tmp_path):
    film = films.open_film(filme_neutro.make(tmp_path / "f"))
    assert output.pdf(tmp_path / "x.pdf", film, [], film.root / "storyboard") == 1


def test_long_text_is_cut_to_its_lines(qt):
    from PySide6.QtGui import QFont, QFontMetricsF
    m = QFontMetricsF(QFont("Arial", 10))
    lines = output.lines_of("palavra " * 200, m, 200, 3)
    assert len(lines) == 3 and lines[-1].endswith("…")
    assert output.lines_of("curto", m, 200, 3) == ["curto"]
