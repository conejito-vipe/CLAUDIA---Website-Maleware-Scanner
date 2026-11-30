/* =========================================================
CLAUDIA – Skript (Deutsch/Englisch, Prüfkatalog, Aktionen, Logo, Navigation, Dashboard)
Wird mit "defer" geladen: das HTML ist beim Start schon vollständig da.
Inhalte: Stand CLAUDIA 2.18.0 (claudia_projekt.json, 2026-11-24)
========================================================= */

/* Marke für die Diagnose in index.html: das Skript wurde fehlerfrei gelesen */
window.CLAUDIA_STARTED=true;

/* ===== DEINE EINTRÄGE =====
GITHUB_REPO  : Repository im Format 'NAME/REPO'.
               Daraus entstehen der Download-Link (neuestes Release) und die Dashboard-Zahlen.
DOWNLOAD_URL : optional, eigener Download-Link. Muss mit https:// beginnen.
               Überschreibt den Link aus GITHUB_REPO.                                      */
var GITHUB_REPO='conejito-vipe/CLAUDIA---Website-Maleware-Scanner';
var DOWNLOAD_URL='';

/* ===== Dein Original-Logo fest einbetten (optional) =====
Von Hand:  var BANNER_DATA='data:image/jpeg;base64,....';
Nicht nötig, wenn assets/claudia-banner.jpg vorhanden ist.                */
var BANNER_DATA='';

(function(){
'use strict';

/* ===== Hilfen ===== */
/* Jeder Baustein läuft einzeln abgesichert; Fehler erscheinen im Kasten #loadError */
function safe(name,fn){
  try{fn()}
  catch(e){
    if(window.console) console.error('CLAUDIA-Seite ['+name+']:',e);
    var b=document.getElementById('loadError');
    if(b){ b.hidden=false; b.querySelector('code').textContent=name+': '+e.message; }
  }
}
var $=function(s,r){return (r||document).querySelector(s)};
var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
/* Ersatzzeichen mit \u0026 geschrieben, damit sie beim Kopieren nicht verändert werden */
var M={'&':'\u0026amp;','<':'\u0026lt;','>':'\u0026gt;','"':'\u0026quot;',"'":'\u0026#39;'};
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return M[c]})};
var norm=function(s){return String(s).toLowerCase()};
var spyUpdate=function(){};
var searchSync=function(){};

/* Alle externen Links (http/https) öffnen in einem neuen Tab, ohne Zugriff auf diese Seite */
function extLinks(){
  $$('a[href^="http"]').forEach(function(a){
    a.setAttribute('target','_blank');
    a.setAttribute('rel','noopener noreferrer');
  });
}

/* ===== Prüfungen für Eingaben, Speicherwerte und Fremddaten ===== */
var REPO_RE=/^[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9_.-]{1,100}$/;
var DOTS_RE=/(^|\/)\.{1,2}($|\/)/;
var VER_RE=/^[A-Za-z0-9._+\-]{1,40}$/;
var IMG_RE=/^data:image\/(?:png|jpeg|webp|gif);base64,[A-Za-z0-9+\/=]+$/;
var FILE_RE=/^image\/(?:png|jpeg|webp|gif)$/;
var okImg=function(s){return typeof s==='string'&&s.length<14000000&&IMG_RE.test(s)};
var num=function(v){v=Number(v);return isFinite(v)&&v>=0?v:null};
function repo(){var r=String(GITHUB_REPO);return REPO_RE.test(r)&&!DOTS_RE.test(r)?r:''}
function httpsUrl(u){try{var x=new URL(u);return x.protocol==='https:'?x.href:''}catch(e){return ''}}

/* ===== Sprache: Deutsch-Texte aus dem HTML sichern (vor jeder Änderung) ===== */
var LANG='de', DE={};
safe('i18n-init',function(){ $$('[data-i]').forEach(function(el){DE[el.getAttribute('data-i')]=el.innerHTML}); });
function T(de,en){return LANG==='en'?en:de}
function pick(p){return LANG==='en'?p[1]:p[0]}

