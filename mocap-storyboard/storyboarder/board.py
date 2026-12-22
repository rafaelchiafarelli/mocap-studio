"""The Board tab (storyboarder-ui shell/4): one row of cards per scene, in
story order; a card is a shot's drawing, its name, its camera, its warnings
and its mark (drawing…, out of date, not drawn). A card is dragged inside its
scene to change the order; double-click opens it in the Panel tab."""
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QLabel, QListView, QListWidget, QListWidgetItem,
                               QScrollArea, QSlider, QVBoxLayout, QWidget)

from storyboarder.i18n import _

ID = Qt.ItemDataRole.UserRole
WARN = QColor("#c77a00")
BUSY = QColor("#2f6fdb")
ZOOM = (160, 260, 480)  # card width: smallest, default, largest


def heading(film, scene):
    s = film.scenes.get(scene)
    if s is None:
        return _("Scene {n}").format(n=scene)
    words = " ".join(x for x in (s.int_ext, s.location) if x) + (f" - {s.time_of_day}" if s.time_of_day else "")
    return _("Scene {n} — {heading}").format(n=scene, heading=words)


def camera_line(shot):
    parts = [shot.get("tamanho"), shot.get("angulo"), shot.get("movimento") if shot.get("movimento") != "static" else None,
             f"{shot['lente']:g} mm" if isinstance(shot.get("lente"), (int, float)) else None]
    return " · ".join(p for p in parts if p)


