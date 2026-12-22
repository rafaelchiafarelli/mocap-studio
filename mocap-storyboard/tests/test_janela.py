"""The storyboarder's window (storyboarder-ui shell/1), off screen."""
import re

from qt_ajuda import HERE, qt  # noqa: F401

from storyboarder import app as sb, i18n, settings


def test_the_window_has_its_tabs_and_menus(qt):
    w = sb.MainWindow()
    assert [w.tabs.tabText(i) for i in range(w.tabs.count())] == ["Board", "Panel", "Elements", "Output"]
    assert [a.text() for a in w.menuBar().actions()] == ["&File", "&Help"]
    assert w.statusBar().currentMessage() == "No film open"


def test_in_portuguese(qt):
    i18n.install("pt_BR")
    w = sb.MainWindow()
    assert [w.tabs.tabText(i) for i in range(w.tabs.count())] == ["Prancha", "Quadro", "Elementos", "Saída"]
    assert w.open_action.text() == "&Abrir filme…"


def test_every_text_has_its_translation():
    po = i18n.read_po((HERE / "storyboarder/locale/pt_BR/LC_MESSAGES/storyboarder.po").read_text(encoding="utf-8"))
    used = set()
    for f in (HERE / "storyboarder").glob("*.py"):
        used |= set(re.findall(r'_\("((?:[^"\\]|\\.)*)"\)', f.read_text(encoding="utf-8")))
    assert sorted(used - set(po)) == []


def test_the_window_keeps_its_place(qt):
    w = sb.MainWindow()
    w.resize(700, 500)  # inside the off-screen 800x600 screen
    w.close()
    again = sb.MainWindow()
    assert (again.width(), again.height()) == (700, 500)


def test_recent_films_newest_first_without_repeats(qt):
    for f in ("a", "b", "a"):
        settings.add_recent(f)
    assert settings.recent() == ["a", "b"]
    for i in range(10):
        settings.add_recent(str(i))
    assert len(settings.recent()) == settings.RECENT


def test_the_command_line():
    a = sb.parse(["C:/filme", "--cena", "3"])
    assert (a.film, a.cena) == ("C:/filme", "3")
    assert sb.parse([]).film is None