/* ===== Englische Texte (US-Englisch) ===== */
var EN = {
nav_flow:`Process`, nav_cat:`Check catalog`, nav_sys:`Systems`, nav_act:`Actions`, nav_sec:`Security`, nav_tech:`Technology`, nav_lim:`Limits`, nav_dl:`Download`, nav_cta:`98 checks`,
hint_t:`The banner was not found. Put the file at <code>assets/claudia-banner.jpg</code> next to this HTML file, or choose it here (or drag it onto this area):`,
hint_b:`Choose image`, scroll:`▾ continue`, totop:`↑ Back to top`,
intro_h1:`CLAUDIA checks Contao, Drupal, Joomla, PrestaShop, Shopware, TYPO3 and WordPress sites for malware and vulnerabilities`,
intro_t:`CLAUDIA is a free Windows program that checks a Joomla, WordPress (including WooCommerce) or Drupal site, as well as TYPO3, Contao, PrestaShop and Shopware installations, over an encrypted SSH connection for traces of a hack and typical vulnerabilities. It is operated in a local web interface on this computer. Checks are read-only; changes to the server are only possible through fixed “one-click solutions” with preview, confirmation and a verified backup. The check catalog below lists the checks for Joomla and WordPress.`,
intro_b1:`How CLAUDIA works`, intro_b2:`View check catalog`, intro_b3:`Honest limits`, intro_b4:`Download`,
flow_eb:`Process`, flow_h:`How CLAUDIA works – in four steps`, flow_l:`From connecting to verification: you decide what happens at every step.`,
st1:`<h3>Connect</h3><p>Encrypted only: SSH/SFTP to the server, https to websites and online sources.</p>`,
st2:`<h3>Check</h3><p>Checks are strictly read-only. Results are findings with severity ok, info, warn or crit.</p>`,
st3:`<h3>Understand</h3><p>Report with the exact file and location. Suspicious code is highlighted in red in the code window.</p>`,
st4:`<h3>Fix</h3><p>Optionally via an action: preview, explicit confirmation, backup, way back.</p>`,
cat_eb:`Check catalog`, cat_h:`All checks at a glance`,
cat_l:`Pick a check group on the left; inside a group the checks are arranged by topic. Click a card to see the details. Server load: <span class="load t-leicht"><span aria-hidden="true">●<span class="faint">●●</span></span> low</span> <span class="load t-mittel"><span aria-hidden="true">●●<span class="faint">●</span></span> medium</span> <span class="load t-hoch"><span aria-hidden="true">●●●</span> high</span>`,
f_sys:`System`, f_load:`Load`, f_needs:`Needs`,
c_all:`All`, c_low:`low`, c_mid:`medium`, c_high:`high`, c_db:`Database`, c_local:`Local`, c_reset:`Reset`,
sys_eb:`Supported systems`, sys_h:`Systems`,
sys_l:`CLAUDIA checks seven systems. The checks for Joomla and WordPress are in the check catalog; for the other systems, this is what is checked.`,
sys1:`<h3>Contao</h3><dl class="wwh"><dt>Since</dt><dd>Version 2.11.0<br><br>Contao 4.13 and later (tested with 5.3).</dd><dt>Checks</dt><dd>Core (bundles against the original packages from github.com/contao), settings, publicly accessible files, packages, backend accounts and code in content.</dd><dt>Test</dt><dd>Rebuilt Contao 5.3 test world.</dd></dl>`,
sys2:`<h3>Drupal</h3><dl class="wwh"><dt>Since</dt><dd>Version 2.8.0<br><br>Drupal 8 and later (tested with 10).</dd><dt>Checks</dt><dd>Core (against the original package), settings (<code>settings.php</code>), publicly accessible files, modules, accounts, database settings and code in content. There are no actions for Drupal.</dd><dt>Test</dt><dd>Rebuilt Drupal 10 test world.</dd></dl>`,
sys3:`<h3>Joomla</h3><dl class="wwh"><dt>Since</dt><dd>Version 1.0</dd><dt>Checks</dt><dd>74 checks in eight groups (see check catalog) and 28 actions with preview, confirmation and backup.</dd><dt>Test</dt><dd>Artificial Joomla test site.</dd></dl>`,
sys4:`<h3>PrestaShop</h3><dl class="wwh"><dt>Since</dt><dd>Version 2.12.0<br><br>Tested with PrestaShop 8.2.</dd><dt>Checks</dt><dd>Core (<code>classes</code>, <code>controllers</code> and <code>src</code> against the original from github.com/PrestaShop), settings, publicly accessible files, modules, employee accounts, shop settings, code in content and the support status.</dd><dt>Test</dt><dd>Rebuilt PrestaShop 8.2 test world.</dd></dl>`,
sys5:`<h3>Shopware</h3><dl class="wwh"><dt>Since</dt><dd>Version 2.13.0<br><br>Shopware 6 (tested with 6.6).</dd><dt>Checks</dt><dd>Core packages (<code>vendor/shopware/core</code>, <code>administration</code>, <code>storefront</code> against the original packages from github.com/shopware), environment files and settings, publicly accessible files, packages and plugins, administrators, shop settings, code in content and the support status.</dd><dt>Test</dt><dd>Rebuilt Shopware 6.6 test world (Composer, <code>custom/plugins</code>, <code>.env</code>).</dd></dl>`,
sys6:`<h3>TYPO3</h3><dl class="wwh"><dt>Since</dt><dd>Version 2.10.0<br><br>Tested with TYPO3 12.</dd><dt>Checks</dt><dd>Core (system extensions against the original from get.typo3.org), settings file, publicly accessible files, extensions, backend accounts and code in content.</dd><dt>Test</dt><dd>Rebuilt TYPO3 12 test world.</dd></dl>`,
sys7:`<h3>WordPress</h3><dl class="wwh"><dt>Since</dt><dd>WooCommerce since version 2.7.0</dd><dt>Checks</dt><dd>72 checks, 6 of them for WooCommerce (see check catalog), and 28 actions with preview, confirmation and backup.</dd><dt>Test</dt><dd>Artificial WordPress test site, also with WooCommerce tables.</dd></dl>`,
sys8:`<h3>For all systems</h3><dl class="wwh"><dt>Type</dt><dd>The checks are read-only. Comparisons with original packages only run over https from the respective official sources.</dd><dt>Limit</dt><dd>Only checked against rebuilt test worlds and artificial test sites, not against real installations or shops.</dd><dt>Join in</dt><dd>Test data from real installations is very welcome. The matching GitHub issues are listed right below.</dd></dl>`,
sys9:`<h3>Test data wanted</h3>
<p>So far, all systems have only been checked against rebuilt test worlds. You are welcome to contribute test data: use the matching GitHub issue. Please do not post passwords or personal data.</p>
<ul class="issue-list">
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/6" target="_blank" rel="noopener noreferrer">Contao (from version 4.13)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/4" target="_blank" rel="noopener noreferrer">Drupal (from version 8)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/1" target="_blank" rel="noopener noreferrer">Joomla (real sites, version 4/5/6)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/7" target="_blank" rel="noopener noreferrer">PrestaShop (from version 1.7)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/8" target="_blank" rel="noopener noreferrer">Shopware (from version 6.5)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/5" target="_blank" rel="noopener noreferrer">TYPO3 (from version 11)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/3" target="_blank" rel="noopener noreferrer">WooCommerce (shops)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/2" target="_blank" rel="noopener noreferrer">WordPress (real sites)</a></li>
<li><a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner/issues/9" target="_blank" rel="noopener noreferrer">Test on a real Mac (from version 2.9.0)</a></li>
</ul>`,
act_eb:`Solutions at the push of a button`, act_h:`37 actions, sorted by risk`,
act_l:`Server changes are only possible through this fixed list. No action starts on its own: preview → explicit confirmation → backup first → execute → verification.`,
act_n:`<sup>1</sup> “with backup” shows the <code>backup</code> field from the <code>ACTIONS</code> dictionary. Quarantine (<code>remove_shells</code>) moves files with a checksum list and can be undone with <code>restore_quarantine</code>. Deleting a quarantine folder (<code>delete_quarantine</code>) is final. There are no actions for Drupal.`,
sec_eb:`Security`, sec_h:`What CLAUDIA promises`, sec_l:`And how CLAUDIA knows what is dangerous right now.`,
sec1:`<h3>Read-only</h3><p>Checks change nothing. The test <code>test_readonly.py</code> proves this against an artificial test site: after a complete run, files and database are unchanged.</p>`,
sec2:`<h3>Local access only</h3><p>The interface runs on 127.0.0.1, protected by a one-time start key, cookie, header and host/origin check.</p>`,
sec3:`<h3>No secrets</h3><p>Passwords and API keys are neither stored nor exported and are masked in reports.</p>`,
sec4:`<h3>Encrypted only</h3><p>SSH to the server, https to websites and online sources. There are no unencrypted connections.</p>`,
sec5:`<h3>Current threat situation</h3><p>Before every run CLAUDIA loads new advisories from the NVD (CVE) and the Joomla list of vulnerable extensions (VEL) and compares them with the version and extensions. <code>CLAUDIA_OFFLINE</code> turns this off.</p>`,
sec6:`<h3>Undo instead of delete</h3><p>Suspicious files go into quarantine (moved, with a SHA-256 list) and can be restored file by file.</p>`,
tech_eb:`Technology`, tech_h:`What runs in the background`, tech_l:`Python standard library plus paramiko; the start window uses PySide6. The interface is vanilla JS and CSS without a build step.`,
ch1:`<strong>start.bat</strong>the only start file (Mac: start.command), sets up .venv and PySide6 on the first start`, ch2:`<strong>launcher.py</strong>start window (PySide6, tkinter fallback), paramiko, self-test`,
ch3:`<strong>server.py</strong>127.0.0.1, start key → cookie`, ch4:`<strong>window.py</strong>program window: pywebview → Edge/Chrome → browser`,
tp1:`<h3>Check engine</h3><dl class="wwh"><dt>What</dt><dd>Checks register themselves via the <code>@check</code> decorator.</dd><dt>Why</dt><dd>New checks without changing the core.</dd><dt>How</dt><dd><code>engine.py</code> runs them; results are <code>CheckResult</code> with <code>ok | info | warn | crit</code>. Access through <code>runner.py</code> (read-only).</dd></dl>`,
tp2:`<h3>Action whitelist</h3><dl class="wwh"><dt>What</dt><dd>Fixed actions in <code>actions.py</code>.</dd><dt>Why</dt><dd>No freely entered commands.</dd><dt>How</dt><dd>Preview, confirmation, backup first, abort without a valid backup, then verification.</dd></dl>`,
tp3:`<h3>Multilingual</h3><dl class="wwh"><dt>What</dt><dd>German and US English.</dd><dt>Why</dt><dd>Further languages as a plain text file.</dd><dt>How</dt><dd><code>lang/[code].json</code>, sentence-by-sentence translation, machine-translated.</dd></dl>`,
lim_eb:`Honesty`, lim_h:`Honest limits`, lim_l:`Nothing is claimed that has not been tested.`,
lim_c:`<strong>Important:</strong> “No findings” does not prove a site is clean. Detection is based on known patterns.`,
la1s:`Test coverage`,
la1:`<li>Online sources (Joomla lists, NVD, GitHub originals, api.wordpress.org, Safe Browsing, JED) were only tested against replicas, not live.</li>
<li>WordPress (including WooCommerce) was only checked against an artificial test site, not against real installations or shops. The plugin checksums (check <code>wp_plugin_integrity</code>) were tested against sample data, not against the live interface of wordpress.org. Of the webhook services, only Zapier, Slack and Make are verified as known.</li>
<li>Drupal (version 8 and later), TYPO3, Contao, PrestaShop and Shopware were only checked against rebuilt test worlds, not against real installations. For Drupal there are also no real updates.drupal.org responses, no real tables and fields and no real core comparison; Drupal 7 is only detected and reported as unsupported.</li>
<li>The Qt start window, the tkinter fallback, <code>start.bat</code> with the console bootstrap, the PySide6 installation, the frameless program window (dragging, resizing), the delete helper of the uninstaller and the Windows delete script (.cmd) were only tested with dummies, not on real Windows.</li>
<li>The Mac version (since 2.9.0) was not tested on a real Mac (only a Linux replica and GitHub macOS runners with a selection of tests). Untested: window, Dock icon, Python installation and Gatekeeper behavior (right-click &gt; Open required). No Apple signature or notarization.</li>
<li>The single program file (PyInstaller) and the installer were tested on Linux (build, self-test); Windows and Mac runs and the first automatically built release are still pending. The Windows run on GitHub only checks a selection of the tests.</li>
<li>The package is not digitally signed and has not been scanned with a virus scanner. SmartScreen may warn.</li>`,
la2s:`Checks`,
la2:`<li>PHP settings are read via the command line and may differ from what the website uses.</li>
<li><code>ps</code>, <code>crontab</code> and <code>ssh-keygen</code> are blocked by some hosts (the check then reports its limit). Cron jobs in the host's customer area are not visible.</li>
<li>The storage location of Joomla API tokens has not been verified against every Joomla version.</li>
<li>The CSP suggestion comes from the home page only; the admin area needs looser rules. The syntax is explained but not fully validated.</li>
<li>End-of-support dates follow endoflife.date (as of 2026-11-07) and were not checked individually against every announcement; WordPress has no fixed deadlines. JED ratings are rounded (as of 2026-11-02).</li>
<li>Safe Browsing needs your own free API key and was only tested without a real key. The backup tool is detected, but CLAUDIA does not check when the last backup was made.</li>
<li>Update search: the cross-check via the update servers was only tested against replicas. “No updates” only appears when the search demonstrably works; in case of doubt the result is reported as unreliable.</li>
<li>The check “Do automatic updates really run?” has not yet been confirmed on a real site (the HTProtect documentation could not be retrieved).</li>`,
la3s:`Actions`,
la3:`<li>Extension updates via the Joomla command line were only tested against test environments; reinstalling the Joomla core needs a verified package.</li>
<li>PHP block in the images folder: Apache/<code>.htaccess</code> only, needs https, tested only against a simulated web server. nginx is detected and deferred.</li>
<li>Quarantine and restoring were only tested against local test worlds on Linux, not against real hosts, and use GNU <code>stat</code>, <code>sha256sum</code>, <code>mv</code>, <code>cp</code>, <code>awk</code>. On BSD servers it aborts per file.</li>
<li>The host's web root is unknown. Only whether the home directory lies inside the site folder is checked. If the web root lies above the site folder in the home directory, only the included access block (<code>.htaccess</code>, <code>index.html</code>) remains.</li>
<li>Restoring cannot set the owner and also restores real malware if it is selected. Deleting a quarantine folder is final (no way back, no backup).</li>
<li>If disk space is short, moving across file system boundaries fails and the original stays in place.</li>
<li>The verification after an action counts findings instead of files, does not overwrite a saved report and checks neither updates nor backups. Write protection: a file watcher cannot be detected reliably; there is only a hint and a write-permission test.</li>
<li>Backup folders in the public area: random name and <code>.htaccess</code> are only a stopgap; not every server honors <code>.htaccess</code>.</li>
<li>Installing security and backup extensions: the WordPress path was only tested against a WP-CLI dummy. For Joomla there is only the store link, unless the vendor offers a verified public update address.</li>`,
la4s:`Language`,
la4:`<li>English texts are machine-generated (7,594 sentences) and have not been reviewed by native speakers. The Tk start window, file contents and names of the site, and some dynamically composed texts stay German.</li>
<li>The access protection keeps foreign scripts out, not someone who modifies the program code on the PC.</li>`,
road_h:`Outlook: noted for later releases`,
road:`<table class="table"><thead><tr><th scope="col">ID</th><th scope="col">Plan (only noted, none of it is implemented)</th></tr></thead><tbody>
<tr><td>Next</td><td>First release v2.18.0 via the automatic publishing on GitHub; practical tests on Windows and Mac</td></tr>
<tr><td>Later</td><td>Checks for automatic updates for Drupal (module “Automatic Updates”) and TYPO3, further webhook services from official sources, Drupal logo</td></tr>
<tr><td>Option</td><td>External mode: retrieval from outside only, without SSH, as a separate decision</td></tr>
<tr><td>Future</td><td>Signed knowledge data and releases (digital signature Ed25519; technically prepared, not switched on yet)</td></tr></tbody></table>`,
ins_eb:`Download`, ins_h:`How to download and install CLAUDIA`,
ins_l:`From download to the first check: four steps. CLAUDIA runs on your Windows PC and connects to your site over SSH.`,
ins_btn:`Download from GitHub`,
ins_hint:`The download link is not set yet. Enter the GitHub address in <code>assets/scripts.js</code> (<code>GITHUB_REPO</code> or <code>DOWNLOAD_URL</code>).`,
ins1:`<h3>Download</h3><p>Download the ZIP file <code>Claudia_v[Version].zip</code> from the latest release on GitHub. In addition, the automatic publishing builds a Windows installer and a Windows and a Mac package as a single program file; the first runs are still pending.</p>`,
ins2:`<h3>Verify</h3><p>Compare the SHA-256 checksum of the downloaded file with the value in the release notes or in the file <code>SHA256SUMS.txt</code> (attachment of the release). The file <code>PRUEFSUMMEN.txt</code> in the package contains checksums for the package. This only protects against changes after the build, not against errors in the build. The package is not digitally signed, so Windows SmartScreen may warn (see <code>SICHERHEIT.txt</code>).</p>`,
ins3:`<h3>Unpack and start</h3><p>Unpack the package into a folder of your choice and start the file <code>start.bat</code> with a double-click (Mac: <code>start.command</code>, right-click &gt; Open). It is the only start file.</p>`,
ins4:`<h3>First start</h3><p>On the first start, <code>start.bat</code> sets up the Python environment (<code>.venv</code>) and PySide6 in the console. Then the start window opens, installs paramiko (optionally pywebview) and runs a self-test. After that the program window opens. At startup CLAUDIA also looks for a new version on GitHub; you can cancel, skip or install.</p>`,
ins_req:`<h3>Requirements</h3><ul><li>A Windows PC (the Mac version has not been tested on a real Mac).</li><li>Python is the foundation. CLAUDIA takes care of the setup itself on the first start.</li><li>An internet connection at the first start so that the required packages can be installed.</li><li>SSH access to the site you want to check (Joomla, WordPress, Drupal, TYPO3, Contao, PrestaShop or Shopware).</li></ul>`,
ins_un:`<h3>Uninstall</h3><p>CLAUDIA comes with an uninstall window. It removes what the program created on this PC. The running <code>.venv</code> is deleted after closing by an invisible helper. Quarantine folders on the server can be deleted in the program with the action <code>delete_quarantine</code>.</p>`,
dash_eb:`Dashboard`, dash_h:`CLAUDIA in numbers`,
dash_n:`Downloads only count the release files on GitHub, not the source code download and no clones. GitHub has no ratings, so the dashboard shows stars.`,
foot:`Freeware, free of charge and without any warranty or guarantee of success. vibecoded for humans not systems with Claude (Anthropic) by <a href="https://github.com/conejito-vipe" target="_blank" rel="noopener noreferrer">conejito-vipe</a>. Source code openly readable.<br>Checks are read-only. Changes to the server are at your own risk and only via the buttons you activate yourself.`,
foot2:`CLAUDIA 2.18.0 · Documentation as of 2026-11-24 · <a href="https://github.com/conejito-vipe/CLAUDIA---Website-Maleware-Scanner" target="_blank" rel="noopener noreferrer">GitHub repository</a>`
};

