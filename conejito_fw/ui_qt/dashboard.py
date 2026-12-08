"""Dashboard-Ansicht (Qt, PySide6): Kacheln mit den Summen und je Seite eine Karte mit Stand, Verlauf, Vergleich, Hinweisen und Befunden.

Rechnen übernimmt conejito_fw/dashboard (build); diese Datei zeigt nur das Ergebnis. Unabhängig von Texten und Farben des Programms: Beschriftungen
kommen über set_texts (Schlüssel siehe DEFAULT_TEXTS, Platzhalter in geschweiften Klammern), die Farben der Schwere stehen in COLORS.

  DashboardView.set_texts(texts)   Beschriftungen setzen (fehlende Schlüssel bleiben deutsch)
  DashboardView.set_data(dash)     Ergebnis von dashboard.build zeigen
  Signale: refreshRequested(), exportRequested(site), deleteRequested(site)   Das Programm entscheidet, was dann geschieht."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

COLORS = {"crit": "#E5484D", "warn": "#F5A623", "ok": "#3FB950", "info": "#6C8EBF"}
SHOW_FINDINGS = 5
DEFAULT_TEXTS: Dict[str, str] = {
    "title": "Dashboard", "refresh": "Aktualisieren", "empty": "Noch keine gespeicherten Prüfungen. Nach dem ersten Scan erscheint hier der Stand.",
    "tile.sites": "Websites", "tile.runs": "Prüfungen", "tile.fixed": "Behoben", "tile.crit": "Kritisch offen",
    "lvl.crit": "Kritisch", "lvl.warn": "Warnungen", "lvl.ok": "In Ordnung",
    "c.crit": "Kritisch", "c.warn": "Warnungen", "c.info": "Hinweise", "scans": "{n} Prüfungen", "fixed": "{n} behoben",
    "last": "Letzte Prüfung: {when}", "score": "Wertung {score}", "compare": "Seit der Prüfung davor: {new} neu, {fixed} behoben, {same} unverändert",
    "hint.stale": "Die letzte Prüfung ist {days} Tage her.", "more": "… und {n} weitere", "export": "Als CSV speichern …", "delete": "Verlauf löschen",
    "sev.crit": "Kritisch", "sev.warn": "Warnung", "sev.info": "Hinweis"}


def _plain(text: str = "", name: str = "") -> QLabel:
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    if name:
        label.setObjectName(name)
    return label


class Trend(QWidget):
    """Kleiner Verlauf als Linie: Wertung je Prüfung, ohne Wertung die Zahl der kritischen und Warnfunde."""

    def __init__(self, values: Optional[List[float]] = None, color: str = COLORS["info"]) -> None:
        super().__init__()
        self.values, self.color = list(values or []), color
        self.setFixedSize(180, 38)

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt-Name)
        return QSize(180, 38)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt-Name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        values = self.values
        if len(values) < 2:
            painter.setPen(QPen(QColor(self.color), 2))
            painter.drawPoint(QPointF(self.width() - 6, self.height() / 2))
            return
        low, high = min(values), max(values)
        span = (high - low) or 1.0
        step = (self.width() - 12) / (len(values) - 1)
        points = [QPointF(6 + i * step, 6 + (self.height() - 12) * (1 - (v - low) / span)) for i, v in enumerate(values)]
        painter.setPen(QPen(QColor(self.color), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline(points)
        painter.setBrush(QColor(self.color))
        painter.drawEllipse(points[-1], 3, 3)


def _when(ts: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


class DashboardView(QWidget):
    refreshRequested = Signal()  # noqa: N815 (Qt-Name)
    exportRequested = Signal(str)  # noqa: N815
    deleteRequested = Signal(str)  # noqa: N815

    def __init__(self) -> None:
        super().__init__()
        self.texts = dict(DEFAULT_TEXTS)
        self.dash: Dict[str, Any] = {"sites": [], "totals": {}}
        self.title = _plain(name="h1")
        self.refresh_btn = QPushButton()
        self.refresh_btn.clicked.connect(self.refreshRequested.emit)
        head = QHBoxLayout()
        head.addWidget(self.title, 1)
        head.addWidget(self.refresh_btn)
        self.body = QVBoxLayout()
        self.body.setSpacing(12)
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(0, 0, 0, 0)
        inner_lay.addLayout(self.body)
        inner_lay.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidget(inner)
        inner.setAutoFillBackground(False)
        self.scroll.viewport().setAutoFillBackground(False)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(head)
        lay.addWidget(self.scroll, 1)
        self.set_texts({})

    def tx(self, key: str, **values: Any) -> str:
        text = self.texts.get(key, DEFAULT_TEXTS.get(key, key))
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):
            return text

    def set_texts(self, texts: Dict[str, str]) -> None:
        self.texts = {**DEFAULT_TEXTS, **(texts or {})}
        self.title.setText(self.tx("title"))
        self.refresh_btn.setText(self.tx("refresh"))
        self.set_data(self.dash)

    def set_data(self, dash: Dict[str, Any]) -> None:
        self.dash = dash or {"sites": [], "totals": {}}
        while self.body.count():
            item = self.body.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        sites = self.dash.get("sites") or []
        if not sites:
            self.body.addWidget(_plain(self.tx("empty"), "muted"))
            return
        self.body.addLayout(self._tiles(self.dash.get("totals") or {}))
        for site in sites:
            self.body.addWidget(self._card(site))

    def _tiles(self, totals: Dict[str, Any]) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)
        for key, color in (("sites", None), ("runs", None), ("fixed", COLORS["ok"]), ("crit", COLORS["crit"])):
            tile = QFrame()
            tile.setObjectName("dashtile")
            tile_lay = QVBoxLayout(tile)
            tile_lay.setContentsMargins(12, 8, 12, 8)
            tile_lay.setSpacing(0)
            number = _plain(str(totals.get(key, 0)))
            number.setStyleSheet("font-size: 24px; font-weight: 700;" + (f" color: {color};" if color else ""))
            tile_lay.addWidget(number)
            tile_lay.addWidget(_plain(self.tx("tile." + key), "muted"))
            row.addWidget(tile, 1)
        return row

    def _card(self, s: Dict[str, Any]) -> QFrame:
        card = QFrame()
        card.setObjectName("dashcard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)
        level = s.get("level", "ok")
        pill = QLabel(self.tx("lvl." + level))
        pill.setStyleSheet(f"background: {COLORS.get(level, COLORS['ok'])}; color: white; border-radius: 9px; padding: 1px 10px; font-weight: 600;")
        top = QHBoxLayout()
        top.addWidget(_plain(s.get("label") or s.get("site", ""), "h2"), 1)
        top.addWidget(pill)
        lay.addLayout(top)
        c = s.get("counts") or {}
        parts = [f"{self.tx('c.' + k)} {c.get(k, 0)}" for k in ("crit", "warn", "info")]
        if s.get("score") is not None:
            score = self.tx("score", score=s["score"])
            if s.get("delta"):
                score += f" ({'+' if s['delta'] > 0 else ''}{s['delta']})"
            parts.insert(0, score)
        parts += [self.tx("scans", n=s.get("runs", 0)), self.tx("fixed", n=s.get("fixed", 0))]
        lay.addWidget(_plain(" · ".join(parts)))
        lay.addWidget(_plain(self.tx("last", when=_when(s.get("last_ts", 0))), "muted"))
        trend = s.get("trend") or []
        use_score = all(p.get("score") is not None for p in trend) and bool(trend)
        values = [p["score"] for p in trend] if use_score else [p.get("crit", 0) * 3 + p.get("warn", 0) for p in trend]
        mid = QHBoxLayout()
        mid.addWidget(Trend(values, COLORS.get(level, COLORS["ok"])))
        cmp_ = s.get("compare")
        if cmp_:
            mid.addWidget(_plain(self.tx("compare", new=len(cmp_["new"]), fixed=len(cmp_["fixed"]), same=cmp_["same"])), 1)
        else:
            mid.addStretch(1)
        lay.addLayout(mid)
        for hint in s.get("hints") or []:
            lay.addWidget(_plain(self.tx("hint." + str(hint.get("code")), **{k: v for k, v in hint.items() if k != "code"}), "muted"))
        findings = s.get("findings") or []
        for f in findings[:SHOW_FINDINGS]:
            lay.addWidget(_plain(f"[{self.tx('sev.' + f['sev'])}] {f['id']}: {f['title']}"))
        if len(findings) > SHOW_FINDINGS:
            lay.addWidget(_plain(self.tx("more", n=len(findings) - SHOW_FINDINGS), "muted"))
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        export, delete = QPushButton(self.tx("export")), QPushButton(self.tx("delete"))
        site = s.get("site", "")
        export.clicked.connect(lambda _checked=False, name=site: self.exportRequested.emit(name))
        delete.clicked.connect(lambda _checked=False, name=site: self.deleteRequested.emit(name))
        buttons.addWidget(export)
        buttons.addWidget(delete)
        lay.addLayout(buttons)
        return card
