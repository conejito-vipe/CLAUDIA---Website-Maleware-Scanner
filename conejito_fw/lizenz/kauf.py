"""Kauf-Layout (aus CLAUDIA angebot.py, ohne Anbieter- und Preisangaben): Vergleich der Ausgaben (z. B. Normal und Pro), Kauf im Browser,
Verlängerung. Im Auslieferungszustand AUS: Ohne aktiv=True erscheint nichts, es gibt keinen Kauf-Knopf und keine Preise.

Das Programm prüft nichts online und speichert keine Zahlungsdaten. Bezahlt wird auf der Seite des Anbieters im Browser (kauf_url, nur https,
Vorlage mit {plan}, {betrag}, {waehrung}, {lizenz}); danach stellt der Autor den Schlüssel aus (lizenz.schluessel). Welche Seite, welcher
Preis und welche Ausgaben es gibt, legt jedes Programm in seiner eigenen Einstellung fest (nie im Framework, nie in Release-Texten).

Die Oberfläche dazu: ui_web/kauf.js (Tabelle, Preis, Knopf), gleiches Aussehen in allen Programmen."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import quote

URL_RE = re.compile(r"^https://[A-Za-z0-9.-]+(:\d+)?/[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%{}-]{0,380}\Z")


@dataclass
class Ausgabe:
    id: str
    titel: str
    preis_cent: int = 0                     # 0 = kostenlos bzw. kein Preis genannt


@dataclass
class KaufModell:
    aktiv: bool = False
    waehrung: str = "EUR"
    laufzeit_tage: int = 365
    ausgaben: List[Ausgabe] = field(default_factory=list)
    features: List[Dict[str, Any]] = field(default_factory=list)      # {"id", "text", <ausgabe-id>: bool, ...}
    kauf_url: str = ""
    hinweise: List[str] = field(default_factory=list)                  # z. B. Lizenzbedingungen in Kurzform

    def url_fuer(self, plan: str, lizenz_id: str = "") -> str:
        a = next((x for x in self.ausgaben if x.id == plan), None)
        if not self.aktiv or a is None or not a.preis_cent or not URL_RE.match(self.kauf_url or ""):
            return ""
        url = (self.kauf_url.replace("{plan}", quote(plan, safe="")).replace("{betrag}", "%.2f" % (a.preis_cent / 100))
               .replace("{waehrung}", quote(self.waehrung, safe="")).replace("{lizenz}", quote(lizenz_id, safe="")))
        return url if URL_RE.match(url) and "{" not in url else ""

    def payload(self, lizenz_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Für die Oberfläche (ui_web/kauf.js). Ist das Modell aus, kommt nur {"aktiv": False}."""
        if not self.aktiv:
            return {"aktiv": False}
        st = lizenz_state or {}
        return {"aktiv": True, "waehrung": self.waehrung, "laufzeit_tage": self.laufzeit_tage,
                "ausgaben": [{"id": a.id, "titel": a.titel, "preis_cent": a.preis_cent, "kaufbar": bool(self.url_fuer(a.id))} for a in self.ausgaben],
                "features": [{k: v for k, v in f.items()} for f in self.features], "hinweise": list(self.hinweise),
                "verlaengerung": bool(st.get("has_key")), "lizenz_id": st.get("id") or ""}