/* ===== Daten (aus claudia_projekt.json, Stand 2.18.0, 2026-11-24); Englisch steht jeweils direkt daneben ===== */
/* [id, Titel de, Text de, Titel en, Text en] */
var GROUPS = [
['grundlagen','Grundlagen & Umfeld','Was ist installiert, was liegt im Verzeichnis, gibt es weitere Seiten?','Basics & environment','What is installed, what is in the directory, are there other sites?'],
['dateien','Schadcode im Dateisystem','Gezielte Suche nach versteckten Skripten, Hintertüren und manipulierten Dateien.','Malware in the file system','Targeted search for hidden scripts, backdoors and tampered files.'],
['konto','Konto & Dauerzugänge','Cronjobs, SSH-Schlüssel, Prozesse, Start-Dateien der Shell und angemeldete Sitzungen: Orte, an denen sich ein Angreifer außerhalb der Dateien der Seite festsetzt.','Account & persistence','Cron jobs, SSH keys, processes, shell startup files and logged-in sessions: places where an attacker can settle outside the site\'s files.'],
['konfig','Konfiguration & Zugriffsregeln','.htaccess, PHP-Einstellungen und Konfiguration auf Manipulation prüfen.','Configuration & access rules','.htaccess, PHP settings and configuration checked for tampering.'],
['erweiterungen','Erweiterungen','Welche Erweiterungen laufen – und gibt es bekannte Sicherheitslücken?','Extensions','Which extensions are running – and are there known security vulnerabilities?'],
['datenbank','Daten in der Datenbank','Benutzer, Editor-Profile, eingeschleuster Code in Inhalten und Aktivitätsprotokoll (mit den Zugangsdaten der Seite).','Data in the database','Users, editor profiles, injected code in content and activity log (using the site\'s credentials).'],
['dbbereich','Datenbank (optional, eigene Verbindung)','Prüft ausschließlich die Datenbank selbst: Schadcode in allen Tabellen, Auffälligkeiten im Aufbau und die aktuelle Sicherheitslage des Datenbank-Servers.','Database (optional, own connection)','Checks only the database itself: malicious code in all tables, anomalies in the structure and the current security situation of the database server.'],
['logs','Protokolle & Webseite','Spuren im Zugriffsprotokoll und was Besucher tatsächlich ausgeliefert bekommen.','Logs & website','Traces in the access log and what visitors actually get delivered.']
];
var GM={}; GROUPS.forEach(function(g){GM[g[0]]=g});

