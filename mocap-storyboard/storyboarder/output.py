"""The board as pages and a PDF (storyboarder-ui output/1).

layout() is pure; paint() draws one page with any QPainter (the Output tab's
preview, the PDF); pdf() writes the file whole or not at all.
"""
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen, QPixmap

from storyboarder.board import camera_line, heading
from storyboarder.i18n import _

GRIDS = {2: (2, 1), 4: (2, 2), 6: (3, 2)}  # shots a page -> (columns, rows)
DPI = 300


@dataclass
class Page:
    slots: list = field(default_factory=list)  # (shot, row, column)
    scenes: list = field(default_factory=list)  # the scenes whose first shot is on this page


def layout(shots, per_page=6, scene_pages=True):
    """Shots in board order -> pages. With scene_pages, a scene starts on a new page."""
    columns, rows = GRIDS[per_page]
    pages, page, scene = [], None, object()
    for s in shots:
        new_scene = s["cena"] != scene
        if page is None or len(page.slots) == per_page or (new_scene and scene_pages):
            page = Page()
            pages.append(page)
        if new_scene:
            page.scenes.append(s["cena"])
            scene = s["cena"]
        n = len(page.slots)
        page.slots.append((s, n // columns, n % columns))
    return pages


def lines_of(text, metrics, width, most):
    """The text in at most `most` lines of `width`, the last one cut with …"""
    words, out, line = text.split(), [], ""
    for w in words:
        trial = f"{line} {w}".strip()
        if metrics.horizontalAdvance(trial) <= width or not line:
            line = trial
        else:
            out.append(line)
            line = w
            if len(out) == most:
                break
    if line and len(out) < most:
        out.append(line)
    if len(out) == most and " ".join(out) != " ".join(words):
        out[-1] = metrics.elidedText(out[-1] + " …", Qt.TextElideMode.ElideRight, width)
    return out


def paint(painter, rect, film, page, number, total, board_dir, per_page=6):
    """One page in rect (any unit: the painter's)."""
    columns, rows = GRIDS[per_page]
    u = rect.height() / 100  # 1 % of the page's height
    pad = 2.5 * u
    body = rect.adjusted(pad, pad, -pad, -pad)
    painter.save()
    painter.fillRect(rect, QColor("white"))
    small, bold, title = QFont("Arial"), QFont("Arial"), QFont("Arial")
    small.setPixelSize(max(1, int(1.6 * u)))
    bold.setPixelSize(max(1, int(1.7 * u)))
    bold.setBold(True)
    title.setPixelSize(max(1, int(2.2 * u)))
    title.setBold(True)
    ink = QColor("#111111")
    painter.setPen(ink)

    top = body.top()
    if page.scenes:
        painter.setFont(title)
        painter.drawText(QRectF(body.left(), top, body.width(), 3.5 * u), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         "   ·   ".join(heading(film, sc) for sc in page.scenes))
        top += 4.5 * u
    foot = 3 * u
    grid = QRectF(body.left(), top, body.width(), body.bottom() - foot - top)
    gap = 2 * u
    cell_w = (grid.width() - gap * (columns - 1)) / columns
    cell_h = (grid.height() - gap * (rows - 1)) / rows
    text_h = 9 * u
    for s, r, c in page.slots:
        cell = QRectF(grid.left() + c * (cell_w + gap), grid.top() + r * (cell_h + gap), cell_w, cell_h)
        frame_h = min(cell.height() - text_h, cell.width() / s.get("proporcao", 16 / 9))
        frame = QRectF(cell.left(), cell.top(), cell.width(), frame_h)
        png = Path(board_dir) / "quadros" / f"{s['arquivo']}.png"
        pix = QPixmap(str(png)) if png.exists() else QPixmap()
        if pix.isNull():
            painter.fillRect(frame, QColor("#eeeeee"))
            painter.setFont(small)
            painter.drawText(frame, Qt.AlignmentFlag.AlignCenter, _("not drawn yet"))
        else:
            scaled = pix.size().scaled(int(frame.width()), int(frame.height()), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRectF(frame.left() + (frame.width() - scaled.width()) / 2, frame.top(), scaled.width(), scaled.height())
            painter.drawPixmap(target, pix, QRectF(pix.rect()))
            frame = target
        painter.setPen(QPen(ink, max(1.0, 0.15 * u)))
        painter.drawRect(frame)
        y = frame.bottom() + 0.8 * u
        painter.setFont(bold)
        painter.drawText(QRectF(cell.left(), y, cell.width(), 2.2 * u), Qt.AlignmentFlag.AlignLeft,
                         f"{s['nome']}   {camera_line(s)}")
        y += 2.4 * u
        painter.setFont(small)
        passage = f"“{s['trecho']}”" if s.get("trecho") else ""
        text = " — ".join(x for x in (passage, s.get("descricao", "")) if x)
        for line in lines_of(text, QFontMetricsF(small, painter.device()), cell.width(), 3):
            painter.drawText(QRectF(cell.left(), y, cell.width(), 2 * u), Qt.AlignmentFlag.AlignLeft, line)
            y += 2 * u
    painter.setFont(small)
    painter.setPen(QColor("#555555"))
    foot_rect = QRectF(body.left(), body.bottom() - foot + u, body.width(), foot - u)
    painter.drawText(foot_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                     f"{film.root.name} — {time.strftime('%Y-%m-%d')}")
    painter.drawText(foot_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                     _("page {n} of {total}").format(n=number, total=total))
    painter.restore()


def pdf(path, film, shots, board_dir, per_page=6, scene_pages=True):
    """Writes the board's PDF at path (A4 landscape); returns the number of pages."""
    path = Path(path)
    pages = layout(shots, per_page, scene_pages) or [Page()]
    making = path.with_name(path.name + ".novo")
    writer = QPdfWriter(str(making))
    writer.setResolution(DPI)
    writer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Landscape, QMarginsF(0, 0, 0, 0)))
    writer.setTitle(f"{film.root.name} — storyboard")
    painter = QPainter(writer)
    try:
        for i, page in enumerate(pages, 1):
            if i > 1:
                writer.newPage()
            paint(painter, QRectF(0, 0, writer.width(), writer.height()), film, page, i, len(pages), board_dir, per_page)
    finally:
        painter.end()
    making.replace(path)
    return len(pages)
