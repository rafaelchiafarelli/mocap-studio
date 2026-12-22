"""The storyboarder's window (storyboarder-ui shell)."""
import argparse
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QMainWindow, QMessageBox, QTabWidget

import planos
import storyboard as engine
from mocap_contracts import db
from mocap_contracts.errors import DatabaseBusy, StaleRecord

from storyboarder import film as films, handwork, i18n, settings, shot as shot_fields, single
from storyboarder.board import Board
from storyboarder.drawqueue import DrawQueue
from storyboarder.outputtab import OutputTab
from storyboarder.panel import Panel
from storyboarder.i18n import _

VERSION = "0.1"
LIVE_MS = 2000  # how often what another program saved is looked for


def placeholder(text):
    w = QLabel(text)
    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.setWordWrap(True)
    return w


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.film = None  # the engine's planos.Film, read from its database
        self.queue = None  # its DrawQueue
        self.shots = []    # its shots, in story order (planos.shots)
        self.watch = None  # a connection to its database, only to ask changed() (shell/5)
        self.live = QTimer(self)
        self.live.setInterval(LIVE_MS)
        self.live.timeout.connect(self.check_live)
        self.listener = single.Listener(self)  # a second start on this film comes here (shell/6)
        self.listener.asked.connect(self.come_forward)
        self.setWindowTitle(_("Storyboarder"))
        self.tabs = QTabWidget()
        self.board = Board()
        self.board.open_shot.connect(self.open_shot)
        self.board.reordered.connect(self.reorder)
        self.panel = Panel()  # panel/2
        self.panel.edited.connect(self.edit_shot)
        self.panel.step.connect(self.step_shot)
        self.panel.open_blender.connect(self.open_in_blender)
        self.panel.rebuild.connect(self.rebuild_shot)
        self.scenes = handwork.Watcher()  # saves made in Blender (open-in-blender/1)
        self.elements = placeholder(_("The film's characters, sets and props, and their pieces."))
        self.output = OutputTab()  # output/2
        for w, name in ((self.board, _("Board")), (self.panel, _("Panel")), (self.elements, _("Elements")), (self.output, _("Output"))):
            self.tabs.addTab(w, name)
        self.setCentralWidget(self.tabs)
        self.make_menus()
        self.statusBar().showMessage(_("No film open"))
        self.restore()

    def make_menus(self):
        file = self.menuBar().addMenu(_("&File"))
        self.open_action = QAction(_("&Open film…"), self, shortcut=QKeySequence.StandardKey.Open)
        self.open_action.triggered.connect(self.ask_film)
        file.addAction(self.open_action)
        self.recent_menu = file.addMenu(_("Recent films"))
        self.problems_action = QAction(_("Film &problems…"), self)
        self.problems_action.triggered.connect(self.show_problems)
        self.problems_action.setEnabled(False)
        file.addAction(self.problems_action)
        file.addSeparator()
        quit_ = QAction(_("&Quit"), self, shortcut=QKeySequence.StandardKey.Quit)
        quit_.triggered.connect(self.close)
        file.addAction(quit_)
        help_ = self.menuBar().addMenu(_("&Help"))
        about = QAction(_("&About"), self)
        about.triggered.connect(self.about)
        help_.addAction(about)
        self.fill_recent()

    def fill_recent(self):
        self.recent_menu.clear()
        recent = settings.recent()
        for f in recent:
            self.recent_menu.addAction(f).triggered.connect(lambda _checked=False, f=f: self.open_film(f))
        self.recent_menu.setEnabled(bool(recent))

    def ask_film(self):
        root = QFileDialog.getExistingDirectory(self, _("Open film"))
        if root:
            self.open_film(root)

    def open_film(self, root, scene=None):
        """Shows the film at root; False, after saying why, if it cannot be opened."""
        try:
            film = films.open_film(root)
        except films.Refused as e:
            QMessageBox.warning(self, _("Open film"), str(e))
            return False
        self.close_queue()
        self.film = film
        self.shots = planos.shots(film)
        board = film.root / "storyboard"
        for d in ("quadros", "cenas"):
            (board / d).mkdir(parents=True, exist_ok=True)
        self.queue = DrawQueue(board, engine.StateTable(film.database))
        self.queue.drawing.connect(self.on_drawing)
        self.queue.drawn.connect(self.on_done)
        self.queue.failed.connect(self.on_done)
        self.queue.drawing.connect(lambda sid: self.board.mark(sid, "drawing"))
        self.queue.drawn.connect(self.board.drawn)
        self.queue.failed.connect(lambda sid, why: self.board.mark(sid, "failed", why))
        self.queue.drawing.connect(lambda sid: self.panel.mark(sid, "drawing"))
        self.queue.drawn.connect(self.panel.drawn)
        self.queue.failed.connect(lambda sid, why: self.panel.mark(sid, "failed", why))
        self.panel.clear()
        self.queue.drawn.connect(self.after_drawing)
        self.queue.drawn.connect(self.output.changed)
        self.scenes = handwork.Watcher()
        self.board.by_hand = set()
        self.board.show_film(film, self.shots, {})
        self.output.set_film(self.film, self.shots, self.film.root / "storyboard")
        self.watch = db.open(film.database, program="storyboarder")
        self.watch.changed()  # from now on
        self.live.start()
        self.listener.listen(film.root)
        if scene:
            self.board.show_scene(str(scene))
        for s in self.shots:  # in story order; the ones up to date are only reported
            self.queue.want(s)
        self.setWindowTitle(_("{film} — Storyboarder").format(film=film.root.name))
        self.statusBar().showMessage(str(film.root))
        settings.add_recent(film.root)
        self.fill_recent()
        self.problems_action.setEnabled(bool(film.problems))
        if film.problems:
            self.show_problems()
        return True

    def come_forward(self, scene):
        """A second start on this film: to the front, at its scene."""
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        if scene:
            self.tabs.setCurrentWidget(self.board)
            self.board.show_scene(scene)

    def open_shot(self, sid):
        """A board card double-clicked: the shot in the Panel tab."""
        self.panel.say("")
        self.show_panel(sid)
        self.tabs.setCurrentWidget(self.panel)

    def show_panel(self, sid):
        s = next((x for x in self.shots if x["id"] == sid), None)
        if s is None or self.film is None:
            return
        shown = self.board.shots.get(sid, s)
        if shown.get("avisos_desenho") is not None:
            s = dict(s, avisos_desenho=shown["avisos_desenho"])
        self.panel.show_shot(self.film, s, self.film.pictures.get(sid), self.film.root / "storyboard",
                             self.board.marks.get(sid, ("drawn", "")), sid in self.board.by_hand)

    def open_in_blender(self, sid):
        """The shot's scene in Blender's own window; its saves are drawn again (check_live)."""
        s = next((x for x in self.shots if x["id"] == sid), None)
        path = handwork.scene_file(self.film.root / "storyboard", s) if s else None
        if path is None or not path.exists():
            self.panel.say(_("Not drawn yet: wait for its drawing, then open it in Blender."))
            return
        try:
            handwork.start_blender(path)
        except OSError as e:
            self.panel.say(_("Blender could not be started: {why}").format(why=e))
            return
        self.panel.say(_("Opened in Blender: save there and the drawing follows."))

    def rebuild_shot(self, sid):
        """Back to the scene built from the parameters: the hand-made one kept beside it."""
        s = next((x for x in self.shots if x["id"] == sid), None)
        if s is None:
            return
        path = handwork.scene_file(self.film.root / "storyboard", s)
        asked = QMessageBox.question(self, _("Rebuild from the parameters"), _(
            "Build {shot} again from its parameters? The scene edited by hand is kept beside it, renamed.").format(shot=s["nome"]))
        if asked != QMessageBox.StandardButton.Yes:
            return
        try:
            kept = handwork.keep_aside(path) if path.exists() else None
        except OSError as e:
            self.panel.say(_("The scene could not be renamed (is it open in Blender? close it there first): {why}").format(why=e))
            return
        self.board.by_hand.discard(sid)
        self.board.mark(sid, "out of date")
        self.queue.want(s, first=True)
        self.show_panel(sid)
        self.panel.say(_("The scene edited by hand is kept as {name}.").format(name=kept.name) if kept else "")

    def after_drawing(self, sid, *_rest):
        """A drawing done: whether its scene is the engine's or Rafael's; its file counts as seen."""
        s = next((x for x in self.shots if x["id"] == sid), None)
        if s is None or self.film is None:
            return
        self.scenes.note(self.film.root / "storyboard", s)
        try:
            hand = handwork.by_hand(engine.StateTable(self.film.database), sid)
        except DatabaseBusy:
            return
        if hand != (sid in self.board.by_hand):
            (self.board.by_hand.add if hand else self.board.by_hand.discard)(sid)
            if sid in self.board.items:
                self.board.paint(sid)
            if sid == self.panel.sid:
                self.show_panel(sid)

    def step_shot(self, by):
        """Previous / next shot in board order."""
        ids = [s["id"] for s in self.shots]
        if self.panel.sid in ids:
            i = ids.index(self.panel.sid) + by
            if 0 <= i < len(ids):
                self.panel.say("")
                self.show_panel(ids[i])

    def edit_shot(self, sid, new):
        """A control changed: written as the storyboarder, the film read again,
        the shot drawn again before the rest (panel/2)."""
        try:
            shot_fields.change(self.film, sid, new)
        except ValueError as e:
            self.panel.say(str(e))
            self.show_panel(sid)
            return
        except (StaleRecord, DatabaseBusy):
            self.panel.say(_("The writer was saving this shot: it was read again. Change it again."))
            self.reload()
            self.show_panel(sid)
            return
        self.panel.say("")
        self.reload()
        s = next((x for x in self.shots if x["id"] == sid), None)
        if s is not None and self.queue is not None:
            self.board.mark(sid, "out of date")
            self.queue.want(s, first=True)
        self.show_panel(sid)

    def reorder(self, scene, ids):
        """A card dragged inside its scene: the new order in the database, the board read again."""
        try:
            films.reorder(self.film, ids)
        except StaleRecord:
            QMessageBox.information(self, _("Board"), _("The writer changed these shots meanwhile: the board was read again. Drag the card again."))
        self.reload()

    def reload(self):
        """The film read again from its database; the board keeps its scroll and marks."""
        try:
            film = films.open_film(self.film.root)
        except films.Refused as e:
            self.statusBar().showMessage(str(e))
            return
        self.film, self.shots = film, planos.shots(film)
        self.board.show_film(film, self.shots)
        self.output.set_film(self.film, self.shots, self.film.root / "storyboard")

    def check_live(self):
        """What the writer (or anyone) saved since the last look: the board follows,
        a shot that changed or came is drawn again. A busy database is looked at next time."""
        if self.watch is None:
            return
        for sid in self.scenes.changed(self.film.root / "storyboard", self.shots):  # saved in Blender
            s = next(x for x in self.shots if x["id"] == sid)
            self.board.mark(sid, "out of date")
            self.queue.want(s, first=sid == self.panel.sid)
        try:
            if not self.watch.changed():
                return
        except DatabaseBusy:
            return
        before = {s["id"]: s for s in self.shots}
        try:
            film = films.open_film(self.film.root)
        except films.Refused as e:
            self.statusBar().showMessage(str(e))
            return
        shots = planos.shots(film)
        if shots == self.shots and film.scenes.keys() == self.film.scenes.keys():
            self.film = film
            return  # only drawings' records or nothing the board shows
        self.film, self.shots = film, shots
        changed = [s for s in shots if before.get(s["id"]) != s]
        for s in changed:
            self.board.marks[s["id"]] = ("out of date", "")
        self.board.show_film(film, shots)
        self.output.set_film(self.film, self.shots, self.film.root / "storyboard")
        for s in changed:
            self.queue.want(s, first=s["id"] == self.panel.sid)
        if self.panel.sid is not None:
            if any(s["id"] == self.panel.sid for s in shots):
                self.show_panel(self.panel.sid)  # what is being typed stays
            else:
                self.panel.clear()

    def close_queue(self):
        self.live.stop()
        if self.watch is not None:
            self.watch.close()
            self.watch = None
        if self.queue is not None:
            self.queue.close()
            self.queue = None

    def name_of(self, sid):
        return next((s["nome"] for s in self.shots if s["id"] == sid), sid)

    def on_drawing(self, sid):
        waiting = len(self.queue.pending()) - 1 if self.queue else 0
        self.statusBar().showMessage(_("Drawing {shot}…").format(shot=self.name_of(sid))
                                     + (_(" ({n} waiting)").format(n=waiting) if waiting > 0 else ""))

    def on_done(self, sid, *_rest):
        if self.queue is not None and not self.queue.pending():
            self.statusBar().showMessage(str(self.film.root))

    def show_problems(self):
        if self.film is not None:
            box = QMessageBox(QMessageBox.Icon.Information, _("Film problems"),
                              _("{n} problems in {film}:").format(n=len(self.film.problems), film=self.film.root.name), parent=self)
            box.setDetailedText("\n".join(self.film.problems))
            box.setInformativeText("\n".join(self.film.problems[:10]))
            box.exec()

    def about(self):
        QMessageBox.about(self, _("About"), _("Storyboarder {version}: the film's storyboard from its shots.").format(version=VERSION))

    def restore(self):
        geometry = settings.store().value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        else:
            self.resize(1280, 800)

    def closeEvent(self, event):
        self.close_queue()
        self.listener.stop()
        settings.store().setValue("window/geometry", self.saveGeometry())
        super().closeEvent(event)


def parse(argv):
    a = argparse.ArgumentParser(prog="storyboarder")
    a.add_argument("film", nargs="?")
    a.add_argument("--cena")
    return a.parse_args(argv)


def main(argv=None):
    args = parse(sys.argv[1:] if argv is None else argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    if args.film and single.hand_over(args.film, args.cena):
        return 0  # the window already showing this film takes it
    i18n.install()
    w = MainWindow()
    w.show()
    if args.film:
        w.open_film(args.film, args.cena)
    return app.exec()
