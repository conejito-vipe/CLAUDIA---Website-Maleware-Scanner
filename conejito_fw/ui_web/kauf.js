/* CONEJITO Framework - Kauf-Layout (lizenz/kauf.py). Zeigt nichts, solange das Modell aus ist ({aktiv: false}).
   fwKauf(dlg, payload, onBuy): Vergleichstabelle der Ausgaben, Preis je Ausgabe, Kauf-Knopf (öffnet die Seite des Anbieters im Browser über onBuy). */
"use strict";
function fwEuro(cent, cur) { return (cent / 100).toLocaleString(L.code === "de" ? "de-DE" : "en-US", { style: "currency", currency: cur || "EUR" }); }
function fwKauf(dlg, p, onBuy) {
  if (!p || !p.aktiv) return false;
  const aus = p.ausgaben || [];
  const mark = v => h("td", { class: "fw-kauf-mark", text: v ? "✓" : "–", "aria-label": v ? "ja" : "nein" });
  const table = h("table", { class: "fw-kauf-table" },
    h("tr", {}, h("th", { text: "" }), aus.map(a => h("th", { text: a.titel }))),
    (p.features || []).map(f => h("tr", {}, h("td", { text: f.text }), aus.map(a => mark(!!f[a.id])))),
    h("tr", { class: "fw-kauf-price" }, h("td", { text: "Preis" }), aus.map(a => h("td", { text: a.preis_cent ? fwEuro(a.preis_cent, p.waehrung) : "kostenlos" }))));
  const foot = aus.filter(a => a.kaufbar).map(a => h("button", { class: "btn primary", type: "button", onclick: () => onBuy(a.id) },
    (p.verlaengerung ? "Verlängern: " : "Kaufen: ") + a.titel));
  fwDialog(dlg, "Ausgaben vergleichen", h("div", {}, table, (p.hinweise || []).length ? h("ul", { class: "small" }, p.hinweise.map(t => h("li", { text: t }))) : null,
    h("p", { class: "small", text: "Bezahlt wird auf der Seite des Anbieters im Browser. Das Programm speichert keine Zahlungsdaten. Laufzeit: " + p.laufzeit_tage + " Tage." })),
    foot.length ? foot : null);
  return true;
}
