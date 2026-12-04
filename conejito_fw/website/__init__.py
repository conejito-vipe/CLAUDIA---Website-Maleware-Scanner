"""Website eines Programms (Ordner docs/, veröffentlicht über Cloudflare Pages) hinterlegen und bei jedem Release pflegen.

Parameter (app.toml, Abschnitt [website]); fehlende fragt Claude ab (tools/website_setup.py --check zeigt sie):
  url          https-Adresse der Seite, endet auf / (z. B. https://conejito-claudia.pages.dev/)
  logo         Logo, Pfad relativ zum Programm-Ordner (z. B. docs/assets/claudia-logo.png); fehlt es bewusst: ohne_logo = true (dann kein og:image)
  banner       Vorschaubild für soziale Netzwerke (og:image), Pfad relativ zum Programm-Ordner
  projekt      Kennung im Projektwechsler (projekte.json), z. B. "claudia"
  seiten       weitere Seiten für sitemap.xml (relativ zur url), optional
  spiegel      weitere Dateien, die dieselbe Seite als Quelle enthalten (z. B. tools/index.src.html); bekommen Umschalter, CSS-Link und
               Stand-Zeile genauso, optional
  erlaubt      Muster für Stellen, die trotz Inhaltsprüfung erlaubt sind (z. B. Datenlizenzen wie "CC BY 4.0", "Lizenz: ODbL"), optional
  zahlen_text  lesbare Namen der Zahlen für llms.txt, z. B. {jw_checks = "Prüfungen für Joomla und WordPress"}, optional
  betriebssysteme, kategorie  für JSON-LD, wenn die Seite keins hat (Standard "Windows, macOS, Linux", "UtilitiesApplication")
  css          "datei" (Standard: docs/assets/fw-projekte.css) oder "inline" (Stil im <head>, für Seiten, die als eine Datei laufen müssen)
  release_anker  Muster, hinter dem der Release-Block beim ersten Lauf eingefügt wird (Standard: Ende des Abschnitts id="download")
dazu aus dem Hauptteil von app.toml: name, version, repo.

update() ändert nur markierte Stellen und ist beliebig oft wiederholbar:
  <!-- FW:PROJEKTE --> ... <!-- /FW:PROJEKTE -->   Projektwechsler oben (alle Projekte aus projekte.json, aktuelles markiert)
  <!-- FW:META --> ... <!-- /FW:META -->           canonical, og:url, og:image und twitter:image als absolute Adressen
  <!-- FW:RELEASE --> ... <!-- /FW:RELEASE -->     aktuelle Version, Datum, Download-Link, wichtigste Änderungen (aus aenderungen.<sprache>.txt)
  JSON-LD (script id="ld"): softwareVersion, dateModified, downloadUrl
  Zahlen: Regeln (Muster mit einer Gruppe) ersetzen Zahlen in index.html und assets/scripts.js, z. B. "(\\d+) Prüfungen"
  robots.txt (alle Suchmaschinen und KI-Crawler ausdrücklich erlaubt), sitemap.xml (lastmod = heute) und llms.txt (Zusammenfassung für
  Sprachmodelle nach llmstxt.org) werden neu geschrieben.
SEO/LLM: Der META-Block ergänzt fehlende og:title/og:description/og:type/og:site_name/og:locale, twitter:card und meta robots (große
Vorschauen). Fehlt JSON-LD ganz, kommt ein Block FW:LD dazu (SoftwareApplication bzw. WebSite, ohne Preise/"offers"). seo_hints() meldet
Schwächen (Titel, Beschreibung, Sprache, h1, alt-Texte, JSON-LD); release_prepare zeigt sie an.
Fehlen die Marken, werden sie beim ersten Lauf an festen Stellen eingefügt (nach <body>, vor </head>, vor dem Ende des Download-Abschnitts)."""
from __future__ import annotations

import html
import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ("url", "logo", "projekt")         # logo entfällt nur mit ausdrücklichem ohne_logo = true
URL_RE = re.compile(r"^https://[a-z0-9.-]+\.[a-z]{2,}/\Z")
CSS_NAME = "fw-projekte.css"

