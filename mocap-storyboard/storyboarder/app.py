"""The storyboarder's window (storyboarder-ui shell)."""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox, QTabWidget

from storyboarder import i18n, settings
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
        file.addAction(self.open_action)
        self.recent_menu = file.addMenu(_("Recent films"))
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
        films = settings.recent()
        for f in films:
            self.recent_menu.addAction(f)
        self.recent_menu.setEnabled(bool(films))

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
    return app.exec()
