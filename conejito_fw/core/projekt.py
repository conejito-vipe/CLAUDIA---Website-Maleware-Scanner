"""Projekt-JSON: Jedes Programm hat eine Datei projekt.json mit dem Stand des Projekts (Version, offene Punkte, Entscheidungen, Übergabe an
andere Chats). Sie wird NUR lokal erzeugt und ausgegeben (z. B. in die Übergabe-ZIP), NIE auf GitHub.

Absicherung an drei Stellen:
1. .gitignore der Vorlage enthält projekt.json (setup/gitignore.template).
2. check_repo(root) meldet eine eingecheckte projekt.json (git ls-files) und wird im Build und in der CI aufgerufen (Abbruch).
3. write() verweigert das Schreiben in einen Ordner, in dem die Datei nicht von .gitignore ausgeschlossen ist.

Inhalt (Schema v1): {"v": 1, "app": Name, "version": x.y.z, "stand": Datum, "framework": Version, "offen": [...], "entscheidungen": [...],
"regeln": [...], "naechste_schritte": [...], "oeffentlich": {...}}. Keine Passwörter, keine Schlüssel, keine Kundendaten.

"oeffentlich" ist der einzige Teil, der auf die Projektseite (docs/) darf: {"beschreibung": {"de", "en"}, "merkmale": {"de": [...], "en": [...]},
"zahlen": {Name: Zahl}, "aenderungen": {"de": [...], "en": [...]}}. Er beschreibt nur das Projekt selbst; Lizenz-, Schlüssel-, Preis-,
Pro/Admin- und CONEJITO-Themen sind dort verboten (website.FORBIDDEN, geprüft in refresh() und website.update()).
refresh() pflegt die Datei vor jedem Release selbst (tools/release_prepare.py): Version, Stand, Framework-Version, Zahlen, Änderungen."""
from __future__ import annotations

import json
import os
import subprocess
import time
from typing import Any, Dict, List, Optional

FILE = "projekt.json"
SCHEMA_KEYS = ("v", "app", "version", "stand", "framework", "offen", "entscheidungen", "regeln", "naechste_schritte", "oeffentlich")
PUBLIC_KEYS = ("beschreibung", "merkmale", "zahlen", "aenderungen")
FORBIDDEN = ("passwort", "password", "secret", "private_key", "privat", "token", "iban", "paypal")


class ProjektError(ValueError):
    pass


def new(app: str, version: str, framework: str) -> Dict[str, Any]:
    return {"v": 1, "app": app, "version": version, "stand": time.strftime("%Y-%m-%d"), "framework": framework,
            "offen": [], "entscheidungen": [], "regeln": [], "naechste_schritte": [],
            "oeffentlich": {"beschreibung": {"de": "", "en": ""}, "merkmale": {"de": [], "en": []}, "zahlen": {}, "aenderungen": {"de": [], "en": []}}}


def validate(d: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(d, dict) or d.get("v") != 1:
        raise ProjektError("projekt.json: unbekanntes Format (v muss 1 sein).")
    extra = [k for k in d if k not in SCHEMA_KEYS]
    if extra:
        raise ProjektError("projekt.json: unbekannte Felder: %s" % ", ".join(extra))
    from .support import SECRET_RE
    text = json.dumps(d, ensure_ascii=False).lower()
    bad = [w for w in FORBIDDEN if '"%s' % w in text]
    if SECRET_RE.search(text):
        bad.append("Zugangsdaten-Muster")
    if bad:
        raise ProjektError("projekt.json darf keine Geheimnisse enthalten (gefunden: %s)." % ", ".join(bad))
    for k in ("offen", "entscheidungen", "regeln", "naechste_schritte"):
        if not isinstance(d.get(k), list) or not all(isinstance(x, str) for x in d[k]):
            raise ProjektError("projekt.json: '%s' muss eine Liste von Texten sein." % k)
    pub = d.get("oeffentlich", {})
    if not isinstance(pub, dict) or any(k not in PUBLIC_KEYS for k in pub):
        raise ProjektError("projekt.json: 'oeffentlich' darf nur %s enthalten." % ", ".join(PUBLIC_KEYS))
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (pub.get("zahlen") or {}).values()):
        raise ProjektError("projekt.json: 'oeffentlich.zahlen' muss ganze Zahlen enthalten.")
    from ..website import forbidden_hits
    hits = forbidden_hits(json.dumps(pub, ensure_ascii=False))
    if hits:
        raise ProjektError("projekt.json: Der öffentliche Teil beschreibt nur das Projekt; verboten: %s" % "; ".join(hits))
    return d


def refresh(root: str, app: str, version: str, framework: str, numbers: Optional[Dict[str, int]] = None,
            changes: Optional[Dict[str, List[str]]] = None, today: str = "") -> Dict[str, Any]:
    """Vor jedem Release: projekt.json anlegen oder aktualisieren (Version, Stand, Framework, Zahlen, Änderungen der Version) und schreiben.
    Was der Nutzer oder Claude von Hand pflegt (offen, entscheidungen, regeln, naechste_schritte, beschreibung, merkmale), bleibt erhalten."""
    d = read(root) or new(app, version, framework)
    d.update(app=app, version=version, framework=framework, stand=today or time.strftime("%Y-%m-%d"))
    pub = d.setdefault("oeffentlich", {})
    for k, default in (("beschreibung", {"de": "", "en": ""}), ("merkmale", {"de": [], "en": []}), ("zahlen", {}), ("aenderungen", {"de": [], "en": []})):
        pub.setdefault(k, default)
    if numbers:
        pub["zahlen"].update({k: int(v) for k, v in numbers.items()})
    if changes is not None:
        pub["aenderungen"] = {lg: list(v)[:12] for lg, v in changes.items()}
    write(root, d)
    return d


def ignored(root: str) -> bool:
    """Ist projekt.json im Ordner per .gitignore ausgeschlossen? Ohne git: Blick in .gitignore."""
    try:
        r = subprocess.run(["git", "check-ignore", "-q", FILE], cwd=root, capture_output=True, timeout=10)
        if r.returncode in (0, 1):
            return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        with open(os.path.join(root, ".gitignore"), encoding="utf-8") as fh:
            return any(ln.strip() in (FILE, "/" + FILE) for ln in fh)
    except OSError:
        return False


def tracked(root: str) -> bool:
    """Ist projekt.json im git-Repository eingecheckt (verboten)?"""
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", FILE], cwd=root, capture_output=True, timeout=10)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def check_repo(root: str) -> List[str]:
    """Probleme für Build und CI (leer = in Ordnung)."""
    out = []
    if tracked(root):
        out.append("projekt.json ist im Repository eingecheckt. Entfernen: git rm --cached projekt.json")
    if not ignored(root):
        out.append("projekt.json fehlt in .gitignore.")
    return out


def write(root: str, d: Dict[str, Any]) -> str:
    if not ignored(root):
        raise ProjektError("projekt.json wird nicht geschrieben: Sie ist in diesem Ordner nicht von .gitignore ausgeschlossen.")
    validate(d)
    path = os.path.join(root, FILE)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)
    return path


def read(root: str) -> Optional[Dict[str, Any]]:
    try:
        with open(os.path.join(root, FILE), encoding="utf-8") as fh:
            return validate(json.load(fh))
    except (OSError, ValueError):
        return None
