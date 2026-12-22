"""The Panel tab: one shot's drawing and its parameters (storyboarder-ui panel/2).

The panel shows and asks; the window writes (shot.change), reads the film
again and queues the shot first. A control being typed in is never
overwritten by a refresh.
"""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget)

from storyboarder import shot as shots
from storyboarder.board import WARN, BUSY, Board, camera_line, heading
from storyboarder.i18n import _

NONE = ""  # the first entry of a list: no value

# what the engine draws when a field is empty, from its resolved shot (planos.shots)
IN_USE = {"framing.size": "tamanho", "framing.angle": "angulo", "framing.pov": "pov", "lens.focal_length": "lente",
          "movement.movement": "movimento"}


def in_use(shot, name):
    value = shot.get(IN_USE.get(name, ""), None)
    if name == "timing.aspect_ratio" and isinstance(shot.get("proporcao"), float):
        return f"{shot['proporcao']:.2f}:1"
    return f"{value:g}" if isinstance(value, float) else value

GROUPS = {"Framing": lambda: _("Framing"), "Camera": lambda: _("Camera"), "Light": lambda: _("Light"), "Who": lambda: _("Who")}
LABELS = {
    "Size": lambda: _("Size"), "Angle": lambda: _("Angle"), "Dutch tilt": lambda: _("Dutch tilt"),
    "Point of view": lambda: _("Point of view"), "Seen by": lambda: _("Seen by"), "Camera side": lambda: _("Camera side"),
    "Looking at": lambda: _("Looking at"), "Lens": lambda: _("Lens"), "Aspect ratio": lambda: _("Aspect ratio"),
    "Movement": lambda: _("Movement"), "Set's light": lambda: _("Set's light"), "Key": lambda: _("Key"),
    "Characters": lambda: _("Characters"), "Variation": lambda: _("Variation"), "Props": lambda: _("Props"),
}


