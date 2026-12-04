"""Nutzerverwaltung (optional, nur wo ein Programm Konten braucht, z. B. CONEJITO Administration mit mehreren Bearbeitern).

Speicher: JSON-Datei im Roaming-Ordner (nutzer.json), Passwörter nur als scrypt-Hash mit Salz (nie im Klartext, nie exportiert).
Rollen: 'admin' (alles, Nutzer verwalten), 'bearbeiter', 'lesen'. Der erste angelegte Nutzer ist admin. Sperre nach 5 Fehlversuchen für 15 Minuten.
Sitzungen hält der lokale Server (core.server); dieses Modul prüft nur Anmeldung und Rechte."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from typing import Any, Dict, List, Optional

ROLLEN = ("admin", "bearbeiter", "lesen")
NAME_RE = re.compile(r"^[A-Za-z0-9._@-]{2,60}\Z")
MIN_PW = 10
MAX_FAILS = 5
LOCK_SECONDS = 15 * 60
FILE = "nutzer.json"
_N, _R, _P = 2 ** 14, 8, 1


class NutzerError(ValueError):
    pass


def _hash(pw: str, salt: bytes) -> str:
    return base64.b64encode(hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32)).decode("ascii")


class Nutzer:
    def __init__(self, base: str):
        self.path = os.path.join(base, FILE)
        self.data: Dict[str, Any] = {"v": 1, "users": {}}
        try:
            with open(self.path, encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict) and isinstance(d.get("users"), dict):
                self.data = d
        except (OSError, ValueError):
            pass

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def liste(self) -> List[Dict[str, Any]]:
        return [{"name": n, "rolle": u["rolle"], "aktiv": u.get("aktiv", True)} for n, u in sorted(self.data["users"].items())]

    def anlegen(self, name: str, pw: str, rolle: str = "bearbeiter") -> None:
        if not NAME_RE.match(name or ""):
            raise NutzerError("Ungültiger Name.")
        if name in self.data["users"]:
            raise NutzerError("Den Namen gibt es schon.")
        if len(pw or "") < MIN_PW:
            raise NutzerError("Das Passwort braucht mindestens %d Zeichen." % MIN_PW)
        if rolle not in ROLLEN:
            raise NutzerError("Unbekannte Rolle.")
        if not self.data["users"]:
            rolle = "admin"
        salt = secrets.token_bytes(16)
        self.data["users"][name] = {"rolle": rolle, "salt": base64.b64encode(salt).decode("ascii"), "hash": _hash(pw, salt), "aktiv": True,
                                    "fails": 0, "locked_until": 0}
        self._save()

    def anmelden(self, name: str, pw: str, now: Optional[float] = None) -> Optional[Dict[str, Any]]:
        now = now or time.time()
        u = self.data["users"].get(name)
        if not u or not u.get("aktiv", True):
            _hash(pw or "x", b"0" * 16)            # gleiche Rechenzeit, verrät nicht, ob es den Namen gibt
            return None
        if u.get("locked_until", 0) > now:
            return None
        ok = hmac.compare_digest(_hash(pw or "", base64.b64decode(u["salt"])), u["hash"])
        if ok:
            u["fails"], u["locked_until"] = 0, 0
        else:
            u["fails"] = u.get("fails", 0) + 1
            if u["fails"] >= MAX_FAILS:
                u["locked_until"], u["fails"] = now + LOCK_SECONDS, 0
        self._save()
        return {"name": name, "rolle": u["rolle"]} if ok else None

    def darf(self, rolle: str, recht: str) -> bool:
        stufe = {"lesen": 0, "bearbeiter": 1, "admin": 2}
        noetig = {"lesen": 0, "bearbeiten": 1, "verwalten": 2}
        return stufe.get(rolle, -1) >= noetig.get(recht, 99)

    def entfernen(self, name: str) -> None:
        if name not in self.data["users"]:
            raise NutzerError("Unbekannter Nutzer.")
        if self.data["users"][name]["rolle"] == "admin" and sum(1 for u in self.data["users"].values() if u["rolle"] == "admin") == 1:
            raise NutzerError("Der letzte Administrator kann nicht entfernt werden.")
        del self.data["users"][name]
        self._save()
