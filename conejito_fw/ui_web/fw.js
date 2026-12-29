/* CONEJITO Framework - gemeinsamer Teil der Web-Oberfläche (reines JavaScript, keine Fremdbibliotheken).
   Enthält: h() und $() (DOM nur als Text, nie innerHTML), api() mit Schutzkopf X-App, Sprachen (gleiche Satzlogik wie core/i18n.py),
   Titelleiste des rahmenlosen Fensters (Minimieren, Maximieren, Schließen, Ziehgriffe), Lebenszeichen für den Wächter, Codezeilen in der
   Fußzeile, Dialograhmen mit X in der Ecke, Hilfe-Ansicht (stehende Seitenleiste, eigenes Schließen, Esc), Toast.
   Das Programm lädt diese Datei vor seiner eigenen (index.html: <script src="/fw.js"></script><script src="/app.js"></script>). */
"use strict";

const FW = { header: "X-App", loc: 0 };
/* Sitzungsgeheimnis (core/server.py, secret_header): kommt einmal im Adress-Fragment (#t=...), das nie an einen Server geht, und bleibt nur in
   diesem Tab (an Adresse und Port gebunden). Ohne Geheimnis gilt wie bisher "1". */
const FW_SESSION = (() => {
  if (typeof location === "undefined") return "1";
  const m = /^#t=([\w-]+)$/.exec(location.hash || "");
  let t = m ? m[1] : "";
  try { if (t) sessionStorage.setItem("fw_t", t); else t = sessionStorage.getItem("fw_t") || ""; } catch (e) { /* ohne Speicher gilt es bis zum Neuladen */ }
  if (m) history.replaceState(null, "", location.pathname);
  return t || "1";
})();
function fwHeaders(extra) { return Object.assign({ [FW.header]: FW_SESSION }, extra || {}); }
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value" || k === "checked" || k === "disabled" || k === "hidden" || k === "open") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const $ = (sel, root) => (root || document).querySelector(sel);
async function api(path, body) {
  const opt = { headers: fwHeaders() };
  if (body !== undefined) { opt.method = "POST"; opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
  const r = await fetch(path, opt);
  const j = await r.json().catch(() => ({ error: "Ungültige Antwort." }));
  if (!r.ok) throw j;
  return j;
}
function toast(text, ms) {
  let box = $("#fw-toast");
  if (!box) { box = h("div", { id: "fw-toast", role: "status", "aria-live": "polite" }); document.body.append(box); }
  const t = h("div", { class: "fw-toast", text });
  box.append(t);
  setTimeout(() => t.remove(), ms || 4500);
}

/* ------------------------------------------------------------------ Sprachen (aus CLAUDIA app.js) */
const L = { code: "de", exact: new Map(), tpl: [], cache: new Map(), obs: null };
const L_ABBR = ["z. B.", "d. h.", "u. a.", "u. U.", "z. T.", "i. d. R.", "s. o.", "s. u.", "o. ä.", "v. a.", "ca.", "bzw.", "evtl.", "ggf.", "Nr.", "usw.", "etc.", "inkl.", "vgl.", "max.", "min.", "ggü.", "Dr.", "Abs.", "Std.", "Sek."];
const L_PH = /%(?:\d+\$)?[-+ 0#]*\d*(?:\.\d+)?[sdifx]|\{\d*\}|\{[a-z_]+\}/g;
const L_BOUND = /(?<=[.!?:])(\s+)(?=[A-ZÄÖÜ0-9%{„"'(\[])/g;
const L_ARROW = /(\s+(?:->|<-|\|)\s+)/;
const L_DASH = /(\s+-\s+)/;
const L_ATTRS = ["title", "placeholder", "aria-label", "alt"];
const reEsc = x => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
function lAfterAbbr(before) {
  for (const a of L_ABBR) if (before.endsWith(a) && (before.length === a.length || !/[A-Za-z0-9ÄÖÜäöüß]/.test(before[before.length - a.length - 1]))) return true;
  const toks = before.split(/\s+/).filter(Boolean);
  return toks.length > 0 && /^[A-Za-zÄÖÜäöü]\.$/.test(toks[toks.length - 1].replace(/^[("'\[]+/, ""));
}
function splitSentences(text) {
  const out = [];
  text.split(/(\n+)/).forEach((line, i) => {
    if (i % 2) { out.push(line); return; }
    let pos = 0;
    for (const m of line.matchAll(L_BOUND)) {
      if (lAfterAbbr(line.slice(pos, m.index))) continue;
      out.push(line.slice(pos, m.index), m[1]);
      pos = m.index + m[1].length;
    }
    out.push(line.slice(pos));
  });
  return out;
}
function setCatalog(payload) {
  L.code = (payload && payload.code) || "de";
  L.exact = new Map(); L.tpl = []; L.cache = new Map();
  const msg = (payload && payload.msg) || {};
  for (const [k, v] of Object.entries(msg)) {
    if (!v || v === k) continue;
    const phs = k.match(L_PH);
    if (!phs) { L.exact.set(k, v); continue; }
    let rx = "", pos = 0, m;
    L_PH.lastIndex = 0;
    while ((m = L_PH.exec(k))) {
      rx += reEsc(k.slice(pos, m.index)) + (/^%.*[dif]$/.test(m[0]) ? "([-+]?\\d[\\d.,]*)" : "([\\s\\S]*?)");
      pos = m.index + m[0].length;
    }
    rx += reEsc(k.slice(pos));
    if (!/\{\d+\}/.test(v)) L.exact.set(k, v);
    L.tpl.push({ rx: new RegExp("^" + rx + "$"), v, lit: k.replace(L_PH, "").length });
  }
  L.tpl.sort((a, b) => b.lit - a.lit);
}
function lFill(v, groups) {
  if (/\{\d+\}/.test(v)) return v.replace(/\{(\d+)\}/g, (m, n) => (+n > 0 && +n <= groups.length ? groups[+n - 1] : m));
  let i = 0;
  return v.replace(L_PH, m => (i < groups.length ? groups[i++] : m));
}
function trOne(s) {
  if (L.exact.has(s)) return L.exact.get(s);
  for (const t of L.tpl) { const m = t.rx.exec(s); if (m) return lFill(t.v, m.slice(1).map(g => (g && g.length <= 120 && L.exact.has(g) ? L.exact.get(g) : g))); }
  if (L_ARROW.test(s)) return s.split(L_ARROW).map((p, i) => (i % 2 ? p : (p.trim() ? p.slice(0, p.indexOf(p.trim())) + trOne(p.trim()) + p.slice(p.indexOf(p.trim()) + p.trim().length) : p))).join("");
  if (L_DASH.test(s)) {
    const out = s.split(L_DASH).map((p, i) => (i % 2 ? p : (p.trim() ? p.slice(0, p.indexOf(p.trim())) + trOne(p.trim()) + p.slice(p.indexOf(p.trim()) + p.trim().length) : p))).join("");
    if (out !== s) return out;
  }
  const look = x => { const r = L.exact.get(x); if (r !== undefined) return r; for (const t of L.tpl) { const m = t.rx.exec(x); if (m) return lFill(t.v, m.slice(1)); } };
  const lm = /^([^:\n]{2,60}:)(\s+)(\S[\s\S]*)$/.exec(s);
  if (lm) {
    let lab = look(lm[1]);
    if (lab === undefined) { const b = look(lm[1].slice(0, -1)); if (b !== undefined) lab = b + ":"; }
    if (lab !== undefined) return lab + lm[2] + trOne(lm[3]);
  }
  for (const end of [".", ":"]) if (s.endsWith(end) && s.length > 2) { const r = look(s.slice(0, -1)); if (r !== undefined) return r + end; }
  return s;
}
function trCore(p) { const core = p.trim(); return core ? p.slice(0, p.indexOf(core)) + trOne(core) + p.slice(p.indexOf(core) + core.length) : p; }
function lMatch(x) {                                    // nur Schlüssel/Vorlage, ohne Ersatzstrategien
  if (L.exact.has(x)) return L.exact.get(x);
  for (const t of L.tpl) { const m = t.rx.exec(x); if (m) return lFill(t.v, m.slice(1).map(g => (g && g.length <= 120 && L.exact.has(g) ? L.exact.get(g) : g))); }
  return undefined;
}
function trSentences(parts) {                           // wie Catalog._sentences: bis zu 3 Nachbarsätze zusammen versuchen
  let out = "", i = 0; const n = parts.length;
  while (i < n) {
    let used = 1, res;
    if (parts[i].trim() && lMatch(parts[i].trim()) === undefined) {
      for (const span of [3, 2]) {
        const j = i + 2 * (span - 1);
        if (j < n) {
          const joined = parts.slice(i, j + 1).join(""), r = lMatch(joined.trim());
          if (r !== undefined) { const c = joined.trim(); res = joined.slice(0, joined.indexOf(c)) + r + joined.slice(joined.indexOf(c) + c.length); used = 2 * span - 1; break; }
        }
      }
    }
    out += res !== undefined ? res : trCore(parts[i]);
    i += used;
    if (i < n) { out += parts[i]; i++; }
  }
  return out;
}
function tr(text) {
  if (L.code === "de" || !text || typeof text !== "string") return text;
  const c = L.cache.get(text);
  if (c !== undefined) return c;
  let res = L.exact.get(text);
  if (res === undefined) res = trSentences(splitSentences(text));
  if (L.cache.size > 20000) L.cache.clear();
  L.cache.set(text, res);
  return res;
}
/* Jeder Textknoten und jedes Attribut merkt sich den deutschen Ursprungstext, damit beim Umschalten wieder neu übersetzt werden kann. */
const L_NODES = new WeakMap();
function lText(node) {
  const rec = L_NODES.get(node);
  const src = rec && node.data === rec.out ? rec.src : node.data;
  const out = tr(src);
  L_NODES.set(node, { src, out });
  if (node.data !== out) node.data = out;
}
function lAttrs(el) {
  let rec = L_NODES.get(el); if (!rec) { rec = {}; L_NODES.set(el, rec); }
  for (const a of L_ATTRS) {
    const cur = el.getAttribute(a);
    if (cur === null) continue;
    const r = rec[a];
    const src = r && cur === r.out ? r.src : cur;
    const out = tr(src);
    rec[a] = { src, out };
    if (cur !== out) el.setAttribute(a, out);
  }
}
function lWalk(root) {
  if (root.nodeType === 3) { lText(root); return; }
  if (root.nodeType !== 1 || /^(SCRIPT|STYLE|CODE|PRE|TEXTAREA)$/.test(root.tagName) || root.closest && root.closest("[data-nt]")) {
    if (root.nodeType === 1 && root.tagName === "TEXTAREA" && !root.closest("[data-nt]")) lAttrs(root);   // Platzhalter ja, Inhalt nein
    return;
  }
  lAttrs(root);
  for (const k of root.childNodes) lWalk(k);
}
function lStart() {
  if (L.obs) return;
  L.obs = new MutationObserver(list => {
    for (const m of list) {
      if (m.type === "characterData") lText(m.target);
      else if (m.type === "attributes") lAttrs(m.target);
      else m.addedNodes.forEach(n => lWalk(n));
    }
  });
  L.obs.observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: L_ATTRS });
}
/* Codezeilen in der Fußzeile: beim Bauen gezählt (ohne Kommentare und Docstrings); Tausendertrennzeichen wie in der gewählten Sprache (28.083 / 28,083). */
function applyLang(payload) {
  setCatalog(payload);
  const m = (payload && payload.meta) || {};
  document.documentElement.lang = m.html || L.code;
  lStart();
  lWalk(document.body);
  showLoc();
}

/* ------------------------------------------------------------------ Fußzeile: Codezeilen (beim Bauen gezählt), Tausendertrennzeichen je Sprache */
function showLoc(n) {
  if (n !== undefined) FW.loc = Number(n) || 0;
  const num = $("#fw-locn"), box = $("#fw-loc");
  if (!num || !box || !(FW.loc > 0)) return;
  num.textContent = FW.loc.toLocaleString(L.code === "de" ? "de-DE" : "en-US");
  box.hidden = false;
}

/* ------------------------------------------------------------------ Support-Paket: Vorschau, "Speichern unter ...", sofortige Rückmeldung
   fwSupport(box) liefert { create, show }. box = Element, in dem Rückmeldung und Vorschau erscheinen (direkt unter dem Knopf); create ist der Klick-Handler des Knopfes.
   Zuverlässig: Rückmeldung sofort beim Klick, Fehler sichtbar, Vorschau bleibt bei jedem Neuzeichnen erhalten (show() erneut aufrufen), und das Fenster-Programm
   (pywebview) wird beim allerersten Klick bis zu 3 s abgewartet. Server: POST /api/support-package {save:false} -> {text}; {save:true} -> {file} (Browser-Modus). */
function fwSupport(box) {
  const st = { sp: null };
  const T = tr;
  function show() {
    const sp = st.sp, el = typeof box === "function" ? box() : box;
    if (!el) return;
    if (!sp) { el.replaceChildren(); return; }
    if (sp.busy) { el.replaceChildren(h("div", { class: "fw-busy", role: "status" }, T("Support-Paket wird erstellt …"))); return; }
    if (sp.error) { el.replaceChildren(h("div", { class: "fw-note fw-err", role: "alert" }, sp.error)); return; }
    el.replaceChildren(h("div", { class: "fw-support" },
      h("h3", {}, T("Support-Paket: Vorschau")),
      h("p", { class: "fw-small" }, T("Lies den Text kurz durch. Er enthält keine Passwörter, keine Server- oder Zugangsdaten. Gespeichert wird erst, wenn du einen Ort wählst.")),
      h("textarea", { class: "fw-support-text", readonly: "readonly", rows: "12", text: sp.text }),
      h("div", { class: "fw-actions" },
        h("button", { class: "btn primary", type: "button", onclick: save }, T("Speichern unter …")),
        h("button", { class: "btn", type: "button", onclick: () => { st.sp = null; show(); } }, T("Abbrechen"))),
      sp.done ? h("div", { class: "fw-note " + (sp.done.ok ? "fw-ok" : "fw-warn"), role: "status" }, sp.done.text) : null));
  }
  async function winApi() {
    for (let i = 0; i < 30; i++) {
      const a = window.pywebview && window.pywebview.api;
      if (a && a.save_support_package) return a;
      if (!window.pywebview) return null;                      // kein Fenster-Programm (Browser-Modus): Datei im Berichte-Ordner ablegen
      await new Promise(r => setTimeout(r, 100));
    }
    return null;
  }
  async function save() {
    const sp = st.sp; if (!sp) return;
    const done = (ok, text) => { sp.done = { ok, text }; show(); };
    try {
      const a = await winApi();
      if (a) {
        const p = await a.save_support_package();
        done(!!p, p ? T("Gespeichert:") + " " + p + ". " + T("Hänge die Datei an dein GitHub-Issue.") : T("Nicht gespeichert (abgebrochen)."));
      } else {
        const r = await api("/api/support-package", { save: true });
        done(true, T("Gespeichert:") + " " + r.file + ". " + T("Hänge die Datei an dein GitHub-Issue."));
      }
    } catch (e) { done(false, (e && (e.error || e.message)) || T("Die Datei konnte nicht gespeichert werden.")); }
  }
  async function create(ev) {
    const btn = ev && ev.currentTarget;
    if (btn) btn.disabled = true;
    st.sp = { busy: true }; show();
    try { const r = await api("/api/support-package", { save: false }); st.sp = { text: r.text }; }
    catch (e) { st.sp = { error: (e && (e.error || e.message)) || T("Nicht möglich.") }; }
    if (btn) btn.disabled = false;
    show();
    const el = typeof box === "function" ? box() : box;
    if (el && el.scrollIntoView) el.scrollIntoView({ block: "center", behavior: "smooth" });
  }
  return { create, show };
}

/* ------------------------------------------------------------------ Lebenszeichen für den Wächter (core/instance.Watchdog) */
function fwHeartbeat() { fetch("/api/ping?v=" + (document.hidden ? "hidden" : "visible"), { headers: fwHeaders() }).catch(() => {}); }
setInterval(fwHeartbeat, 5000);
document.addEventListener("visibilitychange", fwHeartbeat);

/* ------------------------------------------------------------------ Dialograhmen: Überschrift, X bündig in der Ecke, Inhalt rollt, Fuß ohne Trennlinie */
function fwDialog(dlg, title, body, foot) {
  const box = dlg.querySelector(".fw-dlg-body") || dlg.appendChild(h("div", { class: "fw-dlg-body" }));
  box.replaceChildren(
    h("div", { class: "fw-dlg-head" }, h("h2", { text: title }), h("button", { class: "fw-dlg-x", type: "button", title: "Schließen", "aria-label": "Schließen", onclick: () => dlg.close(), text: "✕" })),
    h("div", { class: "fw-dlg-scroll" }, body),
    foot ? h("div", { class: "fw-dlg-foot" }, foot) : null);
  if (!dlg.open) dlg.showModal();
  const first = box.querySelector(".fw-dlg-foot .btn.primary:not([disabled])") || box.querySelector(".fw-dlg-foot .btn:not([disabled])");
  if (first) first.focus(); else box.querySelector(".fw-dlg-x")?.blur();
}

/* ------------------------------------------------------------------ Hilfe: füllt die sichtbare Fläche, Seitenleiste und Text rollen getrennt */
function fwFitHelp(box) {
  if (!box.isConnected) return false;
  const foot = $("#fw-sbar");
  const bottom = foot ? foot.getBoundingClientRect().top : window.innerHeight;
  box.style.height = Math.max(320, Math.floor(bottom - box.getBoundingClientRect().top - 10)) + "px";
  return true;
}
function fwHelpView(loadDocs, onClose, loadTech) {
  const box = h("div", { class: "fw-help" }, h("p", { text: "Lade die Dokumentation …" }));
  const onResize = () => { if (!fwFitHelp(box)) window.removeEventListener("resize", onResize); };
  const back = () => { window.removeEventListener("resize", onResize); document.removeEventListener("keydown", onKey); onClose(); };
  const onKey = ev => { if (!box.isConnected) { document.removeEventListener("keydown", onKey); return; } if (ev.key === "Escape" && !document.querySelector("dialog[open]")) back(); };
  window.addEventListener("resize", onResize);
  document.addEventListener("keydown", onKey);
  requestAnimationFrame(() => fwFitHelp(box));
  (async () => {
    try { const d = await loadDocs(); box.replaceChildren(); window.FwDocs.mount(box, d, { onclose: back, loadTech }); fwFitHelp(box); }
    catch (e) { box.replaceChildren(h("p", { text: String((e && (e.error || e.message)) || e) }), h("button", { class: "btn", type: "button", onclick: back }, "Zurück")); }
  })();
  return box;
}

/* ------------------------------------------------------------------ Titelleiste des rahmenlosen Fensters (ui_web/window.py) */
(function () {
  let done = false;
  async function setup() {
    if (done || !window.pywebview || !window.pywebview.api || !window.pywebview.api.is_custom_frame) return;
    done = true;
    try {
      if (!(await window.pywebview.api.is_custom_frame())) return;
    } catch (e) { return; }
    document.documentElement.classList.add("has-titlebar");
    document.getElementById("titlebar").hidden = false;
    document.getElementById("tb-min").addEventListener("click", () => window.pywebview.api.minimize());
    document.getElementById("tb-max").addEventListener("click", () => { document.documentElement.classList.toggle("maxed"); window.pywebview.api.toggle_maximize(); });
    document.getElementById("tb-close").addEventListener("click", () => window.pywebview.api.close());
    /* Zustand "maximiert" vom Fenster übernehmen (auch bei Win+Pfeil oben oder Systemmenü) */
    let syncT = 0;
    window.addEventListener("resize", () => {
      clearTimeout(syncT);
      syncT = setTimeout(async () => {
        try { document.documentElement.classList.toggle("maxed", !!(await window.pywebview.api.is_maximized())); } catch (e) { /* Fenster zu */ }
      }, 150);
    });
    /* Größe ändern: rahmenlose Fenster haben keinen eigenen Rand zum Ziehen, deshalb Griffe links, rechts, unten und in den unteren Ecken */
    for (const g of document.querySelectorAll(".rz")) {
      g.hidden = false;
      g.addEventListener("pointerdown", async ev => {
        ev.preventDefault();
        g.setPointerCapture(ev.pointerId);
        const x0 = ev.screenX, y0 = ev.screenY, dir = g.dataset.dir;
        let rect = [0, 0, 0, 0];
        try { rect = await window.pywebview.api.get_rect(); } catch (e) { return; }
        let busy = false, next = null;
        const send = async (dx, dy) => {
          if (busy) { next = [dx, dy]; return; }
          busy = true;
          try { await window.pywebview.api.resize_by(rect[0], rect[1], rect[2], rect[3], dx, dy, dir); } catch (e) { /* Fenster zu */ }
          busy = false;
          if (next) { const n = next; next = null; send(n[0], n[1]); }
        };
        const move = e => send(e.screenX - x0, e.screenY - y0);
        const up = () => { g.removeEventListener("pointermove", move); g.removeEventListener("pointerup", up); g.removeEventListener("pointercancel", up); };
        g.addEventListener("pointermove", move); g.addEventListener("pointerup", up); g.addEventListener("pointercancel", up);
      });
    }
    document.getElementById("titlebar").addEventListener("dblclick", e => { if (e.target.id === "titlebar" || e.target.classList.contains("tb-space")) { document.documentElement.classList.toggle("maxed"); window.pywebview.api.toggle_maximize(); } });
  }
  window.addEventListener("pywebviewready", setup);
  setup();
})();
