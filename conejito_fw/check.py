"""Selbstprüfung der eingebundenen Framework-Kopie, ohne das Framework-Repository (für Tests und CI der Programme).

  python -m conejito_fw.check            (im Hauptordner des Programms)  -> Exit 0 = Kopie unverändert, projekt.json nicht eingecheckt

Vergleicht jede Datei mit framework.lock (SHA-256), meldet fehlende, veränderte und zusätzliche Dateien, prüft .gitignore auf projekt.json und
dass projekt.json nicht im Repository liegt."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from typing import List

DIRS = ("conejito_fw", "conejito_fw_setup", "conejito_fw_release")


def problems(root: str) -> List[str]:
    out: List[str] = []
    try:
        with open(os.path.join(root, "framework.lock"), encoding="utf-8") as fh:
            files = json.load(fh).get("files") or {}
    except (OSError, ValueError):
        return ["framework.lock fehlt oder ist kaputt."]
    for rel, want in files.items():
        p = os.path.join(root, *rel.split("/"))
        try:
            with open(p, "rb") as fh:
                if hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest() != want:     # CRLF aus git unter Windows zählt nicht
                    out.append("verändert (nur im Framework ändern): %s" % rel)
        except OSError:
            out.append("fehlt: %s" % rel)
    for d in DIRS:
        base = os.path.join(root, d)
        for cur, dirs, fs in os.walk(base):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            for f in fs:
                if f.endswith((".pyc", ".pyo")):
                    continue
                rel = os.path.relpath(os.path.join(cur, f), root).replace(os.sep, "/")
                if rel not in files:
                    out.append("zusätzlich (gehört nicht zum Framework): %s" % rel)
    from .core import projekt
    out += projekt.check_repo(root)
    return out


def main() -> int:
    p = problems(os.getcwd())
    for x in p:
        print("PROBLEM:", x)
    print("Framework-Kopie in Ordnung." if not p else "%d Problem(e)." % len(p))
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
