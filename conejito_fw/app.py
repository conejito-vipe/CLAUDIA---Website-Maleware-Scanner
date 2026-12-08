"""Beschreibung des Programms (aus app.toml). Jedes Framework-Modul bekommt nur diese Angaben, nie einen festen Programmnamen.

app.toml liegt im Hauptordner des Programms (neben dem Paket). Pflicht: name. Alles andere hat Standardwerte."""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

try:                                   # Python 3.11+
    import tomllib as _toml  # type: ignore
except ImportError:                    # pragma: no cover  (Python 3.9/3.10)
    _toml = None

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _-]{0,39}\Z")
SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]{0,39}\Z")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}\Z")


class AppConfigError(ValueError):
    pass


@dataclass(frozen=True)
class AppInfo:
    name: str                                     # Anzeigename und Ordnername unter %APPDATA% / %LOCALAPPDATA%, z. B. "CLAUDIA"
    version: str = "0.0.0"
    slug: str = ""                                # klein, für Linux-Ordner und Dateinamen, z. B. "claudia"
    package: str = ""                             # Python-Paket des Programms (für Zeilenzähler und Selbsttest)
    author: str = "conejito-vipe"
    author_url: str = "https://github.com/conejito-vipe"
    repo: str = ""                                # owner/repo für Update-Suche und Release
    accent: str = ""                              # Akzentfarbe des Projekts; das Framework legt keine Farben fest
    footer: str = "vibecoded for humans not systems by"          # vor dem Namen des Autors
    footer_after: str = "with Claude (Anthropic)"                 # hinter dem Namen des Autors
    env_prefix: str = ""                          # Präfix der Umgebungsvariablen für Tests, z. B. "CLAUDIA" -> CLAUDIA_HOME
    languages: List[str] = field(default_factory=lambda: ["de", "en"])
    resources: List[str] = field(default_factory=list)       # Dateien, die der Selbsttest im Paket erwartet (relativ zum Paket)
    personal_files: List[str] = field(default_factory=list)  # persönliche Dateien im Roaming-Ordner (Deinstallation: nur nach Rückfrage)
    extra: Dict[str, Any] = field(default_factory=dict)      # alles Weitere aus app.toml (Abschnitt [extra])
    theme: Dict[str, str] = field(default_factory=dict)      # Farben des Projekts (Abschnitt [theme]), z. B. für das Startbild (ui_splash.render.KEYS)

    def env(self, key: str) -> Optional[str]:
        return os.environ.get("%s_%s" % (self.env_prefix or self.slug.upper(), key)) or None


def from_dict(d: Dict[str, Any]) -> AppInfo:
    name = str(d.get("name") or "")
    if not NAME_RE.match(name):
        raise AppConfigError("app.toml: 'name' fehlt oder ist ungültig (Buchstaben, Ziffern, Leerzeichen, _ und -, höchstens 40 Zeichen).")
    slug = str(d.get("slug") or re.sub(r"[^a-z0-9_-]", "", name.lower()))
    if not SLUG_RE.match(slug):
        raise AppConfigError("app.toml: 'slug' ist ungültig.")
    accent = str(d.get("accent") or "")
    if accent and not HEX_RE.match(accent):
        raise AppConfigError("app.toml: 'accent' muss eine Farbe wie #0b6e7f sein.")
    theme = d.get("theme") or {}
    if not isinstance(theme, dict) or any(not isinstance(v, str) or not HEX_RE.match(v) for v in theme.values()):
        raise AppConfigError("app.toml: [theme] darf nur Farben wie \"#0b6e7f\" enthalten.")
    langs = [str(x) for x in (d.get("languages") or ["de", "en"])]
    if not langs or any(not re.match(r"^[a-z]{2}\Z", x) for x in langs) or langs[0] != "de":
        raise AppConfigError("app.toml: 'languages' muss mit 'de' beginnen (Quellsprache) und nur Codes wie 'en' enthalten.")
    repo = str(d.get("repo") or "")
    if repo and (not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z", repo) or any(x in (".", "..") for x in repo.split("/"))):
        raise AppConfigError("app.toml: 'repo' muss die Form owner/repo haben.")
    known = {f for f in AppInfo.__dataclass_fields__}
    kw = {k: d[k] for k in d if k in known and k not in ("name", "slug", "accent", "languages", "repo", "extra", "theme")}
    for k in ("resources", "personal_files"):
        kw[k] = [str(x) for x in (d.get(k) or [])]
    return AppInfo(name=name, slug=slug, accent=accent, languages=langs, repo=repo, extra=dict(d.get("extra") or {}), theme=dict(theme),
                   **{k: (str(v) if not isinstance(v, list) else v) for k, v in kw.items()})


def load(path: str) -> AppInfo:
    """app.toml lesen. Ohne tomllib (Python < 3.11) wird eine einfache Teilmenge (key = "wert", key = ["a", "b"]) gelesen."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if _toml is not None:
        return from_dict(_toml.loads(raw.decode("utf-8")))
    return from_dict(_mini_toml(raw.decode("utf-8")))         # pragma: no cover


def _mini_toml(text: str) -> Dict[str, Any]:                     # pragma: no cover
    import json
    out: Dict[str, Any] = {}
    cur = out
    for ln in text.splitlines():
        q = max(ln.rfind('"'), ln.rfind("'"))
        cut = ln.find("#", q + 1 if q >= 0 else 0)                # Kommentar erst hinter dem letzten Anführungszeichen (Farben wie "#ffffff")
        ln = (ln[:cut] if cut >= 0 else ln).strip()
        if not ln:
            continue
        if ln.startswith("[") and ln.endswith("]"):
            cur = out.setdefault(ln[1:-1].strip(), {})
            continue
        k, _, v = ln.partition("=")
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] == "'":                  # Literal-String ('...'): ohne Escapes, wie in TOML
            cur[k.strip()] = v[1:-1]
        else:
            cur[k.strip()] = json.loads(v)
    return out


def frozen() -> bool:
    """Läuft das Programm als gebaute Programmdatei (PyInstaller)?"""
    return bool(getattr(sys, "frozen", False))
