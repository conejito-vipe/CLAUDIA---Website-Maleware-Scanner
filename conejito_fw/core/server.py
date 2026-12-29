"""Lokaler Server für die Web-Oberfläche (nur 127.0.0.1), mit den Schutzmaßnahmen aus CLAUDIA:

- Einmal-Startschlüssel: Das Fenster öffnet /?k=<Schlüssel> (zufällig, 2 Minuten gültig, nur einmal). Der Server tauscht ihn gegen ein
  Sitzungs-Cookie (HttpOnly, SameSite=Strict) und leitet auf / um. Der Schlüssel steht nie in einer Seite, einer Datei oder der Ausgabe.
- Host- und Origin-Prüfung gegen DNS-Rebinding und fremde Webseiten.
- Jede API-Anfrage braucht Sitzung UND den Kopf X-App: 1 (den eine fremde Seite ohne CORS-Freigabe nicht setzen kann).
- LocalServer(..., secret_header=True) (für neue Programme empfohlen): Statt "1" muss im Kopf ein zufälliges Sitzungsgeheimnis stehen. Cookies gelten
  im Browser für alle Ports von 127.0.0.1; ein anderes lokales Programm könnte das Cookie also bekommen. Das Geheimnis kommt im Adress-Fragment
  (#t=...), das der Browser nie an einen Server schickt; fw.js nimmt es selbst entgegen. Eigene fetch-Aufrufe des Programms müssen fwHeaders() verwenden.
- Größengrenze für JSON-Anfragen, Zeitlimit für hängende Verbindungen, keine Ausgabe von Stacktraces an den Browser.
- /api/ping (Lebenszeichen der Seite, ?v=hidden bei verdecktem Fenster) für den Wächter (instance.Watchdog).

Das Programm registriert seine Wege: srv.route("GET", "/api/init", fn) mit fn(query, body) -> dict (oder ApiError werfen)."""
from __future__ import annotations

import json
import os
import secrets
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

COOKIE = "fwsid"
HEADER = "X-App"
MAX_JSON = 1_000_000
KEY_TTL = 120

Route = Callable[[Dict[str, List[str]], Dict[str, Any]], Any]


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400, **extra: Any):
        super().__init__(message)
        self.status, self.extra = status, extra