/* Untergruppen (Cluster): Bezeichnungen sind redaktionell, in den Projektdaten stehen nur die IDs. [de, en] */
var CL = {
umfeld:['Umfeld','Environment'], rechte:['Dateirechte','File permissions'], update:['Aktualisierung','Updating'],
php_shells:['PHP-Hintertüren und Web-Shells','PHP backdoors and web shells'], js_inject:['JavaScript-Einschleusung','JavaScript injection'], versteck:['Verstecke und Spuren','Hiding places and traces'],
konto:['Dauerzugänge im Konto','Persistence in the account'], zugriffsregeln:['Zugriffsregeln und PHP-Einstellungen','Access rules and PHP settings'], einstieg:['Konfiguration und Einstiegsdateien','Configuration and entry files'],
ext_schutz:['Schutz','Protection'], ext_sicherung:['Sicherung','Backup'], ext_pruefen:['Erweiterungen prüfen','Checking extensions'],
joomla_zugang:['Zugang','Access'], joomla_konten:['Konten und Aktivität','Accounts and activity'], joomla_einst:['Einstellungen','Settings'], joomla_code:['Eingeschleuster Code','Injected code'],
dbx_aufbau:['Server und Rechte','Server and privileges'], dbx_inject:['Code-Suche','Code search'], dbx_auffaellig:['Auffälligkeiten','Anomalies'], dbx_lage:['Sicherheitslage','Security situation'],
logs_spuren:['Angriffsspuren in Protokollen','Attack traces in logs'], besucher:['Besuchersicht','Visitor view'], _wp:['Nur WordPress','WordPress only']
};

/* [id, gruppe, cluster, last, braucht, systeme(J/W), titel de, titel en] */
var CHECKS = [
['joomla_info','grundlagen','umfeld','leicht','ssh','J','Joomla-Version und Umgebung','Joomla version and environment'],
['root_files','grundlagen','umfeld','leicht','ssh','JW','Hauptverzeichnis auf fremde Dateien prüfen','Check the main directory for foreign files'],
['other_installs','grundlagen','umfeld','mittel','ssh','JW','Weitere Webseiten auf demselben Webspace','Other websites on the same web space'],
['threat_intel','grundlagen','umfeld','leicht','web','JW','Aktuelle Bedrohungslage (NVD/CVE und Joomla-VEL)','Current threat situation (NVD/CVE and Joomla VEL)'],
['mail_dns','grundlagen','umfeld','leicht','ssh','JW','E-Mail-Absender der Domain (SPF, DMARC, DKIM)','Email sender protection of the domain (SPF, DMARC, DKIM)'],
['dns_changes','grundlagen','umfeld','leicht','ssh','JW','DNS-Änderungen seit der gespeicherten Basis','DNS changes since the saved baseline'],
['mail_send','grundlagen','umfeld','leicht','ssh','JW','E-Mail-Versand der Seite','Email sending of the site'],
['perms','grundlagen','rechte','leicht','ssh','JW','Dateirechte (schreibbar für alle?)','File permissions (writable by everyone?)'],
['update_ready','grundlagen','update','leicht','ssh','JW','Lässt sich die Seite automatisch aktualisieren?','Can the site be updated automatically?'],
['auto_updates','grundlagen','update','leicht','ssh','JW','Laufen die automatischen Updates wirklich?','Do automatic updates really run?'],
['wp_info','grundlagen','','leicht','ssh','W','WordPress-Version und Umgebung','WordPress version and environment'],
['php_in_uploads','dateien','php_shells','mittel','ssh','JW','PHP-Dateien in Upload- und Temp-Ordnern','PHP files in upload and temp folders'],
['webshells','dateien','php_shells','hoch','ssh','JW','Hintertüren (Web-Shells) in PHP-Dateien suchen','Search PHP files for backdoors (web shells)'],
['suspicious_names','dateien','php_shells','leicht','ssh','JW','Auffällige Dateinamen','Suspicious file names'],
['malware_patterns','dateien','php_shells','hoch','ssh','JW','Bekannte Malware-Muster (erweitert)','Known malware patterns (extended)'],
['js_scan','dateien','js_inject','hoch','ssh','JW','JavaScript-Dateien auf Schadcode prüfen','Scan JavaScript files for malicious code'],
['skimmer_scan','dateien','js_inject','hoch','ssh','JW','Skimmer-Suche (Kartendaten-Diebstahl)','Skimmer search (card data theft)'],
['js_libs','dateien','js_inject','leicht','ssh','JW','Veraltete JavaScript-Bibliotheken auf dem Server','Outdated JavaScript libraries on the server'],
['node_modules','dateien','versteck','leicht','ssh','JW','Ordner node_modules (Versteck für Schadcode)','node_modules folder (hiding place for malicious code)'],
['recent_changes','dateien','versteck','mittel','ssh','JW','Kürzlich geänderte Dateien','Recently modified files'],
['backups_in_webroot','dateien','versteck','leicht','ssh','JW','Backups und Dumps im Web-Verzeichnis','Backups and dumps in the web directory'],
['hidden_structure','dateien','versteck','mittel','ssh','JW','Versteckte Dateien und auffällige Dateistrukturen','Hidden files and unusual file structures'],
['compare_runs','dateien','versteck','hoch','ssh','JW','Vergleich mit gespeicherter Basis','Comparison with saved baseline'],
['backup_age','dateien','versteck','mittel','ssh','JW','Alter und Zustand der Sicherungen im Konto','Age and condition of backups in the account'],
['seo_spam_files','dateien','versteck','leicht','ssh','JW','Spam für Suchmaschinen: Sitemaps, robots.txt, ads.txt','Search-engine spam: sitemaps, robots.txt, ads.txt'],
['locked_files','dateien','versteck','mittel','ssh','JW','Nicht löschbare Dateien und Ordner','Undeletable files and folders'],
['crontab','konto','konto','leicht','ssh','JW','Cronjobs des Server-Kontos','Cron jobs of the server account'],
['authorized_keys','konto','konto','leicht','ssh','JW','SSH-Schlüssel mit Zugang zum Konto','SSH keys with access to the account'],
['processes','konto','konto','leicht','ssh','JW','Laufende Prozesse des Kontos','Running processes of the account'],
['shell_startup','konto','konto','leicht','ssh','JW','Start-Dateien der Shell (.bashrc, .profile ...)','Shell startup files (.bashrc, .profile ...)'],
['sessions','konto','konto','leicht','db','JW','Angemeldete Sitzungen im Admin-Bereich','Logged-in sessions in the admin area'],
['joomla_api','konto','konto','leicht','db','J','API-Zugang (Web-Services und Tokens)','API access (web services and tokens)'],
['plaintext_creds','konto','konto','leicht','ssh','JW','Klartext-Zugangsdaten im Konto','Plaintext credentials in the account'],
['wp_cron','konto','','mittel','db','W','WordPress-Cron (geplante Aufgaben)','WordPress cron (scheduled tasks)'],
['htaccess','konfig','zugriffsregeln','leicht','ssh','JW','.htaccess-Dateien auf Manipulation prüfen','Check .htaccess files for tampering'],
['php_ini','konfig','zugriffsregeln','leicht','ssh','JW','PHP-Einstellungsdateien (.user.ini, php.ini)','PHP settings files (.user.ini, php.ini)'],
['php_settings','konfig','zugriffsregeln','leicht','ssh','JW','Kritische PHP-Einstellungen','Critical PHP settings'],
['htaccess_structure','konfig','zugriffsregeln','leicht','ssh','JW','.htaccess-Dateien: Aufbau und Verstecke','.htaccess files: structure and hiding places'],
['configuration','konfig','einstieg','leicht','ssh','J','Joomla-Konfiguration (configuration.php)','Joomla configuration (configuration.php)'],
['entry_points','konfig','einstieg','leicht','ssh','J','Einstiegsdateien und Template-Dateien','Entry files and template files'],
['joomla_core','konfig','einstieg','mittel','ssh','J','Joomla-Kern gegen Original prüfen','Compare Joomla core against the original'],
['config_integrity','konfig','einstieg','leicht','ssh','J','Integrität der configuration.php','Integrity of configuration.php'],
['wp_config','konfig','','leicht','ssh','W','WordPress-Konfiguration (wp-config.php)','WordPress configuration (wp-config.php)'],
['wp_entry_points','konfig','','leicht','ssh','W','Einstiegsdateien, Drop-ins und Must-Use-Plugins','Entry files, drop-ins and must-use plugins'],
['wp_core','konfig','','mittel','ssh','W','WordPress-Kern gegen Original prüfen','Compare WordPress core against the original'],
['wp_hidden_code','konfig','','mittel','ssh','W','Versteckter Code: Benutzer-Tarnung, Drop-ins, Platzhalter','Hidden code: user camouflage, drop-ins, placeholders'],
['security_ext','erweiterungen','ext_schutz','leicht','ssh','JW','Schutz durch eine Sicherheits-Erweiterung','Protection by a security extension'],
['backup_tool','erweiterungen','ext_sicherung','leicht','ssh','JW','Sicherungs-Erweiterung','Backup extension'],
['extensions_fs','erweiterungen','ext_pruefen','leicht','ssh','J','Erweiterungen und bekannte Sicherheitslücken','Extensions and known vulnerabilities'],
['vel_feed','erweiterungen','ext_pruefen','leicht','ssh','J','Aktuelle Joomla-Liste verwundbarer Erweiterungen (online)','Current Joomla list of vulnerable extensions (online)'],
['jed_listing','erweiterungen','ext_pruefen','mittel','ssh','J','Erweiterungen im offiziellen Joomla-Verzeichnis (JED) nachschlagen','Look up extensions in the official Joomla Extensions Directory (JED)'],
['ext_integrity','erweiterungen','ext_pruefen','mittel','ssh','J','Erweiterungen gegen das Paket des Herstellers prüfen','Check extensions against the vendor\'s package'],
['joomla_known_exploits','erweiterungen','ext_pruefen','leicht','ssh','J','Bekannte Angriffe: Helix3, JCE, Template-Defacement','Known attacks: Helix3, JCE, template defacement'],
['wp_plugins','erweiterungen','','leicht','ssh','W','Plugins und Themes inventarisieren und gegen Listen prüfen','Inventory plugins and themes and check against lists'],
['wp_plugins_online','erweiterungen','','mittel','ssh','W','Plugins und Themes online abgleichen','Compare plugins and themes online'],
['wp_plugin_integrity','erweiterungen','','mittel','ssh','W','Plugin-Dateien gegen das Original prüfen','Check plugin files against the original'],
['wp_theme_integrity','erweiterungen','','mittel','ssh','W','Theme-Dateien gegen das Original prüfen','Check theme files against the original'],
['woo_overview','erweiterungen','','leicht','db','W','WooCommerce: Überblick','WooCommerce: overview'],
['woo_api_keys','erweiterungen','','leicht','db','W','WooCommerce: API-Schlüssel','WooCommerce: API keys'],
['woo_webhooks','erweiterungen','','leicht','db','W','WooCommerce: Webhooks','WooCommerce: webhooks'],
['woo_gateways','erweiterungen','','leicht','db','W','WooCommerce: Zahlungsarten','WooCommerce: payment methods'],
['woo_managers','erweiterungen','','leicht','db','W','WooCommerce: Konten mit Shop-Rechten','WooCommerce: accounts with shop rights'],
['woo_exposed','erweiterungen','','leicht','web','W','WooCommerce: frei abrufbare Shop-Daten','WooCommerce: publicly accessible shop data'],
['db_access','datenbank','joomla_zugang','leicht','db','JW','Datenbank-Zugang vom Server aus','Database access from the server'],
['db_users','datenbank','joomla_konten','leicht','db','J','Benutzer und Administratoren','Users and administrators'],
['db_jce','datenbank','joomla_konten','leicht','db','J','JCE-Editor-Profile','JCE editor profiles'],
['db_actionlog','datenbank','joomla_konten','leicht','db','J','Joomla-Aktivitätsprotokoll (Admin-Aktionen)','Joomla activity log (admin actions)'],
['db_registration','datenbank','joomla_konten','leicht','db','J','Benutzer-Registrierung','User registration'],
['db_mfa','datenbank','joomla_konten','leicht','db','J','Zwei-Faktor-Anmeldung der Backend-Konten','Two-factor login of backend accounts'],
['db_admin_logins','datenbank','joomla_konten','leicht','db','J','Auffällige Anmeldungen im Backend','Suspicious backend logins'],
['db_textfilter','datenbank','joomla_einst','leicht','db','J','Textfilter der Benutzergruppen','Text filters of user groups'],
['db_upload_ext','datenbank','joomla_einst','leicht','db','J','Erlaubte Upload-Endungen der Medien','Allowed upload extensions of the media manager'],
['db_ext_age','datenbank','joomla_einst','leicht','db','J','Lange nicht aktualisierte Erweiterungen','Extensions not updated for a long time'],
['db_content','datenbank','joomla_code','mittel','db','J','Eingeschleuster Code in Artikeln, Modulen und Template-Einstellungen','Injected code in articles, modules and template settings'],
['db_extensions','datenbank','joomla_code','leicht','db','J','Erweiterungen: Datenbank gegen Dateien abgleichen','Extensions: compare database against files'],
['db_redirects','datenbank','joomla_code','leicht','db','J','Weiterleitungen, externe Menü-Links und geplante Aufgaben','Redirects, external menu links and scheduled tasks'],
['wp_db_users','datenbank','','leicht','db','W','Benutzer und Administratoren','Users and administrators'],
['wp_2fa','datenbank','','leicht','db','W','Zwei-Faktor und Anmeldeschutz (WordPress)','Two-factor and login protection (WordPress)'],
['wp_db_options','datenbank','','leicht','db','W','Einstellungen: Webadresse, Registrierung, aktive Plugins, Widgets','Settings: site URL, registration, active plugins, widgets'],
['wp_db_content','datenbank','','mittel','db','W','Eingeschleuster Code in Beiträgen, Optionen und Kommentaren','Injected code in posts, options and comments'],
['wp_db_hidden_options','datenbank','','leicht','db','W','Versteckte Optionen und WebSocket-Skripte in den Einstellungen','Hidden options and WebSocket scripts in the settings'],
['dbx_server','dbbereich','dbx_aufbau','leicht','db','JW','Datenbank-Server und Rechte des Zugangs','Database server and privileges of the access'],
['dbx_codescan','dbbereich','dbx_inject','hoch','db','JW','Datenbank auf eingeschleusten Code durchsuchen','Search the database for injected code'],
['dbx_anomalies','dbbereich','dbx_auffaellig','leicht','db','JW','Auffälligkeiten im Aufbau der Datenbank','Anomalies in the database structure'],
['dbx_incidents','dbbereich','dbx_lage','leicht','db','J','Aktuelle Sicherheitsvorfälle rund um die Datenbank','Current security incidents around the database'],
['wp_db_incidents','dbbereich','','leicht','db','W','Aktuelle Sicherheitslage: aktive Plugins','Current security situation: active plugins'],
['access_logs','logs','logs_spuren','hoch','ssh','JW','Zugriffsprotokoll auf dem Server nach Angriffsspuren durchsuchen','Search the server access log for attack traces'],
['local_logs','logs','logs_spuren','mittel','local','JW','Zugriffsprotokoll von diesem PC auswerten','Evaluate the access log from this PC'],
['joomla_logs','logs','logs_spuren','leicht','ssh','J','Joomla- und PHP-Fehlerprotokolle','Joomla and PHP error logs'],
['web_source','logs','besucher','leicht','web','JW','Webseite aus Besuchersicht prüfen',"Check the website from the visitor's perspective"],
['web_headers','logs','besucher','leicht','web','JW','HTTPS, Sicherheits-Header und Zertifikat prüfen','Check HTTPS, security headers and certificate'],
['joomla_api_exposure','logs','besucher','leicht','web','J','Joomla-API: Konfiguration ohne Anmeldung (CVE-2023-23752)','Joomla API: configuration without login (CVE-2023-23752)'],
['web_csp','logs','besucher','leicht','web','JW','Content-Security-Policy (CSP) prüfen','Check Content Security Policy (CSP)'],
['safe_browsing','logs','besucher','leicht','web','JW','Blacklist-Abgleich (Google Safe Browsing)','Blacklist check (Google Safe Browsing)'],
['tls_protocols','logs','besucher','leicht','web','JW','Verschlüsselungsprotokolle der Webseite (TLS)','Encryption protocols of the website (TLS)'],
['cookie_flags','logs','besucher','leicht','web','JW','Sicherheits-Merkmale der Cookies','Security attributes of cookies'],
['wp_logs','logs','','leicht','ssh','W','WordPress- und PHP-Fehlerprotokolle','WordPress and PHP error logs'],
['wp_exposure','logs','','leicht','web','W','Öffentlich abrufbare Dateien und Schnittstellen','Publicly accessible files and interfaces']
];

