"""Test helper: the storyboarder's window off screen, with its settings in a temporary folder."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE)]

import pytest  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QSettings  # noqa: E402

import storyboarder  # noqa: E402,F401  (puts the engine and the contracts on the path)


def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication(["storyboarder"])


@pytest.fixture
def qt(tmp_path, monkeypatch):
    """The QApplication, the settings in tmp_path, English texts."""
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    from storyboarder import i18n
    i18n.install("en")
    yield app()
    i18n.install("en")