class Handler(BaseHTTPRequestHandler):
    server_version = "local"
    protocol_version = "HTTP/1.0"
    timeout = 60

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    # ---------------------------------------------------------------- Schutz
    def _guard(self) -> bool:
        port = self.server.server_address[1]
        allowed = {"127.0.0.1:%d" % port, "localhost:%d" % port}
        if (self.headers.get("Host") or "").lower() not in allowed:
            self._send(403, b"Forbidden", "text/plain")
            return False
        origin = self.headers.get("Origin")
        if origin and origin.lower() not in {"http://" + a for a in allowed}:
            self._send(403, b"Forbidden", "text/plain")
            return False
        return True

    def _cookie(self) -> str:
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE:
                return v
        return ""

    def _api_ok(self) -> bool:
        return self.server.api_valid(self._cookie(), self.headers.get(HEADER) or "")              # type: ignore[attr-defined]

    # ---------------------------------------------------------------- Antworten
    def _send(self, code: int, body: bytes, ctype: str, extra: Optional[Dict[str, str]] = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj: Any, code: int = 200) -> None:
        obj = self.server.translate(obj)                                                     # type: ignore[attr-defined]
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    # ---------------------------------------------------------------- Wege
    def do_GET(self) -> None:  # noqa: N802
        if not self._guard():
            return
        srv = self.server
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            key = (parse_qs(u.query).get("k") or [""])[0]
            if key:
                sid = srv.redeem(key)                                                        # type: ignore[attr-defined]
                if not sid:
                    return self._send(403, srv.locked_page(), "text/html; charset=utf-8")   # type: ignore[attr-defined]
                to = "/#t=" + srv.token_of(sid) if srv.secret_header else "/"                  # type: ignore[attr-defined]
                return self._send(302, b"", "text/plain", {"Location": to, "Set-Cookie": "%s=%s; Path=/; HttpOnly; SameSite=Strict" % (COOKIE, sid)})
            if not srv.session_valid(self._cookie()):                                       # type: ignore[attr-defined]
                return self._send(403, srv.locked_page(), "text/html; charset=utf-8")       # type: ignore[attr-defined]
            srv.page_loaded.set()                                                            # type: ignore[attr-defined]
            return self._send(200, srv.index_html(), "text/html; charset=utf-8")            # type: ignore[attr-defined]
        static = srv.static_file(u.path)                                                     # type: ignore[attr-defined]
        if static:
            return self._send(200, static[0], static[1])
        if u.path.startswith("/api/"):
            return self._api("GET", u.path, parse_qs(u.query), {})
        self._send(404, b"Not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        if not self._guard():
            return
        u = urlparse(self.path)
        if not self._api_ok():
            return self._json({"error": "Nicht autorisiert."}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0 or n > MAX_JSON:
                return self._json({"error": "Anfrage zu groß."}, 413)
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            if not isinstance(body, dict):
                raise ValueError
        except (ValueError, OSError):
            return self._json({"error": "Ungültige Anfrage."}, 400)
        self._api("POST", u.path, {}, body)

    def _api(self, method: str, path: str, q: Dict[str, List[str]], body: Dict[str, Any]) -> None:
        srv = self.server
        if not self._api_ok():
            return self._json({"error": "Nicht autorisiert."}, 403)
        if method == "GET" and path == "/api/ping":
            srv.ping((q.get("v") or [""])[0] == "hidden")                                  # type: ignore[attr-defined]
            return self._json({"ok": True})
        fn = srv.routes.get((method, path))                                                  # type: ignore[attr-defined]
        if fn is None:
            return self._json({"error": "Unbekannter Weg."}, 404)
        try:
            return self._json(fn(q, body))
        except ApiError as e:
            return self._json(dict({"error": str(e)}, **e.extra), e.status)
        except Exception as e:                                                               # noqa: BLE001  (kein Stacktrace an den Browser)
            import traceback
            traceback.print_exc()
            return self._json({"error": "Interner Fehler (%s). Details stehen im Programmprotokoll." % type(e).__name__}, 500)


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, web_dir: str, port: int = 0, static: Optional[Dict[str, Tuple[str, str]]] = None,
                 translate: Optional[Callable[[Any], Any]] = None, secret_header: bool = False):
        super().__init__(("127.0.0.1", port), Handler)
        self.web_dir = web_dir
        self.static = dict(static or {})                 # Weg -> (Datei im web_dir, Content-Type)
        self.routes: Dict[Tuple[str, str], Route] = {}
        self.translate = translate or (lambda o: o)
        self._keys: Dict[str, float] = {}
        self.secret_header = bool(secret_header)
        self._sessions: Dict[str, str] = {}               # Sitzungs-Cookie -> Wert, den der Kopf X-App haben muss
        self._lock = threading.Lock()
        self.last_ping = time.monotonic()
        self.page_hidden = False
        self.page_loaded = threading.Event()
        self.on_stop: List[Callable[[], None]] = []

    @property
    def url(self) -> str:
        return "http://127.0.0.1:%d/" % self.server_address[1]

    def route(self, method: str, path: str, fn: Route) -> None:
        if not path.startswith("/api/") or path == "/api/ping":
            raise ValueError("Wege beginnen mit /api/ (außer /api/ping).")
        self.routes[(method.upper(), path)] = fn

    def handle_error(self, request: Any, client_address: Any) -> None:
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError, socket.timeout)):
            return
        super().handle_error(request, client_address)

    # --- Zugang
    def new_key(self) -> str:
        key = secrets.token_urlsafe(24)
        with self._lock:
            now = time.monotonic()
            self._keys = {k: t for k, t in self._keys.items() if now - t < KEY_TTL}
            self._keys[key] = now
        return key

    def entry_url(self) -> str:
        return self.url + "?k=" + self.new_key()

    def redeem(self, key: str) -> str:
        with self._lock:
            t = self._keys.pop(key, None)
            if t is None or time.monotonic() - t > KEY_TTL:
                return ""
            sid = secrets.token_urlsafe(24)
            self._sessions[sid] = secrets.token_urlsafe(24) if self.secret_header else "1"
            for old in list(self._sessions)[:-4]:
                del self._sessions[old]
            return sid

    def token_of(self, sid: str) -> str:
        with self._lock:
            return self._sessions.get(sid, "")

    def api_valid(self, sid: str, token: str) -> bool:
        want = self.token_of(sid) if self.session_valid(sid) else ""
        return bool(want) and secrets.compare_digest(want.encode("utf-8"), token.encode("utf-8", "replace"))

    def session_valid(self, sid: str) -> bool:
        with self._lock:
            return any(secrets.compare_digest(sid, s) for s in self._sessions) if sid else False

    def ping(self, hidden: bool = False) -> None:
        self.last_ping = time.monotonic()
        self.page_hidden = bool(hidden)

    # --- Inhalte
    def index_html(self) -> bytes:
        with open(os.path.join(self.web_dir, "index.html"), "rb") as fh:
            return fh.read()

    def static_file(self, path: str) -> Optional[Tuple[bytes, str]]:
        hit = self.static.get(path)
        if not hit:
            return None
        name, ctype = hit
        if os.path.basename(name) != name:                 # nur Dateien direkt im web_dir
            return None
        with open(os.path.join(self.web_dir, name), "rb") as fh:
            return fh.read(), ctype

    def locked_page(self) -> bytes:
        return ("<!doctype html><meta charset=utf-8><title>Gesperrt</title><body style='font:16px system-ui;margin:12vh auto;max-width:34rem'>"
                "<h1>Bitte über das Programmfenster öffnen</h1><p>Diese Oberfläche lässt sich nur aus dem eigenen Fenster bedienen.</p>").encode("utf-8")

    def stop(self) -> None:
        for cb in list(self.on_stop):
            try:
                cb()
            except Exception:                              # noqa: BLE001
                pass
        threading.Thread(target=self.shutdown, daemon=True).start()
