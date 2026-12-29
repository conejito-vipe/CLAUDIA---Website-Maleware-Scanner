"""Kleine Hilfsfunktionen (Quoting, Versionen, Maskierung, Hosts)."""
from __future__ import annotations

import re
import shlex
import xml.etree.ElementTree as ET
from typing import Any, Iterable, List, Optional, Tuple


def sq(value: str) -> str:
    """Shell-sicheres Quoting für Linux-Befehle auf dem Server."""
    return shlex.quote(value)


def parse_xml(text, max_len: int = 3_000_000) -> Optional[ET.Element]:
    """Fremdes XML (Update-Listen, Manifeste) sicher lesen: einheitlich für alle Stellen.
    Kein Text, zu lang, mit DOCTYPE/ENTITY (Entity-Bombe) oder kaputt -> None, nie eine Ausnahme."""
    if isinstance(text, (bytes, bytearray)):
        try:
            text = bytes(text).decode("utf-8")
        except UnicodeDecodeError:
            return None
    if not isinstance(text, str) or not text.strip() or len(text) > max_len:
        return None
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        return None
    try:
        return ET.fromstring(text)
    except (ET.ParseError, ValueError, RecursionError):
        return None


def digits(value) -> bool:
    """True nur für echte ASCII-Ziffern (str.isdigit() lässt auch '²' oder arabische Ziffern durch, int() scheitert dann)."""
    return isinstance(value, str) and bool(value) and value.isascii() and value.isdigit()


# ---------------------------------------------------------------- Versionen
def vtuple(version: str) -> Tuple[int, ...]:
    """'2.9.99.7' -> (2, 9, 99, 7). Nicht-numerische Zusätze werden ignoriert."""
    if not version:
        return tuple()
    m = re.match(r"\s*[vV]?(\d+(?:\.\d+)*)", str(version))
    if not m:
        return tuple()
    return tuple(int(p) for p in m.group(1).split(".")[:6])


def vcmp(a: str, b: str) -> int:
    """-1 / 0 / 1 wie cmp. Fehlende Stellen zählen als 0."""
    ta, tb = vtuple(a), vtuple(b)
    n = max(len(ta), len(tb))
    ta = ta + (0,) * (n - len(ta))
    tb = tb + (0,) * (n - len(tb))
    return (ta > tb) - (ta < tb)


# ---------------------------------------------------------------- Maskierung
# Erkannt werden Zugangsdaten an ihrem NAMEN, in allen Schreibweisen der unterstützten Systeme: $name = '...', const NAME = '...', define('NAME', '...'),
# 'name' => '...', ['name'] = '...', NAME=... (.env), name: ... (yaml) und benutzer:passwort@ in Adressen. Die Muster sind so gebaut, dass sie
# höchstens begrenzt zurückspringen (Laufzeit linear, auch bei nicht geschlossenen Anführungszeichen); ein offener Wert wird bis zum Zeilenende geschwärzt.
_SECRET_NAME = (r"(?:[\w.\-]{0,60}?(?:passw(?:or)?d|passphrase|secret|salt|token|api_?key|encryption_?key|private_?key|cookie_?key|auth_?key|logged_in_key|nonce_key|"
                r"(?:server|redis|memcached?)_auth|(?:smtp|ftp|proxy|db|mail|sftp|ssh|redis|auth|user)_?pass)[\w.\-]{0,60}|pass|pwd)")
_USER_NAME = r"(?:user|smtpuser|ftp_user|proxy_user|ftp_root|DB_USER|DB_HOST)"                 # nur bei $name und define(): keine Geheimnisse, aber unkenntlich
# Ein geschlossener Wert darf über mehrere Zeilen gehen (PHP erlaubt das); ein offener endet am Zeilenende.
_VALUE = r"""(?P<q>['"])(?P<v>(?:\\[\s\S]|(?!(?P=q))[^\\]){0,4096}(?=(?P=q))|(?:\\.|(?!(?P=q))[^\\\n])*)(?P<e>(?P=q)?)"""
_VAR_RE = re.compile(r"""(?P<a>(?:\$|\bconst\s{1,9})(?P<n>%s|%s)\s{0,9}=\s{0,9})%s""" % (_SECRET_NAME, _USER_NAME, _VALUE), re.I)
_DEFINE_SECRET_RE = re.compile(r"""(?P<a>\bdefine\s{0,9}\(\s{0,9}['"](?P<n>%s|%s)['"]\s{0,9},\s{0,9}(?:\w{1,60}\s{0,9}\(\s{0,9}['"][^'"\n]{0,200}['"]\s{0,9},\s{0,9})?)%s"""
                               % (_SECRET_NAME, _USER_NAME, _VALUE), re.I)