/* [id, titel de, risiko, sicherung, nur, titel en] */
var ACTIONS = [
['backup_now','Vollständige Sicherung anlegen','niedrig',true,'beide','Create a full backup'],
['fix_permissions',"Schreibrechte für 'alle' entfernen",'niedrig',false,'beide',"Remove write permissions for 'everyone'"],
['fix_update_perms','Schreibrecht für den Besitzer wiederherstellen','niedrig',false,'beide','Restore write permission for the owner'],
['wp_remove_maintenance','Hängenden Wartungsmodus beenden (.maintenance löschen)','niedrig',false,'wordpress','End stuck maintenance mode (delete .maintenance)'],
['check_updates','Nach Joomla- und Erweiterungs-Updates suchen','keine',false,'joomla','Search for Joomla and extension updates'],
['core_update','Joomla auf die neueste Version aktualisieren','hoch',true,'joomla','Update Joomla to the latest version'],
['update_extensions','Erweiterungen aktualisieren','hoch',true,'joomla','Update extensions'],
['clean_tmp','Temp-Ordner leeren (tmp und images/tmp)','mittel',false,'beide','Empty temp folders (tmp and images/tmp)'],
['delete_old_backups','Alte Sicherungen auf dem Server löschen','mittel',false,'beide','Delete old backups on the server'],
['remove_jce_profiles','Schädliche JCE-Profile löschen','mittel',false,'joomla','Delete malicious JCE profiles'],
['remove_shells','Hintertüren und PHP-Dateien in images in Quarantäne verschieben','mittel',false,'beide','Move backdoors and PHP files in images to quarantine'],
['restore_quarantine','Dateien aus der Quarantäne zurückholen','hoch',false,'beide','Restore files from quarantine'],
['delete_quarantine','Quarantäne-Ordner auf dem Server löschen','hoch',false,'beide','Delete quarantine folder on the server'],
['reset_htaccess','Hauptdatei .htaccess auf den Standard zurücksetzen','hoch',false,'beide','Reset the main .htaccess file to the default'],
['remove_db_code','Eingeschleusten Code in der Datenbank entfernen','hoch',false,'beide','Remove injected code in the database'],
['block_php_uploads','PHP-Ausführung im Bilder-Ordner sperren','mittel',false,'beide','Block PHP execution in the images folder'],
['wp_update','WordPress, Plugins und Themes aktualisieren','hoch',true,'wordpress','Update WordPress, plugins and themes'],
['joomla_core_reinstall','Joomla-Kerndateien neu einspielen','mittel',true,'joomla','Reinstall Joomla core files'],
['wp_core_reinstall','WordPress-Kerndateien neu installieren','mittel',true,'wordpress','Reinstall WordPress core files'],
['wp_fix_registration','Gefährliche Registrierungs-Einstellung zurücksetzen','niedrig',false,'wordpress','Reset dangerous registration setting'],
['wp_salts','Schlüssel und Salts in der wp-config.php erneuern','niedrig',false,'wordpress','Renew keys and salts in wp-config.php'],
['wp_disallow_edit','Dateibearbeitung im Dashboard sperren','niedrig',false,'wordpress','Disable file editing in the dashboard'],
['block_users','Verdächtige Benutzerkonten sperren','mittel',false,'beide','Block suspicious user accounts'],
['revoke_tokens','API-Tokens und Anwendungs-Passwörter widerrufen','mittel',false,'beide','Revoke API tokens and application passwords'],
['end_sessions','Alle angemeldeten Sitzungen beenden','niedrig',false,'beide','End all logged-in sessions'],
['deactivate_extension','Verwundbare Erweiterung ausschalten','mittel',false,'joomla','Deactivate vulnerable extension'],
['disable_api','Joomla-API (Web-Services) abschalten','mittel',false,'joomla','Switch off the Joomla API (web services)'],
['enable_autoupdate_api','API für automatische Joomla-Updates einschalten','mittel',false,'joomla','Enable the API for automatic Joomla updates'],
['wp_deactivate_plugin','Verwundbares Plugin ausschalten','mittel',false,'wordpress','Deactivate vulnerable plugin'],
['install_security','Sicherheits-Erweiterung installieren','mittel',true,'beide','Install security extension'],
['install_backup','Sicherungs-Erweiterung installieren','mittel',true,'beide','Install backup extension'],
['clear_cache','Joomla-Cache leeren','niedrig',false,'joomla','Clear Joomla cache'],
['harden_headers','Sicherheits-Header setzen','mittel',false,'beide','Set security headers'],
['harden_hsts','HSTS aktivieren (Browser erzwingen https)','hoch',false,'beide','Enable HSTS (browsers enforce https)'],
['harden_listing','Ordnerlisten abschalten','niedrig',false,'wordpress','Disable directory listings'],
['wp_block_xmlrpc','XML-RPC von WordPress sperren','niedrig',false,'wordpress','Block WordPress XML-RPC'],
['harden_perms','Dateirechte auf Sollwerte setzen','mittel',false,'beide','Set file permissions to target values']
];

