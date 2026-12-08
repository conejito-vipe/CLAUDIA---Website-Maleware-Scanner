#!/usr/bin/env python3
"""Release-Werkzeuge (aus CLAUDIA tools/release_body.py und build_release.py, für alle Programme).

  python release/release_tools.py sums <Ordner>                         SHA256SUMS.txt und je Datei <name>.sha256 schreiben (Format sha256sum)
  python release/release_tools.py body <Ordner> <Name> <Version> NOTES  Release-Text: Notes + Dateiliste + "SHA-256:"-Zeile des Hauptpakets
  python release/release_tools.py check <Datei> [<Datei> ...]           Release-Texte auf verbotene Inhalte prüfen (Exit 1 bei Fund)
  python release/release_tools.py changelog <docs-Ordner> <Name> de|en  CHANGELOG.md aus aenderungen.<sprache>.txt erzeugen (stdout)

Verboten in Release-Texten und auf GitHub: Lizenz-, Preis-, Kosten-, Zahlungs- und Rabattangaben, auch in anderen Sprachen und Wortformen (FORBIDDEN)."""
from __future__ import annotations

import hashlib
import os
import re
import sys
from typing import List

SUMS = "SHA256SUMS.txt"
FORBIDDEN = [r"paypal", r"rabatt", r"\bRB1\b", r"lizenzschl[üu]ssel", r"licen[cs]e\s*key", r"\bpreis(e|en)?\b", r"\bprice(s)?\b",
    r"kost", r"cost", r"\bco[uû]ts?\b", r"\bprix\b", r"\bprecios?\b", r"\bprezz[oi]\b", r"\bpre[cç]os?\b", r"\bprij[sz]\w*",   # Kosten in jeder Sprache und Form (kostet, kostenlos, costs, coût, coste, ...)
     r"€\s*\d|\d\s*€", r"\bEUR\s*\d"]
KINDS = [
    ("{n}-Setup-{v}.exe", "Windows installer, single file, no Python needed (per-user, no administrator rights)"),
    ("{n}_v{v}_Windows.zip", "Windows, portable folder with {n}.exe, no Python needed"),
    ("{n}_v{v}_Mac.zip", "macOS (Apple silicon), {n}.app, no Python needed; not notarized: first start via right click > Open"),
    ("{n}_v{v}.zip", "Source package"),
    (SUMS, "SHA-256 of every file of this release"),
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_sums(folder: str) -> str:
    """SHA256SUMS.txt für alle Release-Dateien und zu jeder Datei <name>.sha256 (Format sha256sum: Prüfsumme, zwei Leerzeichen, Name)."""
    names = sorted(n for n in os.listdir(folder)
                   if n != SUMS and not n.endswith(".sha256") and os.path.isfile(os.path.join(folder, n)))
    path = os.path.join(folder, SUMS)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for n in names:
            line = "%s  %s\n" % (sha256_file(os.path.join(folder, n)), n)
            fh.write(line)
            with open(os.path.join(folder, n + ".sha256"), "w", encoding="utf-8", newline="\n") as one:
                one.write(line)
    return path


def check_text(text: str) -> List[str]:
    return [p for p in FORBIDDEN if re.search(p, text, re.I)]


def body(folder: str, name: str, version: str, notes: str) -> str:
    m = re.match(r"#\s*%s\s+(\d+\.\d+\.\d+)\b" % re.escape(name), notes)
    if not m or m.group(1) != version:
        raise ValueError("RELEASE_NOTES.md gehört nicht zur Version %s." % version)
    bad = check_text(notes)
    if bad:
        raise ValueError("Verbotene Angaben im Release-Text: %s" % ", ".join(bad))
    write_sums(folder)
    files = set(os.listdir(folder))
    lines = [notes.rstrip(), "", "## Files", ""]
    for pat, desc in KINDS:
        fn = pat.format(n=name, v=version)
        if fn in files:
            lines.append("- `%s`: %s" % (fn, desc.format(n=name)))
    if any(f.endswith(".sha256") for f in files):
        lines.append("- `<file>.sha256`: SHA-256 of the file with the same name")
    main = "%s_v%s.zip" % (name, version)
    if main in files:
        lines += ["", "SHA-256: %s" % sha256_file(os.path.join(folder, main))]
    return "\n".join(lines) + "\n"


def changelog(docs: str, name: str, lang: str) -> str:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from conejito_fw import hilfe
    hilfe.set_dir(docs)
    out = ["# %s - %s" % (name, "Änderungen" if lang == "de" else "Changelog"), ""]
    for r in hilfe.changelog(lang):
        out += ["## %s (%s) - %s" % (r["version"], r["date"], r["title"]), ""]
        for it in r["items"]:
            out.append("### %s" % it["title"])
            for k, lab in (("what", "Was" if lang == "de" else "What"), ("why", "Warum" if lang == "de" else "Why"), ("how", "Wie" if lang == "de" else "How")):
                if it[k]:
                    out.append("- **%s:** %s" % (lab, it[k]))
            out.append("")
    return "\n".join(out)


def main(argv: List[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "sums":
        print(open(write_sums(argv[2]), encoding="utf-8").read(), end="")
        return 0
    if cmd == "body":
        print(body(argv[2], argv[3], argv[4], open(argv[5], encoding="utf-8").read()), end="")
        return 0
    if cmd == "check":
        bad = {f: check_text(open(f, encoding="utf-8").read()) for f in argv[2:]}
        bad = {f: b for f, b in bad.items() if b}
        for f, b in bad.items():
            print("VERBOTEN in %s: %s" % (f, ", ".join(b)))
        return 1 if bad else 0
    if cmd == "changelog":
        print(changelog(argv[2], argv[3], argv[4]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
