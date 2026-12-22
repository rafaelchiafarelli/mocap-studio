"""The storyboarder's window (storyboarder-ui shell)."""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QMainWindow, QMessageBox, QTabWidget

from storyboarder import film as films, i18n, settings
from storyboarder.i18n import _

VERSION = "0.1"


def placeholder(text):
    w = QLabel(text)
    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.setWordWrap(True)
    return w


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.film = None  # the engine's planos.Film, read from its database
        self.setWindowTitle(_("Storyboarder"))
        self.tabs = QTabWidget()
        self.board = placeholder(_("Open a film to see its board: File → Open film…"))
        self.panel = placeholder(_("A shot's drawing and its parameters, from the Board."))
        self.elements = placeholder(_("The film's characters, sets and props, and their pieces."))
        self.output = placeholder(_("The board as a page or a PDF."))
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
        self.film = film
        self.setWindowTitle(_("{film} — Storyboarder").format(film=film.root.name))
        self.statusBar().showMessage(str(film.root))
        settings.add_recent(film.root)
        self.fill_recent()
        self.problems_action.setEnabled(bool(film.problems))
        if film.problems:
            self.show_problems()
        return True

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
    i18n.install()
    w = MainWindow()
    w.show()
    if args.film:
        w.open_film(args.film, args.cena)
    return app.exec()
