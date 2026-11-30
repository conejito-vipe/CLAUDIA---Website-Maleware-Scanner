"""Aktion 'API für automatische Joomla-Updates einschalten' (Angebot, Vorschau, Ausführung, Hinweisdatei ohne Ausschalt-Befehl, Zugriffsebene, Schutz, Abbruch ohne Sicherung).

3.1.4: Die zwei Plugins des Update-Dienstes schaltet CLAUDIA nie aus, auch nicht über eine Rückgängig-Datei, über 'API abschalten' oder 'Erweiterungen ausschalten'."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import test_actions2 as t2  # noqa: E402
from claudia import actions  # noqa: E402
from claudia.runner import LocalRunner  # noqa: E402
from test_account_actions import CH, q  # noqa: E402

INS = ("INSERT INTO j_extensions (extension_id,name,type,element,folder,client_id,enabled,manifest_cache,params,protected) VALUES "
       "(801,'Web Services - Joomla-Update','plugin','joomlaupdate','webservices',0,0,'{}','',0),"
       "(802,'API-Authentifizierung - Token','plugin','token','api-authentication',0,0,'{}','',0),"
       "(803,'Web Services - Content','plugin','content','webservices',0,0,'{}','',0),"
       "(804,'Benutzer - Joomla API-Token','plugin','token','user',0,0,'{}','',0),"
       "(805,'System - Fremd','plugin','fremd','system',0,0,'{}','',0)")
TITLE = "Die Joomla-API ist (teilweise) ausgeschaltet: automatische Updates können nicht laufen"


def offer(findings, cms="joomla", rid="auto_updates"):
    res = [{"id": rid, "title": "x", "status": "crit", "findings": findings}]
    info = {"cms": cms, "php_candidates": [{"name": "php8.3", "version": "PHP 8.3.6"}]}
    return {a["id"]: a for a in actions.available(res, info, "8.3", {}, {})}


class Offer(unittest.TestCase):
    def test_offered_only_for_the_api_finding(self):
        self.assertIn("enable_autoupdate_api", offer([{"sev": "crit", "title": TITLE, "items": []}]))
        self.assertNotIn("enable_autoupdate_api", offer([{"sev": "warn", "title": "Automatische Updates sind in Joomla ausgeschaltet", "items": []}]))
        self.assertNotIn("enable_autoupdate_api", offer([{"sev": "crit", "title": TITLE, "items": []}], rid="joomla_api"))
        self.assertNotIn("enable_autoupdate_api", offer([{"sev": "crit", "title": TITLE, "items": []}], cms="wordpress"))

    def test_has_undo_backup_and_risk(self):
        a = offer([{"sev": "crit", "title": TITLE, "items": []}])["enable_autoupdate_api"]
        self.assertIn("nie aus", a["undo"])
        self.assertIn("extensions.sql.gz", a["undo"])
        self.assertEqual(a["sicherung"]["art"], "gezielt")
        self.assertEqual(a["risk"], "mittel")
        self.assertIn("Zielkonflikt", a["warning"])

    def test_disable_api_warns_about_autoupdates(self):
        self.assertIn("automatischen Core-Updates", actions.ACTIONS["disable_api"]["warning"])
        self.assertIn("automatischen Core-Updates", actions.STEP_WHY["disable_api"])

    def test_preview_shows_commands(self):
        txt = "\n".join(actions.commands_preview("enable_autoupdate_api", {}, CH))
        self.assertIn("UPDATE #__extensions SET enabled = 1, access = 1", txt)
        self.assertNotIn("SET enabled = 0", txt)
        self.assertIn("joomlaupdate/healthcheck", txt)

    def test_disable_previews_exclude_update_service(self):
        txt = "\n".join(actions.commands_preview("disable_api", {}, CH))
        self.assertIn("AND NOT (type = 'plugin' AND ((folder = 'webservices' AND element = 'joomlaupdate')", txt)
        txt = "\n".join(actions.commands_preview("deactivate_extension", {"selected_pick": ["e:plugin/webservices/joomlaupdate"]}, CH))
        self.assertIn("Update-Dienst", txt)


class Run(unittest.TestCase):
    def test_switches_on_only_the_two_plugins_and_writes_undo(self):
        r, w = t2.world()
        q(w, INS)
        res = actions.run_action(r, w["site_rel"], "enable_autoupdate_api", {}, CH)
        self.assertTrue(res["ok"], res)
        st = dict(q(w, "SELECT extension_id, enabled FROM j_extensions WHERE extension_id BETWEEN 801 AND 805"))
        self.assertEqual(st, {801: 1, 802: 1, 803: 0, 804: 0, 805: 0})                 # nur die zwei nötigen, keine weiteren API-Plugins
        txt = open(os.path.join(res["backup_dir"], "rueckgaengig.sql")).read()
        self.assertNotIn("UPDATE", txt)                                              # bewusst kein Befehl zum Ausschalten
        self.assertIn("nie aus", txt)
        self.assertTrue(os.path.exists(os.path.join(res["backup_dir"], "extensions.sql.gz")))

    def test_no_tokens_created(self):
        r, w = t2.world()
        q(w, INS)
        n = q(w, "SELECT COUNT(*) FROM j_user_profiles")[0][0]
        actions.run_action(r, w["site_rel"], "enable_autoupdate_api", {}, CH)
        self.assertEqual(q(w, "SELECT COUNT(*) FROM j_user_profiles")[0][0], n)

    def test_nothing_to_do(self):
        r, w = t2.world()
        res = actions.run_action(r, w["site_rel"], "enable_autoupdate_api", {}, CH)
        self.assertTrue(res["ok"])
        self.assertFalse(res.get("backup_dir"))
        self.assertIn("nichts einzuschalten", res["message"])

    def test_no_backup_no_change(self):
        r, w = t2.world()
        q(w, INS)
        broken = tempfile.mkdtemp(prefix="claudia_nodump_")
        t2.script(os.path.join(broken, "mysqldump"), "echo kaputt >&2; exit 2")
        r2 = LocalRunner(w["home"], extra_path=broken + os.pathsep + w["bin"])
        res = actions.run_action(r2, w["site_rel"], "enable_autoupdate_api", {}, CH)
        self.assertFalse(res["ok"])
        self.assertEqual(q(w, "SELECT COUNT(*) FROM j_extensions WHERE extension_id IN (801,802) AND enabled=1")[0][0], 0)

    def test_not_public_is_fixed(self):
        r, w = t2.world()
        q(w, INS)
        q(w, "UPDATE j_extensions SET enabled = 1, access = 2 WHERE extension_id IN (801,802)")
        res = actions.run_action(r, w["site_rel"], "enable_autoupdate_api", {}, CH)
        self.assertTrue(res["ok"], res)
        self.assertEqual(dict(q(w, "SELECT extension_id, access FROM j_extensions WHERE extension_id IN (801,802)")), {801: 1, 802: 1})


class NeverDisable(unittest.TestCase):
    """Keine Aktion darf die zwei Plugins des Update-Dienstes ausschalten."""

    def on(self, w):
        q(w, INS)
        q(w, "UPDATE j_extensions SET enabled = 1")

    def test_disable_api_keeps_them(self):
        r, w = t2.world()
        self.on(w)
        res = actions.run_action(r, w["site_rel"], "disable_api", {}, CH)
        self.assertTrue(res["ok"], res)
        st = dict(q(w, "SELECT extension_id, enabled FROM j_extensions WHERE extension_id BETWEEN 801 AND 805"))
        self.assertEqual((st[801], st[802], st[803], st[804]), (1, 1, 0, 0))
        undo = open(os.path.join(res["backup_dir"], "rueckgaengig.sql")).read()
        self.assertNotIn("801", undo)

    def test_deactivate_extension_skips_them(self):
        r, w = t2.world()
        self.on(w)
        res = actions.run_action(r, w["site_rel"], "deactivate_extension", {"selected_pick": ["e:plugin/webservices/joomlaupdate", "e:plugin/api-authentication/token", "e:plugin/system/fremd"]}, CH)
        st = dict(q(w, "SELECT extension_id, enabled FROM j_extensions WHERE extension_id IN (801,802,805)"))
        self.assertEqual(st, {801: 1, 802: 1, 805: 0}, res)
        self.assertIn("Update-Dienst von Joomla", " ".join(s["output"] for s in res["steps"]))

    def test_each_guard_layer_holds_alone(self):
        """Jede Schutzschicht für sich: SQL-Bedingung im UPDATE, Python-Filter, Überspringen in der Auswahl."""
        from unittest import mock
        r, w = t2.world()
        self.on(w)
        with mock.patch.object(actions, "never_disable", return_value=False):           # nur die SQL-Bedingung im UPDATE schützt
            actions.run_action(r, w["site_rel"], "deactivate_extension", {"selected_pick": ["e:plugin/webservices/joomlaupdate", "e:plugin/system/fremd"]}, CH)
        st = dict(q(w, "SELECT extension_id, enabled FROM j_extensions WHERE extension_id IN (801,805)"))
        self.assertEqual(st, {801: 1, 805: 0})
        r, w = t2.world()
        self.on(w)
        with mock.patch.object(actions, "NEVER_DISABLE_SQL", "1 = 0"):                    # nur der Python-Filter schützt
            actions.run_action(r, w["site_rel"], "disable_api", {}, CH)
        st = dict(q(w, "SELECT extension_id, enabled FROM j_extensions WHERE extension_id IN (801,802,803)"))
        self.assertEqual(st, {801: 1, 802: 1, 803: 0})

    def test_helper(self):
        self.assertTrue(actions.never_disable("plugin", "webservices", "joomlaupdate"))
        self.assertTrue(actions.never_disable("Plugin", "API-Authentication", "token"))
        self.assertFalse(actions.never_disable("plugin", "user", "token"))
        self.assertFalse(actions.never_disable("component", "", "joomlaupdate"))


if __name__ == "__main__":
    unittest.main()
