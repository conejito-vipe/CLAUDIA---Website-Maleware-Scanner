"""Navigationsleiste mit Symbolen (Qt, PySide6): schmale Leiste, je Eintrag Symbol mit Beschriftung darunter.

  nav_icon(path, normal, active)   Symbol aus einem SVG-Pfad (24er Raster, Strichgrafik) in den Farben der Zustände
  RailDelegate                     zeichnet je Eintrag Symbol und Beschriftung auf einer abgerundeten Fläche (gewählt / darüber)

Maße (Fehler früherer Fassungen: Inhalt war 2 px zu hoch für die Zeile und saß unten am Kasten, die Beschriftung wurde angeschnitten):
Der Inhalt eines Eintrags (Symbol, Abstand, Beschriftung) steht immer mittig in der Zeile. Die Zeilenhöhe ist Inhalt + 2 x PAD und
wird aus der Schrift berechnet, damit nichts abgeschnitten wird, auch nicht bei großen Schriften oder 150 % Skalierung.
Die Datei ist unabhängig von Farben und Texten des Programms: Farben kommen aus dem Aufruf, die Beschriftung aus den Einträgen."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle, QStyledItemDelegate

SIZE = 22      # Kantenlänge des Symbols in Pixeln
GAP = 4        # Abstand zwischen Symbol und Beschriftung
PAD = 8        # Rand oben und unten in der Zeile
LABEL_PX = 11  # Schrifthöhe der Beschriftung in Pixeln
RAIL_W = 116   # Breite der Leiste (Eintrag: RAIL_W - 8)
RADIUS = 10    # Rundung der Fläche


def svg_pixmap(path: str, color: str, size: int = SIZE, ratio: float = 2.0) -> QPixmap:
    svg = (f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>')
    pixmap = QPixmap(int(size * ratio), int(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(svg.encode("utf-8")).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def nav_icon(path: str, normal: str, active: str, size: int = SIZE) -> QIcon:
    icon = QIcon()
    icon.addPixmap(svg_pixmap(path, normal, size), QIcon.Mode.Normal)
    icon.addPixmap(svg_pixmap(path, active, size), QIcon.Mode.Selected)
    icon.addPixmap(svg_pixmap(path, active, size), QIcon.Mode.Active)
    return icon


def label_font(base: Optional[QFont] = None) -> QFont:
    font = QFont(base) if base is not None else QFont()
    font.setPixelSize(LABEL_PX)
    return font


def row_height(base: Optional[QFont] = None) -> int:
    """Zeilenhöhe: Symbol + Abstand + Schrifthöhe + Rand oben und unten."""
    return PAD * 2 + SIZE + GAP + QFontMetrics(label_font(base)).height()


class RailDelegate(QStyledItemDelegate):
    """Zeichnet je Eintrag Symbol und Beschriftung mittig auf einer abgerundeten Fläche (gewählt: Akzent, darüber: Hover)."""

    def __init__(self, parent=None, selected_bg: str = "#3A2A18", hover_bg: str = "#1E2A36",
                 active: str = "#FFB066", muted: str = "#8A97A6", width: int = RAIL_W - 8) -> None:
        super().__init__(parent)
        self.selected_bg, self.hover_bg, self.active, self.muted, self.width = selected_bg, hover_bg, active, muted, width

    def sizeHint(self, option, index) -> QSize:  # noqa: N802 (Qt-Name)
        return QSize(self.width, row_height(option.font if option is not None else None))

    def paint(self, painter, option, index) -> None:  # noqa: N802 (Qt-Name)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        rect = option.rect
        font = label_font(option.font)
        metrics = QFontMetrics(font)
        block = SIZE + GAP + metrics.height()
        top = rect.y() + (rect.height() - block) // 2  # Inhalt mittig in der Zeile
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if selected or hover:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.selected_bg if selected else self.hover_bg))
            painter.drawRoundedRect(QRectF(rect).adjusted(1, 1, -1, -1), RADIUS, RADIUS)
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if isinstance(icon, QIcon):
            mode = QIcon.Mode.Selected if selected else QIcon.Mode.Normal
            icon.paint(painter, rect.x() + (rect.width() - SIZE) // 2, top, SIZE, SIZE, Qt.AlignmentFlag.AlignCenter, mode)
        painter.setFont(font)
        painter.setPen(QColor(self.active if selected else self.muted))
        label = metrics.elidedText(str(index.data(Qt.ItemDataRole.DisplayRole) or ""), Qt.TextElideMode.ElideRight, rect.width() - 6)
        painter.drawText(QRectF(rect.x() + 3, top + SIZE + GAP, rect.width() - 6, metrics.height()),
                         Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, label)
        painter.restore()