/* Beschriftungen als [de, en] */
var NEEDS_LBL={ssh:['SSH','SSH'],web:['Web','Web'],db:['Datenbank','Database'],local:['Lokal','Local']};
var NEEDS_TXT={
ssh:['SSH-Verbindung zum Server (nur lesende Befehle)','SSH connection to the server (read-only commands)'],
web:['Öffentlicher Abruf der Seite über https','Public retrieval of the site over https'],
db:['Datenbankzugang (lesende SELECT-Abfragen über das mysql-Programm auf dem Server)','Database access (read-only SELECT queries via the mysql program on the server)'],
local:['Dateien auf diesem PC (z. B. gesicherte Zugriffsprotokolle)','Files on this PC (e.g. saved access logs)']
};
var LAST_TXT={leicht:['geringe Serverlast','low server load'],mittel:['mittlere Serverlast','medium server load'],hoch:['hohe Serverlast','high server load']};
var LAST_WORD={leicht:['leicht','low'],mittel:['mittel','medium'],hoch:['hoch','high']};
var LOAD_N={leicht:1,mittel:2,hoch:3};
var RISK={keine:['keine','none'],niedrig:['niedrig','low'],mittel:['mittel','medium'],hoch:['hoch','high']};

function gTitle(id){var g=GM[id];return g?(LANG==='en'?g[3]:g[1]):id}
function gDesc(id){var g=GM[id];return g?(LANG==='en'?g[4]:g[2]):''}
function clName(k){var p=CL[k];return p?pick(p):k}
function cTitle(c){return LANG==='en'?c[7]:c[6]}
function aTitle(a){return LANG==='en'?a[5]:a[1]}
function loadBadge(l){
  var n=LOAD_N[l];
  return '<span class="load t-'+l+'" title="'+esc(pick(LAST_TXT[l]))+'"><span aria-hidden="true">'+'●'.repeat(n)+'<span class="faint">'+'●'.repeat(3-n)+'</span></span> '+pick(LAST_WORD[l])+'</span>';
}
function sysBadges(s){return (s.indexOf('J')>-1?'<span class="badge j">Joomla</span>':'')+(s.indexOf('W')>-1?'<span class="badge w">WordPress</span>':'')}

var cs={cms:'all',last:'all',needs:'all',group:'all'};
var query='';

/* ===== Kennzahlen ===== */
function renderStats(){
  var nJ=CHECKS.filter(function(c){return c[5].indexOf('J')>-1}).length;
  var nW=CHECKS.filter(function(c){return c[5].indexOf('W')>-1}).length;
  $('#stats').innerHTML=[
    [CHECKS.length,T('Prüfungen, nur lesend','checks, read-only'),''],
    [ACTIONS.length,T('Aktionen mit Bestätigung','actions with confirmation'),' is-accent'],
    [GROUPS.length,T('Prüfgruppen','check groups'),''],
    [nJ+' / '+nW,'Joomla / WordPress',' is-accent'],
    ['DE / EN',T('Sprachen','languages'),'']
  ].map(function(s){return '<div class="stat'+s[2]+'"><strong>'+s[0]+'</strong> <span>'+s[1]+'</span></div>'}).join('');
}

/* ===== Prüfkatalog: Gruppe → Untergruppe → Prüfung ===== */
function passes(c){
  var q=norm(query);
  return (cs.cms==='all'||c[5].indexOf(cs.cms)>-1) && (cs.last==='all'||c[3]===cs.last) && (cs.needs==='all'||c[4]===cs.needs) &&
    (!q || norm(c[0]+' '+c[6]+' '+c[7]+' '+gTitle(c[1])+' '+clName(c[2]||'_wp')).indexOf(q)>-1);
}
function gitem(key,num,title,n){
  var on=(cs.group===key);
  return '<button type="button" class="gitem'+(on?' is-on':'')+(n?'':' is-zero')+'" data-g="'+key+'"'+(on?' aria-current="true"':'')+'><span class="gn">'+num+'</span><span class="gt">'+esc(title)+'</span><span class="gc">'+n+'</span></button>';
}
function renderGnav(base){
  var h='<p class="gnav-title">'+T('Prüfgruppen','Check groups')+'</p>'+gitem('all','∑',T('Alle Gruppen','All groups'),base.length);
  GROUPS.forEach(function(g,i){
    h+=gitem(g[0],String(i+1),gTitle(g[0]),base.filter(function(c){return c[1]===g[0]}).length);
  });
  $('#gnav').innerHTML=h;
}
function cardHtml(c){
  var sys=(c[5].indexOf('J')>-1?'Joomla':'')+(c[5]==='JW'?T(' und ',' and '):'')+(c[5].indexOf('W')>-1?'WordPress':'');
  return '<details class="card"><summary>'+
    '<span class="card-row"><span class="card-id mono">'+esc(c[0])+'</span>'+loadBadge(c[3])+'</span>'+
    '<span class="card-title">'+esc(cTitle(c))+'</span>'+
    '<span class="meta">'+sysBadges(c[5])+'<span class="badge">'+esc(pick(NEEDS_LBL[c[4]]))+'</span></span>'+
    '</summary><dl class="detail">'+
    '<dt>ID</dt><dd class="mono">'+esc(c[0])+'</dd>'+
    '<dt>'+T('Gruppe','Group')+'</dt><dd>'+esc(gTitle(c[1]))+'</dd>'+
    '<dt>'+T('Thema','Topic')+'</dt><dd>'+esc(clName(c[2]||'_wp'))+' <span class="mono dim">('+esc(c[2]||'–')+')</span></dd>'+
    '<dt>'+T('Last','Load')+'</dt><dd>'+pick(LAST_WORD[c[3]])+' ('+pick(LAST_TXT[c[3]])+')</dd>'+
    '<dt>'+T('Braucht','Needs')+'</dt><dd>'+esc(pick(NEEDS_TXT[c[4]]))+'</dd>'+
    '<dt>'+T('Systeme','Systems')+'</dt><dd>'+sys+'</dd>'+
    '<dt>'+T('Art','Type')+'</dt><dd>'+T('rein lesend','read-only')+'</dd>'+
    '</dl></details>';
}
function renderChecks(){
  var base=CHECKS.filter(passes);
  renderGnav(base);
  var list=cs.group==='all'?base:base.filter(function(c){return c[1]===cs.group});
  $('#cInfo').textContent=list.length+T(' von ',' of ')+CHECKS.length+T(' Prüfungen',' checks');
  if(!list.length){ $('#cList').innerHTML='<div class="empty">'+T('Keine Prüfung passt zu diesen Filtern.','No check matches these filters.')+'</div>'; return; }
  var html='';
  GROUPS.forEach(function(g,gi){
    if(cs.group!=='all' && cs.group!==g[0]) return;
    var items=list.filter(function(c){return c[1]===g[0]});
    if(!items.length) return;
    html+='<div class="gblock"><div class="ghead"><span class="num">'+(gi+1)+'</span><h3>'+esc(gTitle(g[0]))+'</h3><em>'+items.length+T(' Treffer',' matches')+'</em><p>'+esc(gDesc(g[0]))+'</p></div>';
    var keys=[]; items.forEach(function(c){var k=c[2]||'_wp'; if(keys.indexOf(k)<0) keys.push(k)});
    keys.sort(function(a,b){return (a==='_wp')-(b==='_wp')});
    keys.forEach(function(k){
      var sub=items.filter(function(c){return (c[2]||'_wp')===k});
      html+='<div class="cl">'+esc(clName(k))+' <em>('+sub.length+')</em></div><div class="grid grid--2">'+sub.map(cardHtml).join('')+'</div>';
    });
    html+='</div>';
  });
  $('#cList').innerHTML=html;
}

