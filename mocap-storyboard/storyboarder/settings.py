"""What the storyboarder remembers between runs (shell/1-2): the window's place
and size, the recent films. An .ini in the user's settings folder
(QSettings, IniFormat), never in a film."""
from PySide6.QtCore import QSettings

RECENT = 8


def store():
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "mocap-studio", "storyboarder")


def recent():
    v = store().value("films/recent", [])
    return [v] if isinstance(v, str) else list(v or [])


def add_recent(root):
    root = str(root)
    films = [root] + [f for f in recent() if f != root]
    store().setValue("films/recent", films[:RECENT])
