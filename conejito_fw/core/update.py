"""Programm-Update über GitHub-Releases (nur https, auch bei Umleitungen), mit erzwungener Prüfsumme.

check(app)            -> {"current", "latest", "newer", "notes", "page", "assets": {name: url}} oder {"error": ...}
download_verified()   -> lädt eine Datei (Größengrenze), vergleicht sie mit SHA256SUMS.txt desselben Releases und bricht bei Abweichung ab;
                         ist eine Signaturprüfung aktiv (lizenz.signatur), muss zusätzlich <datei>.sig gültig sein.
run_setup(path)       -> startet den Windows-Installer still (/SILENT); das Programm beendet sich danach selbst.
Ohne Rückfrage wird nichts installiert: Die Oberfläche fragt, der Nutzer bestätigt."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from ..app import AppInfo

API = "https://api.github.com/repos/%s/releases/latest"
MAX_BYTES = 300 * 1024 * 1024
TIMEOUT = 30


class UpdateError(Exception):
    pass


def vcmp(a: str, b: str) -> int:
    def parts(v: str):
        return [int(x) if x.isdigit() else 0 for x in re.split(r"[.+-]", v.lstrip("v"))[:4]]
    pa, pb = parts(a), parts(b)
    n = max(len(pa), len(pb))
    pa += [0] * (n - len(pa))
    pb += [0] * (n - len(pb))
    return (pa > pb) - (pa < pb)


class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise urllib.error.URLError("Weiterleitung auf eine unverschlüsselte Adresse wird nicht befolgt.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url: str, accept: str = "application/octet-stream"):
    if not url.lower().startswith("https://"):
        raise UpdateError("Nur https-Adressen sind erlaubt.")
    op = urllib.request.build_opener(_HttpsOnly())
    return op.open(urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "conejito-fw-update"}), timeout=TIMEOUT)


def check(app: AppInfo) -> Dict[str, Any]:
    if not app.repo:
        return {"error": "Kein Repository in app.toml eingetragen."}
    try:
        with _open(API % app.repo, "application/vnd.github+json") as r:
            d = json.loads(r.read(2_000_000).decode("utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return {"error": "Die Suche war nicht möglich (%s)." % type(e).__name__}
    tag = str(d.get("tag_name") or "").lstrip("v")
    if not re.match(r"^\d+\.\d+\.\d+\Z", tag):
        return {"error": "Unbekanntes Versionsformat im Release."}
    assets = {str(a.get("name")): str(a.get("browser_download_url")) for a in d.get("assets") or [] if str(a.get("browser_download_url", "")).startswith("https://")}
    return {"current": app.version, "latest": tag, "newer": vcmp(tag, app.version) > 0, "notes": str(d.get("body") or "")[:20000],
            "page": str(d.get("html_url") or ""), "assets": assets}


def _sums(text: str) -> Dict[str, str]:
    out = {}
    for ln in text.splitlines():
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(\S+)\s*$", ln.strip())
        if m:
            out[m.group(2)] = m.group(1).lower()
    return out


def download_verified(info: Dict[str, Any], name: str, target_dir: Optional[str] = None, verify_sig=None) -> str:
    """verify_sig(data: bytes, sig_text: str) -> bool (optional, z. B. lizenz.signatur.verify mit Zweck 'release')."""
    assets = info.get("assets") or {}
    if name not in assets or "SHA256SUMS.txt" not in assets:
        raise UpdateError("Im Release fehlt die Datei oder die Prüfsummenliste.")
    with _open(assets["SHA256SUMS.txt"]) as r:
        want = _sums(r.read(200_000).decode("utf-8", "replace")).get(name)
    if not want:
        raise UpdateError("Für %s steht keine Prüfsumme in SHA256SUMS.txt." % name)
    h = hashlib.sha256()
    fd, path = tempfile.mkstemp(prefix="update-", suffix="-" + re.sub(r"[^\w.-]", "_", name), dir=target_dir)
    total = 0
    try:
        with os.fdopen(fd, "wb") as fh, _open(assets[name]) as r:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise UpdateError("Die Datei ist zu groß.")
                h.update(chunk)
                fh.write(chunk)
        if h.hexdigest() != want:
            raise UpdateError("Die Prüfsumme stimmt nicht. Die Datei wird nicht verwendet.")
        if verify_sig is not None:
            sig_url = assets.get(name + ".sig")
            if not sig_url:
                raise UpdateError("Die Unterschrift (.sig) fehlt.")
            with _open(sig_url) as r:
                sig = r.read(2000).decode("ascii", "replace")
            with open(path, "rb") as fh:
                if not verify_sig(fh.read(), sig):
                    raise UpdateError("Die Unterschrift ist ungültig.")
        return path
    except BaseException:
        try:
            os.remove(path)
        except OSError:
            pass
        raise


def run_setup(path: str) -> None:
    if os.name != "nt" or not path.lower().endswith(".exe"):
        raise UpdateError("Das Setup lässt sich nur unter Windows starten.")
    subprocess.Popen([path, "/SILENT", "/NORESTART"], close_fds=True)