_ARRAY_RE = re.compile(r"""(?P<a>['"](?P<n>%s)['"]\s{0,9}(?:=>|\]\s{0,9}=)\s{0,9})%s""" % (_SECRET_NAME, _VALUE), re.I)
_ENV_RE = re.compile(r"""(?P<a>^[ \t]{0,40}(?:export[ \t]{1,9})?(?P<n>%s)[ \t]{0,9}(?:=(?!>)|:(?=[ \t]))[ \t]{0,9})(?P<v>(?![ \t'"]|\*\*\*)[^\s#][^\r\n]*)""" % _SECRET_NAME, re.I | re.M)
_ENVQ_RE = re.compile(r"""(?P<a>^[ \t]{0,40}(?:export[ \t]{1,9})?(?P<n>%s)[ \t]{0,9}(?:=(?!>)|:(?=[ \t]))[ \t]{0,9})%s""" % (_SECRET_NAME, _VALUE), re.I | re.M)
_URL_LOGIN_RE = re.compile(r"""(?P<a>://[^\s'"/@:]{0,200}:)(?P<v>[^\s'"/@]{1,400})(?=@)""")
_QUOTED_RES = (_VAR_RE, _DEFINE_SECRET_RE, _ARRAY_RE, _ENVQ_RE)


def mask_secrets(text: str) -> str:
    """Ersetzt Passwörter/Geheimnisse in Konfigurationen (Joomla, WordPress, Drupal, TYPO3, Contao, Shopware, PrestaShop) durch ***.
    Wirkt auf ganze Dateien und auf einzelne Zeilen daraus, auch wenn hinter dem Wert fremder Code angehängt ist."""
    for rx in _QUOTED_RES:
        text = rx.sub(lambda m: m.group("a") + m.group("q") + ("***" if m.group("v") else "") + m.group("e"), text)
    text = _ENV_RE.sub(lambda m: m.group("a") + "***", text)
    return _URL_LOGIN_RE.sub(lambda m: m.group("a") + "***", text)


_NO_SECRET = {"true", "false", "null", "none", "localhost", "root", "admin", "password", "passwort", "secret", "mysql", "mysqli"}
# Die Werte kommen von einer möglicherweise gehackten Seite: Wer 'eval(' oder 'shell.php' als Passwort einträgt, soll damit keine Funde unkenntlich machen.
_CODE_WORD_RE = re.compile(r"<\?(?:php|=)?|[\w./\-]*\.(?:php\d?|phtml|phar|html?|js|ini|txt|htaccess|ico|png|gif|jpe?g|svg|zip|sh)|\.htaccess|"
                           r"[@$]?_?(?:eval|assert|system|exec|shell_exec|passthru|proc_open|popen|base64_decode|gzinflate|gzuncompress|str_rot13|create_function|"
                           r"preg_replace|call_user_func(?:_array)?|include(?:_once)?|require(?:_once)?|file_(?:put|get)_contents|curl_exec|fsockopen|move_uploaded_file|"
                           r"post|get|request|cookie|server|files|globals|function|webshell|backdoor|malware|schadcode|crit|warn|info|https?|php)[\s(\[:/]*", re.I)


def find_secrets(text: str, extra: Iterable[Any] = ()) -> List[str]:
    """Die Werte der Zugangsdaten aus einer Konfiguration, damit der Bericht sie überall unkenntlich machen kann (längste zuerst).
    Benutzer- und Servernamen sowie sehr kurze oder allgemeine Werte sind nicht dabei: Sie würden den Bericht unleserlich machen."""
    from urllib.parse import unquote
    found = {v for v in extra if isinstance(v, str)}
    for rx in _QUOTED_RES + (_ENV_RE, _URL_LOGIN_RE):
        for m in rx.finditer(text or ""):
            if re.fullmatch(_USER_NAME, m.groupdict().get("n") or "", re.I):
                continue
            v = m.group("v").strip()
            found.update((v, unquote(v), v.replace("\\'", "'").replace('\\"', '"').replace("\\\\", "\\")))
    return sorted((v for v in found if len(v) >= 4 and v.lower() not in _NO_SECRET and not _CODE_WORD_RE.fullmatch(v)), key=lambda v: (-len(v), v))


