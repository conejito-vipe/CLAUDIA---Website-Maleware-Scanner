#!/usr/bin/env python3
"""Zählt die Zeilen reinen Python-Codes eines Programms (Paket und tools/, ohne tests/), beim Bauen.

Nicht gezählt: Leerzeilen, Kommentare, Docstrings. Eine mehrzeilige Zeichenkette (z. B. ein eingebettetes Shell- oder SQL-Skript) zählt nur mit ihrer ersten Zeile,
denn ihr Inhalt ist kein Python. Das Ergebnis steht in <paket>/loc.json und wird in der Fußzeile des Programms angezeigt.

  python -m conejito_fw.core.loc <Hauptordner> <paket> [--write]"""
from __future__ import annotations

import ast
import io
import json
import os
import sys
import tokenize
from typing import Set

SKIP_DIRS = {"__pycache__", "tests", ".venv", ".git", "dist", "build"}
SKIP_TOK = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER}


def _doc_lines(tree: ast.AST) -> Set[int]:
    out: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            out.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return out


def count_source(text: str) -> int:
    tree = ast.parse(text)
    doc = _doc_lines(tree)
    lines: Set[int] = set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in SKIP_TOK:
            continue
        if tok.type == tokenize.STRING:
            lines.add(tok.start[0])
        elif tok.type == getattr(tokenize, "FSTRING_START", -1) or tok.type in (getattr(tokenize, "FSTRING_MIDDLE", -1), getattr(tokenize, "FSTRING_END", -1)):
            lines.add(tok.start[0])
        else:
            lines.update(range(tok.start[0], tok.end[0] + 1))
    return len(lines - doc)


def count(root: str, package: str) -> int:
    total = 0
    for sub in (package, "tools", "conejito_fw"):          # das eingebundene Framework gehört zum Programm und zählt mit
        for d, dirs, fs in os.walk(os.path.join(root, sub)):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in fs:
                if f.endswith(".py"):
                    with open(os.path.join(d, f), encoding="utf-8") as fh:
                        total += count_source(fh.read())
    return total


def write(root: str, package: str) -> int:
    n = count(root, package)
    with open(os.path.join(root, package, "loc.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"python_lines": n}, fh)
        fh.write("\n")
    return n


def read(package_dir: str) -> int:
    """Zeilenzahl aus <paket>/loc.json (0 = unbekannt)."""
    try:
        with open(os.path.join(package_dir, "loc.json"), encoding="utf-8") as fh:
            return max(0, int(json.load(fh).get("python_lines", 0)))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def main(argv) -> int:
    args = [a for a in argv[1:] if not a.startswith("-")]
    if len(args) != 2:
        print(__doc__)
        return 2
    n = write(*args) if "--write" in argv else count(*args)
    print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