/* ===== Aktionen nach Risiko (Sicherung mit Fußnote 1) ===== */
function renderActions(){
  var order=['keine','niedrig','mittel','hoch'];
  $('#actions').innerHTML=order.map(function(r){
    var items=ACTIONS.filter(function(a){return a[2]===r});
    if(!items.length) return '';
    return '<div class="acol t-'+r+'"><h3>'+T('Risiko: ','Risk: ')+pick(RISK[r])+' <em>'+items.length+'</em></h3><ul>'+items.map(function(a){
      var sys=a[4]==='beide'?'Joomla + WordPress':(a[4]==='joomla'?T('nur Joomla','Joomla only'):T('nur WordPress','WordPress only'));
      return '<li>'+esc(aTitle(a))+'<code>'+esc(a[0])+'</code><span class="sys">'+sys+'</span>'+(a[3]?' · <span class="bk">'+T('mit Sicherung','with backup')+'<sup><a href="#fn1" title="'+T('Fußnote','Footnote')+'">1</a></sup></span>':'')+'</li>';
    }).join('')+'</ul></div>';
  }).join('');
}

/* ===== Dashboard: Downloads, Sterne und neueste Version von GitHub ===== */
var DASH={dl:null,stars:null,ver:'',err:''};
function nf(n){try{return Number(n).toLocaleString(LANG==='en'?'en-US':'de-DE')}catch(e){return String(n)}}
/* Bezeichnung und Hinweis stehen in getrennten Zeilen mit Leerzeichen dazwischen */
function dashTile(val,label,note,acc){
  return '<div class="stat'+(acc?' is-accent':'')+'"><strong>'+esc(val)+'</strong> <span>'+esc(label)+'</span> '+(note?'<small>'+esc(note)+'</small>':'')+'</div>';
}
function renderDash(){
  var el=$('#dash'); if(!el) return;
  var D=DASH, none='–', waiting=(repo() && !D.err && D.dl===null), gerr='';
  if(!repo()) gerr=T('GitHub: Adresse noch nicht eingetragen','GitHub: address not set yet');
  else if(D.err==='limit') gerr=T('GitHub: Limit erreicht, bitte später neu laden','GitHub: rate limit reached, please reload later');
  else if(D.err) gerr=T('GitHub: nicht erreichbar','GitHub: not reachable');
  el.innerHTML=
    dashTile(D.dl!==null?nf(D.dl):(waiting?'…':none),'Downloads',D.dl!==null?T('nur Release-Dateien','release files only'):gerr,false)+
    dashTile(D.stars!==null?nf(D.stars):(waiting?'…':none),T('GitHub-Sterne','GitHub stars'),D.stars!==null?T('GitHub kennt keine Bewertungen','GitHub has no ratings'):gerr,true)+
    dashTile(D.ver||(waiting?'…':none),T('Neueste Version','Latest version'),D.ver?'':(D.dl!==null?T('noch kein Release','no release yet'):gerr),false);
}
/* Abruf ohne Cookies und ohne Referrer */
var FETCH_OPT={credentials:'omit',referrerPolicy:'no-referrer'};
function getJson(url){
  return fetch(url,FETCH_OPT).then(function(r){
    if(r.status===403||r.status===429) throw new Error('limit');
    if(!r.ok) throw new Error('http');
    return r.json();
  });
}
function loadDash(){
  var R=repo(); if(!R) return;
  var key='claudia_gh_'+R, cached=null;
  try{cached=JSON.parse(localStorage.getItem(key)||'null')}catch(e){}
  if(cached && num(cached.t)!==null && Date.now()-cached.t<3600000 && num(cached.dl)!==null && num(cached.stars)!==null){
    DASH.dl=num(cached.dl); DASH.stars=num(cached.stars);
    var cv=String(cached.ver||''); DASH.ver=VER_RE.test(cv)?cv:'';
    renderDash();
  }else if(window.fetch){
    var base='https://api.github.com/repos/'+R;
    Promise.all([getJson(base),getJson(base+'/releases?per_page=100')]).then(function(r){
      var rel=Array.isArray(r[1])?r[1]:[], dl=0;
      rel.forEach(function(x){ if(x && Array.isArray(x.assets)) x.assets.forEach(function(a){ dl+=num(a && a.download_count)||0; }); });
      var tag=(rel.length && rel[0])?String(rel[0].tag_name||''):'';
      DASH.dl=dl; DASH.stars=num(r[0] && r[0].stargazers_count)||0; DASH.ver=VER_RE.test(tag)?tag:'';
      try{localStorage.setItem(key,JSON.stringify({t:Date.now(),dl:DASH.dl,stars:DASH.stars,ver:DASH.ver}))}catch(e){}
      renderDash();
    }).catch(function(e){ DASH.err=(e && e.message==='limit')?'limit':'net'; renderDash(); });
  }else{ DASH.err='net'; renderDash(); }
}

/* ===== Titel und Meta-Angaben je Sprache (Suchmaschinen, Link-Vorschau) ===== */
function setMeta(sel,attr,val){var m=$(sel); if(m) m.setAttribute(attr,val)}
function renderSeo(){
  var title=T('CLAUDIA – Malware-Scanner für Joomla, WordPress & Shops','CLAUDIA – Malware Scanner for Joomla, WordPress & Shops');
  var desc=T('Kostenloser Malware-Scanner per SSH für Joomla, WordPress, Drupal, TYPO3, Contao, PrestaShop und Shopware. Nur lesend, Änderungen mit Vorschau und Sicherung.','Free malware scanner over SSH for Joomla, WordPress, Drupal, TYPO3, Contao, PrestaShop and Shopware. Read-only checks, fixes with preview and backup.');
  document.title=title;
  setMeta('meta[name="description"]','content',desc);
  setMeta('meta[property="og:title"]','content',title);
  setMeta('meta[property="og:description"]','content',desc);
  setMeta('meta[property="og:locale"]','content',T('de_DE','en_US'));
  setMeta('meta[property="og:locale:alternate"]','content',T('en_US','de_DE'));
  setMeta('meta[name="twitter:title"]','content',title);
  setMeta('meta[name="twitter:description"]','content',desc);
}

/* ===== Sprache umschalten (jeder Teil einzeln abgesichert) ===== */
function setLang(l){
  LANG=(l==='en')?'en':'de';
  document.documentElement.lang=LANG;
  try{localStorage.setItem('claudia_lang',LANG)}catch(e){}
  safe('texte',function(){
    $$('[data-i]').forEach(function(el){
      var k=el.getAttribute('data-i');
      el.innerHTML=(LANG==='en'&&EN[k]!==undefined)?EN[k]:DE[k];
    });
  });
  safe('sprach-knoepfe',function(){
    $$('.lang button').forEach(function(b){b.classList.toggle('is-on',b.getAttribute('data-lang')===LANG)});
    var q=$('#q'); if(q){ q.placeholder=T('Prüfungen suchen …','Search checks …'); q.setAttribute('aria-label',T('Prüfungen suchen','Search checks')); }
    searchSync();
  });
  safe('seo',renderSeo);
  safe('kennzahlen',renderStats);
  safe('pruefkatalog',renderChecks);
  safe('aktionen',renderActions);
  safe('dashboard',renderDash);
  safe('externe-links',extLinks);
  spyUpdate();
}