# Jede Website steht für sich (Framework-Regel): keine Angaben zu Lizenzen (auch geplanten), Preisen, Zahlungen, Pro- oder Admin-Funktionen
# und keine Anbindung an CONEJITO bzw. andere Projekte (außer den Links im Projektumschalter). update() bricht bei einem Fund ab.
FORBIDDEN = [r"freeware", r"kostenlos und", r"free of charge", r"lizenz", r"licen[cs]e", r"rabatt", r"discount", r"paypal", r"\bpreis(e|en)?\b", r"\bprices?\b", r"\bkauf(en)?\b", r"\bbuy\b",
             r"kostenlos(e|er|es)?\s+(programm|windows|malware|version|software|tool|scanner)", r"\bfree\s+(program|windows|malware|version|software|tool|scanner|of charge)",
             r"isAccessibleForFree", r'"offers"\s*:', r"\bpro[- ](version|funktion|feature|edition|plan)", r"admin-funktion", r"admin features?",
             r"conejito[- ]admin(istration)?\b(?![^<]*pages\.dev)", r"an conejito angebunden", r"connected to conejito",
             r"schlüsseldatei", r"key[- ]file", r"privaten? schlüssel", r"private keys?", r"freischalt", r"aktivierungs(schlüssel|code)", r"activation (key|code)",
             r"seriennummer", r"serial (number|key)", r"verwaltungstool", r"admin tool"]


def forbidden_hits(text: str, allowed: Optional[List[str]] = None) -> List[str]:
    """Verbotene Inhalte (ohne den Projektumschalter, dessen Links erlaubt sind, und ohne Stellen aus 'allowed', z. B. Datenlizenzen)."""
    text = re.sub(r"<!-- FW:PROJEKTE -->.*?<!-- /FW:PROJEKTE -->", "", text, flags=re.S)
    for pat in allowed or []:
        text = re.sub(pat, " ", text, flags=re.I)
    hits = []
    for pat in FORBIDDEN:
        m = re.search(pat, text, re.I)
        if m:
            a = max(0, m.start() - 40)
            hits.append("%s: …%s…" % (pat, re.sub(r"\s+", " ", text[a:m.end() + 40])))
    return hits


def projects() -> List[Dict[str, str]]:
    with open(os.path.join(HERE, "projekte.json"), encoding="utf-8") as fh:
        return json.load(fh)["projekte"]


def missing(cfg: Dict[str, Any], app_dir: str = "") -> List[str]:
    """Fehlende oder ungültige Parameter (für die Abfrage)."""
    out = []
    web = cfg.get("website") or {}
    for k in REQUIRED:
        if not web.get(k) and not (k == "logo" and web.get("ohne_logo") is True):
            out.append(k)
    if web.get("url") and not URL_RE.match(str(web["url"])):
        out.append("url (muss https://…/ sein)")
    if web.get("projekt") and web["projekt"] not in {p["id"] for p in projects()}:
        out.append("projekt (unbekannt, erst in projekte.json eintragen)")
    if app_dir:
        for k in ("logo", "banner"):
            if web.get(k) and not os.path.isfile(os.path.join(app_dir, web[k])):
                out.append("%s (Datei fehlt: %s)" % (k, web[k]))
    for k in ("name", "version", "repo"):
        if not cfg.get(k):
            out.append(k)
    return out


def _block(text: str, name: str, content: str, anchor_re: str, after: bool) -> str:
    start, end = "<!-- FW:%s -->" % name, "<!-- /FW:%s -->" % name
    new = "%s\n%s\n%s" % (start, content, end)
    if start in text and end in text:
        a, b = text.index(start), text.index(end) + len(end)
        return text[:a] + new + text[b:]
    m = re.search(anchor_re, text, re.I | re.S)
    if not m:
        raise ValueError("Stelle für %s nicht gefunden (%s)." % (name, anchor_re))
    pos = m.end() if after else m.start()
    return text[:pos] + "\n" + new + "\n" + text[pos:]


