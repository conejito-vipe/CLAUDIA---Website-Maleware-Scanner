"""JCE-Update hinter einem Bot-Schutz: der Download liefert eine Schutzseite statt der ZIP-Datei.
Erwartet: genau EIN Versuch (keine sinnlosen Wiederholungen), die Meldung nennt den Weg über den Browser, und das Ergebnis enthält Name, Version,
Adresse und Prüfsumme für die Oberfläche (zwei Klicks: Paket im Browser laden, dann 'Erweiterung vom PC installieren')."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import test_actions2 as t  # noqa: E402
from claudia import actions  # noqa: E402

SUM = "a" * 64
XML = """<?xml version="1.0"?><updates>
 <update><name>Demo</name><element>com_demo2</element><version>2.0.0</version><sha256>%s</sha256>
  <downloads><downloadurl type="full" format="zip">https://example.org/demo-2.0.0.zip</downloadurl></downloads></update>
</updates>""" % SUM

# curl-Ersatz: das Manifest kommt normal, das Paket (-o DATEI) ist eine Bot-Schutz-Seite ("Loader") statt einer ZIP-Datei
CURL_BLOCKED = r'''out=""; prev=""; for a in "$@"; do if [ "$prev" = "-o" ]; then out="$a"; fi; prev="$a"; done
if [ -n "$out" ]; then echo x >> "$HOME/downloads.txt"; printf '<html><head><title>Loader</title></head><body>Bitte warten</body></html>' > "$out"; exit 0; fi
cat <<'EOF'
%s
EOF
''' % XML

import hashlib  # noqa: E402

DEMO_URL = "https://example.org/demo-2.0.0.zip"
SUM_DEMO = hashlib.sha256(("PK" + DEMO_URL).encode()).hexdigest()
XML_BOTH = ("<?xml version=\"1.0\"?><updates>"
            "<update><name>Demo</name><element>com_demo2</element><version>2.0.0</version><sha256>%s</sha256><downloads><downloadurl type=\"full\" format=\"zip\">%s</downloadurl></downloads></update>"
            "<update><name>Paid</name><element>com_paid</element><version>3.0.0</version><sha256>%s</sha256><downloads><downloadurl type=\"full\" format=\"zip\">https://example.org/paid-3.0.0.zip</downloadurl></downloads></update>"
            "</updates>") % (SUM_DEMO, DEMO_URL, SUM)
# Paid: Schutzseite, Demo: normales Paket (wie der Ersatz-curl der übrigen Tests: "PK" + Adresse)
CURL_MIXED = r'''out=""; prev=""; last=""; for a in "$@"; do if [ "$prev" = "-o" ]; then out="$a"; fi; prev="$a"; last="$a"; done
if [ -n "$out" ]; then case "$last" in *paid-3.0.0*) printf '<html><title>Loader</title></html>' > "$out";; *) printf 'PK%%s' "$last" > "$out";; esac; exit 0; fi
cat <<'EOF'
%s
EOF
''' % XML_BOTH


class Blocked(t.UpdateExtensions):
    def _ctx(self):
        return {"ext_updates": [{"uid": 1, "eid": 900, "name": "Demo", "element": "com_demo2", "old_version": "1.0.0", "new_version": "2.0.0",
                                 "detailsurl": "https://example.org/demo.xml", "needs_key": False}]}

    def _run(self):
        first = self.r.extra_path.split(os.pathsep)[0]
        t.script(os.path.join(first, "curl"), CURL_BLOCKED)
        events = []
        res = actions.run_action(self.r, self.w["site_rel"], "update_extensions", {"php": "php8.3", "selected": [1]}, t.CHOICES,
                                 emit=lambda k, x: events.append((k, x)), context=self._ctx())
        return res, events

    def test_one_attempt_and_browser_way(self):
        res, events = self._run()
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed"], [])                                   # nicht "fehlgeschlagen", sondern "geblockt"
        self.assertEqual(res["blocked"], [{"name": "Demo", "version": "2.0.0", "url": "https://example.org/demo-2.0.0.zip", "sha256": SUM}])
        with open(os.path.join(self.w["home"], "downloads.txt")) as fh:
            n = len(fh.read().split())
        self.assertEqual(n, 2, "Ein Versuch = zwei Abrufe (erst normal, dann mit Browser-Kennung); vorher waren es 4 Versuche = 8 Abrufe")
        self.assertIn("Bot-Schutz", res["error"])
        self.assertIn("Erweiterung vom PC installieren", res["error"])
        self.assertNotIn("Auch nach", res["error"])
        self.assertFalse(any("Wiederholung 1 von" in x for _, x in events))
        self.assertEqual(self_version(self.w), "1.0.0")                       # nichts wurde installiert oder verändert

    def test_partly_blocked_is_not_ok(self):
        """Eine Erweiterung kommt durch, eine hängt am Bot-Schutz: Gesamtergebnis darf NICHT 'ok' sein (sonst glaubt man, alles sei aktuell)."""
        first = self.r.extra_path.split(os.pathsep)[0]
        t.script(os.path.join(first, "curl"), CURL_MIXED)
        ctx = self._ctx()
        ctx["ext_updates"].append({"uid": 2, "eid": 901, "name": "Paid", "element": "com_paid", "old_version": "1.0.0", "new_version": "3.0.0",
                                   "detailsurl": "https://example.org/paid.xml", "needs_key": False})
        res = actions.run_action(self.r, self.w["site_rel"], "update_extensions", {"php": "php8.3", "selected": [1, 2]}, t.CHOICES,
                                 emit=lambda k, x: None, context=ctx)
        self.assertEqual(res["updated"], ["Demo"], res)
        self.assertEqual([b["name"] for b in res["blocked"]], ["Paid"])
        self.assertFalse(res["ok"])


def self_version(w):
    return t.rows(w, "SELECT json_extract(manifest_cache,'$.version') FROM j_extensions WHERE extension_id=900")[0][0]


# die geerbten Tests laufen schon in test_actions2; hier nur der neue Fall
for _n in [n for n in dir(t.UpdateExtensions) if n.startswith("test_")]:
    setattr(Blocked, _n, None)
Blocked.test_one_attempt_and_browser_way = Blocked.test_one_attempt_and_browser_way

if __name__ == "__main__":
    unittest.main()
