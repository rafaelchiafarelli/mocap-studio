"""Opening a film in the storyboarder (storyboarder-ui shell/2), off screen, on neutral films."""
import json

import pytest
from qt_ajuda import qt  # noqa: F401

import filme_neutro
from mocap_contracts.errors import DatabaseBusy, DatabaseTooNew, WrongSystem
from storyboarder import app as sb, film as films, settings


@pytest.fixture
def said(monkeypatch):
    """What the window said in its message boxes."""
    out = []
    monkeypatch.setattr(sb.QMessageBox, "warning", lambda parent, title, text: out.append(text))
    monkeypatch.setattr(sb.QMessageBox, "exec", lambda self: out.append(self.informativeText()))
    return out


def test_a_neutral_film_opens(qt, tmp_path, said):
    root = filme_neutro.make(tmp_path / "Filme")
    w = sb.MainWindow()
    assert w.open_film(root)
    assert w.film.database and w.windowTitle() == "Filme — Storyboarder"
    assert settings.recent() == [str(root)] and not said


def test_from_the_command_line(qt, tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    shown = []
    monkeypatch.setattr(sb.MainWindow, "show", lambda self: shown.append(self))
    monkeypatch.setattr(sb.QApplication, "exec", lambda self: 0)
    assert sb.main([str(root), "--cena", "1"]) == 0
    assert shown[0].film.root == root


def test_no_film_json(qt, tmp_path, said):
    w = sb.MainWindow()
    assert not w.open_film(tmp_path)
    assert "has no film.json" in said[0] and w.film is None


def test_a_film_still_in_files(tmp_path):
    root = filme_neutro.make(tmp_path / "f")
    f = json.loads((root / "film.json").read_text(encoding="utf-8"))
    del f["storage"]
    (root / "film.json").write_text(json.dumps(f), encoding="utf-8")
    with pytest.raises(films.Refused, match="keeps its records in files"):
        films.open_film(root)


@pytest.mark.parametrize("error, words", [(DatabaseTooNew, "newer version"), (WrongSystem, "Windows disk")])
def test_what_the_database_refuses_is_said(tmp_path, monkeypatch, error, words):
    root = filme_neutro.make(tmp_path / "f")
    monkeypatch.setattr(films.planos, "open_film", lambda r: (_ for _ in ()).throw(error("x")))
    with pytest.raises(films.Refused, match=words):
        films.open_film(root)


def test_a_busy_database_is_tried_once_more(tmp_path, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    real, tries = films.planos.open_film, []
    monkeypatch.setattr(films, "BUSY_WAIT", 0)

    def busy_once(r):
        tries.append(r)
        if len(tries) == 1:
            raise DatabaseBusy("busy")
        return real(r)
    monkeypatch.setattr(films.planos, "open_film", busy_once)
    assert films.open_film(root).database and len(tries) == 2
    monkeypatch.setattr(films.planos, "open_film", lambda r: (_ for _ in ()).throw(DatabaseBusy("busy")))
    with pytest.raises(films.Refused, match="busy"):
        films.open_film(root)


def test_the_film_problems_are_shown(qt, tmp_path, said, monkeypatch):
    root = filme_neutro.make(tmp_path / "f")
    real = films.planos.open_film

    def with_a_problem(r):
        f = real(r)
        f.problems.append("pecas.json ainda não está no banco")
        return f
    monkeypatch.setattr(films.planos, "open_film", with_a_problem)
    w = sb.MainWindow()
    w.open_film(root)
    assert said == ["pecas.json ainda não está no banco"] and w.problems_action.isEnabled()


def test_opening_a_film_queues_its_shots_for_drawing(qt, tmp_path, said):
    from test_fila import wait
    root = filme_neutro.make(tmp_path / "f")
    w = sb.MainWindow()
    failed = []
    w.open_film(root)
    w.queue.failed.connect(lambda sid, why: failed.append(sid))
    assert wait(lambda: failed == ["annotation-w-1"])  # queued; drawing fails: no Blender in tests
    w.close()
    assert w.queue is None
