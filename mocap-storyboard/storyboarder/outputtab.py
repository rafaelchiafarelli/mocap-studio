"""The Output tab: the board's pages as they will print, and Save PDF… (storyboarder-ui output/2)."""
from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
                               QScrollArea, QVBoxLayout, QWidget)

from storyboarder import output, settings
from storyboarder.i18n import _

PREVIEW_WIDTH = 900   # pixels of one page shown
A4 = 297 / 210        # landscape: width / height


class OutputTab(QWidget):
    def __init__(self):
        super().__init__()
        self.film, self.shots, self.board_dir = None, [], None
        s = settings.store()
        self.per_page = QComboBox()
        for n in (6, 4, 2):
            self.per_page.addItem(str(n), n)
        self.per_page.setCurrentIndex(max(0, self.per_page.findData(int(s.value("output/per_page", 6)))))
        self.scene_pages = QCheckBox(_("Each scene on a new page"))
        self.scene_pages.setChecked(str(s.value("output/scene_pages", "true")).lower() == "true")
        self.save_button = QPushButton(_("Save PDF…"))
        self.save_button.clicked.connect(self.save)
        self.count = QLabel()
        self.per_page.currentIndexChanged.connect(self.options_changed)
        self.scene_pages.toggled.connect(self.options_changed)
        bar = QHBoxLayout()
        bar.addWidget(QLabel(_("Shots a page")))
        bar.addWidget(self.per_page)
        bar.addWidget(self.scene_pages)
        bar.addStretch(1)
        bar.addWidget(self.count)
        bar.addWidget(self.save_button)
        self.pages_box = QWidget()
        self.pages_layout = QVBoxLayout(self.pages_box)
        self.pages_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.pages_box)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(scroll, 1)
        self.later = QTimer(self, singleShot=True, interval=300)  # drawings done in a row: drawn once
        self.later.timeout.connect(self.refresh)
        self.stale = False
        self.set_film(None, [], None)

    def options(self):
        return self.per_page.currentData(), self.scene_pages.isChecked()

    def options_changed(self):
        per, scene_pages = self.options()
        settings.store().setValue("output/per_page", per)
        settings.store().setValue("output/scene_pages", "true" if scene_pages else "false")
        self.refresh()

    def set_film(self, film, shots, board_dir):
        self.film, self.shots, self.board_dir = film, list(shots), board_dir
        self.save_button.setEnabled(film is not None and bool(shots))
        self.changed()

    def changed(self, *_args):
        """The board changed (a drawing done): the pages follow, once for a row of changes."""
        if self.isVisible():
            self.later.start()
            self.stale = False
        else:
            self.stale = True

    def showEvent(self, e):
        super().showEvent(e)
        if getattr(self, "stale", False):
            self.stale = False
            self.refresh()

    def refresh(self):
        while self.pages_layout.count():
            w = self.pages_layout.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        if self.film is None or not self.shots:
            self.count.setText("")
            self.pages_layout.addWidget(QLabel(_("No shots to print yet.")))
            return
        per, scene_pages = self.options()
        pages = output.layout(self.shots, per, scene_pages)
        self.count.setText(_("1 page") if len(pages) == 1 else _("{n} pages").format(n=len(pages)))
        size = QSize(PREVIEW_WIDTH, int(PREVIEW_WIDTH / A4))
        for i, page in enumerate(pages, 1):
            pix = QPixmap(size)
            pix.fill(Qt.GlobalColor.white)
            p = QPainter(pix)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            output.paint(p, QRectF(0, 0, size.width(), size.height()), self.film, page, i, len(pages), self.board_dir, per)
            p.end()
            label = QLabel()
            label.setPixmap(pix)
            label.setStyleSheet("border: 1px solid #999; background: white")
            self.pages_layout.addWidget(label)

    def save(self):
        if self.film is None:
            return
        folder = settings.store().value("output/folder", str(self.film.root))
        proposed = str(Path(folder) / f"{self.film.root.name}-storyboard.pdf")
        path, _filter = QFileDialog.getSaveFileName(self, _("Save PDF"), proposed, _("PDF (*.pdf)"))
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        per, scene_pages = self.options()
        try:
            n = output.pdf(path, self.film, self.shots, self.board_dir, per, scene_pages)
        except OSError as e:
            QMessageBox.warning(self, _("Save PDF"), _("The PDF could not be written: {why}").format(why=e))
            return
        settings.store().setValue("output/folder", str(Path(path).parent))
        self.count.setText(_("Saved {name} ({n} pages).").format(name=Path(path).name, n=n))
