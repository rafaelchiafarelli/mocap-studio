"""One storyboarder per film (storyboarder-ui shell/6).

The window showing a film listens on a local socket named after the film's
folder. A second start on that film hands it the scene and exits, so the
writer's "Open in the storyboarder" brings the open window forward.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

WAIT_MS = 1000  # how long a second start waits for the first to answer


def name(root):
    """The socket name of the film at root: the same for any spelling of its path."""
    path = os.path.normcase(str(Path(root).resolve()))
    return "mocap-storyboarder-" + hashlib.sha1(path.encode("utf-8")).hexdigest()[:16]


def hand_over(root, scene=None):
    """True if a storyboarder already shows the film at root; it was sent the scene."""
    sock = QLocalSocket()
    sock.connectToServer(name(root))
    if not sock.waitForConnected(WAIT_MS):
        return False
    if sys.platform == "win32":  # the first window may come to the front
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
    sock.write((json.dumps({"cena": scene}) + "\n").encode("utf-8"))
    sock.flush()
    # the first window answers once it has the scene: leaving before that
    # can lose the message (Windows' pipes); a window that never answers is
    # still there, so no second one is opened either
    while not sock.canReadLine() and sock.waitForReadyRead(WAIT_MS * 5):
        pass
    sock.disconnectFromServer()
    return True


class Listener(QObject):
    """Listens for second starts on one film; asked(scene or None) for each."""

    asked = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.server = None

    def listen(self, root):
        self.stop()
        probe = QLocalSocket()
        probe.connectToServer(name(root))
        if probe.waitForConnected(WAIT_MS // 4):  # another window has this film: leave it its name
            probe.disconnectFromServer()
            return False
        self.server = QLocalServer(self)
        QLocalServer.removeServer(name(root))  # a name left by a window that crashed
        if not self.server.listen(name(root)):
            self.server = None
            return False
        self.server.newConnection.connect(self.accept)
        return True

    def stop(self):
        if self.server is not None:
            self.server.close()
            self.server.deleteLater()
            self.server = None

    def accept(self):
        while self.server is not None and self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            sock.readyRead.connect(lambda s=sock: self.read(s))
            sock.disconnected.connect(sock.deleteLater)
            if sock.canReadLine():
                self.read(sock)

    def read(self, sock):
        while sock.canReadLine():
            try:
                message = json.loads(bytes(sock.readLine()).decode("utf-8"))
            except ValueError:
                continue
            scene = message.get("cena") if isinstance(message, dict) else None
            self.asked.emit(None if scene is None else str(scene))
            sock.write(b"ok\n")
            sock.flush()