class SceneRow(QListWidget):
    """One scene's cards; a drop puts the dragged card where it fell."""
    reordered = Signal(str, list)  # scene, shot ids in the new order

    def __init__(self, scene, width):
        super().__init__()
        self.scene = scene
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Snap)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWordWrap(True)
        self.setSpacing(8)
        self.set_width(width)

    def set_width(self, width):
        self.setIconSize(QSize(width, int(width / 2.35)))
        self.setGridSize(QSize(width + 16, int(width / 2.35) + 96))
        self.fit()

    def fit(self):
        """As tall as its cards, so the board scrolls, not the row."""
        per_row = max(1, (self.viewport().width() or 1200) // self.gridSize().width())
        rows = max(1, -(-self.count() // per_row))
        self.setFixedHeight(rows * self.gridSize().height() + 12)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def ids(self):
        return [self.item(i).data(ID) for i in range(self.count())]

    def dropEvent(self, e):
        moved = self.currentItem()
        if moved is None:
            return e.ignore()
        target = self.indexAt(e.position().toPoint())
        ids = self.ids()
        ids.remove(moved.data(ID))
        ids.insert(target.row() if target.isValid() else len(ids), moved.data(ID))
        e.setDropAction(Qt.DropAction.IgnoreAction)
        e.accept()
        if ids != self.ids():
            self.reordered.emit(self.scene, ids)


class Board(QWidget):
    open_shot = Signal(str)        # double-click on a card
    reordered = Signal(str, list)  # scene, shot ids

    def __init__(self):
        super().__init__()
        self.width_ = ZOOM[1]
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(ZOOM[0], ZOOM[2])
        self.zoom.setValue(self.width_)
        self.zoom.setMaximumWidth(220)
        self.zoom.valueChanged.connect(self.set_width)
        bar = QHBoxLayout()
        bar.addStretch()
        bar.addWidget(QLabel(_("Size")))
        bar.addWidget(self.zoom)
        self.inner = QWidget()
        self.rows_layout = QVBoxLayout(self.inner)
        self.rows_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.inner)
        out = QVBoxLayout(self)
        out.addLayout(bar)
        out.addWidget(self.scroll)
        self.rows, self.items, self.shots, self.marks, self.titles = {}, {}, {}, {}, {}
        self.by_hand = set()  # shots whose scene was edited in Blender (open-in-blender/1)
        self.board_dir = None
        self.empty = QLabel(_("Open a film to see its board: File → Open film…"))
        self.rows_layout.addWidget(self.empty)

    def show_film(self, film, shots, marks=None):
        """Builds the board again for these shots (story order), keeping the scroll."""
        keep = self.scroll.verticalScrollBar().value()
        selected = self.selected()
        self.board_dir = Path(film.root) / "storyboard"
        self.marks = dict(marks or self.marks)
        while self.rows_layout.count():
            w = self.rows_layout.takeAt(0).widget()
            if w is not None and w is not self.empty:
                w.deleteLater()
        self.empty.hide()
        self.rows, self.items, self.titles = {}, {}, {}
        drawn_warnings = {k: v.get("avisos_desenho") for k, v in self.shots.items() if v.get("avisos_desenho") is not None}
        self.shots = {s["id"]: dict(s) | ({"avisos_desenho": drawn_warnings[s["id"]]} if s["id"] in drawn_warnings else {}) for s in shots}
        scenes = list(dict.fromkeys(s["cena"] for s in shots))
        for scene in sorted(film.scenes, key=lambda n: film.scenes[n].order):
            if scene not in scenes:
                scenes.append(scene)
        for scene in scenes:
            title = QLabel(heading(film, scene))
            title.setStyleSheet("font-weight: bold; margin-top: 10px")
            self.rows_layout.addWidget(title)
            self.titles[scene] = title
            mine = [s for s in shots if s["cena"] == scene]
            if not mine:
                hint = QLabel(_("No shot marked yet. In the writer: select a passage, Ctrl+Shift+A, kind Shot."))
                hint.setStyleSheet("color: gray")
                self.rows_layout.addWidget(hint)
                continue
            row = SceneRow(scene, self.width_)
            row.reordered.connect(self.reordered)
            row.itemDoubleClicked.connect(lambda it: self.open_shot.emit(it.data(ID)))
            for s in mine:
                it = QListWidgetItem()
                it.setData(ID, s["id"])
                row.addItem(it)
                self.items[s["id"]] = it
                self.paint(s["id"])
            row.fit()
            self.rows[scene] = row
            self.rows_layout.addWidget(row)
        self.scroll.verticalScrollBar().setValue(keep)
        if selected in self.items:
            it = self.items[selected]
            it.listWidget().setCurrentItem(it)

    def selected(self):
        """The id of the card selected, or None."""
        for row in self.rows.values():
            if row.currentItem() is not None and row.currentItem().isSelected():
                return row.currentItem().data(ID)
        return None

    def show_scene(self, scene):
        """Scrolls to a scene's row (the writer's --cena)."""
        if scene in self.titles:
            self.inner.adjustSize()
            self.scroll.verticalScrollBar().setValue(self.titles[scene].y())

    def drawn(self, sid, warnings):
        if sid in self.shots:
            self.shots[sid]["avisos_desenho"] = list(warnings)
        self.mark(sid, "drawn")

    def set_width(self, width):
        self.width_ = width
        for row in self.rows.values():
            row.set_width(width)
        for sid in self.items:
            self.paint(sid)

    def mark(self, sid, kind, text=""):
        """kind: "drawing", "drawn", "out of date", "failed" (text: why)."""
        self.marks[sid] = (kind, text)
        if sid in self.items:
            self.paint(sid)

    def paint(self, sid):
        it, s = self.items[sid], self.shots[sid]
        kind, why = self.marks.get(sid, ("drawn", ""))
        png = self.board_dir / "quadros" / f"{s['arquivo']}.png"
        pix = QPixmap(str(png)) if png.exists() else QPixmap()
        size = QSize(self.width_, int(self.width_ / 2.35))
        if pix.isNull():
            pix = self.blank(size)
        else:
            pix = pix.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        it.setIcon(QIcon(pix))
        lines = [s["nome"], camera_line(s)]
        extra = {"drawing": _("drawing…"), "out of date": _("● out of date"),
                 "failed": _("not drawn: {why}").format(why=why[:120])}.get(kind)
        warnings = self.warnings_of(sid)
        if extra:
            lines.append(extra)
        if sid in self.by_hand:
            lines.append(_("✋ edited by hand"))
        lines += [f"⚠ {w}" for w in warnings[:2]]
        it.setText("\n".join(lines))
        it.setToolTip("\n".join([s["nome"], camera_line(s)] + ([why] if why else []) + [f"⚠ {w}" for w in warnings]))
        it.setForeground(QBrush(WARN) if kind in ("out of date", "failed") else QBrush(BUSY) if kind == "drawing" else QBrush())

    @staticmethod
    def blank(size):
        """The place of a drawing not made yet."""
        pix = QPixmap(size)
        pix.fill(QColor("#d9dbe0"))
        p = QPainter(pix)
        p.setPen(QColor("#6b7280"))
        p.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, _("no drawing yet"))
        p.end()
        return pix

    def warnings_of(self, sid):
        return list(self.shots[sid].get("avisos_desenho") or self.shots[sid].get("avisos") or [])