class Panel(QWidget):
    edited = Signal(str, dict)  # shot id, {field: value}
    step = Signal(int)          # -1 previous, +1 next
    open_blender = Signal(str)  # shot id (open-in-blender/1)
    rebuild = Signal(str)       # shot id (open-in-blender/2)

    def __init__(self):
        super().__init__()
        self.sid, self.filling, self.controls, self.png, self.values = None, False, {}, None, {}
        self.empty = QLabel(_("Double-click a shot on the Board to open it here."))
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(320, 180)
        self.mark_label = QLabel()
        self.warnings = QLabel()
        self.warnings.setWordWrap(True)
        self.hand = QLabel(_("Edited by hand in Blender: its parameters no longer change the drawing."))
        self.hand.setWordWrap(True)
        self.hand.setStyleSheet(f"color: {BUSY.name()}")
        self.hand.hide()
        self.blender_button = QPushButton(_("Open in Blender"))
        self.blender_button.clicked.connect(lambda: self.sid and self.open_blender.emit(self.sid))
        self.rebuild_button = QPushButton(_("Rebuild from the parameters…"))
        self.rebuild_button.clicked.connect(lambda: self.sid and self.rebuild.emit(self.sid))
        self.rebuild_button.hide()
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setStyleSheet(f"color: {WARN.name()}")
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.addWidget(self.picture, 1)
        lv.addWidget(self.mark_label)
        lv.addWidget(self.warnings)
        tools = QHBoxLayout()
        tools.addWidget(self.blender_button)
        tools.addWidget(self.rebuild_button)
        tools.addStretch(1)
        lv.addLayout(tools)
        lv.addWidget(self.hand)

        self.title = QLabel()
        self.title.setStyleSheet("font-weight: bold")
        self.scene = QLabel()
        self.passage = QLabel()
        self.passage.setWordWrap(True)
        self.passage.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.position = QLabel()
        self.position.setWordWrap(True)
        self.prev_button, self.next_button = QPushButton(_("◀ Previous")), QPushButton(_("Next ▶"))
        self.prev_button.clicked.connect(lambda: self.step.emit(-1))
        self.next_button.clicked.connect(lambda: self.step.emit(1))
        QShortcut(QKeySequence(Qt.Key.Key_PageUp), self, lambda: self.step.emit(-1))
        QShortcut(QKeySequence(Qt.Key.Key_PageDown), self, lambda: self.step.emit(1))

        form = QWidget()
        fv = QVBoxLayout(form)
        nav = QHBoxLayout()
        nav.addWidget(self.prev_button)
        nav.addWidget(self.next_button)
        fv.addLayout(nav)
        for w in (self.title, self.scene, self.passage, self.description, self.position, self.message):
            fv.addWidget(w)
        self.forms = {}
        for g in GROUPS:
            box = QGroupBox(GROUPS[g]())
            self.forms[g] = QFormLayout(box)
            fv.addWidget(box)
        for f in shots.FIELDS:
            self.controls[f.name] = self.make(f)
            if self.controls[f.name] is not None:
                label = LABELS[f.label]() + (f" ({f.unit})" if f.unit else "")
                self.forms[f.group].addRow(label, self.controls[f.name])
        self.variations = QFormLayout()
        self.forms["Who"].addRow(LABELS["Variation"](), self.variation_box())
        fv.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(form)

        self.split = QSplitter()
        self.split.addWidget(left)
        self.split.addWidget(scroll)
        self.split.setStretchFactor(0, 3)
        self.split.setStretchFactor(1, 2)
        layout = QVBoxLayout(self)
        layout.addWidget(self.empty)
        layout.addWidget(self.split)
        self.split.hide()

    # --- controls

    def make(self, f):
        if f.kind == "variation":
            return None  # one list per character, made in show()
        if f.kind in ("number", "text"):
            w = QLineEdit()
            w.editingFinished.connect(lambda n=f.name, w=w: self.typed(n, w.text()))
            return w
        if f.kind in ("characters", "props"):
            w = QListWidget()
            w.setMaximumHeight(110)
            w.itemChanged.connect(lambda _it, n=f.name, w=w: self.ticked(n, w))
            return w
        w = QComboBox()
        w.activated.connect(lambda _i, n=f.name, w=w: self.chose(n, w))
        return w

    def variation_box(self):
        box = QWidget()
        box.setLayout(self.variations)
        return box

    def typed(self, name, text):
        if not self.filling and text != (self.values.get(name) or ""):
            self.edited.emit(self.sid, {name: text})

    def chose(self, name, w):
        if self.filling:
            return
        value = w.currentData()
        if shots.BY_NAME[name].kind == "link":
            value = [value] if value else []
        if value != (self.values.get(name) if shots.BY_NAME[name].kind != "link" else self.values.get(name, [])):
            self.edited.emit(self.sid, {name: value or None})

    def ticked(self, name, w):
        if not self.filling:
            ids = [w.item(i).data(Qt.ItemDataRole.UserRole) for i in range(w.count())
                   if w.item(i).checkState() == Qt.CheckState.Checked]
            self.edited.emit(self.sid, {name: ids})

    def chose_variation(self, character, w):
        if not self.filling:
            now = dict(self.values.get("variation", {}))
            if w.currentData():
                now[character] = w.currentData()
            else:
                now.pop(character, None)
            self.edited.emit(self.sid, {"variation": now})

    # --- showing

    def show_shot(self, film, shot, picture, board_dir, mark=("drawn", ""), by_hand=False):
        """shot: the engine's resolved shot (planos.shots); picture: its ShotPicture or None;
        by_hand: its scene was edited in Blender."""
        self.filling = True
        self.hand.setVisible(by_hand)
        self.rebuild_button.setVisible(by_hand)
        try:
            self.sid, self.board_dir, self.shot = shot["id"], board_dir, shot
            self.values = shots.values(picture)
            options = shots.choices(film, shot["id"])
            self.empty.hide()
            self.split.show()
            self.title.setText(shot["nome"] + " — " + camera_line(shot))
            self.scene.setText(heading(film, shot["cena"]))
            self.passage.setText(f"“{shot['trecho']}”" if shot["trecho"] else _("(the whole element)"))
            self.description.setText(shot["descricao"])
            self.description.setVisible(bool(shot["descricao"]))
            typed = picture.previz_position if picture is not None and picture.HasField("previz_position") else ""
            self.position.setText(_("Position as written: {words}").format(words=typed) if typed else "")
            self.position.setVisible(bool(typed))
            for f in shots.FIELDS:
                w = self.controls.get(f.name)
                if w is not None:
                    self.fill(f, w, options[f.name], self.values[f.name], in_use(shot, f.name))
            self.fill_variations(options["variation"], dict(options["framing.characters"]))
            self.controls["framing.dutch_tilt"].setEnabled(self.values["framing.angle"] == "dutch" or bool(self.values["framing.dutch_tilt"]))
            self.controls["framing.pov_of"].setEnabled(self.values["framing.pov"] in ("POV", "over the shoulder"))
            self.mark(shot["id"], *mark)
        finally:
            self.filling = False

    def fill(self, f, w, options, value, default=None):
        if isinstance(w, QLineEdit):
            w.setPlaceholderText(_("in use: {value}").format(value=default) if default else "")
            if not w.hasFocus():  # never what is being typed
                w.setText(value or "")
        elif isinstance(w, QListWidget):
            w.clear()
            known = {i for i, _n in options}
            for i, name in options + [(x, x) for x in value if x not in known]:
                it = QListWidgetItem(name)
                it.setData(Qt.ItemDataRole.UserRole, i)
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(Qt.CheckState.Checked if i in value else Qt.CheckState.Unchecked)
                w.addItem(it)
        else:
            w.clear()
            w.addItem(_("— in use: {value}").format(value=default) if default else _("(none)") if f.kind != "choice" else "—", NONE)
            current = value[0] if isinstance(value, list) and value else value
            known = [i for i, _n in options]
            for i, name in options + ([(current, current)] if current and current not in known else []):
                w.addItem(name.replace("_", " ") if f.kind == "side" else name, i)
            w.setCurrentIndex(max(0, w.findData(current)) if current else 0)

    def fill_variations(self, options, names):
        while self.variations.rowCount():
            self.variations.removeRow(0)
        for c in self.values["framing.characters"]:
            w = QComboBox()
            w.addItem(_("(normal)"), NONE)
            for v, shown in options.get(c, []):
                w.addItem(shown, v)
            now = self.values["variation"].get(c)
            if now and w.findData(now) < 0:
                w.addItem(now, now)
            w.setCurrentIndex(max(0, w.findData(now)) if now else 0)
            w.setEnabled(w.count() > 1)
            w.activated.connect(lambda _i, c=c, w=w: self.chose_variation(c, w))
            self.variations.addRow(names.get(c, c), w)

    def mark(self, sid, kind, text=""):
        """The queue's news about a shot; only this panel's shot shows."""
        if sid != self.sid:
            return
        self.mark_label.setText({"drawing": _("drawing…"), "out of date": _("● out of date"),
                                 "failed": _("not drawn: {why}").format(why=text[:300])}.get(kind, ""))
        self.mark_label.setStyleSheet(f"color: {(BUSY if kind == 'drawing' else WARN).name()}")
        if kind in ("drawn", "failed", "drawing", "out of date"):
            self.show_picture()
        warnings = self.shot.get("avisos_desenho") or self.shot.get("avisos") or []
        self.warnings.setText("\n".join(f"⚠ {w}" for w in warnings))

    def drawn(self, sid, warnings):
        if sid == self.sid:
            self.shot["avisos_desenho"] = list(warnings)
            self.mark(sid, "drawn")

    def show_picture(self):
        png = self.board_dir / "quadros" / f"{self.shot['arquivo']}.png"
        pix = QPixmap(str(png)) if png.exists() else QPixmap()
        size = self.picture.size()
        if pix.isNull():
            pix = Board.blank(QSize(max(size.width(), 320), max(int(size.width() / 2.35), 136)))
        self.png = pix
        self.picture.setPixmap(pix.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.png is not None:
            self.picture.setPixmap(self.png.scaled(self.picture.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                                   Qt.TransformationMode.SmoothTransformation))

    def clear(self):
        """No shot (another film, or the shot was removed)."""
        self.sid, self.png, self.values = None, None, {}
        self.split.hide()
        self.empty.show()

    def say(self, text):
        self.message.setText(text)