def switch_html(current: str) -> str:
    """Projektumschalter wie bei CLAUDIOS: nur die anderen Projekte, nur ihre Namen."""
    links = "".join('<a href="%s">%s</a>' % (html.escape(p["url"]), html.escape(p["name"])) for p in projects() if p["id"] != current)
    return ('<nav class="pswitch" aria-label="Weitere Projekte" data-aria-en="Other projects"><span class="pswitch-label">'
            '<span class="fw-lang fw-lang-de" lang="de">Projekte</span><span class="fw-lang fw-lang-en" lang="en">Projects</span></span>%s</nav>' % links)


SWITCH_CSS = """/* Release-Block */
.fw-release{margin:18px 0 6px;padding:14px 18px;border:1px solid rgba(76,195,255,.25);border-radius:12px;background:rgba(16,40,71,.5)}
.fw-release ul{margin:6px 0 10px 18px;padding:0}
.fw-lang{display:none}
html:not([lang|="en"]) .fw-lang-de, html[lang|="en"] .fw-lang-en{display:block}
/* CONEJITO Framework - Projektumschalter (Aufbau wie CLAUDIOS). Farben aus der Seite: Text erbt, Linien/Fläche aus --line/--panel, sonst neutral. */
.pswitch{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;padding:8px 16px;background:var(--panel,transparent);border-bottom:1px solid var(--line,rgba(127,127,127,.3));font-size:.85rem;color:inherit}
.pswitch-label{margin-right:4px;opacity:.75;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase}
.pswitch-label .fw-lang{display:none}
html:not([lang|="en"]) .pswitch-label .fw-lang-de,html[lang|="en"] .pswitch-label .fw-lang-en{display:inline}
.pswitch a{padding:4px 12px;border:1px solid var(--line,rgba(127,127,127,.35));border-radius:999px;color:inherit;text-decoration:none}
.pswitch a:hover,.pswitch a:focus-visible{border-color:currentColor;outline:2px solid var(--orange-hi,var(--accent,#ff7a1a));outline-offset:2px}
"""


def _release_one(cfg: Dict[str, Any], changes: List[Dict[str, Any]], lang: str) -> str:
    v, repo, name = cfg["version"], cfg["repo"], cfg["name"]
    rel = next((r for r in changes if r.get("version") == v), changes[0] if changes else {"version": v, "date": "", "title": "", "items": []})
    items = "".join("<li>%s</li>" % html.escape(it["title"]) for it in rel.get("items", [])[:8])
    url = "https://github.com/%s/releases/latest" % repo
    return ('<div class="fw-lang fw-lang-%s" lang="%s"><p class="fw-release-v"><strong>%s %s</strong>%s%s</p>%s'
            '<p><a class="btn primary" href="%s" rel="noopener noreferrer">%s</a></p></div>') % (
        lang, lang, html.escape(name), html.escape(v), (" &middot; " + html.escape(rel.get("date", ""))) if rel.get("date") else "",
        (" &middot; " + html.escape(rel.get("title", ""))) if rel.get("title") else "", ("<ul>%s</ul>" % items) if items else "",
        html.escape(url), "Neueste Version herunterladen" if lang == "de" else "Download the latest version")


def release_html(cfg: Dict[str, Any], changes_by_lang: Dict[str, List[Dict[str, Any]]]) -> str:
    """Release-Block in jeder Sprache; sichtbar ist der zur Sprache der Seite (html lang, CSS in SWITCH_CSS)."""
    return '<div class="fw-release" data-fw-version="%s">%s</div>' % (
        html.escape(cfg["version"]), "".join(_release_one(cfg, ch, lg) for lg, ch in changes_by_lang.items()))


AI_CRAWLERS = ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
               "Google-Extended", "Applebot-Extended", "Bingbot", "DuckAssistBot", "CCBot", "meta-externalagent", "MistralAI-User")


def _outside(text: str, name: str) -> str:
    return re.sub(r"<!-- FW:%s -->.*?<!-- /FW:%s -->" % (name, name), "", text, flags=re.S)


def _tag(text: str, attr: str, key: str) -> Optional[str]:
    """Inhalt von <meta attr="key" content="..."> (Reihenfolge der Attribute egal) oder None."""
    for m in re.finditer(r"<meta\b[^>]*>", text, re.I):
        t = m.group(0)
        if re.search(r'\b%s\s*=\s*"%s"' % (attr, re.escape(key)), t, re.I):
            c = re.search(r'\bcontent\s*=\s*"([^"]*)"', t, re.I)
            return html.unescape(c.group(1)) if c else ""
    return None


