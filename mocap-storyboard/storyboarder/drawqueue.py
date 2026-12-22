"""The drawing queue (storyboarder-ui shell/3): shots drawn one after another
in a background thread, with one Blender kept open, never blocking the window.

want(shot) puts a shot in the queue (one already up to date is only reported
drawn, without opening Blender); if the same shot is still waiting, the
newer version takes its place (quick changes in a row are drawn once, the
last). The signals arrive in the window's thread:
  drawing(shot id)            it started on this shot
  drawn(shot id, warnings)    done (or nothing to do), with the shot's warnings
  failed(shot id, reason)     not drawn; the next shot goes on
close() stops after the shot being drawn and closes Blender.
"""
import threading

from PySide6.QtCore import QObject, Signal

import storyboard as engine


class DrawQueue(QObject):
    drawing = Signal(str)
    drawn = Signal(str, list)
    failed = Signal(str, str)

    def __init__(self, board, state):
        super().__init__()
        self.board, self.state = board, state
        self.waiting = {}  # shot id -> shot, in the order they came (a newer one keeps the place)
        self.busy = None   # the shot id being drawn
        self.cond = threading.Condition()
        self.stopping = False
        self.vivo = None
        self.thread = threading.Thread(target=self.loop, name="drawing", daemon=True)
        self.thread.start()

    def want(self, shot, first=False):
        """Queues a shot; first: before every other waiting (the panel's shot, panel/2)."""
        with self.cond:
            if first:
                self.waiting = {shot["id"]: dict(shot), **{k: v for k, v in self.waiting.items() if k != shot["id"]}}
            else:
                self.waiting[shot["id"]] = dict(shot)
            self.cond.notify()

    def pending(self):
        """The shot ids waiting or being drawn."""
        with self.cond:
            return ([self.busy] if self.busy else []) + [i for i in self.waiting if i != self.busy]

    def loop(self):
        while True:
            with self.cond:
                while not self.waiting and not self.stopping:
                    self.cond.wait()
                if self.stopping:
                    break
                sid = next(iter(self.waiting))
                shot = self.waiting.pop(sid)
                self.busy = sid
            try:
                if not engine.stale(shot, self.board, self.state):
                    self.drawn.emit(sid, list(shot["avisos"]))  # nothing to do: no "drawing…"
                    with self.cond:
                        self.busy = None
                        self.cond.notify_all()
                    continue
                self.drawing.emit(sid)
                warnings = self.draw(shot)
            except Exception as e:  # noqa: BLE001 — any failure is said, and the queue goes on
                self.failed.emit(sid, str(getattr(e, "stderr", None) or e))
            else:
                self.drawn.emit(sid, warnings)
            with self.cond:
                self.busy = None
                self.cond.notify_all()
        if self.vivo:
            self.vivo.close()

    def draw(self, shot):
        if self.vivo is None:
            self.vivo = engine.Vivo()
        before, engine.VIVO = engine.VIVO, self.vivo  # the engine's own way to use a Blender kept open
        try:
            warnings, _done = engine.draw(shot, self.board, self.state, False)
        finally:
            engine.VIVO = before
        return warnings

    def idle(self, timeout=None):
        """Waits until nothing is waiting or being drawn; False if timeout came first."""
        with self.cond:
            return self.cond.wait_for(lambda: not self.waiting and self.busy is None, timeout)

    def close(self):
        with self.cond:
            self.stopping = True
            self.waiting.clear()
            self.cond.notify_all()
        self.thread.join(60)
