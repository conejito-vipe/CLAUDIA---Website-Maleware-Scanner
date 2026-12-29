"""Support-Paket: kurze Textdatei für Fehlerberichte, ohne Passwörter, Server- oder Zugangsdaten (aus CLAUDIA).

build() setzt Abschnitte zusammen und ersetzt danach jeden Text aus 'hide' (Passwort, Host, Benutzer, Ordner) durch ***; zusätzlich werden
Muster wie password=..., token=..., key=... und IP-Adressen maskiert. Gespeichert wird über den Speichern-Dialog des Fensters
(ui_web/window_api.save_text) oder im Notfall im Berichte-Ordner."""
from __future__ import annotations

import platform
import re
import time
from typing import Dict, Iterable, List, Tuple

# Name (auch als Teil wie smtp_password oder APP_SECRET), dann = : oder =>, dann der Wert mit oder ohne Anführungszeichen (auch JSON und PHP).
SECRET_RE = re.compile(r"""(?i)((?:\b[\w-]{0,40}?(?:pass(?:wd|word|wort|phrase)?|pwd|secret|salt|token|api[_-]?key|dlid|download_key)|\b[\w-]{0,40}?key)\b)['"]?\s{0,9}(?:=>|[=:])\s{0,9}"""
                       r"""(?:"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|[^\s&'"]+)""")
LOGIN_RE = re.compile(r"""(://[^\s'"/@:]{0,200}:)[^\s'"/@]{1,400}(?=@)""")              # benutzer:passwort@ in Adressen
IP_RE = re.compile(r"\b(\d{1,3})\.(\d{1,3})\.\d{1,3}\.\d{1,3}\b")


def mask(text: str, hide: Iterable[str]) -> str:
    for h in sorted({str(x) for x in hide if x and len(str(x)) >= 3}, key=len, reverse=True):
        text = text.replace(h, "***")
    text = SECRET_RE.sub(lambda m: m.group(1) + "=***", text)
    text = LOGIN_RE.sub(r"\1***", text)
    return IP_RE.sub(lambda m: "%s.%s.x.x" % (m.group(1), m.group(2)), text)


def build(app_name: str, version: str, sections: List[Tuple[str, str]], hide: Iterable[str], now: float = 0.0) -> str:
    out = ["%s Support-Paket" % app_name, "Erstellt: %s" % time.strftime("%Y-%m-%d %H:%M", time.localtime(now or time.time())), "",
           "Programm: %s %s" % (app_name, version), "System: %s, Python %s" % (platform.platform(), platform.python_version()), ""]
    for title, body in sections:
        out += ["== %s ==" % title, (body or "(leer)").rstrip(), ""]
    return mask("\n".join(out), list(hide))


def counts(results: List[Dict]) -> str:
    """Kurzfassung je Prüfung: Kennung und Status (ohne Inhalte)."""
    return "\n".join("%s: %s" % (r.get("id", "?"), r.get("status", "?")) for r in results)