_IPV4_RE = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
_IPV6_CAND = re.compile(r"(?<![0-9A-Fa-f:])[0-9A-Fa-f:]{3,39}(?![0-9A-Fa-f:])")


def mask_ip(text: str) -> str:
    """Kürzt IP-Adressen (a.b.c.x) - NUR auf Text anwenden, der IP-Adressen enthält (Logs, Aktivitätsprotokoll).

    Versionsnummern wie 2.9.99.7 sehen wie IPv4-Adressen aus und würden sonst verfälscht.
    """
    import ipaddress

    def v4(m):
        if all(int(g) <= 255 for g in m.groups()):
            return "%s.%s.%s.x" % (m.group(1), m.group(2), m.group(3))
        return m.group(0)

    text = _IPV4_RE.sub(v4, text)

    def v6(m):
        cand = m.group(0)
        if ":" not in cand or cand.count(":") < 2:
            return cand
        try:
            ipaddress.IPv6Address(cand)
        except ValueError:
            return cand
        if "::" not in cand and cand.count(":") != 7:
            return cand
        parts = [p for p in cand.split(":") if p != ""]
        return ":".join(parts[:3]) + "::x"
    return _IPV6_CAND.sub(v6, text)


# ---------------------------------------------------------------- Hosts / URLs
_URL_RE = re.compile(r"""(?:https?:)?//([A-Za-z0-9][A-Za-z0-9.\-]{1,100}\.[A-Za-z]{2,24})(?::\d+)?(?=[/\s"'<>)\\?#]|$)""")


def extract_hosts(text: str) -> List[str]:
    """Alle Hostnamen aus URLs im Text (klein geschrieben, ohne Duplikate, Reihenfolge erhalten)."""
    seen, out = set(), []
    for m in _URL_RE.finditer(text or ""):
        h = m.group(1).lower().rstrip(".")
        if h not in seen:
            seen.add(h)
            out.append(h)
    return out


def host_allowed(host: str, allow: Iterable[str]) -> bool:
    host = host.lower()
    for a in allow:
        a = a.strip().lower().lstrip("*.")
        if a and (host == a or host.endswith("." + a)):
            return True
    return False


def split_allow(text: str) -> List[str]:
    return [x.strip().lower() for x in re.split(r"[\s,;]+", text or "") if x.strip()]


# ---------------------------------------------------------------- Formatierung
def human_size(n: float) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0
    return "%.1f GB" % n


def trunc(text: str, n: int = 200) -> str:
    text = (text or "").replace("\r", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


def clean_line(text: str) -> str:
    """Steuerzeichen entfernen, damit nichts die Berichte verfälscht."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "?", text or "")


def safe_name(text: str, fallback: str = "seite") -> str:
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", text or "").strip("._")
    return s[:60] or fallback


# ---------------------------------------------------------------- mysql --batch
def mysql_unescape(field: str) -> Optional[str]:
    """mysql --batch maskiert \\n \\t \\\\ \\0 und gibt NULL als 'NULL' aus."""
    if field == "NULL":
        return None
    if "\\" not in field:
        return field
    out, i = [], 0
    mapping = {"n": "\n", "t": "\t", "\\": "\\", "0": "\0", "r": "\r"}
    while i < len(field):
        c = field[i]
        if c == "\\" and i + 1 < len(field):
            out.append(mapping.get(field[i + 1], field[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


# ---------------------------------------------------------------- Ausgabe in Abschnitte teilen
def split_sections(text: str, marker: str = "@@") -> dict:
    """Teilt eine Ausgabe in Abschnitte, die mit '@@NAME' beginnen. Liefert {name: text}."""
    sections: dict = {}
    cur, buf = None, []
    for line in (text or "").splitlines():
        if line.startswith(marker) and re.match(r"^@@[A-Z0-9_]+\s*\Z", line):
            if cur is not None:
                sections[cur] = "\n".join(buf)
            cur, buf = line[2:].strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        sections[cur] = "\n".join(buf)
    return sections


def lines_of(section: str) -> List[str]:
    return [l for l in (section or "").splitlines() if l.strip()]


def atomic_write(path: str, text: str) -> None:
    """Schreibt erst in eine Nebendatei im selben Ordner und ersetzt dann die Zieldatei in einem Schritt: ein Abbruch mitten im Schreiben lässt keine halbe Datei zurück."""
    import os
    import tempfile
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
