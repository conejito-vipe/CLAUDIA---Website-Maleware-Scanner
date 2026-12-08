"""Dashboard (Verlauf aller geprüften Seiten): was wurde wann geprüft, wie steht jede Seite da, was hat sich seit der letzten Prüfung geändert.

Aus dem Web-Dashboard eines Schwesterprogramms übernommen und allgemein gemacht: keine Dateien, keine Programmlogik, nur Rechnen. Das Programm
liefert seine gespeicherten Prüfungen als einfache Liste, das Dashboard rechnet Stand, Verlauf, Vergleich und Hinweise aus, die Oberfläche
(ui_qt/dashboard.py oder eine Webseite) zeigt das Ergebnis. Texte stehen nie hier: Hinweise sind Kennungen mit Zahlen, die das Programm übersetzt.

Eine Prüfung (run):
  {"ts": 1767000000, "site": "beispiel.de", "label": "beispiel.de", "score": 82 oder None,
   "counts": {"crit": 0, "warn": 3, "info": 5},                         # Funde je Schwere (fehlende Schlüssel zählen 0)
   "findings": [["check-id", "warn", "Kurztext"], ...]}                 # Schwere: "crit" | "warn" | "info"

build(runs) liefert:
  {"sites": [...], "totals": {"sites", "runs", "fixed", "crit", "warn"}}
  je Seite: site, label, last_ts, age_days, level ("crit"|"warn"|"ok"), counts, score, prev_score, delta, runs, trend (letzte 20),
            fixed (insgesamt behobene Funde), compare ({"new", "fixed", "same"} gegenüber der Prüfung davor oder None),
            hints (Liste von {"code": "stale", "days": N}), findings (kritisch zuerst, höchstens MAX_FINDINGS)
Eine kaputte oder fremde Eintragsform führt nie zu einer Ausnahme: sie wird übersprungen."""
from __future__ import annotations

import csv
import io
import time
from typing import Any, Dict, List, Optional, Sequence

SEVS = ("crit", "warn", "info")
RANK = {"crit": 0, "warn": 1, "info": 2}
STALE_DAYS = 30        # so alt darf die letzte Prüfung einer Seite sein, bevor ein Hinweis erscheint
TREND_RUNS = 20        # so viele letzte Prüfungen je Seite im Verlauf
MAX_FINDINGS = 200     # Funde je Seite in der Ansicht


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _finding(item: Any) -> Optional[tuple]:
    if isinstance(item, (list, tuple)) and len(item) == 3 and item[1] in SEVS:
        return (str(item[0]), str(item[1]), str(item[2]))
    return None


def clean_run(run: Any) -> Optional[Dict[str, Any]]:
    """Eine Prüfung prüfen und vereinheitlichen; None, wenn sie unbrauchbar ist (keine Seite, keine Zeit)."""
    if not isinstance(run, dict):
        return None
    site = str(run.get("site") or "").strip()
    try:
        ts = float(run.get("ts"))
    except (TypeError, ValueError):
        return None
    if not site:
        return None
    counts_in = run.get("counts") if isinstance(run.get("counts"), dict) else {}
    counts = {sev: max(0, _int(counts_in.get(sev))) for sev in SEVS}
    score = run.get("score")
    return {"ts": ts, "site": site[:120], "label": str(run.get("label") or site)[:120],
            "score": _int(score) if isinstance(score, (int, float)) and not isinstance(score, bool) else None,
            "counts": counts, "findings": [f for f in map(_finding, run.get("findings") or []) if f]}


def compare(prev: Dict[str, Any], cur: Dict[str, Any]) -> Dict[str, Any]:
    """Zwei Prüfungen vergleichen: neu, behoben, unverändert (je Prüf-Kennung, Schwere und Text)."""
    a, b = set(prev["findings"]), set(cur["findings"])
    return {"new": sorted(b - a, key=lambda f: (RANK[f[1]], f[0])), "fixed": sorted(a - b, key=lambda f: (RANK[f[1]], f[0])), "same": len(a & b)}


def _level(counts: Dict[str, int]) -> str:
    return "crit" if counts.get("crit") else "warn" if counts.get("warn") else "ok"


def fixed_total(runs: Sequence[Dict[str, Any]]) -> int:
    """Wie viele Funde zwischen je zwei aufeinanderfolgenden Prüfungen verschwunden sind."""
    return sum(len(compare(p, c)["fixed"]) for p, c in zip(runs, runs[1:], strict=False))


def build(runs: Sequence[Any], now: Optional[float] = None, stale_days: int = STALE_DAYS) -> Dict[str, Any]:
    """Alles, was das Dashboard anzeigt (nur lesend)."""
    now = float(now if now is not None else time.time())
    by_site: Dict[str, List[Dict[str, Any]]] = {}
    for item in runs or []:
        run = clean_run(item)
        if run:
            by_site.setdefault(run["site"], []).append(run)
    sites: List[Dict[str, Any]] = []
    for site, items in by_site.items():
        items.sort(key=lambda r: r["ts"])
        last = items[-1]
        prev = items[-2] if len(items) >= 2 else None
        age = max(0, int((now - last["ts"]) // 86400))
        findings = sorted(last["findings"], key=lambda f: (RANK[f[1]], f[0]))[:MAX_FINDINGS]
        sites.append({
            "site": site, "label": last["label"], "last_ts": last["ts"], "age_days": age, "level": _level(last["counts"]),
            "counts": last["counts"], "score": last["score"], "prev_score": prev["score"] if prev else None,
            "delta": (last["score"] - prev["score"]) if prev and last["score"] is not None and prev["score"] is not None else None,
            "runs": len(items), "fixed": fixed_total(items), "compare": compare(prev, last) if prev else None,
            "trend": [{"ts": r["ts"], "score": r["score"], "crit": r["counts"]["crit"], "warn": r["counts"]["warn"]} for r in items[-TREND_RUNS:]],
            "hints": [{"code": "stale", "days": age}] if age >= stale_days else [],
            "findings": [{"id": f[0], "sev": f[1], "title": f[2]} for f in findings]})
    sites.sort(key=lambda s: ({"crit": 0, "warn": 1, "ok": 2}[s["level"]], -s["last_ts"], s["site"]))
    return {"sites": sites, "totals": {"sites": len(sites), "runs": sum(s["runs"] for s in sites), "fixed": sum(s["fixed"] for s in sites),
                                       "crit": sum(s["counts"]["crit"] for s in sites), "warn": sum(s["counts"]["warn"] for s in sites)}}


def export_csv(dash: Dict[str, Any], site: str = "") -> str:
    """Stand je Seite als CSV (Semikolon, damit Excel in deutscher Einstellung es öffnet). Zellen, die mit = + - @ beginnen, werden entschärft."""
    def cell(value: Any) -> str:
        text = "" if value is None else str(value)
        return "'" + text if text[:1] in ("=", "+", "-", "@") and not text.lstrip("-").isdigit() else text

    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")
    writer.writerow(["site", "last_scan", "level", "score", "crit", "warn", "info", "scans", "fixed"])
    for s in dash.get("sites", []):
        if site and s["site"] != site:
            continue
        writer.writerow([cell(s["site"]), time.strftime("%Y-%m-%d %H:%M", time.localtime(s["last_ts"])), s["level"], cell(s["score"]),
                         s["counts"]["crit"], s["counts"]["warn"], s["counts"]["info"], s["runs"], s["fixed"]])
    return out.getvalue()