def page_info(text: str) -> Dict[str, str]:
    """Titel, Beschreibung und Sprache der Seite (für META, JSON-LD und llms.txt)."""
    t = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    lang = re.search(r'<html[^>]*\blang="([^"]+)"', text, re.I)
    return {"title": html.unescape(re.sub(r"\s+", " ", t.group(1)).strip()) if t else "",
            "description": re.sub(r"\s+", " ", _tag(text, "name", "description") or "").strip(),
            "lang": lang.group(1) if lang else ""}


def _meta(web: Dict[str, Any], text: str = "", cfg: Optional[Dict[str, Any]] = None) -> str:
    base = web["url"]
    pic = web.get("banner") or web.get("logo") or ""
    img = base + pic.split("docs/", 1)[-1] if pic else ""
    out = ['<link rel="canonical" href="%s">' % html.escape(base), '<meta property="og:url" content="%s">' % html.escape(base)]
    if img:
        out += ['<meta property="og:image" content="%s">' % html.escape(img), '<meta name="twitter:image" content="%s">' % html.escape(img)]
    rest = _outside(text, "META")                      # nur ergänzen, was die Seite selbst nicht schon hat
    info = page_info(rest)
    name = (cfg or {}).get("name") or ""
    add = [("property", "og:type", "website"), ("property", "og:site_name", name), ("property", "og:title", info["title"]),
           ("property", "og:description", info["description"]), ("property", "og:locale", "de_DE" if info["lang"].startswith("de") else "en_US"),
           ("property", "og:locale:alternate", "en_US" if info["lang"].startswith("de") else "de_DE"),
           ("name", "twitter:card", "summary_large_image" if img else "summary"),
           ("name", "robots", "index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1")]
    for attr, key, val in add:
        if val and _tag(rest, attr, key) is None:
            out.append('<meta %s="%s" content="%s">' % (attr, key, html.escape(val)))
    return "\n".join(out)


def _ld(cfg: Dict[str, Any], web: Dict[str, Any], info: Dict[str, str]) -> str:
    """JSON-LD für Seiten, die noch keins haben: Programm (SoftwareApplication) oder reine Seite (WebSite). Keine Preise ("offers")."""
    langs = list(cfg.get("languages") or ["de", "en"])
    if cfg.get("package"):
        d: Dict[str, Any] = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": cfg["name"],
                             "applicationCategory": web.get("kategorie") or "UtilitiesApplication",
                             "operatingSystem": web.get("betriebssysteme") or "Windows, macOS, Linux",
                             "softwareVersion": cfg["version"], "downloadUrl": "https://github.com/%s/releases/latest" % cfg["repo"]}
    else:
        d = {"@context": "https://schema.org", "@type": "WebSite", "name": cfg["name"]}
    d.update({"url": web["url"], "inLanguage": langs, "description": info["description"],
              "author": {"@type": "Person", "name": cfg.get("author") or "conejito-vipe", "url": cfg.get("author_url") or "https://github.com/conejito-vipe"},
              "sameAs": ["https://github.com/%s" % cfg["repo"]]})
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")      # kein vorzeitiges </script> aus Texten
    return '<script type="application/ld+json" id="ld">\n%s\n</script>' % body