/* ===== Logo: eingebettet → gewählt → assets → transparentes Logo → nur Hinweis ===== */
safe('logo',function(){
  var nl=$('#navLogo');
  nl.addEventListener('error',function(){nl.hidden=true});
  if(nl.complete && nl.naturalWidth===0) nl.hidden=true;

  var img=$('#banner'), hint=$('#bannerHint'), inp=$('#bannerFile'), hero=$('#top');
  var stored=null; try{stored=localStorage.getItem('claudia_banner')}catch(e){}
  if(stored && !okImg(stored)){ stored=null; try{localStorage.removeItem('claudia_banner')}catch(e){} }
  var C=[];
  if(okImg(BANNER_DATA)) C.push({s:BANNER_DATA,logo:false});
  if(stored) C.push({s:stored,logo:false});
  ['assets/claudia-banner.jpg','assets/claudia-banner.jpeg','assets/claudia-banner.png','assets/claudia-banner.webp','claudia-banner.jpg','claudia-banner.png'].forEach(function(p){C.push({s:p,logo:false})});
  ['assets/claudia-logo.png','claudia-logo.png'].forEach(function(p){C.push({s:p,logo:true})});
  var i=0, locked=false;
  function showImg(c){
    img.hidden=false;
    img.classList.toggle('is-photo',!c.logo);
    img.classList.toggle('is-logo',c.logo);
    hint.hidden=!c.logo;
    img.removeAttribute('src'); img.src=c.s;
  }
  function none(){ img.hidden=true; hint.hidden=false; }
  function next(){ if(i>=C.length){ none(); return; } showImg(C[i]); }
  img.addEventListener('error',function(){ if(locked) return; i++; next(); });
  /* nur PNG, JPEG, WebP, GIF bis 10 MB */
  function apply(f){
    if(!f || !FILE_RE.test(f.type) || f.size>10485760) return;
    var r=new FileReader();
    r.onload=function(){
      if(!okImg(r.result)) return;
      locked=true; showImg({s:r.result,logo:false});
      try{localStorage.setItem('claudia_banner',r.result)}catch(e){}
    };
    r.readAsDataURL(f);
  }
  inp.addEventListener('change',function(){apply(inp.files&&inp.files[0])});
  hero.addEventListener('dragover',function(e){e.preventDefault();hero.classList.add('is-drag')});
  hero.addEventListener('dragleave',function(){hero.classList.remove('is-drag')});
  hero.addEventListener('drop',function(e){e.preventDefault();hero.classList.remove('is-drag');apply(e.dataTransfer&&e.dataTransfer.files&&e.dataTransfer.files[0])});
  next();
});

/* ===== Download-Knopf: Link aus DOWNLOAD_URL (nur https) oder GITHUB_REPO, auch in die strukturierten Daten ===== */
safe('download',function(){
  var b=$('#dlBtn'), h=$('#dlHint');
  var url=httpsUrl(DOWNLOAD_URL)||(repo()?'https://github.com/'+repo()+'/releases/latest':'');
  if(url){
    b.setAttribute('href',url); b.setAttribute('rel','noopener noreferrer'); b.setAttribute('target','_blank'); h.hidden=true;
    var ld=$('#ld');
    if(ld){
      try{ var o=JSON.parse(ld.textContent); o.downloadUrl=url; ld.textContent=JSON.stringify(o); }catch(e){}
    }
  }else{
    b.removeAttribute('href'); b.setAttribute('aria-disabled','true'); b.classList.add('is-off'); h.hidden=false;
  }
});

/* ===== Navigation: aktuellen Abschnitt beim Scrollen markieren ===== */
safe('scrollspy',function(){
  var links=$$('#navlinks a[data-spy]');
  var secs=links.map(function(a){return $(a.getAttribute('href'))});
  var box=$('#navlinks'), curIdx=-2, ticking=false;
  function update(){
    ticking=false;
    /* Messlinie richtet sich nach der echten Höhe der Navigation (auf dem Handy zweizeilig) */
    var nv=$('.nav'), line=(nv?nv.offsetHeight:72)+30;
    var y=window.pageYOffset||document.documentElement.scrollTop||0, active=-1, i;
    for(i=0;i<secs.length;i++){ if(secs[i] && secs[i].getBoundingClientRect().top<=line) active=i; }
    if(window.innerHeight+y>=document.documentElement.scrollHeight-4) active=secs.length-1;
    if(active===curIdx) return;
    curIdx=active;
    links.forEach(function(a,k){
      var on=(k===active);
      a.classList.toggle('is-active',on);
      if(on) a.setAttribute('aria-current','true'); else a.removeAttribute('aria-current');
    });
    if(active>=0 && box && box.scrollWidth>box.clientWidth){
      var a=links[active];
      box.scrollLeft=a.offsetLeft-(box.clientWidth-a.offsetWidth)/2;
    }
  }
  function req(){ if(!ticking){ ticking=true; (window.requestAnimationFrame||function(f){setTimeout(f,16)})(update); } }
  window.addEventListener('scroll',req,{passive:true});
  window.addEventListener('resize',req);
  window.addEventListener('hashchange',req);
  spyUpdate=function(){ curIdx=-2; req(); };
  update();
});

/* ===== Gruppenleiste, Filter, Suche ===== */
safe('gruppenleiste',function(){
  $('#gnav').addEventListener('click',function(e){
    var b=e.target.closest?e.target.closest('.gitem'):null; if(!b) return;
    cs.group=b.getAttribute('data-g'); renderChecks();
  });
});
safe('filter',function(){
  function setChips(k,v){
    $$('.chip[data-k="'+k+'"]',$('#cf')).forEach(function(x){
      var on=(x.getAttribute('data-v')===v);
      x.classList.toggle('is-on',on); x.setAttribute('aria-pressed',on?'true':'false');
    });
  }
  $('#cf').addEventListener('click',function(e){
    var b=e.target.closest?e.target.closest('.chip[data-k]'):null; if(!b) return;
    var k=b.getAttribute('data-k'); cs[k]=b.getAttribute('data-v');
    setChips(k,cs[k]); renderChecks();
  });
  $('#cReset').addEventListener('click',function(){
    cs={cms:'all',last:'all',needs:'all',group:'all'};
    ['cms','last','needs'].forEach(function(k){setChips(k,'all')});
    $('#q').value=''; query=''; searchSync(); renderChecks();
  });
});
safe('suche',function(){
  var qi=$('#q'), box=qi.parentNode;
  /* Löschknopf (×) hinten im Suchfeld: leert den ganzen Text auf einmal */
  var clr=document.createElement('button');
  clr.type='button'; clr.className='sclear'; clr.hidden=true; clr.textContent='\u00d7';
  box.appendChild(clr);
  searchSync=function(){
    var has=qi.value!=='';
    clr.hidden=!has;
    box.classList.toggle('has-text',has);
    clr.title=T('Suche löschen','Clear search');
    clr.setAttribute('aria-label',T('Suche löschen','Clear search'));
  };
  function clearSearch(){ qi.value=''; query=''; searchSync(); renderChecks(); }
  clr.addEventListener('click',function(){ clearSearch(); qi.focus(); });
  qi.addEventListener('input',function(){query=qi.value;searchSync();renderChecks()});
  document.addEventListener('keydown',function(e){
    var tag=document.activeElement&&document.activeElement.tagName;
    if(e.key==='/' && !/INPUT|SELECT|TEXTAREA/.test(tag)){
      e.preventDefault(); qi.focus();
      var s=$('#pruefungen'); if(s&&s.scrollIntoView) s.scrollIntoView();
    }
    if(e.key==='Escape' && document.activeElement===qi){clearSearch();qi.blur()}
  });
  searchSync();
});

/* ===== Sprachschalter und Startsprache ===== */
safe('sprachschalter',function(){
  $$('.lang button').forEach(function(b){b.addEventListener('click',function(){setLang(b.getAttribute('data-lang'))})});
});
safe('start',function(){
  var l='';
  try{ var m=/[?&]lang=(de|en)/.exec(location.search); if(m) l=m[1]; }catch(e){}
  if(!l){ try{l=localStorage.getItem('claudia_lang')||''}catch(e){} }
  if(!l){ l=(navigator.language||'de').toLowerCase().indexOf('de')===0?'de':'en'; }
  setLang(l);
});
safe('dashboard-laden',loadDash);

/* Marke für die Diagnose in index.html: das Skript wurde bis zum Ende ausgeführt */
window.CLAUDIA_LOADED=true;
})();