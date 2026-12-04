"""Technik der Schlüsseldatei (aus CLAUDIA lizenz.py, für alle Programme): offline prüfbar, digital signiert (Ed25519), ohne Netz und ohne Nutzerdaten.

Aufbau:  <PRÄFIX>.<Angaben als base64url>.<Unterschrift als base64url>   (z. B. CL1. für CLAUDIA)
Angaben (JSON): {"v":1, "kid": Schlüssel-ID, "id": Lizenz-ID, "name": Lizenznehmer, "art": Art, "bis": "JJJJ-MM-TT",
                 "bereiche": "alle" | [Bereich, ...], "plaetze": Zahl (optional)}

Im Programm steht nur der ÖFFENTLICHE Schlüssel (Prüfen ja, Erzeugen nein). Erzeugt wird mit tools/schluessel_werkzeug.py und dem privaten
Schlüssel, der nur beim Autor liegt. Der Schalter: Lizenzmodell.gesperrt nennt Bereiche, die ohne gültigen Schlüssel gesperrt sind;
Standard leer = nichts gesperrt. immer_frei ist nie sperrbar (z. B. die Prüfung selbst, Hilfe, Update, Rückweg)."""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, Optional, Tuple

MAX_KEY_LEN = 4000
WARN_DAYS = 30
ARTEN = ("gewerblich", "gemeinnuetzig", "behoerde", "privat", "test")
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}\Z")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
_PREFIX_RE = re.compile(r"^[A-Z]{1,6}\d\Z")


def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64d(text: str) -> bytes:
    if not re.match(r"^[A-Za-z0-9_-]*\Z", text):
        raise ValueError("Zeichen")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _pubkey(b64: str):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    raw = base64.b64decode(b64)
    if len(raw) != 32:
        raise ValueError("Länge")
    return Ed25519PublicKey.from_public_bytes(raw)