def seo_hints(text: str) -> List[str]:
    """Schwächen der Seite für Suchmaschinen und Sprachmodelle (Hinweise, kein Abbruch). Mit 'WICHTIG' beginnen die, die die Tests verlangen."""
    info, out = page_info(text), []
    if not info["title"]:
        out.append("WICHTIG: <title> fehlt")
    elif len(info["title"]) > 65:
        out.append("Titel länger als 65 Zeichen (%d), wird in Suchergebnissen gekürzt" % len(info["title"]))
    if not info["description"]:
        out.append("WICHTIG: meta description fehlt")
    elif not 50 <= len(info["description"]) <= 170:
        out.append("meta description sollte 50 bis 170 Zeichen haben (%d)" % len(info["description"]))
    if not info["lang"]:
        out.append("WICHTIG: <html lang> fehlt")
    h1 = len(re.findall(r"<h1\b", text, re.I))
    if h1 != 1:
        out.append("WICHTIG: genau eine <h1> erwartet (%d)" % h1)
    noalt = [i for i in re.findall(r"<img\b[^>]*>", text, re.I) if not re.search(r"\balt\s*=", i)]
    if noalt:
        out.append("%d Bild(er) ohne alt-Text" % len(noalt))
    if "application/ld+json" not in text:
        out.append("kein JSON-LD")
    if not re.search(r'<meta[^>]*name="viewport"', text, re.I):
        out.append("meta viewport fehlt (Mobilansicht)")
    return out


def llms_txt(cfg: Dict[str, Any], web: Dict[str, Any], text: str, projekt: Optional[Dict[str, Any]] = None) -> str:
    """llms.txt nach llmstxt.org: Name, Kurzbeschreibung, Merkmale, Zahlen und Links (Abschnitte der Seite, Download, Quellcode).
    Nur öffentliche Angaben (öffentlicher Teil von projekt.json und die Seite selbst)."""
    pub = (projekt or {}).get("oeffentlich") or {}
    info = page_info(text)
    desc = ((pub.get("beschreibung") or {}).get("de") or info["description"] or info["title"]).strip()
    lines = ["# %s" % cfg["name"], "", "> %s" % desc.replace("\n", " "), ""]
    if info["title"] and info["title"] != cfg["name"]:
        lines += [info["title"], ""]
    if cfg.get("package"):
        lines += ["Aktuelle Version: %s" % cfg["version"], ""]
    merk = (pub.get("merkmale") or {}).get("de") or []
    if merk:
        lines += ["## Merkmale", ""] + ["- %s" % m for m in merk] + [""]
    zahlen = pub.get("zahlen") or {}
    if zahlen:
        names = web.get("zahlen_text") or {}                 # lesbare Namen, z. B. jw_checks = "Prüfungen für Joomla und WordPress"
        lines += ["## Zahlen", ""] + ["- %s: %s" % (names.get(k, k), v) for k, v in sorted(zahlen.items(), key=lambda kv: str(names.get(kv[0], kv[0])))] + [""]
    secs = []
    for m in re.finditer(r'<(?:section|h2)\b[^>]*\bid="([A-Za-z][\w-]*)"[^>]*>(.*?)</(?:section|h2)>', text, re.S | re.I):
        h = re.search(r"<h2\b[^>]*>(.*?)</h2>", m.group(0), re.S | re.I) if m.group(0).lower().startswith("<section") else m
        label = re.sub(r"<[^>]+>|\s+", " ", html.unescape(h.group(2) if h is m else h.group(1))).strip() if h else ""
        if label and m.group(1) not in {s[0] for s in secs}:
            secs.append((m.group(1), label[:80]))
    if secs:
        lines += ["## Seite", ""] + ["- [%s](%s#%s)" % (lb, web["url"], i) for i, lb in secs[:20]] + [""]
    lines += ["## Links", "", "- [Website](%s)" % web["url"], "- [Quellcode](https://github.com/%s)" % cfg["repo"]]
    if cfg.get("package"):
        lines.append("- [Neueste Version herunterladen](https://github.com/%s/releases/latest)" % cfg["repo"])
    return "\n".join(lines) + "\n"


