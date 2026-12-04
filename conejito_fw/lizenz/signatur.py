"""Digitale Unterschrift (Ed25519) für heruntergeladene Dateien, an einen Zweck gebunden (aus CLAUDIA signatur.py).

Format: <PRÄFIX>.<Schlüssel-ID>.<Unterschrift base64url>. Unterschrieben wird "<MARKE>\\n<Zweck>\\n<Daten>": eine Unterschrift für einen Zweck
(z. B. 'release') gilt nie für einen anderen. Ohne eingetragenen öffentlichen Schlüssel ist die Prüfung nicht aktiv (aktiv() = False)."""
from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass, field
from typing import Dict, Tuple

_KID_RE = re.compile(r"^[A-Za-z0-9_-]{1,20}\Z")
MAX_SIG_LEN = 400


@dataclass
class Signatur:
    marke: str = "FW-SIG1"
    prefix: str = "CS1"
    zwecke: Tuple[str, ...] = ("release", "wissen")
    public_keys: Dict[str, str] = field(default_factory=dict)

    def aktiv(self) -> bool:
        return bool(self.public_keys)

    def message(self, zweck: str, data: bytes) -> bytes:
        return self.marke.encode("ascii") + b"\n" + zweck.encode("ascii") + b"\n" + data

    def verify(self, zweck: str, data: bytes, sig_text) -> bool:
        try:
            if zweck not in self.zwecke or not isinstance(data, (bytes, bytearray)) or isinstance(sig_text, bool):
                return False
            if isinstance(sig_text, (bytes, bytearray)):
                sig_text = bytes(sig_text).decode("ascii")
            if not isinstance(sig_text, str):
                return False
            sig_text = "".join(sig_text.split())
            if not sig_text or len(sig_text) > MAX_SIG_LEN:
                return False
            parts = sig_text.split(".")
            if len(parts) != 3 or parts[0] != self.prefix or not _KID_RE.match(parts[1]) or parts[1] not in self.public_keys:
                return False
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            raw = base64.b64decode(self.public_keys[parts[1]])
            if len(raw) != 32:
                return False
            sig = base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4))
            Ed25519PublicKey.from_public_bytes(raw).verify(sig, self.message(zweck, bytes(data)))
            return True
        except (ValueError, binascii.Error, UnicodeError, TypeError, KeyError):
            return False
        except Exception:                                                 # noqa: BLE001  (InvalidSignature u. a.: im Zweifel nein)
            return False

    def sign(self, private_key, kid: str, zweck: str, data: bytes) -> str:
        sig = private_key.sign(self.message(zweck, data))
        return "%s.%s.%s" % (self.prefix, kid, base64.urlsafe_b64encode(sig).decode("ascii").rstrip("="))