@dataclass
class Lizenzmodell:
    prefix: str = "CL1"
    datei: str = "lizenz.txt"
    public_keys: Dict[str, str] = field(default_factory=dict)        # Schlüssel-ID -> 32 Byte base64 (öffentlich)
    revoked: Tuple[str, ...] = ()                                    # gesperrte Lizenz-IDs
    bereiche: Dict[str, str] = field(default_factory=dict)           # sperrbare Bereiche (Name -> Anzeigetext)
    gesperrt: Tuple[str, ...] = ()                                   # ohne Lizenz gesperrt (Standard: nichts)
    immer_frei: Tuple[str, ...] = ("pruefung", "verbindung", "hilfe", "sprache", "update", "lizenz", "beenden")

    def __post_init__(self) -> None:
        if not _PREFIX_RE.match(self.prefix):
            raise ValueError("Präfix wie CL1 (Großbuchstaben plus Ziffer).")
        if os.path.basename(self.datei) != self.datei:
            raise ValueError("Dateiname ohne Ordner.")

    # ------------------------------------------------------------ Prüfen
    def parse(self, key: Any, today: Optional[date] = None) -> Dict[str, Any]:
        """Immer ein Wörterbuch, nie eine Ausnahme. valid=True nur bei echter Unterschrift, bekannter ID, nicht gesperrt, nicht abgelaufen."""
        bad = lambda reason: {"valid": False, "reason": reason}          # noqa: E731
        if not isinstance(key, str):
            return bad("kein Text")
        key = "".join(key.split())
        if not key or len(key) > MAX_KEY_LEN:
            return bad("leer oder zu lang")
        parts = key.split(".")
        if len(parts) != 3 or parts[0] != self.prefix:
            return bad("Format")
        try:
            body, sig = b64d(parts[1]), b64d(parts[2])
            data = json.loads(body.decode("utf-8"))
        except (ValueError, binascii.Error, UnicodeDecodeError, RecursionError):
            return bad("Format")
        if not isinstance(data, dict):
            return bad("Format")
        kid = data.get("kid")
        if not isinstance(kid, str) or kid not in self.public_keys:
            return bad("unbekannter Schlüssel")
        try:
            _pubkey(self.public_keys[kid]).verify(sig, self.message(body))
        except Exception:                                               # noqa: BLE001
            return bad("Unterschrift ungültig")
        lid, name, art, bis, areas = data.get("id"), data.get("name"), data.get("art"), data.get("bis"), data.get("bereiche", "alle")
        if not (isinstance(lid, str) and _ID_RE.match(lid) and isinstance(name, str) and 0 < len(name) <= 120 and art in ARTEN
                and isinstance(bis, str) and _DATE_RE.match(bis)):
            return bad("Angaben unvollständig")
        if areas != "alle" and not (isinstance(areas, list) and all(isinstance(b, str) and b in self.bereiche for b in areas)):
            return bad("Angaben unvollständig")
        try:
            until = date.fromisoformat(bis)
        except ValueError:
            return bad("Angaben unvollständig")
        days_left = (until - (today or date.today())).days
        out = {"valid": True, "reason": "", "id": lid, "name": re.sub(r"[\x00-\x1f\x7f]", "", name), "art": art, "until": bis, "days_left": days_left,
               "expired": days_left < 0, "areas": "alle" if areas == "alle" else list(areas),
               "seats": data.get("plaetze") if isinstance(data.get("plaetze"), int) and not isinstance(data.get("plaetze"), bool) else 0}
        if lid in self.revoked:
            out.update(valid=False, reason="gesperrt")
        elif days_left < 0:
            out.update(valid=False, reason="abgelaufen")
        return out

    def message(self, body: bytes) -> bytes:
        """Unterschrieben werden Präfix und Angaben: ein Schlüssel eines anderen Programms (anderes Präfix) gilt nie."""
        return self.prefix.encode("ascii") + b"\n" + body

    # ------------------------------------------------------------ Datei
    def load(self, base: str) -> str:
        try:
            with open(os.path.join(base, self.datei), encoding="utf-8") as fh:
                return fh.read(MAX_KEY_LEN + 10).strip()
        except OSError:
            return ""

    def store(self, base: str, key: str) -> Dict[str, Any]:
        res = self.parse(key)
        if res["valid"] or res.get("reason") == "abgelaufen":
            os.makedirs(base, exist_ok=True)
            tmp = os.path.join(base, self.datei + ".tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write("".join(str(key).split()))
            os.replace(tmp, os.path.join(base, self.datei))
        return res

    def remove(self, base: str) -> bool:
        try:
            os.remove(os.path.join(base, self.datei))
            return True
        except OSError:
            return False

    def state(self, base: str, today: Optional[date] = None) -> Dict[str, Any]:
        key = self.load(base)
        res = self.parse(key, today) if key else {"valid": False, "reason": ""}
        covered = list(self.bereiche) if res.get("valid") and res.get("areas") == "alle" else (res.get("areas") or []) if res.get("valid") else []
        blocked = [b for b in self.gesperrt if b not in covered]
        return dict(res, has_key=bool(key), blocked=blocked, blocked_text=[self.bereiche.get(b, b) for b in blocked],
                    warn_expiry=bool(res.get("valid") and res["days_left"] <= WARN_DAYS), public_key_set=bool(self.public_keys),
                    bereiche=dict(self.bereiche), gesperrt_ohne_lizenz=list(self.gesperrt))

    def frei(self, base: str, area: str) -> bool:
        if area in self.immer_frei or area not in self.gesperrt:
            return True
        return area not in self.state(base)["blocked"]


def sign(modell: Lizenzmodell, private_key, data: Dict[str, Any]) -> str:
    """Schlüssel erzeugen (nur im Werkzeug des Autors, mit dem privaten Schlüssel)."""
    body = json.dumps(dict(data, v=1), ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return "%s.%s.%s" % (modell.prefix, b64e(body), b64e(private_key.sign(modell.message(body))))