def _read(path: str) -> Tuple[str, str]:
    """Text (mit \\n) und die Zeilenenden der Datei, damit eine CRLF-Datei CRLF bleibt (sonst ändert sich jede Zeile im Diff)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    return raw.decode("utf-8").replace("\r\n", "\n"), ("\r\n" if b"\r\n" in raw else "\n")


def _write(path: str, text: str, nl: str) -> None:
    with open(path, "w", encoding="utf-8", newline=nl) as fh:
        fh.write(text)


def _switch(text: str, web: Dict[str, Any]) -> str:
    """CSS-Link und Projektumschalter setzen; einen vorhandenen, von Hand gebauten Umschalter (CLAUDIOS .pswitch, Chronik .projbar) an Ort
    und Stelle ersetzen statt einen zweiten einzufügen."""
    if web.get("css") == "inline":
        text = re.sub(r'\s*<link rel="stylesheet" href="assets/%s">' % re.escape(CSS_NAME), "", text)
        text = _block(text, "CSS", "<style>\n%s</style>" % SWITCH_CSS, r"</head>", after=False)
    elif CSS_NAME not in text:
        text = text.replace("</head>", '<link rel="stylesheet" href="assets/%s">\n</head>' % CSS_NAME, 1)
    if "<!-- FW:PROJEKTE -->" not in text:
        legacy = re.search(r'<nav class="(?:pswitch|projbar|fw-projekte)"[^>]*>.*?</nav>', text, re.S)
        if legacy:
            text = text[:legacy.start()] + "<!-- FW:PROJEKTE -->\n<!-- /FW:PROJEKTE -->" + text[legacy.end():]
    return _block(text, "PROJEKTE", switch_html(web["projekt"]), r"<body[^>]*>", after=True)


def update(app_dir: str, cfg: Dict[str, Any], changes: Optional[Dict[str, List[Dict[str, Any]]]] = None, numbers: Optional[Dict[str, int]] = None,
           today: str = "", projekt: Optional[Dict[str, Any]] = None) -> List[str]:
    """Website im Ordner <app_dir>/docs aktualisieren. Rückgabe: Liste der geänderten Dateien.
    Mit projekt (Inhalt von projekt.json) kommen Version und Zahlen aus dessen öffentlichem Teil; der übrige Inhalt der Datei kommt nie auf die Seite."""
    if projekt:
        pub = projekt.get("oeffentlich") or {}
        cfg = dict(cfg, version=projekt.get("version") or cfg.get("version"))
        numbers = dict(pub.get("zahlen") or {}, **(numbers or {}))
    probs = missing(cfg, app_dir)
    if probs:
        raise ValueError("Website-Angaben fehlen: %s" % ", ".join(probs))
    web = cfg["website"]
    docs = os.path.join(app_dir, "docs")
    today = today or time.strftime("%Y-%m-%d")
    changed: List[str] = []
    idx = os.path.join(docs, "index.html")
    text, idx_nl = _read(idx)
    old = text
    js_path0 = os.path.join(docs, "assets", "scripts.js")
    allowed = [str(x) for x in web.get("erlaubt") or []]
    bad = forbidden_hits(text, allowed) + (forbidden_hits(open(js_path0, encoding="utf-8").read(), allowed) if os.path.isfile(js_path0) else [])
    if bad:
        raise ValueError("Die Website enthält Angaben, die dort nicht stehen dürfen (Lizenzen, Preise, Pro/Admin, CONEJITO-Anbindung):\n  " + "\n  ".join(bad))
    # alte Platzhalter-Hinweise (DEINE-DOMAIN) entfernen, eigene og:image/twitter:image durch absolute ersetzen
    text = re.sub(r"<!--\s*Nach der Veröffentlichung ergänzen.*?-->\s*", "", text, flags=re.S)
    text = re.sub(r'\s*<meta (property="og:image"|name="twitter:image") content="[^"]*">', "", text) if "<!-- FW:META -->" not in text else text
    text = _block(text, "META", _meta(web, text, cfg), r"</head>", after=False)
    if "application/ld+json" not in _outside(text, "LD"):
        text = _block(text, "LD", _ld(cfg, web, page_info(text)), r"</head>", after=False)
    text = _switch(text, web)
    if changes is not None:
        text = _block(text, "RELEASE", release_html(cfg, changes), web.get("release_anker") or r'(<section[^>]*id="download".*?)(?=</section>)', after=True)
    ld = re.search(r'(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', text, re.S)
    if ld:
        try:
            data = json.loads(ld.group(2))
            data.update({"dateModified": today, "url": web["url"]})
            if str(data.get("@type", "")).endswith("Application") or "softwareVersion" in data:   # nur Programme, keine reine Webseite (WebPage)
                data.update({"softwareVersion": cfg["version"], "downloadUrl": "https://github.com/%s/releases/latest" % cfg["repo"]})
            text = text[:ld.start(2)] + "\n" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n" + text[ld.end(2):]
        except ValueError:
            pass
    # Stand-Zeile "<Name> x.y.z · Dokumentationsstand JJJJ-MM-TT" (DE) bzw. "Documentation as of" (EN) in index.html und scripts.js
    stand_rx = re.compile(r"(%s )\d+\.\d+\.\d+( · (?:Dokumentationsstand|Documentation as of) )\d{4}-\d{2}-\d{2}" % re.escape(cfg["name"]))
    stand_sub = lambda m: m.group(1) + cfg["version"] + m.group(2) + today                                       # noqa: E731
    text = stand_rx.sub(stand_sub, text)
    for rel in web.get("spiegel") or []:                       # gleiche Seite als Quelldatei (z. B. tools/index.src.html)
        mp = os.path.abspath(os.path.join(app_dir, str(rel)))
        if not mp.startswith(os.path.abspath(app_dir) + os.sep) or not os.path.isfile(mp):
            raise ValueError("Website-Angabe spiegel: Datei fehlt oder liegt außerhalb des Programms: %s" % rel)
        m_old, m_nl = _read(mp)
        if forbidden_hits(m_old, allowed):
            raise ValueError("Die Spiegeldatei %s enthält Angaben, die auf der Website nicht stehen dürfen." % rel)
        m_new = stand_rx.sub(stand_sub, _switch(_block(m_old, "META", _meta(web, m_old, cfg), r"</head>", after=False), web))
        if m_new != m_old:
            _write(mp, m_new, m_nl)
            changed.append(str(rel).replace(os.sep, "/"))
    rules: List[Tuple[str, str]] = [(r, k) for k, rs in (web.get("zahlen") or {}).items() for r in rs]
    js_path = os.path.join(docs, "assets", "scripts.js")
    js, js_nl = _read(js_path) if os.path.isfile(js_path) else (None, "\n")
    js_old = js
    if js is not None:
        js = stand_rx.sub(stand_sub, js)
    for pattern, key in rules:
        if numbers and key in numbers:
            rx = re.compile(pattern)
            sub = lambda m, _v=str(numbers[key]): m.group(0)[:m.start(1) - m.start(0)] + _v + m.group(0)[m.end(1) - m.start(0):]   # noqa: E731
            text = rx.sub(sub, text)
            if js is not None:
                js = rx.sub(sub, js)
    if text != old:
        _write(idx, text, idx_nl)
        changed.append("docs/index.html")
    if js is not None and js != js_old:
        _write(js_path, js, js_nl)
        changed.append("docs/assets/scripts.js")
    css = os.path.join(docs, "assets", CSS_NAME)
    if web.get("css") != "inline" and (not os.path.isfile(css) or open(css, encoding="utf-8").read() != SWITCH_CSS):
        os.makedirs(os.path.dirname(css), exist_ok=True)
        with open(css, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(SWITCH_CSS)
        changed.append("docs/assets/" + CSS_NAME)
    pages = [web["url"]] + [web["url"] + str(p).lstrip("/") for p in web.get("seiten") or []]
    llms = llms_txt(cfg, web, text, projekt)
    bad = forbidden_hits(llms, allowed)
    if bad:
        raise ValueError("llms.txt enthält Angaben, die dort nicht stehen dürfen:\n  " + "\n  ".join(bad))
    robots = "User-agent: *\nAllow: /\n\n# Suchmaschinen und KI-Assistenten ausdrücklich erlaubt (Zusammenfassung: llms.txt)\n%s\nSitemap: %ssitemap.xml\n" % (
        "".join("User-agent: %s\nAllow: /\n\n" % b for b in AI_CRAWLERS), web["url"])
    files = {"robots.txt": robots, "llms.txt": llms,
             "sitemap.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n'
                            % "".join("  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n" % (html.escape(u), today) for u in pages)}
    for n, content in files.items():
        p = os.path.join(docs, n)
        if not os.path.isfile(p) or open(p, encoding="utf-8").read() != content:
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
            changed.append("docs/" + n)
    return changed
