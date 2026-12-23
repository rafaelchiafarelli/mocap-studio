"""The Output tab (storyboarder-ui output/2)."""
from qt_ajuda import app, qt  # noqa: F401

from storyboarder import outputtab, settings
from test_painel import window  # noqa: F401  (a neutral film, three shots in two scenes)


def shown(w):
    w.tabs.setCurrentWidget(w.output)
    w.output.refresh()
    return w.output.pages_layout.count()


def test_the_pages_follow_the_options(window):
    w = window
    w.output.per_page.setCurrentIndex(w.output.per_page.findData(6))
    w.output.scene_pages.setChecked(True)
    assert shown(w) == 2  # scenes 1 and 2, each on its page
    w.output.scene_pages.setChecked(False)
    assert shown(w) == 1 and w.output.count.text() == "1 page"
    w.output.per_page.setCurrentIndex(w.output.per_page.findData(2))
    assert shown(w) == 2
    assert settings.store().value("output/per_page") in (2, "2")


def test_save_pdf(window, tmp_path, monkeypatch):
    w = window
    target = tmp_path / "saida" / "yara"
    target.parent.mkdir()
    asked = []
    monkeypatch.setattr(outputtab.QFileDialog, "getSaveFileName",
                        lambda *a: asked.append(a[2]) or (str(target), "PDF (*.pdf)"))
    w.output.save()
    assert asked[0].endswith("f-storyboard.pdf")
    assert (tmp_path / "saida" / "yara.pdf").read_bytes().startswith(b"%PDF")
    assert "Saved yara.pdf" in w.output.count.text()
    assert settings.store().value("output/folder") == str(tmp_path / "saida")


def test_cancel_writes_nothing(window, tmp_path, monkeypatch):
    w = window
    monkeypatch.setattr(outputtab.QFileDialog, "getSaveFileName", lambda *a: ("", ""))
    w.output.save()
    assert not list(tmp_path.rglob("*.pdf"))


def test_no_film_no_pages(qt):
    t = outputtab.OutputTab()
    t.show()
    t.refresh()
    assert not t.save_button.isEnabled() and t.pages_layout.count() == 1
