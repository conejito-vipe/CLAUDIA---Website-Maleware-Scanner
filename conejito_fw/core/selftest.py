"""Selbsttest wie in CONEJITO: Umgebung prüfen und den lokalen Server in einem Wegwerf-Ordner wirklich starten.

Aufruf im Programm:  prog --selftest  -> selftest.run(app, package_dir, make_server=..., checks=[...])
Ausgabe: lesbare Zeilen, am Ende "SELFTEST OK <Version>" und Exit-Code 0, sonst 1. Der Release-Workflow bricht bei Code != 0 ab.
Geprüft wird: Python, Pflicht-Bausteine, Programmdaten (app.resources), Codezeilen (loc.json), Schreibrechte der Ordner, Server-Probe
(Startseite mit Startschlüssel, alle statischen Dateien, init-API) und zusätzliche Prüfungen des Programms. Nichts wird in die echten
Ordner geschrieben außer einer Probe-Datei, die sofort wieder gelöscht wird; es gibt keine Verbindung nach außen."""
from __future__ import annotations

import http.cookiejar
import json
import os
import platform
import shutil
import tempfile
import threading
import urllib.request
from typing import Any, Callable, Iterable, List, Optional, Tuple

from ..app import AppInfo, frozen
from . import loc, paths

Check = Callable[[], Tuple[bool, str]]


def resources_missing(package_dir: str, resources: Iterable[str]) -> List[str]:
    return [r for r in resources if not os.path.isfile(os.path.join(package_dir, *r.split("/")))]


def writable(folder: str) -> Tuple[bool, str]:
    try:
        os.makedirs(folder, exist_ok=True)
        probe = os.path.join(folder, ".schreibtest")
        with open(probe, "w") as fh:
            fh.write("x")
        os.remove(probe)
        return True, "%s (beschreibbar)" % folder
    except OSError as e:
        return False, "%s NICHT beschreibbar: %s" % (folder, e)


def server_probe(app: AppInfo, make_server: Callable[[str], Any], static: Iterable[str], init_path: str = "api/init",
                 header: Tuple[str, str] = ("X-App", "1")) -> Tuple[bool, str]:
    """make_server(tmp_dir) -> Server mit .url (endet auf /), .entry_url(), serve_forever, shutdown, server_close."""
    tmp = tempfile.mkdtemp(prefix="%s-selbsttest-" % app.slug)
    keys = ["HOME", "NO_UPDATE_CHECK"]
    pre = app.env_prefix or app.slug.upper()
    keep = {k: os.environ.get("%s_%s" % (pre, k)) for k in keys}
    os.environ["%s_HOME" % pre] = tmp
    os.environ["%s_NO_UPDATE_CHECK" % pre] = "1"
    srv = None
    try:
        srv = make_server(tmp)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        first = op.open(srv.entry_url(), timeout=10)
        if first.status != 200:
            return False, "Startseite antwortet nicht"
        token = first.geturl().partition("#t=")[2]                 # Sitzungsgeheimnis (server.LocalServer mit secret_header)
        static = list(static)
        for p in static:
            if op.open(srv.url + p.lstrip("/"), timeout=10).status != 200:
                return False, "%s fehlt" % p
        req = urllib.request.Request(srv.url + init_path, headers={header[0]: token or header[1]})
        init = json.loads(op.open(req, timeout=20).read().decode("utf-8"))
        if str(init.get("version")) != app.version:
            return False, "init-API meldet Version %s statt %s" % (init.get("version"), app.version)
        return True, "Startseite, %d Dateien und init-API antworten" % len(static)
    except Exception as e:                                       # noqa: BLE001  (Selbsttest meldet, statt abzustürzen)
        return False, "FEHLER (%s: %s)" % (type(e).__name__, str(e)[:120])
    finally:
        if srv is not None:
            for fn in ("shutdown", "server_close"):
                try:
                    getattr(srv, fn)()
                except Exception:                                # noqa: BLE001
                    pass
        for k, v in keep.items():
            key = "%s_%s" % (pre, k)
            if v is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = v
        shutil.rmtree(tmp, ignore_errors=True)


def run(app: AppInfo, package_dir: str, modules: Iterable[str] = (), probe: Optional[Check] = None, checks: Iterable[Tuple[str, Check]] = (),
        out: Callable[[str], None] = print) -> int:
    ok = True
    out("%s %s" % (app.name, app.version))
    out("Python:      %s (%s)" % (platform.python_version(), platform.system()))
    for m in modules:
        try:
            mod = __import__(m)
            out("%-12s %s" % (m + ":", getattr(mod, "__version__", "vorhanden")))
        except ImportError:
            out("%-12s FEHLT" % (m + ":"))
            ok = False
    if frozen():
        out("Fassung:     einzelne Programmdatei")
    miss = resources_missing(package_dir, app.resources)
    out("Programmdaten: %s" % ("vollständig" if not miss else "FEHLEN: " + ", ".join(miss)))
    ok = ok and not miss
    n = loc.read(package_dir)
    out("Codezeilen:  %s" % (n if n else "FEHLT (loc.json, wird beim Bauen gezählt)"))
    ok = ok and n > 0
    for label, d in (("Einstellungen", paths.roaming_dir(app)), ("Lokal", paths.local_dir(app))):
        w, msg = writable(d)
        out("%-12s %s" % (label + ":", msg))
        ok = ok and w
    if probe is not None:
        p_ok, msg = probe()
        out("Oberfläche:  %s" % msg)
        ok = ok and p_ok
    for label, fn in checks:
        try:
            c_ok, msg = fn()
        except Exception as e:                                   # noqa: BLE001
            c_ok, msg = False, "FEHLER (%s)" % type(e).__name__
        out("%-12s %s" % (label + ":", msg))
        ok = ok and c_ok
    out("Ergebnis:    %s" % ("alles in Ordnung" if ok else "Es gibt Probleme (siehe oben)"))
    if ok:
        out("SELFTEST OK %s" % app.version)
    return 0 if ok else 1
