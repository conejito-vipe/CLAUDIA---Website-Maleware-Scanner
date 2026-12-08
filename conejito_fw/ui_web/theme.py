"""Programmfarben aus der custom.css des Programms (wird nach fw.css geladen). Das Framework legt die Programmfarben nicht fest.

REQUIRED     Variablen, die fw.css und fw.js voraussetzen (jedes Programm muss sie in custom.css setzen)
css_vars()   alle '--name: #rrggbb' einer CSS-Datei (Kommentare werden übergangen; der erste Wert je Name zählt: heller Stand)
missing()    welche Pflicht-Variablen fehlen"""
from __future__ import annotations

import re
from typing import Dict, Iterable, List

REQUIRED = ("bg", "panel", "sunk", "ink", "muted", "line", "accent", "accent-ink", "accent-soft",
            "ok", "ok-soft", "ok-ink", "info", "info-soft", "info-ink", "warn", "warn-soft", "warn-ink",
            "crit", "crit-soft", "crit-ink", "skip", "skip-soft", "skip-ink")


def css_vars(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for k, v in re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
        out.setdefault(k, v)
    return out


def missing(text: str, required: Iterable[str] = REQUIRED) -> List[str]:
    have = css_vars(text)
    return [k for k in required if k not in have]
