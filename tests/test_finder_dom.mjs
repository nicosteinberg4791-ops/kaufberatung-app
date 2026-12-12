// Rauchtest der Oberfläche app/finder/finder.js mit einem kleinen DOM-Ersatz (kein Browser, nur eingebaute Module).
// Prüft Abläufe (Kategorie → Budget → Fragen → Ergebnis, Adresse, Vergleich, Budget ändern) und dass Daten nur als Text landen.
// Aufruf: node --test tests/test_finder_dom.mjs
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const HIER = path.dirname(fileURLToPath(import.meta.url));
const ORDNER = path.resolve(HIER, "..", "app", "finder");
const BEISPIEL = fs.readFileSync(path.join(HIER, "vorlagen", "finder-beispiel.json"), "utf8");
// P0 (D30): Oberfläche = Grundlage, Ansichten und Router finder.js, in der Reihenfolge der <script>-Verweise von index.html
const OBERFLAECHE = [...fs.readFileSync(path.join(ORDNER, "index.html"), "utf8").matchAll(/<script src="([^"]+)"><\/script>/g)]
  .map(m => m[1]).filter(d => d !== "bewertung.js");
const oberflaecheQuelle = () => OBERFLAECHE.map(d => fs.readFileSync(path.join(ORDNER, d), "utf8")).join("\n");

// ---- DOM-Ersatz: nur, was finder.js benutzt ----
class Knoten {
  constructor(typ) { this.nodeType = typ; this.childNodes = []; this.parentNode = null; }
  get firstChild() { return this.childNodes[0] || null; }
  appendChild(k) { if (k.parentNode) k.parentNode.removeChild(k); k.parentNode = this; this.childNodes.push(k); return k; }
  removeChild(k) { const i = this.childNodes.indexOf(k); if (i >= 0) this.childNodes.splice(i, 1); k.parentNode = null; return k; }
  get textContent() { return this.nodeType === 3 ? this.daten : this.childNodes.map(k => k.textContent).join(""); }
  set textContent(t) { if (this.nodeType === 3) { this.daten = String(t); return; } this.childNodes = []; if (t !== "") this.appendChild(new Text(String(t))); }
}
class Text extends Knoten { constructor(t) { super(3); this.daten = t; } }
class Element extends Knoten {
  constructor(tag, dok) { super(1); this.tagName = tag.toUpperCase(); this.attr = {}; this.hoerer = {}; this.dok = dok; this.value = ""; this.checked = false; this.disabled = false; this.hidden = false; }
  set innerHTML(v) { throw new Error("innerHTML benutzt"); }
  setAttribute(k, v) { this.attr[k] = String(v); if (k === "value") this.value = String(v); if (k === "checked") this.checked = true; if (k === "disabled") this.disabled = true; }
  getAttribute(k) { return k in this.attr ? this.attr[k] : null; }
  removeAttribute(k) { delete this.attr[k]; }
  set className(v) { this.attr.class = v; } get className() { return this.attr.class || ""; }
  get id() { return this.attr.id || ""; }
  get classList() {
    const e = this, hat = c => e.className.split(/\s+/).includes(c);
    return { add: c => { if (!hat(c)) e.className = (e.className + " " + c).trim(); }, contains: hat,
      toggle: (c, an) => { const soll = an === undefined ? !hat(c) : !!an; e.className = e.className.split(/\s+/).filter(x => x && x !== c).concat(soll ? [c] : []).join(" "); return soll; } };
  }
  addEventListener(t, f) { (this.hoerer[t] = this.hoerer[t] || []).push(f); }
  ausloesen(t) { for (const f of this.hoerer[t] || []) f({ target: this, preventDefault() {} }); }
  focus() { this.dok.activeElement = this; }
  scrollIntoView() {}
}
function neuesDokument() {
  const dok = { activeElement: null, title: "" };
  dok.createElement = t => new Element(t, dok);
  dok.createElementNS = (ns, t) => new Element(t, dok);
  dok.createTextNode = t => new Text(String(t));
  dok.body = new Element("body", dok);
  dok.getElementById = id => alle(dok.body).find(e => e.id === id) || null;
  for (const id of ["inhalt", "datenstand", "ablage", "m-kappung", "leiste-methodik", "sprung"]) { const e = dok.createElement(id === "inhalt" ? "main" : id === "sprung" ? "a" : "div"); e.setAttribute("id", id); dok.body.appendChild(e); }
  return dok;
}
function alle(k, l = []) { for (const c of k.childNodes) if (c.nodeType === 1) { l.push(c); alle(c, l); } return l; }
const text = k => k.textContent.replace(/\s+/g, " ");
const knopf = (dok, t) => alle(dok.body).find(e => e.tagName === "BUTTON" && text(e).includes(t));
const warte = () => new Promise(r => setTimeout(r, 10));

async function starte(hash = "", daten = BEISPIEL, preise = null, extra = {}) {
  const dok = neuesDokument();
  const ort = { hash, pathname: "/", search: "", reload() {} };
  const geschichte = { eintraege: 0, pushState(s, t, u) { this.eintraege++; ort.hash = String(u).startsWith("#") ? u : ""; }, replaceState(s, t, u) { ort.hash = String(u).startsWith("#") ? u : ""; } };
  const hoerer = {};
  const fenster = {
    addEventListener: (t, f) => { (hoerer[t] = hoerer[t] || []).push(f); },
    matchMedia: () => ({ matches: false }), scrollTo() {},
  };
  const kontext = {
    window: fenster, document: dok, location: ort, history: geschichte, URL, URLSearchParams, console, setTimeout,
    fetch: async url => {
      if (url === "finder-daten.json") return daten === null ? { ok: false, status: 404 } : { ok: true, json: async () => JSON.parse(daten) };
      if (url === "finder-preise.json" && preise) return { ok: true, json: async () => preise };
      return { ok: false, status: 404 };
    },
  };
  // G1-04/G1-05: Proben können Fenster (matchMedia) und Kontext (IntersectionObserver) ersetzen
  Object.assign(fenster, extra.fenster || {});
  Object.assign(kontext, extra.kontext || {});
  fenster.KBBewertung = undefined;
  vm.createContext(kontext);
  kontext.self = kontext.window;
  vm.runInContext(fs.readFileSync(path.join(ORDNER, "bewertung.js"), "utf8"), kontext);
  kontext.window.KBBewertung = kontext.self.KBBewertung;
  for (const d of OBERFLAECHE) vm.runInContext(fs.readFileSync(path.join(ORDNER, d), "utf8"), kontext, { filename: d });
  await warte();
  return { dok, ort, geschichte, zurueck: async h => { ort.hash = h; for (const f of hoerer.popstate || []) f(); await warte(); },
    hashWechsel: async h => { ort.hash = h; for (const f of hoerer.hashchange || []) f(); await warte(); } };
}

test("Quelltext: kein innerHTML, Links nur mit noopener noreferrer", () => {
  const js = oberflaecheQuelle().replace(/\/\*[\s\S]*?\*\//g, "");
  assert.equal(/innerHTML|outerHTML|insertAdjacentHTML|document\.write/.test(js), false);
  assert.match(js, /rel: "noopener noreferrer"/);
  assert.equal(/<script[^>]+src="https?:/i.test(fs.readFileSync(path.join(ORDNER, "index.html"), "utf8")), false);
});

test("P1-02: „haupt“ ist nur noch Knopfstil, das Layout heißt .hauptspalte (Browserbefund 24.11., Codex P1-02)", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  // jeder Selektorteil mit der Klasse .haupt (Wortgrenze, nicht .rang-haupt/.hauptspalte) ist genau .knopf.haupt
  const selektoren = [...css.matchAll(/(^|\})([^{}]+)\{/g)].flatMap(m => m[2].split(",").map(x => x.trim()));
  const mitHaupt = selektoren.filter(x => /\.haupt(?![\w-])/.test(x));
  assert.ok(mitHaupt.length >= 1);
  for (const x of mitHaupt) assert.match(x, /^\.knopf\.haupt$/, "Selektor trifft mehr als den Knopf: " + x);
  assert.match(css, /(^|\})\s*\.leiste, \.hauptspalte, \.fuss \{[^}]*width: 100%/);
  assert.match(fs.readFileSync(path.join(ORDNER, "index.html"), "utf8"), /<main id="inhalt" class="hauptspalte"/);
  // in den Skripten steht „haupt“ als Klasse nur zusammen mit „knopf“ (Ablage, Angebotslink, Neu laden, Weiter)
  for (const datei of OBERFLAECHE.concat(["finder-app.js"])) {
    const js = fs.readFileSync(path.join(ORDNER, datei), "utf8");
    for (const m of js.matchAll(/(?:class(?:Name)?\s*[:=]\s*)"([^"]*)"/g)) {
      if (m[1].split(/\s+/).includes("haupt")) assert.ok(m[1].split(/\s+/).includes("knopf"), datei + ": " + m[1]);
    }
  }
  const text = (css.match(/\.ablage-text \{([^}]*)\}/) || [])[1] || "";
  assert.match(text, /white-space: nowrap/);
});

test("Ablauf Fernseher: Kacheln → Budget → Fragen → Ergebnis mit Empfehlung und Aufpreis-Hinweis", async () => {
  const { dok, ort, geschichte } = await starte();
  const kacheln = alle(dok.body).filter(e => e.className.includes("kachel") && e.tagName === "BUTTON");
  assert.equal(kacheln.length, 14);
  assert.ok(text(dok.body).includes("Wohnzimmer"));
  kacheln.find(e => text(e).includes("Fernseher")).ausloesen("click");
  assert.match(ort.hash, /k=fernseher/);
  assert.ok(text(dok.body).includes("Wie viel möchtest du höchstens ausgeben?"));
  assert.ok(text(dok.body).includes("Welche Größe soll er haben?"));
  knopf(dok, "bis 600 €").ausloesen("click");
  assert.match(ort.hash, /b=600/);
  assert.equal(knopf(dok, "bis 600 €").getAttribute("aria-pressed"), "true");
  knopf(dok, "Weiter zu den Fragen").ausloesen("click");
  assert.ok(text(dok.body).includes("Wofür nutzt du den Fernseher meistens?"));
  const egal = alle(dok.body).filter(e => e.tagName === "INPUT" && e.attr.type === "radio" && e.checked);
  assert.equal(egal.length, 4, "jede Frage hat eine sichtbare Vorauswahl");
  const spiele = alle(dok.body).find(e => e.id === "frage-zweck-spiele");
  spiele.checked = true; spiele.ausloesen("change");
  assert.match(ort.hash, /a=zweck\.spiele/);
  knopf(dok, "Ergebnis zeigen").ausloesen("click");
  const t = text(dok.body);
  assert.ok(t.includes("Passt am besten zu dir bis 600 €"), t.slice(0, 400));
  assert.ok(t.includes("aus dem Datenblatt, kein Test"));
  assert.ok(t.includes("Zum Angebot"));
  assert.ok(t.includes("Alle passenden Modelle"));
  const angebot = alle(dok.body).find(e => e.tagName === "A" && text(e) === "Zum Angebot");
  assert.equal(angebot.getAttribute("rel"), "noopener noreferrer");
  assert.equal(angebot.getAttribute("target"), "_blank");
  assert.ok(angebot.getAttribute("href").startsWith("https://example.org/"));
  assert.ok(geschichte.eintraege >= 3);
});

test("Ergebnis aus der Adresse, Budget ändern ohne Neuaufbau, Vergleich, Sortierung", async () => {
  const { dok, ort } = await starte("#k=fernseher&s=ergebnis&b=500");
  let t = text(dok.body);
  assert.ok(t.includes("Für 140 € mehr bekommst du +16 Punkte."), t.slice(0, 600));
  const feld = dok.getElementById("budget-fernseher-oben");
  assert.ok(feld);
  feld.focus(); feld.value = "1500"; feld.ausloesen("input");
  assert.equal(dok.getElementById("budget-fernseher-oben"), feld, "Eingabefeld bleibt dasselbe Element");
  assert.equal(dok.activeElement, feld);
  assert.match(ort.hash, /b=1500/);
  t = text(dok.body);
  assert.ok(t.includes("Passt am besten zu dir bis 1.500 €"));
  // zwei Modelle vergleichen
  // G1: Umschaltknopf mit aria-pressed statt Kontrollkästchen
  const schalter = alle(dok.body).filter(e => e.tagName === "BUTTON" && e.id.startsWith("vgl-rang-"));
  assert.ok(schalter.length >= 2 && schalter.every(e => e.getAttribute("aria-pressed") === "false"));
  assert.equal(alle(dok.body).some(e => e.tagName === "INPUT" && e.attr.type === "checkbox"), false, "kein Kontrollkästchen mehr");
  schalter[0].ausloesen("click");
  let s2 = alle(dok.body).filter(e => e.tagName === "BUTTON" && e.id.startsWith("vgl-rang-"));
  assert.equal(s2[0].getAttribute("aria-pressed"), "true");
  assert.ok(text(s2[0]).includes("Im Vergleich"));
  s2[1].ausloesen("click");
  assert.match(ort.hash, /v=[a-z0-9-]+~[a-z0-9-]+/);
  t = text(dok.body);
  assert.ok(t.includes("2 von 3 gewählt"));
  assert.ok(dok.body.classList.contains("mit-ablage"), "07 B12: Platz für die Ablage");
  assert.ok(alle(dok.body).some(e => /vgl-bahn farbe-\d vorn/.test(e.className)), "Bahn des Vorderen markiert");
  assert.ok(/Vorn: |gleichauf/.test(text(dok.getElementById("vergleich"))), "Marke je Merkmal");
  assert.equal(dok.getElementById("ablage").hidden, false);
  // Sortierung nach Preis
  const preis = alle(dok.body).find(e => e.tagName === "INPUT" && e.attr.name === "sortierung" && e.attr.value === "preis");
  preis.checked = true; preis.ausloesen("change");
  assert.match(ort.hash, /o=preis/);
  // sortiert wird die Rangliste; Modelle ohne Note stehen getrennt darunter (07 B10)
  const preise = alle(alle(dok.body).find(e => e.className === "rang")).filter(e => e.className === "rang-preis").map(e => text(e));
  const zahlen = preise.filter(p => p !== "–").map(p => Number(p.replace(/[^\d,]/g, "").replace(",", ".")));
  assert.deepEqual(zahlen, zahlen.slice().sort((a, b) => a - b));
  // Egal-Budget: kein Aufpreis-Hinweis
  knopf(dok, "Egal").ausloesen("click");
  assert.equal(text(dok.body).includes("mehr bekommst du"), false);
  assert.equal(/b=/.test(ort.hash), false);
});

test("Zurück-Knopf des Browsers stellt den Schritt wieder her", async () => {
  const app = await starte("#k=airfryer&s=ergebnis&b=100");
  assert.ok(text(app.dok.body).includes("Air Fryer"));
  await app.zurueck("#k=airfryer&s=fragen&b=100");
  assert.ok(text(app.dok.body).includes("Für wie viele Personen kochst du meistens?"));
  await app.zurueck("");
  assert.ok(text(app.dok.body).includes("Was suchst du?"));
});

test("Kopfknöpfe „Kategorien“ und „Zurück“ sowie Rücksprünge im Ergebnis (Befund 06.12.2026, Codex F-01)", async () => {
  const { dok, ort } = await starte("#k=fernseher&s=budget");
  const kategorien = knopf(dok, "Kategorien");
  assert.equal(kategorien.className, "zurueck");
  kategorien.ausloesen("click");   // warf vorher ReferenceError: setze is not defined
  assert.equal(ort.hash, "");
  assert.ok(text(dok.body).includes("Was suchst du?"));
  const fragen = await starte("#k=fernseher&s=fragen");
  const zurueck = alle(fragen.dok.body).find(e => e.tagName === "BUTTON" && e.className === "zurueck");
  assert.equal(text(zurueck).trim(), "Zurück");
  zurueck.ausloesen("click");
  assert.equal(fragen.ort.hash, "#k=fernseher&s=budget");
  assert.ok(text(fragen.dok.body).includes("Wie viel möchtest du höchstens ausgeben?"));
  const ergebnis = await starte("#k=fernseher&s=ergebnis");
  alle(ergebnis.dok.body).find(e => e.tagName === "BUTTON" && e.className === "zurueck").ausloesen("click");
  assert.equal(ergebnis.ort.hash, "#k=fernseher&s=fragen");
  const andere = await starte("#k=fernseher&s=ergebnis");
  knopf(andere.dok, "Andere Kategorie").ausloesen("click");
  assert.equal(andere.ort.hash, "");
  assert.ok(text(andere.dok.body).includes("Was suchst du?"));
});

test("Budget aus der Adresse im Ergebnis: Feld und Schnellwahl ziehen nach (Browserbefund 21.11.)", async () => {
  const app = await starte("#k=fernseher&s=ergebnis&b=500");
  const feld = app.dok.getElementById("budget-fernseher-oben");
  assert.equal(feld.value, "500");
  await app.zurueck("#k=fernseher&s=ergebnis&b=1500");
  assert.equal(app.dok.getElementById("budget-fernseher-oben"), feld, "Feld bleibt dasselbe Element");
  assert.equal(feld.value, "1500", "Eingabefeld zeigt das Budget aus der Adresse");
  assert.ok(text(app.dok.body).includes("Passt am besten zu dir bis 1.500 €"));
  const gedrueckt = alle(app.dok.body).filter(e => e.getAttribute("aria-pressed") === "true" && e.getAttribute("data-budget"));
  assert.ok(gedrueckt.every(e => e.getAttribute("data-budget") === "1500"), "keine alte Schnellwahl bleibt markiert");
});

test("Leere Kategorie, Ladefehler, ungültige Adresse", async () => {
  const leer = await starte("#k=laptop");
  assert.ok(text(leer.dok.body).includes("Hier kommen bald Modelle."));
  const kaputt = await starte("#k=<script>&b=-5&v=x~y");
  assert.ok(text(kaputt.dok.body).includes("Was suchst du?"));
  const fehler = await starte("", null);
  assert.ok(text(fehler.dok.body).includes("nicht laden"));
  const muell = await starte("", "{\"kein\":\"format\"}");
  assert.ok(text(muell.dok.body).includes("beschädigt"));
});

test("Fremde Texte bleiben Text; nur https-Links; aktuelle Preise überlagern", async () => {
  const d = JSON.parse(BEISPIEL);
  const af = d.kategorien.find(k => k.id === "airfryer");
  af.modelle[0].name = "<img src=x onerror=alert(1)>";
  af.modelle[1].preis.url = "javascript:alert(1)";
  const id = af.modelle[2].id;
  const app = await starte("#k=airfryer&s=ergebnis", JSON.stringify(d), { stand: "2026-11-21", preise: { [id]: { eur: 77, haendler: "Neu-Shop", url: "https://example.org/neu", stand: "2026-11-21" } } });
  const t = text(app.dok.body);
  assert.ok(t.includes("<img src=x onerror=alert(1)>"), "als Text sichtbar, nicht als Element");
  assert.equal(alle(app.dok.body).some(e => e.tagName === "IMG"), false);
  assert.equal(alle(app.dok.body).some(e => e.tagName === "A" && /^javascript:/i.test(e.getAttribute("href") || "")), false);
  assert.ok(t.includes("77 €"), "überlagerter Preis in der Rangliste");
});

// ---------- Codex r1 (Finder-Veröffentlichung) ----------
test("F-08/F-09: beschädigte Felder oder Spanne zeigen die Fehlermeldung statt abzubrechen", async () => {
  const d1 = JSON.parse(BEISPIEL); d1.kategorien[0].felder.push(null);
  const a = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d1));
  assert.ok(text(a.dok.body).includes("beschädigt"));
  const d2 = JSON.parse(BEISPIEL); d2.regeln.datenblatt_abschlag.spanne_plus_minus = "0;background:red";
  const b = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d2));
  assert.ok(text(b.dok.body).includes("beschädigt"));
  assert.equal(alle(b.dok.body).some(e => /background/.test(e.getAttribute("style") || "")), false);
});

test("F-10: Modell im Budget ohne Note wird als solches gezeigt, nicht „Im Budget passt nichts“", async () => {
  const d = JSON.parse(BEISPIEL);
  const af = d.kategorien.find(k => k.id === "airfryer");
  af.modelle[0].teilpunkte = {}; af.modelle[0].preis.eur = 10;
  const app = await starte("#k=airfryer&s=ergebnis&b=20", JSON.stringify(d));
  const t = text(app.dok.body);
  assert.equal(t.includes("Im Budget passt nichts"), false);
  assert.ok(t.includes("Modell ohne Note"), t.slice(0, 400));
  assert.ok(t.includes("Keine Note: zu wenig Daten"));
  // Statusansage entsteht bei Änderungen im eingehängten Schirm (Budget ändern ohne Neuaufbau)
  const feld = app.dok.getElementById("budget-airfryer-oben");
  feld.value = "25"; feld.ausloesen("input");
  const status = text(app.dok.getElementById("ergebnis-status"));
  assert.ok(status.includes("Modell ohne Note"), status);
  assert.equal(/–\s*Punkte|Punkte/.test(status), false, "R2-09: kein Punktetext ohne Note: " + status);
});

test("R2-03: Objekt statt Datum in stand zeigt die Fehlermeldung statt einer leeren Seite", async () => {
  const d = JSON.parse(BEISPIEL); d.stand = { toString: null };
  const a = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  assert.ok(text(a.dok.body).includes("beschädigt"), text(a.dok.body).slice(0, 200));
  const w = JSON.parse(BEISPIEL); w.kategorien[0].modelle[0].werte[w.kategorien[0].felder[0].id] = { toString: null };
  const b = await starte("#k=fernseher&s=ergebnis", JSON.stringify(w));
  assert.equal(text(b.dok.body).includes("beschädigt"), false);
  assert.ok(text(b.dok.body).length > 100, "Seite zeichnet trotz kaputtem Einzelwert");
});

test("R3-02: Kategorie constructor / Feld prototype zeigt die Fehlermeldung statt einer leeren Seite", async () => {
  const d = JSON.parse(BEISPIEL); d.kategorien[0].id = "constructor";
  const f = d.kategorien[0].felder.find(x => x.gewicht > 0); f.id = "prototype";
  const a = await starte("#k=constructor&s=ergebnis", JSON.stringify(d));
  assert.ok(text(a.dok.body).includes("beschädigt"), text(a.dok.body).slice(0, 200));
});

// ---------- P1 Sofortfixes (UX-Neuausrichtung, 24.11.2026) ----------
const klassen = (dok, k) => alle(dok.body).filter(e => e.className.split(/\s+/).includes(k));

test("P1/D12: keine Klassenwörter, keine Kappung, Preis vor der Note, Rechnung eingeklappt", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=500");
  const t = text(dok.body);
  for (const wort of ["sehr gut", "hervorragend", "ordentlich", "Unsere Empfehlung", "nur mit unabhängigem Test", "Klasse"]) {
    assert.equal(t.includes(wort), false, "kein „" + wort + "“");
  }
  assert.equal(klassen(dok, "skala-stufe").length + klassen(dok, "skala-test").length + klassen(dok, "rang-klasse").length, 0);
  const karte = klassen(dok, "empfehlung")[0];
  const reihenfolge = karte.childNodes.map(k => k.className);
  assert.ok(reihenfolge.indexOf("kauf") >= 0 && reihenfolge.indexOf("kauf") < reihenfolge.indexOf("note-block"), "08 F: Preis vor Note: " + reihenfolge);
  const details = alle(karte).find(e => e.tagName === "DETAILS");
  assert.ok(details && text(details).includes("So kommt die Note zustande"));
  // G1: Punktbahn mit Spanne steht sichtbar im Notenblock, nicht mehr in der eingeklappten Erklärung
  const block = klassen(dok, "note-block")[0];
  assert.ok(block.childNodes.some(e => e.className === "skala"), "Punktbahn sichtbar");
  assert.equal(alle(details).some(e => e.className === "skala"), false);
});

test("P1 07 B15/B10: gleiche angezeigte Note = gleicher Rang, ohne Note eigene Gruppe ohne Rang mit „fehlt“", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=500");
  const [bewertet, offen] = alle(dok.body).filter(e => e.className === "rang");
  // Beispieldaten: zwei Größen derselben Serie mit 56 Punkten, dann 41 und 39
  assert.deepEqual(alle(bewertet).filter(e => e.className === "rang-nr").map(e => text(e)), ["1", "1", "3", "4"]);
  assert.ok(text(dok.body).includes("Noch nicht bewertbar (1)"));
  assert.equal(alle(offen).filter(e => e.className === "rang-nr").length, 0, "keine Rangnummer");
  assert.ok(alle(offen).some(e => e.className.includes("ohne-nr")));
  assert.match(text(offen), /fehlt: /);
  assert.equal(text(dok.body).includes("zu wenig Daten für eine Note"), false);
});

test("P1 08 F: Deine Angaben mit Fragetext", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=600&g=50-55&a=zweck.spiele~ton.ja");
  const dt = alle(dok.body).filter(e => e.tagName === "DT").map(e => text(e));
  const dd = alle(dok.body).filter(e => e.tagName === "DD").map(e => text(e));
  assert.ok(dt.includes("Wofür nutzt du den Fernseher meistens?"), dt.join(" | "));
  assert.equal(dd[dt.indexOf("Wofür nutzt du den Fernseher meistens?")], "Spielkonsole oder PC");
  assert.equal(dd[dt.indexOf("Größe")], "50 bis 55 Zoll");
  assert.equal(dt.length, 3);
});

test("P1 08 G: ohne Preis keine Empfehlung, auch bei Budget egal", async () => {
  const d = JSON.parse(BEISPIEL);
  const tv = d.kategorien.find(k => k.id === "fernseher");
  const spitze = tv.modelle.find(m => m.id === "tv-a4-65");
  spitze.preis = null;
  const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  const karte = klassen(dok, "empfehlung")[0];
  assert.ok(karte, "es gibt eine Empfehlung");
  assert.equal(text(karte).includes("Preis unbekannt"), false, text(karte).slice(0, 200));
  // nur Modelle ohne Preis: Hinweis statt Empfehlung
  for (const m of tv.modelle) m.preis = null;
  const leer = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  assert.equal(klassen(leer.dok, "empfehlung").length, 0);
  assert.ok(text(leer.dok.body).includes("kennen wir gerade keinen Preis"));
});

test("P1 07 B08 / Testlinks: Variante „Standard“ und doppelte Typnummer weg, Tests anderer als Link", async () => {
  const d = JSON.parse(BEISPIEL);
  const af = d.kategorien.find(k => k.id === "airfryer");
  af.modelle.forEach((m, i) => { m.variante = i % 2 ? "Standard" : m.name.split(" ").pop(); });
  af.modelle.forEach(m => { m.tests = [{ url: "https://example.org/test/" + m.id, titel: "Test bei Beispiel-Labor" }]; });
  const { dok } = await starte("#k=airfryer&s=ergebnis", JSON.stringify(d));
  const t = text(dok.body);
  assert.equal(/, Standard/.test(t), false);
  for (const m of af.modelle) assert.equal(t.includes(m.name + ", " + m.name.split(" ").pop()), false, "Typnummer doppelt: " + m.name);
  assert.ok(t.includes("Tests anderer"));
  const testlink = alle(dok.body).find(e => e.tagName === "A" && text(e) === "Test bei Beispiel-Labor");
  assert.equal(testlink.getAttribute("rel"), "noopener noreferrer");
  assert.ok(testlink.getAttribute("href").startsWith("https://example.org/test/"));
});

test("P1-01: gleiche angezeigte Note → gleicher Rang in jeder Sortierung", async () => {
  const raenge = async o => {
    const { dok } = await starte("#k=fernseher&s=ergebnis&b=500&o=" + o);
    const [bewertet] = alle(dok.body).filter(e => e.className === "rang");
    return Object.fromEntries(alle(bewertet).filter(e => e.className.startsWith("rang-eintrag")).map(li => [
      text(alle(li).find(e => e.className === "rang-name")), text(alle(li).find(e => e.className === "rang-nr"))]));
  };
  const note = await raenge("note");
  assert.deepEqual(Object.values(note).sort(), ["1", "1", "3", "4"]);
  assert.deepEqual(await raenge("preis"), note, "Günstigste");
  assert.deepEqual(await raenge("effizienz"), note, "Punkte je Euro");
});

test("P1-03: gemischte Daten – Meldung nennt Note, Preis und Budget statt pauschal „kein Preis“", async () => {
  const d = JSON.parse(BEISPIEL);
  const tv = d.kategorien.find(k => k.id === "fernseher");
  for (const m of tv.modelle) m.preis = null;
  const ohneNote = tv.modelle.find(m => m.id === "tv-c6-32");
  ohneNote.teilpunkte = {};
  ohneNote.preis = { eur: 100.5, haendler: "Beispielshop", url: "https://example.org/c6", stand: "2026-11-20" };
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=95", JSON.stringify(d));
  const t = text(dok.body);
  assert.equal(klassen(dok, "empfehlung").length, 0);
  assert.equal(t.includes("Für die passenden Modelle kennen wir gerade keinen Preis"), false, t.slice(0, 500));
  assert.ok(t.includes("Für die Modelle mit Note kennen wir gerade keinen Preis, und die Modelle mit Preis liegen über deinem Budget und haben keine Note, weil Datenblattwerte fehlen."), t.slice(0, 500));
  // ohne jeden Preis bleibt die bisherige Meldung
  ohneNote.preis = null;
  const leer = await starte("#k=fernseher&s=ergebnis&b=95", JSON.stringify(d));
  assert.ok(text(leer.dok.body).includes("Für die passenden Modelle kennen wir gerade keinen Preis"));
});

test("P1-04: zählt kein Merkmal (alle Gewichte 0), nennt die Ansicht das statt fehlender Datenblattwerte", async () => {
  const d = JSON.parse(BEISPIEL);
  const tv = d.kategorien.find(k => k.id === "fernseher");
  for (const f of tv.felder) f.gewicht = 0;
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=500", JSON.stringify(d));
  const t = text(dok.body);
  const offen = alle(dok.body).find(e => e.className === "offen");
  assert.ok(offen, t.slice(0, 300));
  const zeilen = alle(offen).filter(e => e.className.startsWith("rang-eintrag"));
  assert.ok(zeilen.length >= 1);
  for (const z of zeilen) assert.ok(text(z).includes("kein Merkmal zählt in die Note"), text(z));
  assert.ok(text(offen).includes("Für deine Angaben zählt gerade kein Merkmal in die Note."));
  assert.equal(t.includes("Datenblattwerte"), false, "keine falsche Ursache: " + t.slice(0, 600));
  assert.equal(t.includes("zu wenig Daten"), false);
  // Gegenfall: fehlende Werte nennen weiter „fehlt: …“
  const normal = await starte("#k=fernseher&s=ergebnis&b=500");
  assert.ok(text(normal.dok.body).includes("Für eine Note fehlen zu viele Datenblattwerte."));
});

test("P1-03/P1-04 r2: ohne Note nennt die Meldung Notengrund und Preisgrund, auch gemischt (Codex r2)", async () => {
  const preis = eur => ({ eur, haendler: "Beispielshop", url: "https://example.org/p" + eur, stand: "2026-11-20" });
  // Air Fryer, nur die Sync-Funktion gewichtet: beim Einkorbmodell nicht anwendbar (kein Merkmal zählt),
  // beim Zweikorbmodell fehlt ihr Wert (zu wenig Daten)
  const meldung = async (p1, p2, b) => {
    const d = JSON.parse(BEISPIEL);
    const af = d.kategorien.find(k => k.id === "airfryer");
    for (const f of af.felder) f.gewicht = f.id === "sync_funktion" ? 10 : 0;
    for (const fr of af.fragen) for (const a of fr.antworten) a.gewichte = {};
    const ein = af.modelle.find(m => m.werte.koerbe === 1), zwei = af.modelle.find(m => m.werte.koerbe === 2);
    delete zwei.teilpunkte.sync_funktion;
    ein.preis = p1; zwei.preis = p2; af.modelle = [ein, zwei];
    const { dok } = await starte("#k=airfryer&s=ergebnis" + (b ? "&b=" + b : ""), JSON.stringify(d));
    assert.equal(klassen(dok, "empfehlung").length, 0);
    return text(klassen(dok, "karte").find(k => k.className.includes("leise")));
  };
  const gemischt = "Keins der passenden Modelle hat eine Note: Bei einigen fehlen Datenblattwerte, bei den anderen zählt für deine Angaben kein Merkmal.";
  let t = await meldung(preis(100), preis(110), 95);
  assert.ok(t.includes(gemischt) && t.includes("Alle liegen über deinem Budget."), t);
  t = await meldung(null, null, null);
  assert.ok(t.includes(gemischt) && t.includes("Einen Preis kennen wir für keins."), t);
  t = await meldung(preis(100), null, 95);
  assert.ok(t.includes("Die Modelle mit Preis liegen über deinem Budget, für die übrigen kennen wir keinen Preis."), t);
  assert.equal(t.includes("reichen die Datenblattangaben"), false, t);
});

test("P1-03/P1-04 r3: gemischt mit Note – Notengrund der Modelle mit Preis (kein Merkmal / beides)", async () => {
  const preis = eur => ({ eur, haendler: "Beispielshop", url: "https://example.org/q" + eur, stand: "2026-11-20" });
  // Air Fryer, nur Sync gewichtet: Zweikorb mit Sync-Wert hat eine Note (ohne Preis); Einkorb: Sync nicht anwendbar
  // (kein Merkmal), zweites Zweikorbmodell ohne Sync-Wert (Datenblatt fehlt)
  const meldung = async mitLuecke => {
    const d = JSON.parse(BEISPIEL);
    const af = d.kategorien.find(k => k.id === "airfryer");
    for (const f of af.felder) f.gewicht = f.id === "sync_funktion" ? 10 : 0;
    for (const fr of af.fragen) for (const a of fr.antworten) a.gewichte = {};
    const ein = af.modelle.find(m => m.werte.koerbe === 1), zwei = af.modelle.find(m => m.werte.koerbe === 2);
    const luecke = JSON.parse(JSON.stringify(zwei)); luecke.id = "af-luecke"; luecke.modell = "Luecke"; delete luecke.teilpunkte.sync_funktion;
    zwei.preis = null; ein.preis = preis(100); luecke.preis = preis(120);
    af.modelle = mitLuecke ? [zwei, ein, luecke] : [zwei, ein];
    const { dok } = await starte("#k=airfryer&s=ergebnis&b=95", JSON.stringify(d));
    assert.equal(klassen(dok, "empfehlung").length, 0);
    return text(klassen(dok, "karte").find(k => k.className.includes("leise")));
  };
  let t = await meldung(false);
  assert.ok(t.includes("haben keine Note, weil für deine Angaben kein Merkmal zählt."), t);
  t = await meldung(true);
  assert.ok(t.includes("haben keine Note, weil Datenblattwerte fehlen oder für deine Angaben kein Merkmal zählt."), t);
});

// ---------- G1: Prioritäten-Regler, Woher die Punkte kommen, Punktbahnen (24.11.2026) ----------
const regler = dok => alle(dok.body).filter(e => e.tagName === "INPUT" && e.attr.type === "range");
const rangNamen = dok => { const [b] = alle(dok.body).filter(e => e.className === "rang");
  return alle(b).filter(e => e.className === "rang-name").map(e => text(e)); };
const bewertung = () => createRequire(import.meta.url)(path.join(ORDNER, "bewertung.js"));

test("G1: Regler verschieben Gewichte live, Adresse p= nur abweichende Stufen, Zurück auf Antworten", async () => {
  const { dok, ort } = await starte("#k=fernseher&s=ergebnis");
  assert.ok(text(dok.body).includes("Deine Prioritäten verschieben"));
  // Reihenfolge: Empfehlung oben, Regler dazwischen, Rangliste und Vergleich darunter (Browserbefund G1)
  const schirm = dok.getElementById("ergebnis-koerper").parentNode;
  const ids = schirm.childNodes.map(k => k.id).filter(Boolean);
  assert.deepEqual(ids.slice(-3), ["ergebnis-koerper", "prio", "ergebnis-unten"]);
  assert.ok(dok.getElementById("ergebnis-unten").childNodes.length >= 2, "Rangliste und Vergleich unten");
  assert.equal(alle(dok.getElementById("ergebnis-koerper")).some(e => e.id === "rang-titel" || e.id === "vergleich"), false);
  const r0 = regler(dok);
  assert.ok(r0.length >= 2, "Regler je bewertetem Merkmal");
  assert.ok(r0.every(e => e.value === "2" && e.attr.min === "0" && e.attr.max === "4"), "Start auf „normal“");
  assert.ok(r0.every(e => /^normal, zählt \d+ %$/.test(e.getAttribute("aria-valuetext"))), r0[0].getAttribute("aria-valuetext"));
  const zurueck = dok.getElementById("prio-zurueck");
  assert.equal(zurueck.hidden, true, "ohne Abweichung kein Zurück-Knopf");
  const vorher = rangNamen(dok);
  // erstes Merkmal aus: Anteil 0, Regler bleibt dasselbe Element (Ziehen bricht nicht ab)
  const erster = r0[0];
  const fid = erster.id.replace("prio-", "");
  erster.focus(); erster.value = "0"; erster.ausloesen("input");
  assert.equal(regler(dok)[0], erster);
  assert.equal(dok.activeElement, erster);
  assert.equal(erster.getAttribute("aria-valuetext"), "aus, zählt nicht");
  assert.ok(ort.hash.includes("p=" + fid + ".0"), ort.hash);
  assert.equal(zurueck.hidden, false);
  // „viel mehr“ auf das zweite steht in der Adresse, „normal“ nie
  const zweiter = regler(dok)[1];
  zweiter.value = "4"; zweiter.ausloesen("input");
  assert.match(ort.hash, /p=[a-z0-9_-]+\.0~[a-z0-9_-]+\.4/);
  assert.match(zweiter.getAttribute("aria-valuetext"), /^viel mehr, zählt \d+ %$/);
  zweiter.value = "2"; zweiter.ausloesen("input");
  assert.equal(/\.2(~|&|$)/.test(ort.hash), false, "normal steht nicht in der Adresse");
  assert.deepEqual(rangNamen(dok).slice().sort(), vorher.slice().sort(), "dieselben Modelle");
  // zurück auf die Antworten: alles normal, p= weg, Reihenfolge wie vorher
  zurueck.ausloesen("click");
  assert.equal(/p=/.test(ort.hash), false);
  assert.ok(regler(dok).every(e => e.value === "2"));
  assert.deepEqual(rangNamen(dok), vorher);
  assert.equal(zurueck.hidden, true);
});

test("G1: Regler rechnen wie bewertung.js (alle Merkmale aus außer einem, Note der Empfehlung)", async () => {
  const B = bewertung();
  const kat = B.datenPruefen(JSON.parse(BEISPIEL)).kategorien.find(k => k.id === "fernseher");
  const bewertet = kat.felder.filter(f => f.gewicht > 0).map(f => f.id);
  const p = bewertet.slice(1).map(f => f + ".0").join("~");
  const app = await starte("#k=fernseher&s=ergebnis&p=" + p);
  const r0 = regler(app.dok).find(e => e.id === "prio-" + bewertet[0]);
  assert.match(r0.getAttribute("aria-valuetext"), /zählt 100 %/);
  assert.ok(regler(app.dok).filter(e => e !== r0).every(e => e.getAttribute("aria-valuetext") === "aus, zählt nicht"));
  const faktoren = Object.fromEntries(bewertet.slice(1).map(f => [f, 0]));
  assert.deepEqual(Object.keys(B.gewichte(kat, {}, faktoren)), [bewertet[0]]);
  // angezeigte Note der Empfehlung = Rechnung mit denselben Faktoren
  const daten = B.datenPruefen(JSON.parse(BEISPIEL));
  const r = B.auswerten(daten.kategorien.find(k => k.id === "fernseher"), daten.regeln, { antworten: {}, prioritaeten: faktoren });
  if (r.empfehlung && r.empfehlung.note !== null) {
    const zahl = klassen(app.dok, "note-zahl")[0];
    assert.ok(text(zahl).startsWith(String(Math.round(r.empfehlung.note))), text(zahl));
  }
});

test("G1: Adresse p= wird geprüft (unbekanntes Feld, Filterfeld, Stufe außerhalb 0–4, normal, doppelt)", async () => {
  const kat = JSON.parse(BEISPIEL).kategorien.find(k => k.id === "fernseher");
  const feld = kat.felder.find(f => f.gewicht > 0).id;
  const filter = (kat.felder.find(f => f.gewicht === 0) || { id: "gibtsnicht" }).id;
  const app = await starte("#k=fernseher&s=ergebnis&p=" + [feld + ".3", feld + ".0", "constructor.1", "__proto__.1", filter + ".1", "x.9", feld + ".5", "zz.2"].join("~"));
  const r = regler(app.dok).find(e => e.id === "prio-" + feld);
  assert.equal(r.value, "3", "erste gültige Angabe gilt");
  assert.equal(regler(app.dok).filter(e => e.value !== "2").length, 1);
  // nach der nächsten Änderung steht nur noch die bereinigte Angabe in der Adresse
  const anderer = regler(app.dok).find(e => e.id !== "prio-" + feld);
  anderer.value = "1"; anderer.ausloesen("input");
  assert.ok(app.ort.hash.endsWith("&p=" + feld + ".3~" + anderer.id.replace("prio-", "") + ".1"), app.ort.hash);
  // eine neue Kategorie beginnt ohne Regleränderung
  const neu = await starte("#k=fernseher&s=ergebnis&p=" + feld + ".4");
  knopf(neu.dok, "Andere Kategorie").ausloesen("click");
  alle(neu.dok.body).filter(e => e.className.includes("kachel") && e.tagName === "BUTTON").find(e => text(e).includes("Fernseher")).ausloesen("click");
  assert.equal(/p=/.test(neu.ort.hash), false);
});

test("G1: Woher die Punkte kommen, Punktbahn in Rangliste, Vorn/gleichauf", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=1500");
  const karte = klassen(dok, "empfehlung")[0];
  const t = text(karte);
  assert.ok(t.includes("Woher die Punkte kommen"));
  assert.equal(t.includes("Stärken laut Datenblatt"), false);
  const zeilen = alle(karte).filter(e => e.className.split(/\s+/).includes("hz"));
  assert.ok(zeilen.length >= 2);
  for (const z of zeilen) assert.match(text(z), /zählt (\d+|unter 1) %/);
  for (const b of klassen(dok, "hz-balken")) assert.match(b.getAttribute("style"), /^width:\d+(\.\d+)?%$/);
  // Rangliste: Achse einmal, Bahn je bewertetem Eintrag, Vorn-Zeile
  const [bewertet] = alle(dok.body).filter(e => e.className === "rang");
  const eintraege = alle(bewertet).filter(e => e.className.startsWith("rang-eintrag"));
  assert.equal(klassen(dok, "rang-achse").length, 1);
  assert.equal(alle(bewertet).filter(e => e.className === "rang-bahn").length, eintraege.length);
  assert.ok(eintraege.every(e => e.getAttribute("data-modell")), "FLIP-Schlüssel je Eintrag");
  assert.match(text(klassen(dok, "rang-vorn")[0]), /^(Vorn: .+ mit \d+ Punkten vor .+\.|Gleichauf( vorn)?: .+ und .+( liegen weniger als 3 Punkte auseinander|\. Ihre Spannen überlappen, der Abstand ist also nicht sicher|\. Ihre Spannen überlappen oder sie liegen weniger als 3 Punkte auseinander)\.)$/);
  // Beispieldaten bis 500 €: zwei Modelle mit 56 Punkten → gleichauf
  const b2 = await starte("#k=fernseher&s=ergebnis&b=500");
  assert.ok(klassen(b2.dok, "rang-vorn")[0].className.includes("gleichauf"));
});

test("D29: Rangliste nennt die ganze Spitzengruppe (70/70/68 → alle drei), wie der Vergleich", async () => {
  const d = JSON.parse(BEISPIEL);
  const kat = d.kategorien.find(k => k.id === "fernseher");
  for (const m of kat.modelle) for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = 20;
  const setze = (id, x) => { const m = kat.modelle.find(m => m.id === id); for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = x; };
  setze("tv-b2-55", 77); setze("tv-c3-55", 77); setze("tv-b5-55", 76);   // Noten 70, 70, 68 (siehe Note-Zeilen-Test)
  d.regeln.datenblatt_abschlag.spanne_plus_minus = 0;   // D32: ohne Spanne gilt nur die 3-Punkte-Regel (D29)
  const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  const zeile = text(klassen(dok, "rang-vorn")[0]);
  assert.match(zeile, /^Gleichauf vorn: .+ liegen weniger als 3 Punkte auseinander\.$/, zeile);
  for (const name of ["Klarsicht Q, 55 Zoll", "Lichtfeld LD, 55 Zoll", "Klarsicht O, 55 Zoll"]) assert.ok(zeile.includes(name), name + ": " + zeile);
  assert.equal(zeile.split(" und ").length, 2, "drei Namen: zwei mit Komma, einer mit „und“");
});

/* D29-02 (Codex r1): Grenze genau 3 Punkte. Ein Modell 3 angezeigte Punkte hinter dem Besten gehört nicht zur Spitzengruppe
   (Rangliste wie Note-Zeile im Vergleich); zusätzlich: allein vorn mit genau 3 Punkten Vorsprung. */
test("D29-02: Rangliste – genau 3 Punkte hinter dem Besten gehört nicht zur Spitzengruppe", async () => {
  const fall = async (werte, noten, erwartet) => {
    const d = JSON.parse(BEISPIEL);
    d.regeln.datenblatt_abschlag.spanne_plus_minus = 0;   // D32: ohne Spanne nur die 3-Punkte-Regel
    const kat = d.kategorien.find(k => k.id === "fernseher");
    for (const m of kat.modelle) for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = 20;
    ["tv-b2-55", "tv-c3-55", "tv-b5-55"].forEach((id, i) => { const m = kat.modelle.find(m => m.id === id); for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = werte[i]; });
    const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
    assert.deepEqual(klassen(dok, "rang-note").slice(0, 3).map(text), noten, "Probe setzt die Noten");
    assert.equal(text(klassen(dok, "rang-vorn")[0]), erwartet, JSON.stringify(noten));
  };
  await fall([77, 77, 75], ["70", "70", "67"], "Gleichauf vorn: Beispiel B Klarsicht Q, 55 Zoll und Beispiel C Lichtfeld LD, 55 Zoll liegen weniger als 3 Punkte auseinander.");
  await fall([77, 76, 75], ["70", "69", "67"], "Gleichauf vorn: Beispiel B Klarsicht Q, 55 Zoll und Beispiel C Lichtfeld LD, 55 Zoll liegen weniger als 3 Punkte auseinander.");
  await fall([77, 74, 70], ["70", "67", "63"], "Vorn: Beispiel B Klarsicht Q, 55 Zoll mit 3 Punkten vor Beispiel C Lichtfeld LD, 55 Zoll.");
});

test("G1: Vergleich mit drei Modellen: Farbe je Platz, Name in jeder Bahn, Text nie in Serienfarbe, voll deaktiviert", async () => {
  const ids = JSON.parse(BEISPIEL).kategorien.find(k => k.id === "fernseher").modelle.slice(0, 3).map(m => m.id);
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=" + ids.join("~"));
  const vgl = dok.getElementById("vergleich");
  const bahnen = alle(vgl).filter(e => e.className.startsWith("vgl-bahn farbe-"));
  assert.ok(bahnen.length >= 6, String(bahnen.length));
  for (const b of bahnen) assert.ok(text(alle(b).find(e => e.className === "vgl-bahn-name")).length > 0, "Name als Text");
  assert.deepEqual([...new Set(bahnen.map(b => b.className.match(/farbe-(\d)/)[1]))].sort(), ["1", "2", "3"]);
  assert.equal(alle(vgl).some(e => /farbe-\d/.test(e.className) && e.tagName === "SPAN"), false);
  // D32 (c): Rangliste bei vollem Vergleich ohne deaktivierte Knöpfe (eigener Test unten)
  assert.equal(alle(dok.body).some(e => e.tagName === "BUTTON" && e.id.startsWith("vgl-rang-") && e.disabled), false);
});

// ---------- G1 Codex r1 (G1-01 … G1-05) ----------
test("G1-01: Wechsel der Ergebnisadresse baut fehlende Regler nach (Antwort, die ein Merkmal abschaltet)", async () => {
  const app = await starte("#k=fernseher&s=ergebnis&a=ton.ja");
  assert.equal(app.dok.getElementById("prio-lautsprecher_w"), null, "mit ton.ja zählt die Lautsprecherleistung nicht");
  await app.zurueck("#k=fernseher&s=ergebnis");
  assert.ok(app.dok.getElementById("prio-lautsprecher_w"), "nach dem Wechsel zählt sie wieder, also braucht sie einen Regler");
  const direkt = await starte("#k=fernseher&s=ergebnis");
  assert.deepEqual(regler(app.dok).map(e => e.id), regler(direkt.dok).map(e => e.id), "wie beim direkten Öffnen");
  // umgekehrt: abgeschaltetes Merkmal verliert seinen Regler; ohne Feldwechsel bleibt der Regler dasselbe Element
  await app.zurueck("#k=fernseher&s=ergebnis&a=ton.ja");
  assert.equal(app.dok.getElementById("prio-lautsprecher_w"), null);
  const r = regler(app.dok)[0];
  await app.zurueck("#k=fernseher&s=ergebnis&a=ton.ja&b=900");
  assert.equal(regler(app.dok)[0], r);
});

test("G1-02: fehlender Wert heißt in der Punkteherkunft „nicht angegeben“, nicht „0 Punkte“", async () => {
  const d = JSON.parse(BEISPIEL);
  for (const m of d.kategorien.find(k => k.id === "fernseher").modelle) { delete m.werte.tuner_triple; delete m.teilpunkte.tuner_triple; }
  const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  const fehlt = alle(klassen(dok, "empfehlung")[0]).filter(e => e.className === "hz fehlt");
  assert.ok(fehlt.length >= 1, "Zeile für den fehlenden Wert");
  for (const z of fehlt) {
    const bahn = alle(z).find(e => e.className === "hz-bahn");
    assert.equal(bahn.getAttribute("aria-label"), "nicht angegeben");
    assert.ok(text(z).includes("nicht angegeben"));
  }
  // G1-R2-04: vorhandener Wert mit echten 0 Teilpunkten bleibt eine Punkteangabe, nicht „nicht angegeben“
  const d0 = JSON.parse(BEISPIEL);
  for (const m of d0.kategorien.find(k => k.id === "fernseher").modelle) m.teilpunkte.bildtechnik = 0;
  const null0 = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d0));
  const zeilen0 = alle(klassen(null0.dok, "empfehlung")[0]).filter(e => e.className.split(/\s+/).includes("hz"));
  const bild0 = zeilen0.find(z => text(alle(z).find(e => e.className === "hz-name")) === "Bildtechnik");
  assert.ok(bild0, "Zeile Bildtechnik mit 0 Teilpunkten");
  assert.equal(bild0.className, "hz", "0 Teilpunkte sind kein fehlender Wert");
  assert.equal(alle(bild0).find(e => e.className === "hz-bahn").getAttribute("aria-label"), "0 von 100 Teilpunkten");
  assert.equal(text(alle(bild0).find(e => e.className === "hz-punkte")), "0");
  assert.equal(text(bild0).includes("nicht angegeben"), false);
});

test("G1-03: Vergleich – Vorn/gleichauf aus den angezeigten Teilpunkten (82,6 vs 80,4 → 83 vs 80 = Vorn +3)", async () => {
  const d = JSON.parse(BEISPIEL);
  const [m1, m2] = d.kategorien.find(k => k.id === "fernseher").modelle;
  m1.teilpunkte.bildtechnik = 82.6; m2.teilpunkte.bildtechnik = 80.4;
  m1.teilpunkte.hdr_formate = 80.4; m2.teilpunkte.hdr_formate = 82.4;   // 80 vs 82 → gleichauf
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=" + m1.id + "~" + m2.id, JSON.stringify(d));
  const block = name => alle(dok.getElementById("vergleich")).find(e => e.className === "vgl-block" && text(alle(e).find(x => x.className === "vgl-feld-name")) === name);
  const bild = block("Bildtechnik");
  assert.ok(bild, "Block Bildtechnik");
  const marke = text(alle(bild).find(e => e.className.startsWith("vgl-marke")));
  assert.match(marke, /^Vorn: .+ \+3 Punkte$/);
  assert.ok(text(bild).includes("83 von 100 Teilpunkten") && text(bild).includes("80 von 100 Teilpunkten"));
  const hdr = alle(dok.getElementById("vergleich")).filter(e => e.className === "vgl-block").find(e => /HDR/.test(text(e)));
  assert.equal(text(alle(hdr).find(e => e.className.startsWith("vgl-marke"))), "gleichauf");
});

test("D29 (b): Aufklappbereiche tragen eine Auf/Zu-Marke, ohne Drehung bei weniger Bewegung", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const regeln = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m => ({ sel: m[1].split(",").map(x => x.trim()), dekl: m[2] }));
  const regel = (sel, muster) => regeln.find(r => r.sel.includes(sel) && muster.test(r.dekl));
  for (const bereich of [".regler-mehr", ".hz-mehr", ".note-herkunft", ".gewichte-mehr"]) {
    assert.ok(regel(bereich + " summary::after", /content: ""/), "Marke fehlt: " + bereich);
    // D29-03 (Codex r1): offen um 180° gedreht, zu ohne Drehung – nicht nur „irgendein transform“
    assert.ok(regel(bereich + "[open] > summary::after", /transform: rotate\(180deg\)/), "offen nicht um 180° gedreht: " + bereich);
    const zu = regeln.filter(r => r.sel.includes(bereich + " summary::after") && /transform\s*:/.test(r.dekl));
    assert.equal(zu.length, 0, "zu schon gedreht (offen = zu): " + bereich);
    assert.ok(regel(bereich + " summary::-webkit-details-marker", /display: none/), "Safari-Dreieck nicht aus: " + bereich);
  }
  const ruhig = (css.match(/@media \(prefers-reduced-motion: reduce\) \{([\s\S]*?)\n\}/) || [])[1] || "";
  assert.match(ruhig, /summary::after[^{]*\{[^}]*transition: none/, "weniger Bewegung: Marke ohne Übergang");
  // alle Aufklappbereiche der Oberfläche sind abgedeckt
  const js = oberflaecheQuelle() + fs.readFileSync(path.join(ORDNER, "index.html"), "utf8");
  const klassen = new Set([...js.matchAll(/h\("details", \{ class: "([\w-]+)"/g), ...js.matchAll(/<details class="([\w-]+)"/g)].map(m => m[1]));
  assert.deepEqual([...klassen].sort(), ["gewichte-mehr", "hz-mehr", "note-herkunft", "regler-mehr"]);
});

/* D29-04 (Codex r1): Im Windows-Kontrastmodus ersetzt der Browser Hintergrundfarben; der maskierte Winkel (background: currentColor)
   würde zur Fläche. Darum je Bereich: Systemfarbe CanvasText und forced-color-adjust: none in @media (forced-colors: active). */
test("D29-04: Auf/Zu-Marke im Kontrastmodus in Systemfarbe, an allen vier Bereichen", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const block = (css.match(/@media \(forced-colors: active\) \{([\s\S]*?)\n\}/) || [])[1];
  assert.ok(block, "Regel für den Kontrastmodus fehlt");
  const regeln = [...block.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m => ({ sel: m[1].split(",").map(x => x.trim()), dekl: m[2] }));
  for (const bereich of [".regler-mehr", ".hz-mehr", ".note-herkunft", ".gewichte-mehr"]) {
    const r = regeln.find(r => r.sel.includes(bereich + " summary::after"));
    assert.ok(r, "Bereich fehlt im Kontrastmodus: " + bereich);
    assert.match(r.dekl, /forced-color-adjust: none/, "Browser überschreibt sonst den Hintergrund: " + bereich);
    assert.match(r.dekl, /background: CanvasText/, "Winkel nicht in Textfarbe des Systems: " + bereich);
  }
});

/* D29 (c): „gleichauf“ nur, wenn alle gewählten Modelle einen Wert haben und höchstens 2 Punkte auseinanderliegen;
   sonst Spitzengruppe mit Namen (Ratgeber-Regel: Gruppe = weniger als 3 Punkte hinter dem Besten), auch in der Note-Zeile. */
async function dreierVergleich(setze) {
  const d = JSON.parse(BEISPIEL);
  const kat = d.kategorien.find(k => k.id === "fernseher");
  const ids = ["tv-b2-55", "tv-c3-55", "tv-b5-55"];
  const ms = ids.map(id => kat.modelle.find(m => m.id === id));
  setze(ms, kat, d);
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=" + ids.join("~"), JSON.stringify(d));
  const vgl = dok.getElementById("vergleich");
  const block = name => alle(vgl).find(e => /(^|\s)vgl-block(\s|$)/.test(e.className) && text(alle(e).find(x => x.className === "vgl-feld-name")) === name);
  const marke = b => { const m = alle(b).find(e => e.className.startsWith("vgl-marke")); return m ? text(m) : null; };
  return { dok, vgl, block, marke };
}
const gleich = (ms, werte) => ms.forEach((m, i) => { for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = werte[i]; });

test("D29: Merkmal – gleichauf nur, wenn alle drei höchstens 2 Punkte auseinanderliegen", async () => {
  const fall = async (werte, erwartet, fehlt) => {
    const { block, marke } = await dreierVergleich(ms => {
      ms.forEach((m, i) => { m.teilpunkte.bildtechnik = werte[i]; });
      if (fehlt !== undefined) delete ms[fehlt].teilpunkte.bildtechnik;
    });
    assert.equal(marke(block("Bildtechnik")), erwartet, JSON.stringify(werte));
  };
  await fall([80, 79, 78], "gleichauf");
  await fall([80, 80, 70], "Gleichauf vorn: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll");      // Foto-Fall F, F, G
  await fall([70, 80, 78.4], "Gleichauf vorn: Lichtfeld LD, 55 Zoll und Klarsicht O, 55 Zoll");      // gerundet 78 → Gruppe
  await fall([70, 80, 77.4], "Vorn: Lichtfeld LD, 55 Zoll +3 Punkte");                              // gerundet 77 → allein vorn
  await fall([80, 79, 0], "Gleichauf: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll", 2);           // drittes Modell ohne Wert
  await fall([80, 70, 0], "Vorn: Klarsicht Q, 55 Zoll +10 Punkte", 2);
});

test("D29: Note-Zeile im Vergleich trägt dieselbe Marke wie jedes Merkmal", async () => {
  // gleichförmige Teilpunkte → Noten (Beispieldaten): 66 → 61/61/60, 70 → 64/64/63, 76 → 69/69/68, 77 → 70/70/69
  const fall = async (werte, noten, erwartet) => {
    const { vgl, marke } = await dreierVergleich((ms, kat, d) => { gleich(ms, werte); d.regeln.datenblatt_abschlag.spanne_plus_minus = 0; });
    const gesamt = alle(vgl).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
    assert.ok(gesamt, "Note-Zeile");
    assert.deepEqual(alle(gesamt).filter(e => e.className === "vgl-bahn-wert").map(e => text(e).replace(" (vorn)", "")), noten, "Probe setzt die Noten");
    assert.equal(marke(gesamt), erwartet, JSON.stringify(noten));
  };
  await fall([77, 77, 66], ["70", "70", "60"], "Gleichauf vorn: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll");
  await fall([77, 76, 76], ["70", "69", "68"], "gleichauf");
  await fall([66, 77, 70], ["61", "70", "63"], "Vorn: Lichtfeld LD, 55 Zoll +7 Punkte");
  const { vgl } = await dreierVergleich((ms, kat, d) => { gleich(ms, [66, 77, 70]); d.regeln.datenblatt_abschlag.spanne_plus_minus = 0; });
  const vorn = alle(alle(vgl).find(e => /vgl-gesamt/.test(e.className))).filter(e => e.className.split(/\s+/).includes("vgl-bahn") && e.className.split(/\s+/).includes("vorn"));
  assert.equal(vorn.length, 1, "Note-Zeile hebt das allein vorne Modell hervor");
  assert.ok(text(vorn[0]).includes("Lichtfeld LD") && text(vorn[0]).includes("(vorn)"));
});

/* D32 (a): Note-Zeile im Vergleich und Ranglistenzeile – „Vorn“ nur, wenn sich die angezeigten Spannen (gerundete Enden aus
   Note ± spanne_plus_minus) nicht überlappen; Enden berühren sich = Überlappung. Sonst Spitzengruppe mit Grund. */
const spannen = wurzel => alle(wurzel).filter(e => e.getAttribute("role") === "img" && /Spanne etwa/.test(e.getAttribute("aria-label") || ""))
  .map(e => e.getAttribute("aria-label").replace(/^.*Note (\d+) von 100, Spanne etwa (\d+) bis (\d+)$/, "$1:$2-$3"));
test("D32: Note-Zeile im Vergleich – Vorn nur ohne Überlappung der angezeigten Spannen (±8)", async () => {
  const fall = async (werte, probe, erwartet) => {
    const { vgl, marke } = await dreierVergleich(ms => gleich(ms, werte));
    const gesamt = alle(vgl).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
    assert.deepEqual(spannen(gesamt), probe, "Probe setzt Note und Spanne");
    // D32-03 (Codex): die gezeichnete Spanne endet genau an den angezeigten (gerundeten) Zahlen
    assert.deepEqual(alle(gesamt).filter(e => e.className === "skala-spanne").map(e => e.getAttribute("style")),
      probe.map(x => { const [, u, o] = x.match(/:(\d+)-(\d+)$/); return "left:" + u + "%;width:" + (o - u) + "%"; }));
    assert.equal(marke(gesamt), erwartet, JSON.stringify(probe));
    return gesamt;
  };
  // D29 wäre „Vorn +6“; die Spannen überlappen alle → gemeinsam vorn mit Grund
  await fall([77, 70, 66], ["70:62-78", "64:56-72", "60:52-68"], "gleichauf (Spannen überlappen)");
  // Grenze: unteres Ende des Besten = oberes Ende des Zweiten (73) → Überlappung
  await fall([90, 71, 60], ["81:73-89", "65:57-73", "55:47-63"], "Gleichauf vorn: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll (Spannen überlappen)");
  // ein Punkt Luft (73 > 72) → Vorn mit Einheit
  const g = await fall([90, 70, 60], ["81:73-89", "64:56-72", "55:47-63"], "Vorn: Klarsicht Q, 55 Zoll +17 Punkte");
  const vorn = alle(g).filter(e => e.className.split(/\s+/).includes("vgl-bahn") && e.className.split(/\s+/).includes("vorn"));
  assert.equal(vorn.length, 1);
  assert.ok(text(vorn[0]).includes("Klarsicht Q") && text(vorn[0]).includes("(vorn)"));
  // Gruppe schon nach der 3-Punkte-Regel, Spannen überlappen ohnehin → Grund nennen
  await fall([77, 77, 40], ["70:62-78", "70:62-78", "38:30-46"], "Gleichauf vorn: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll (Spannen überlappen)");
});

/* Vorprüfung D32: bei kleiner Spanne (0,4) entsteht die Gruppe nur über die 3-Punkte-Regel – kein Grund „Spannen überlappen“ */
test("D32: Grund „Spannen überlappen“ nur, wenn die Spannen die Spitze wirklich erreichen", async () => {
  const { vgl, marke } = await dreierVergleich((ms, kat, d) => { gleich(ms, [77, 74.8, 66]); d.regeln.datenblatt_abschlag.spanne_plus_minus = 0.4; });
  const gesamt = alle(vgl).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  assert.deepEqual(spannen(gesamt), ["70:70-70", "68:68-68", "60:59-60"], "Probe: 68 liegt 2 Punkte zurück, Spanne erreicht 70 nicht");
  assert.equal(marke(gesamt), "Gleichauf vorn: Klarsicht Q, 55 Zoll und Lichtfeld LD, 55 Zoll");
});

/* D32-01 (Codex): gemischte Gruppe – zwei Spannen überlappen, ein drittes Modell gehört nur über die 3-Punkte-Regel dazu → Grund bleibt */
test("D32-01: gemischte Spitzengruppe nennt die Überlappung (Vergleich und Rangliste)", async () => {
  const { vgl, marke } = await dreierVergleich((ms, kat, d) => { gleich(ms, [77, 74.3, 77]); d.regeln.datenblatt_abschlag.spanne_plus_minus = 0.6; });
  const gesamt = alle(vgl).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  assert.deepEqual(spannen(gesamt), ["70:69-71", "68:67-68", "69:68-70"], "Probe: 68 erreicht 69 nicht, 69 überlappt");
  assert.equal(marke(gesamt), "gleichauf (Spannen überlappen)");
  const d = JSON.parse(BEISPIEL);
  d.regeln.datenblatt_abschlag.spanne_plus_minus = 0.6;
  const kat = d.kategorien.find(k => k.id === "fernseher");
  for (const m of kat.modelle) for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = 20;
  ["tv-b2-55", "tv-c3-55", "tv-b5-55"].forEach((id, i) => { const m = kat.modelle.find(m => m.id === id); for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = [77, 74.3, 77][i]; });
  const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  assert.equal(text(klassen(dok, "rang-vorn")[0]), "Gleichauf vorn: Beispiel B Klarsicht Q, 55 Zoll, Beispiel B Klarsicht O, 55 Zoll und Beispiel C Lichtfeld LD, 55 Zoll. Ihre Spannen überlappen oder sie liegen weniger als 3 Punkte auseinander.");   // D32-R2-01: gemischt
});

test("D32: Merkmale bleiben bei der 3-Punkte-Regel (D29), auch mit Spanne ±8", async () => {
  const { block, marke } = await dreierVergleich(ms => ms.forEach((m, i) => { m.teilpunkte.bildtechnik = [70, 80, 77.4][i]; }));
  assert.equal(marke(block("Bildtechnik")), "Vorn: Lichtfeld LD, 55 Zoll +3 Punkte");
});

test("D32: Ranglistenzeile – Vorn nur ohne Überlappung der angezeigten Spannen (±8), Grenze berühren = Gruppe", async () => {
  const fall = async (werte, probe, erwartet) => {
    const d = JSON.parse(BEISPIEL);
    const kat = d.kategorien.find(k => k.id === "fernseher");
    for (const m of kat.modelle) for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = 20;
    ["tv-b2-55", "tv-c3-55", "tv-b5-55"].forEach((id, i) => { const m = kat.modelle.find(m => m.id === id); for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = werte[i]; });
    const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
    const liste = alle(dok.body).find(e => e.className === "rang");
    assert.deepEqual(spannen(liste).slice(0, 3), probe, "Probe setzt Note und Spanne");
    assert.equal(text(klassen(dok, "rang-vorn")[0]), erwartet, JSON.stringify(probe));
  };
  await fall([90, 71, 60], ["81:73-89", "65:57-73", "55:47-63"],
    "Gleichauf vorn: Beispiel B Klarsicht Q, 55 Zoll und Beispiel C Lichtfeld LD, 55 Zoll. Ihre Spannen überlappen, der Abstand ist also nicht sicher.");
  await fall([90, 70, 60], ["81:73-89", "64:56-72", "55:47-63"], "Vorn: Beispiel B Klarsicht Q, 55 Zoll mit 17 Punkten vor Beispiel C Lichtfeld LD, 55 Zoll.");
  // D29 wäre „Vorn … mit 6 Punkten“; mit Spannen alle drei vorn
  await fall([77, 70, 66], ["70:62-78", "64:56-72", "60:52-68"],
    "Gleichauf vorn: Beispiel B Klarsicht Q, 55 Zoll, Beispiel C Lichtfeld LD, 55 Zoll und Beispiel B Klarsicht O, 55 Zoll. Ihre Spannen überlappen, der Abstand ist also nicht sicher.");
});

/* D32 (c): Rangliste bei vollem Vergleich – Knöpfe der nicht gewählten Zeilen weg, ein Hinweis oben; Hinweis- und Empfehlungskarte unverändert. */
test("D32: Rangliste bei vollem Vergleich ohne Knöpfe nicht gewählter Zeilen, ein Hinweis oben", async () => {
  const ids = ["tv-b2-55", "tv-c3-55", "tv-b5-55"];
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=" + ids.join("~"));
  const rang = alle(dok.body).find(e => e.className === "abschnitt" && e.getAttribute("aria-labelledby") === "rang-titel");
  const knoepfe = alle(rang).filter(e => e.tagName === "BUTTON" && e.id.startsWith("vgl-rang-"));
  assert.deepEqual(knoepfe.map(e => e.id.replace("vgl-rang-", "")).sort(), ids.slice().sort(), "nur die gewählten Zeilen behalten ihren Knopf");
  assert.ok(knoepfe.every(e => !e.disabled && e.getAttribute("aria-pressed") === "true"));
  const zeilen = alle(rang).filter(e => (e.className || "").startsWith("rang-eintrag"));
  assert.ok(zeilen.length > 3, "Probe: es gibt nicht gewählte Zeilen");
  const hinweise = alle(rang).filter(e => text(e) === "Vergleich voll – erst eins entfernen");
  assert.equal(hinweise.length, 1, "genau ein Hinweis");
  const reihe = alle(rang);
  assert.ok(reihe.indexOf(hinweise[0]) < reihe.indexOf(zeilen[0]), "Hinweis steht über der Liste");
  // D32-04 (Codex): Hinweis- und Empfehlungskarten bleiben – ungewählte Karten mit deaktiviertem Knopf und Grund
  const ohne = await starte("#k=fernseher&s=ergebnis");
  const karten = alle(ohne.dok.body).filter(e => e.tagName === "BUTTON" && /^vgl-(mehr|weniger|empf)-/.test(e.id)).map(e => e.id);
  assert.ok(karten.some(id => id.startsWith("vgl-empf-")) && karten.some(id => /^vgl-(mehr|weniger)-/.test(id)), "Probe: Empfehlung und Hinweiskarte da: " + karten);
  const kartenModelle = new Set(karten.map(id => id.replace(/^vgl-(mehr|weniger|empf)-/, "")));
  const frei = alle(ohne.dok.body).filter(e => (e.className || "").startsWith("rang-eintrag")).map(e => e.getAttribute("data-modell")).filter(id => !kartenModelle.has(id)).slice(0, 3);
  const voll = await starte("#k=fernseher&s=ergebnis&v=" + frei.join("~"));
  for (const id of karten) {
    const k = voll.dok.getElementById(id);
    assert.ok(k, "Kartenknopf fehlt: " + id);
    assert.equal(k.disabled, true, "Kartenknopf aktiv: " + id);
    assert.ok(text(k).includes("Vergleich voll (3)"), id + ": " + text(k));
  }
  // nicht voll: kein Hinweis, alle Zeilen mit Knopf
  const zwei = await starte("#k=fernseher&s=ergebnis&v=" + ids.slice(0, 2).join("~"));
  assert.equal(alle(zwei.dok.body).some(e => text(e) === "Vergleich voll – erst eins entfernen"), false);
  const rang2 = alle(zwei.dok.body).find(e => e.className === "abschnitt" && e.getAttribute("aria-labelledby") === "rang-titel");
  assert.equal(alle(rang2).filter(e => e.tagName === "BUTTON" && e.id.startsWith("vgl-rang-")).length,
    alle(rang2).filter(e => (e.className || "").startsWith("rang-eintrag")).length);
});

/* D29-01 (Codex r1): Der Hilfetext unter dem Vergleich erklärt jede Marke, die dort stehen kann, auch die benannte Spitzengruppe
   („Gleichauf vorn: A und B“ = ein weiteres Modell liegt zurück, „Gleichauf: A und B“ = den übrigen fehlt der Wert). */
test("D29-01: Hilfetext im Vergleich erklärt jede angezeigte Marke", async () => {
  const faelle = [[[80, 79, 70]], [[80, 79, 0], 2], [[80, 79, 78]], [[80, 70, 60]], [[80, 70, 0], 2]];
  const gesehen = new Set();
  for (const [werte, fehlt] of faelle) {
    const { vgl, block, marke } = await dreierVergleich(ms => {
      ms.forEach((m, i) => { m.teilpunkte.bildtechnik = werte[i]; });
      if (fehlt !== undefined) delete ms[fehlt].teilpunkte.bildtechnik;
    });
    const form = marke(block("Bildtechnik")).replace(/:.*$/, "");
    gesehen.add(form);
    const hilfe = text(alle(vgl).filter(e => e.className === "hilfe").pop());
    assert.ok(hilfe.includes("„" + form + "“"), "Marke „" + form + "“ nicht erklärt: " + hilfe);
    assert.match(hilfe, /angezeigt|gerundet/, "Regel rechnet mit den angezeigten Zahlen");
    assert.match(hilfe, /weiteres Modell (liegt )?zurück|zurückliegt/, "Gleichauf vorn: Grund fehlt");
    assert.match(hilfe, /Wert fehlt/, "Gleichauf: Grund fehlt");
    // VER-G1-01-Folge (Codex Veröffentlichung, D29-01): „Vorn“ auch bei fehlendem Wert eines Modells (80/70/fehlt) – Vorsprung nur vor Modellen mit Wert
    assert.match(hilfe, /Vorsprung vor allen anderen Modellen mit Wert/, "Vorn: Bezug auf Modelle mit Wert fehlt");
    // D32: Note-Zeile – Spannen-Regel samt Grenze und Zusatz erklärt
    assert.match(hilfe, /Spannen/, "D32: Spannen-Regel der Note fehlt");
    assert.match(hilfe, /berühren/, "D32: Grenze (Enden berühren sich) fehlt");
    assert.match(hilfe, /Spanne \(oder der Punkt\) eines Modells bis an die Spanne \(oder den Punkt\) des Besten/, "D32-02: Bezug auf Spanne/Punkt des Besten fehlt");
    assert.ok(hilfe.includes("„Spannen überlappen“"), "D32: Zusatz der Marke nicht erklärt");
  }
  assert.deepEqual([...gesehen].sort(), ["Gleichauf", "Gleichauf vorn", "Vorn", "gleichauf"], "Probe deckt alle vier Marken");
});

/* VER-G1-01 (Codex Veröffentlichung): Modellnamen ohne Trennstelle dürfen Marke und Ranglistenzeile auf schmalen Displays nicht verbreitern;
   geerbtes overflow-wrap: break-word zählt für die Mindestbreite in Grid/Flex nicht. */
test("VER-G1-01: Vergleichsmarke, Ranglistenzeile und Karten brechen lange Namen überall um", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  for (const sel of [".vgl-marke", ".rang-vorn", ".karte"]) {   // .karte: Empfehlungskarte (Modellname als h2 im Grid), gleiche Klasse
    const r = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].find(m => m[1].split(",").map(x => x.trim()).includes(sel));
    assert.ok(r, "Regel fehlt: " + sel);
    assert.match(r[2], /overflow-wrap: anywhere/, "langer Name verbreitert die Ansicht: " + sel);
  }
});

test("G1-04: Glas-Beobachter meldet entfernte Hinweiskarten ab (Schirmwechsel, Neurechnen ohne Karten)", async () => {
  const beobachtet = new Set();
  class IO { constructor() { this.eigene = new Set(); }
    observe(k) { this.eigene.add(k); beobachtet.add(k); }
    disconnect() { for (const k of this.eigene) beobachtet.delete(k); this.eigene.clear(); } }
  const app = await starte("#k=fernseher&s=ergebnis&b=500", BEISPIEL, null, { kontext: { IntersectionObserver: IO } });
  assert.ok(beobachtet.size >= 1, "bei 500 € gibt es den Aufpreis-Hinweis");
  // G1-R2-03: Neurechnen auf demselben Schirm zu einem Ergebnis ganz ohne Hinweiskarten (900 € und 300 €)
  for (const ziel of ["#k=fernseher&s=ergebnis&b=900", "#k=fernseher&s=ergebnis&b=300"]) {
    await app.zurueck("#k=fernseher&s=ergebnis&b=500");
    assert.ok(beobachtet.size >= 1, "vorher wieder eine beobachtete Karte");
    await app.zurueck(ziel);
    assert.ok(app.dok.getElementById("ergebnis-koerper"), "noch der Ergebnisschirm: " + ziel);
    assert.equal(klassen(app.dok, "glas-hin").length, 0, "Probe braucht ein Ergebnis ohne Karten: " + ziel);
    assert.equal(beobachtet.size, 0, "keine Karte mehr beobachtet: " + ziel);
  }
  // Schirmwechsel mit einer noch beobachteten Karte
  await app.zurueck("#k=fernseher&s=ergebnis&b=500");
  assert.ok(beobachtet.size >= 1);
  await app.zurueck("#k=fernseher&s=budget");
  assert.equal(beobachtet.size, 0, "Budgetschirm: keine Karte mehr beobachtet");
});

test("G1-05: FLIP fragt die Bewegungseinstellung bei jedem Umordnen neu", async () => {
  const stand = { reduziert: false };
  let animiert = 0;
  Element.prototype.getBoundingClientRect = function () { const p = this.parentNode; return { top: p ? p.childNodes.indexOf(this) * 100 : 0 }; };
  Element.prototype.animate = function () { animiert++; };
  try {
    const { dok } = await starte("#k=fernseher&s=ergebnis", BEISPIEL, null,
      { fenster: { matchMedia: () => ({ get matches() { return stand.reduziert; } }) } });
    const vorher = rangNamen(dok);
    const erster = regler(dok)[0];
    erster.value = "0"; erster.ausloesen("input");
    assert.notDeepEqual(rangNamen(dok), vorher, "Probe braucht eine Umordnung");
    assert.ok(animiert > 0, "ohne Reduktion gleitet die Liste");
    // Reduktion bei offener Seite einschalten: nächste Umordnung ohne Animation
    stand.reduziert = true;
    const n = animiert;
    erster.value = "2"; erster.ausloesen("input");
    assert.deepEqual(rangNamen(dok), vorher);
    assert.equal(animiert, n, "reduziert: sofort, ohne Animation");
  } finally { delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; }
});


// ---------- G1 Codex r2 (G1-R2-01, G1-R2-02) ----------
test("G1-R2-01: Neuaufbau der Regler behält aufgeklappte Bereiche und den Fokus im Bereich „Alle Merkmale“", async () => {
  // wie im Browser: ein Element in einem zugeklappten <details> nimmt den Fokus nicht an
  const fokusEcht = Element.prototype.focus;
  Element.prototype.focus = function () {
    for (let k = this.parentNode; k; k = k.parentNode) if (k.tagName === "DETAILS" && !k.open) return;
    this.dok.activeElement = this;
  };
  try {
    const app = await starte("#k=fernseher&s=ergebnis&a=ton.ja&p=tuner_triple.4");
    const mehr = () => klassen(app.dok, "regler-mehr")[0];
    const tuner = () => app.dok.getElementById("prio-tuner_triple");
    assert.ok(mehr() && alle(mehr()).includes(tuner()), "Tuner-Regler steht unter „Alle Merkmale“");
    mehr().open = true;
    tuner().focus();
    assert.equal(app.dok.activeElement, tuner());
    const altesPanel = app.dok.getElementById("prio");
    await app.zurueck("#k=fernseher&s=ergebnis&p=tuner_triple.4");   // andere Feldauswahl: Panel wird neu gebaut
    assert.notEqual(app.dok.getElementById("prio"), altesPanel, "Probe braucht den Neuaufbau");
    assert.equal(tuner().value, "4");
    assert.equal(mehr().open, true, "„Alle Merkmale“ bleibt aufgeklappt");
    assert.equal(app.dok.activeElement, tuner(), "Fokus bleibt auf dem Tuner-Regler");
    // Fokusziel in einem zugeklappten Bereich wird freigelegt
    mehr().open = false;
    app.dok.activeElement = tuner();
    await app.zurueck("#k=fernseher&s=ergebnis&a=ton.ja&p=tuner_triple.4");
    assert.equal(app.dok.activeElement, tuner(), "Fokus erreicht den Regler");
    assert.equal(mehr().open, true);
    // Punkteherkunft: aufgeklappt bleibt aufgeklappt, wenn ein Regler neu rechnen lässt
    const hz = () => klassen(app.dok, "hz-mehr")[0];
    assert.ok(hz(), "Punkteherkunft hat „Alle Merkmale“");
    hz().open = true;
    const r = regler(app.dok)[0];
    r.value = "3"; r.ausloesen("input");
    assert.equal(hz().open, true, "nach dem Neurechnen noch aufgeklappt");
  } finally { Element.prototype.focus = fokusEcht; }
});

test("G1-R2-02: eingeschaltete Bewegungsreduktion bricht laufende Gleitbewegungen ab", async () => {
  const stand = { reduziert: false, hoerer: [] };
  const laufend = new Set();
  let gestartet = 0;
  Element.prototype.getBoundingClientRect = function () { const p = this.parentNode; return { top: p ? p.childNodes.indexOf(this) * 100 : 0 }; };
  Element.prototype.animate = function () { gestartet++; const a = { cancel() { laufend.delete(a); } }; laufend.add(a); return a; };
  try {
    const mq = { get matches() { return stand.reduziert; }, addEventListener: (t, f) => { if (t === "change") stand.hoerer.push(f); } };
    const { dok } = await starte("#k=fernseher&s=ergebnis", BEISPIEL, null, { fenster: { matchMedia: () => mq } });
    assert.ok(stand.hoerer.length >= 1, "Seite hört auf Änderungen der Bewegungseinstellung");
    const vorher = rangNamen(dok);
    const erster = regler(dok)[0];
    erster.value = "0"; erster.ausloesen("input");
    assert.notDeepEqual(rangNamen(dok), vorher, "Probe braucht eine Umordnung");
    assert.ok(laufend.size > 0, "Gleitbewegung läuft");
    // nächstes Neurechnen beendet die alte Bewegung, bevor neue starten
    const alt = new Set(laufend);
    erster.value = "2"; erster.ausloesen("input");
    assert.equal([...alt].some(a => laufend.has(a)), false, "alte Bewegungen beendet");
    erster.value = "0"; erster.ausloesen("input");
    assert.ok(laufend.size > 0);
    // Reduktion während der Bewegung einschalten
    stand.reduziert = true;
    for (const f of stand.hoerer) f({ matches: true });
    assert.equal(laufend.size, 0, "keine Bewegung läuft mehr");
    const n = gestartet;
    erster.value = "2"; erster.ausloesen("input");
    assert.equal(gestartet, n, "reduziert: keine neue Bewegung");
  } finally { delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; }
});

// ---------- G1 Codex r3 (G1-R3-01, G1-R3-02) ----------
test("G1-R3-01: fokussierte Bereichsüberschriften behalten nach dem Neuaufbau den Fokus, zu bleibt zu", async () => {
  const fokusEcht = Element.prototype.focus;
  Element.prototype.focus = function () {
    for (let k = this.parentNode; k; k = k.parentNode) if (k.tagName === "DETAILS" && !k.open && this.tagName !== "SUMMARY") return;
    this.dok.activeElement = this;
  };
  const summary = (dok, klasse) => alle(klassen(dok, klasse)[0]).find(e => e.tagName === "SUMMARY");
  try {
    // Körper neu gefüllt (Adresswechsel 500 € → 900 €): „So kommt die Note zustande“ aufgeklappt und zugeklappt
    for (const offen of [true, false]) {
      const app = await starte("#k=fernseher&s=ergebnis&b=500");
      klassen(app.dok, "note-herkunft")[0].open = offen;
      summary(app.dok, "note-herkunft").focus();
      const alt = summary(app.dok, "note-herkunft");
      await app.zurueck("#k=fernseher&s=ergebnis&b=900");
      assert.notEqual(summary(app.dok, "note-herkunft"), alt, "Probe braucht den Neuaufbau");
      assert.equal(app.dok.activeElement, summary(app.dok, "note-herkunft"), "Fokus auf der neuen Überschrift");
      assert.equal(!!klassen(app.dok, "note-herkunft")[0].open, offen, "Bereich bleibt, wie er war");
    }
    // Panel neu gebaut (andere Feldauswahl): Überschrift „Alle Merkmale“ der Regler, zugeklappt
    const app = await starte("#k=fernseher&s=ergebnis&a=ton.ja");
    summary(app.dok, "regler-mehr").focus();
    const panel = app.dok.getElementById("prio");
    await app.zurueck("#k=fernseher&s=ergebnis");
    assert.notEqual(app.dok.getElementById("prio"), panel, "Probe braucht den Neuaufbau");
    assert.equal(app.dok.activeElement, summary(app.dok, "regler-mehr"));
    assert.equal(!!klassen(app.dok, "regler-mehr")[0].open, false, "zugeklappt bleibt zugeklappt");
    // Punkteherkunft „Alle Merkmale“: Regler rechnet neu, Fokus bleibt auf der Überschrift
    const hz = summary(app.dok, "hz-mehr");
    hz.focus();
    const r = regler(app.dok)[0];
    r.value = "3"; r.ausloesen("input");
    assert.notEqual(summary(app.dok, "hz-mehr"), hz, "Probe braucht den Neuaufbau");
    assert.equal(app.dok.activeElement, summary(app.dok, "hz-mehr"));
  } finally { Element.prototype.focus = fokusEcht; }
});

test("G1-R3-02: Schirmwechsel beendet laufende Gleitbewegungen", async () => {
  const laufend = new Set();
  Element.prototype.getBoundingClientRect = function () { const p = this.parentNode; return { top: p ? p.childNodes.indexOf(this) * 100 : 0 }; };
  Element.prototype.animate = function () { const a = { cancel() { laufend.delete(a); } }; laufend.add(a); return a; };
  try {
    for (const ziel of ["#k=fernseher&s=budget", "#k=fernseher&s=fragen", ""]) {
      const app = await starte("#k=fernseher&s=ergebnis");
      const erster = regler(app.dok)[0];
      erster.value = "0"; erster.ausloesen("input");
      assert.ok(laufend.size > 0, "Gleitbewegung läuft");
      await app.zurueck(ziel);
      assert.equal(app.dok.getElementById("ergebnis-koerper"), null, "Ergebnisschirm verlassen: " + ziel);
      assert.equal(laufend.size, 0, "keine Bewegung läuft mehr: " + ziel);
    }
  } finally { delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; }
});

// ---------- Stufe 2 Bewegung: Pille gleitet, Schriftfarbe kommt mit (Browserprüfung 03.12.2026) ----------
test("Stufe 2: Budget-Schnellwahl – Pille gleitet von der alten Wahl, Schrift tauscht in die richtige Richtung", async () => {
  const WEISS = "rgb(255, 255, 255)", DUNKEL = "rgb(14, 18, 24)";
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: 90, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) { const a = { kf, opt, ziel: this, cancel() {} }; laeufe.push(a); return a; };
  const setzenOrig = Element.prototype.setAttribute;
  try {
    // Einträge, die stehen bleiben, sind mitten in ihrer CSS-Transition: ohne transition: none liefert der Browser die Startfarbe
    // _uebergang: Eintrag wechselte gerade den Zustand und steht noch in der CSS-Transition (sichtbar: alte Farbe)
    const farbe = e => { const gewaehlt = e.getAttribute("aria-pressed") === "true"; const sichtbarAlt = e._uebergang && e.style.transition !== "none"; return { color: (sichtbarAlt ? !gewaehlt : gewaehlt) ? WEISS : DUNKEL }; };
    Element.prototype.setAttribute = function (k, v) { if (k === "aria-pressed" && this.getAttribute(k) !== null && this.getAttribute(k) !== String(v)) this._uebergang = true; return setzenOrig.call(this, k, v); };
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const gruppe = chips()[0].parentNode;
    assert.equal(gruppe.getAttribute("data-pille"), "budget");
    assert.ok(gruppe.classList.contains("pille-an"), "Pille gemessen");
    const erster = chips()[0], zweiter = chips()[2];
    erster.ausloesen("click");
    laeufe.length = 0;
    for (const c of chips()) delete c._uebergang;   // Zeit vergeht: Transitionen der ersten Wahl sind fertig
    zweiter.ausloesen("click");
    const neuerChip = chips().find(e => e.getAttribute("data-budget") === zweiter.getAttribute("data-budget"));
    const alterChip = chips().find(e => e.getAttribute("data-budget") === erster.getAttribute("data-budget"));
    assert.equal(neuerChip.getAttribute("aria-pressed"), "true");
    const gleiten = laeufe.find(a => /(^|\s)pille(\s|$)/.test(a.ziel.className));
    assert.ok(gleiten, "Pille gleitet");
    assert.equal(gleiten.kf[0].transform, "translate(0px, 0px)", "startet an der alten Wahl");
    assert.equal(gleiten.kf[1].transform, "translate(200px, 0px)", "endet an der neuen Wahl");
    // Schriftebene (Befund Besitzer 03.12.2026): die echten Einträge stehen während des Gleitens in Ruhefarbe,
    // die Wahlfarbe zeigt allein die auf die Pille beschnittene Ebene
    const schrift = e => laeufe.find(a => a.ziel === e && a.kf[0].color);
    assert.deepEqual([...schrift(neuerChip).kf].map(k => k.color), [DUNKEL, DUNKEL], "neue Wahl bleibt bis zur Ankunft in Ruhefarbe");
    assert.equal(schrift(neuerChip).opt.duration, gleiten.opt.duration, "so lange wie die Pille");
    assert.deepEqual([...schrift(alterChip).kf].map(k => k.color), [DUNKEL, DUNKEL], "alte Wahl steht sofort in Ruhefarbe (Endfarbe trotz CSS-Transition)");
    assert.equal(neuerChip.style.transition, "", "Inline-Übergang wieder freigegeben");
  } finally {
    Element.prototype.setAttribute = setzenOrig;
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate;
  }
});

test("Stufe 2: Kontrastmodus – keine Pillenbewegung, Pille auch mit pille-an ausgeblendet", async () => {
  const laeufe = [];
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 90, height: 44 }; };
  Element.prototype.animate = function (kf) { laeufe.push(kf); return { cancel() {} }; };
  try {
    const mm = q => ({ matches: q === "(forced-colors: active)", addEventListener() {} });
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { matchMedia: mm } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    chips()[0].ausloesen("click");
    laeufe.length = 0;
    chips()[2].ausloesen("click");
    assert.equal(chips()[2].getAttribute("aria-pressed"), "true");
    assert.equal(laeufe.length, 0, "keine Pillen- oder Schriftbewegung im Kontrastmodus");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate;
  }
  // CSS: im Kontrastmodus-Block muss die Regel mindestens so spezifisch sein wie .pille-an > .pille
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8");
  const bloecke = [...css.matchAll(/@media \(forced-colors: active\) \{([\s\S]*?)\n\}/g)].map(m => m[1]).join("\n");
  assert.match(bloecke, /\.pille-an > \.pille[^{]*\{[^}]*display: none/, "Pille im Kontrastmodus aus, auch mit pille-an");
  // Audit 03.12.2026 (P1): .pille-an .segment-wahl input:checked + span setzt die Fläche transparent; im Kontrastmodus
  // muss eine gleich spezifische Regel Highlight zurückgeben, sonst steht HighlightText auf Canvas.
  assert.match(bloecke, /\.pille-an \.segment-wahl input:checked \+ span[^{]*\{[^}]*background: Highlight/, "gewählte Sortierung im Kontrastmodus mit Fläche, auch mit pille-an");
});

test("Stufe 2: neu gebaute Antworten – alle Gruppen tragen pille-an schon bei der ersten Messung (keine Doppelpille)", async () => {
  // Jede Layout-Abfrage berechnet im Browser den Stil der ganzen Seite. Fehlt einer noch nicht gemessenen Gruppe dann
  // pille-an, startet die Fläche ihrer Wahl hell und blendet per Transition aus (Doppelpille, Messung 03.12.2026:
  // „Sport“ ::before rgb(243,241,237) → transparent über 200 ms). Darum: bei jeder Messung alle Gruppen im Dokument prüfen.
  const ohne = [];
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  const allePruefen = e => {
    let w = e; while (w.parentNode) w = w.parentNode;
    if (!e.dok || w !== e.dok.body) return;   // noch nicht im Dokument: kein Stil
    for (const g of alle(w)) if (g.getAttribute("data-pille") && !g.classList.contains("pille-an")) ohne.push(g.getAttribute("data-pille"));
  };
  def("offsetLeft", function () { allePruefen(this); return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  Element.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, width: 90, height: 44 }; };
  Element.prototype.animate = function () { return { cancel() {} }; };
  try {
    const { dok } = await starte("#k=fernseher&s=fragen");
    const radios = alle(dok.body).filter(e => e.tagName === "INPUT" && e.getAttribute("type") === "radio" && /^frage-/.test(e.getAttribute("name") || ""));
    assert.ok(radios.length > 2, "Probe braucht Antworten");
    ohne.length = 0;
    radios[2].checked = true; radios[2].ausloesen("change");
    assert.ok(alle(dok.body).some(e => e.getAttribute("data-pille") && e.classList.contains("pille-an")), "Pille gemessen");
    assert.deepEqual([...ohne], [], "gemessen ohne pille-an");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate;
  }
});

test("Stufe 2: Abbruch mitten im Gleiten – alte Wahl startet bei ihrer sichtbaren Schriftfarbe (Motion-Review r2)", async () => {
  // Die Wahl A hat die helle Wahlfarbe noch nicht angenommen (ihre Farbbewegung wartet auf die Pille), da kommt Wahl B.
  // Der Tausch darf A nicht zuerst auf die Wahlfarbe setzen (blitzte dunkel auf dunkel), sondern startet bei ihrer Ruhefarbe.
  const WEISS = "rgb(255, 255, 255)", DUNKEL = "rgb(14, 18, 24)";
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: 90, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) { const a = { kf, opt, ziel: this, cancel() {} }; laeufe.push(a); if (kf[0].color) this._farbLauf = a; return a; };
  try {
    // sichtbare Farbe: läuft eine Farbbewegung, zeigt sie (noch in der Verzögerung) ihre Startfarbe; sonst Ruhefarbe
    const farbe = e => {
      if (e.style.transition !== "none" && e._farbLauf) return { color: e._farbLauf.kf[0].color };
      return { color: e.getAttribute("aria-pressed") === "true" ? WEISS : DUNKEL };
    };
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const [a, b, c] = [chips()[0].getAttribute("data-budget"), chips()[1].getAttribute("data-budget"), chips()[2].getAttribute("data-budget")];
    const per = w => chips().find(e => e.getAttribute("data-budget") === w);
    per(a).ausloesen("click");
    per(b).ausloesen("click");          // A → B: B wartet mit heller Schrift auf die Pille
    laeufe.length = 0;
    per(c).ausloesen("click");          // Abbruch: B → C, bevor die Pille B erreicht hat
    const weg = laeufe.find(x => x.ziel === per(b) && x.kf[0].color);
    assert.ok(!weg || weg.kf[0].color === DUNKEL, "verlassene Wahl startet nicht bei der Wahlfarbe: " + (weg && weg.kf[0].color));
    const neu = laeufe.find(x => x.ziel === per(c) && x.kf[0].color);
    assert.ok(neu && neu.kf.every(k => k.color === DUNKEL), "neue Wahl blitzt nicht hell vor der Pille (Wahlfarbe nur in der Schriftebene)");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate;
  }
});

// ---------- Stufe 2, Befunde Besitzer 03.12.2026: Glasrand, Ziel behält Rand, Schrift unter der Pille, Abbruch ----------
// Klon für den DOM-Ersatz (der Browser kopiert dabei auch den checked-Zustand von Eingaben)
function klonEinbauen() {
  Element.prototype.cloneNode = function (tief) {
    const k = new Element(this.tagName.toLowerCase(), this.dok);
    k.attr = { ...this.attr }; k.checked = this.checked; k.value = this.value;
    if (tief) for (const c of this.childNodes) k.appendChild(c.nodeType === 3 ? new Text(c.daten) : c.cloneNode(true));
    return k;
  };
  Object.defineProperty(Element.prototype, "attributes", { get() { return Object.keys(this.attr).map(name => ({ name })); }, configurable: true });
}
function klonAusbauen() { delete Element.prototype.cloneNode; delete Element.prototype.attributes; }

test("Stufe 2: Schriftebene – Abbild in Wahlfarbe, auf die Pille beschnitten, gleitet mit derselben Kurve, ohne Doppel im Dokument", async () => {
  const WEISS = "rgb(255, 255, 255)", DUNKEL = "rgb(14, 18, 24)";
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("clientWidth", function () { return 500; });
  def("clientHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: 90, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) { const a = { kf, opt, ziel: this, cancel() {} }; laeufe.push(a); return a; };
  klonEinbauen();
  try {
    const farbe = e => ({ color: e.getAttribute("aria-pressed") === "true" ? WEISS : DUNKEL, borderRadius: "999px" });
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const anzahl = chips().length;
    chips()[0].ausloesen("click");
    laeufe.length = 0;
    chips()[2].ausloesen("click");
    const gruppe = chips()[2].parentNode;
    const ebene = gruppe.childNodes.find(k => k.nodeType === 1 && /(^|\s)pille-schrift(\s|$)/.test(k.className));
    assert.ok(ebene, "Schriftebene liegt in der Gruppe");
    assert.equal(chips().length, anzahl, "Abbild trägt keine Datenmerkmale (kein Doppel für Abfragen)");
    assert.equal(ebene.getAttribute("aria-hidden"), "true");
    assert.equal(ebene.getAttribute("inert"), "");
    assert.equal(ebene.getAttribute("data-pille"), null, "Abbild ist keine Pillengruppe");
    assert.ok(!/(^|\s)pille-an(\s|$)/.test(ebene.className));
    assert.ok(!alle(ebene).some(k => /(^|\s)pille(\s|$)/.test(k.className)), "ohne eigene Pille");
    assert.ok(!alle(ebene).some(k => k.getAttribute("aria-pressed") !== null || k.getAttribute("id") !== null), "keine Zustände oder IDs im Abbild");
    assert.ok(alle(ebene).filter(k => k.tagName === "BUTTON").every(k => k.disabled && k.getAttribute("tabindex") === "-1"), "nicht bedienbar");
    assert.match(ebene.getAttribute("style"), /--ps-farbe: rgb\(255, 255, 255\)/, "Abbild in Wahlfarbe");
    const pille = laeufe.find(a => /(^|\s)pille(\s|$)/.test(a.ziel.className));
    const clip = laeufe.find(a => a.ziel === ebene);
    assert.ok(clip, "Ebene gleitet");
    assert.deepEqual([clip.opt.duration, clip.opt.easing], [pille.opt.duration, pille.opt.easing], "gleicher Takt wie die Pille");
    // Pille 0 → 200 px, 90 × 44 in einer Gruppe 500 × 44: Ausschnitt deckt genau die Pille
    assert.equal(clip.kf[0].clipPath, "inset(0px 410px 0px 0px round 999px)");
    assert.equal(clip.kf[1].clipPath, "inset(0px 210px 0px 200px round 999px)");
    // Ende oder Abbruch: Ebene verschwindet
    clip.onfinish();
    assert.ok(!gruppe.childNodes.includes(ebene), "Ebene nach dem Gleiten entfernt");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "clientWidth", "clientHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; klonAusbauen();
  }
});

test("Stufe 2: Schriftebene bei Wahlkacheln – Abbild-Radios ohne Namen, die echte Wahl bleibt gewählt", async () => {
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  let n = 0;   // jede Messung der Pille liegt woanders: es gibt immer eine Strecke
  Element.prototype.getBoundingClientRect = function () { return /(^|\s)pille(\s|$)/.test(this.className) ? { left: (n++ % 3) * 100, top: 0, width: 90, height: 44 } : { left: 0, top: 0, width: 90, height: 44 }; };
  const angehaengt = [];
  Element.prototype.animate = function () { return { cancel() {} }; };
  klonEinbauen();
  const anhaengenOrig = Knoten.prototype.appendChild;
  Knoten.prototype.appendChild = function (k) {
    if (k && /(^|\s)pille-schrift(\s|$)/.test(k.className || "")) angehaengt.push(alle(k).filter(x => x.tagName === "INPUT").map(x => x.getAttribute("name")));
    return anhaengenOrig.call(this, k);
  };
  try {
    const farbe = e => ({ color: alle(e).some(x => x.tagName === "INPUT" && x.checked) ? "rgb(255, 255, 255)" : "rgb(14, 18, 24)" });
    const { dok } = await starte("#k=fernseher&s=fragen", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const radios = () => alle(dok.body).filter(e => e.tagName === "INPUT" && e.getAttribute("type") === "radio" && /^frage-/.test(e.getAttribute("name") || ""));
    const name = radios()[0].getAttribute("name");
    const gruppeRadios = () => radios().filter(r => r.getAttribute("name") === name);
    gruppeRadios()[0].checked = true; gruppeRadios()[0].ausloesen("change");
    gruppeRadios()[2].checked = true; gruppeRadios()[2].ausloesen("change");
    assert.ok(angehaengt.length > 0, "Schriftebene gebaut");
    for (const namen of angehaengt) assert.deepEqual(namen.filter(x => x !== null), [], "Abbild-Radios beim Einfügen ohne Namen");
    assert.ok(gruppeRadios()[2].checked, "echte Wahl bleibt");
  } finally {
    Knoten.prototype.appendChild = anhaengenOrig;
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; klonAusbauen();
  }
});

test("Stufe 2: Abbruch mitten im Gleiten – weiter ohne langsamen Anlauf (Pille hing zwischen den Zeilen)", async () => {
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  // die Pille steht sichtbar 30 px vor ihrem Ziel (mitten im Gleiten)
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: Math.max(0, x - 30), top: y, width: 90, height: 44 };
  };
  let fertig = false;
  Element.prototype.animate = function (kf, opt) {
    const a = { kf, opt, id: opt && opt.id, ziel: this, cancel() { this.playState = "idle"; } };
    a.playState = fertig ? "finished" : "running"; laeufe.push(a); this._laeufe = (this._laeufe || []).concat([a]); return a;
  };
  Element.prototype.getAnimations = function () { return (this._laeufe || []).filter(a => a.playState !== "idle"); };
  klonEinbauen();
  try {
    const farbe = e => ({ color: e.getAttribute("aria-pressed") === "true" ? "rgb(255, 255, 255)" : "rgb(14, 18, 24)" });
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const pillLaeufe = () => laeufe.filter(a => /(^|\s)pille(\s|$)/.test(a.ziel.className));
    chips()[0].ausloesen("click");
    for (const a of laeufe) a.playState = "finished";   // Zeit vergeht: diese Bewegung ist fertig
    chips()[2].ausloesen("click");      // aus dem Stand, läuft noch
    const normal = pillLaeufe().at(-1);
    assert.equal(normal.opt.easing, "cubic-bezier(.65, 0, .2, 1)", "erste Bewegung mit der normalen Kurve");
    chips()[1].ausloesen("click");      // Abbruch
    const abbruch = pillLaeufe().at(-1);
    assert.notEqual(abbruch, normal);
    assert.equal(abbruch.opt.easing, "cubic-bezier(.25, .8, .25, 1)", "Abbruch ohne langsamen Anlauf");
    const ebene = laeufe.filter(a => /(^|\s)pille-schrift(\s|$)/.test(a.ziel.className)).at(-1);
    assert.ok(ebene, "Schriftebene gleitet mit");
    assert.equal(ebene.opt.easing, abbruch.opt.easing, "Schriftebene im selben Takt wie die Pille, auch beim Abbruch");
    // nach dem Ende ist eine neue Wahl wieder normal
    for (const a of laeufe) a.playState = "finished";
    fertig = true;
    chips()[3].ausloesen("click");
    assert.equal(pillLaeufe().at(-1).opt.easing, "cubic-bezier(.65, 0, .2, 1)", "aus dem Stand wieder die normale Kurve");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; delete Element.prototype.getAnimations; klonAusbauen();
  }
});

test("Stufe 2 (Codex D38-04): freier Betrag mitten im Gleiten räumt Pille, Farbsperren und Schriftebene ab", async () => {
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: 90, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) {
    const a = { kf, opt, id: opt && opt.id, ziel: this, playState: "running", cancel() { this.playState = "idle"; } };
    laeufe.push(a); this._laeufe = (this._laeufe || []).concat([a]); return a;
  };
  Element.prototype.getAnimations = function () { return (this._laeufe || []).filter(a => a.playState !== "idle"); };
  klonEinbauen();
  try {
    const farbe = e => ({ color: e.getAttribute("aria-pressed") === "true" ? "rgb(255, 255, 255)" : "rgb(14, 18, 24)" });
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const gruppe = chips()[0].parentNode;
    chips()[0].ausloesen("click");
    for (const a of laeufe) a.playState = "finished";
    chips()[2].ausloesen("click");      // gleitet jetzt
    assert.ok(laeufe.some(a => a.playState === "running" && /(^|\s)pille(\s|$)/.test(a.ziel.className)), "Pille gleitet");
    assert.ok(alle(gruppe).some(e => /(^|\s)pille-schrift(\s|$)/.test(e.className || "")), "Schriftebene liegt");
    // freier Betrag, den kein Chip trägt
    const feld = alle(dok.body).find(e => e.tagName === "INPUT" && /budget-zahl/.test(e.className || ""));
    feld.value = "1234"; feld.ausloesen("input");
    assert.equal(laeufe.filter(a => a.playState === "running").length, 0, "keine Bewegung läuft weiter (Pille, Farbsperren, Ebene)");
    assert.ok(!alle(gruppe).some(e => /(^|\s)pille-schrift(\s|$)/.test(e.className || "")), "Schriftebene entfernt");
    assert.ok(!gruppe.classList.contains("pille-an"), "ohne Wahl keine Pille");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; delete Element.prototype.getAnimations; klonAusbauen();
  }
});

/* Codex D38-08 (Veröffentlichungsprüfung 04.12.2026): Größenänderung mitten im Gleiten wird übersprungen, weil das Ende
   der Bewegung ohnehin nachmisst. Bricht danach die eingeschaltete Bewegungsreduktion die Bewegung ab, fällt dieses Ende
   weg: Die Pille muss beim Abbruch sofort neu vermessen werden, sonst behält sie die alte Breite. */
test("Stufe 2 (Codex D38-08): Größenänderung im Gleiten, dann Bewegungsreduktion: Pille nimmt die neue Breite an", async () => {
  const laeufe = [], beobachter = [];
  const stand = { reduziert: false, hoerer: [], breite: 90 };
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return stand.breite; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: stand.breite, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) {
    const a = { kf, opt, id: opt && opt.id, ziel: this, playState: "running", cancel() { this.playState = "idle"; } };
    laeufe.push(a); this._laeufe = (this._laeufe || []).concat([a]); return a;
  };
  Element.prototype.getAnimations = function () { return (this._laeufe || []).filter(a => a.playState !== "idle"); };
  class RO { constructor(f) { this.f = f; beobachter.push(this); } observe() {} disconnect() {} }
  klonEinbauen();
  try {
    const farbe = e => ({ color: e.getAttribute("aria-pressed") === "true" ? "rgb(255, 255, 255)" : "rgb(14, 18, 24)" });
    const mq = { get matches() { return stand.reduziert; }, addEventListener: (t, f) => { if (t === "change") stand.hoerer.push(f); } };
    const { dok } = await starte("#k=fernseher&s=budget", BEISPIEL, null,
      { fenster: { getComputedStyle: farbe, matchMedia: () => mq }, kontext: { ResizeObserver: RO } });
    const chips = () => alle(dok.body).filter(e => e.getAttribute("data-budget"));
    const gruppe = chips()[0].parentNode;
    const pille = () => alle(gruppe).find(e => /(^|\s)pille(\s|$)/.test(e.className || ""));
    const breite = () => Number((/width: ([\d.]+)px/.exec(pille().getAttribute("style") || "") || [])[1]);
    chips()[0].ausloesen("click");
    for (const a of laeufe) a.playState = "finished";
    chips()[2].ausloesen("click");      // gleitet jetzt
    assert.ok(laeufe.some(a => a.playState === "running" && a.ziel === pille()), "Pille gleitet");
    assert.equal(breite(), 90);
    // Chips werden schmaler (Fenster, Schrift), der Beobachter meldet es mitten im Gleiten
    stand.breite = 60;
    assert.ok(beobachter.length >= 1, "Größenbeobachter angelegt");
    for (const b of beobachter) b.f([{ target: gruppe }]);
    assert.equal(breite(), 90, "Probe: während des Gleitens wird nicht nachgemessen");
    // Bewegungsreduktion einschalten: Abbruch muss die neue Breite übernehmen
    stand.reduziert = true;
    for (const f of stand.hoerer) f({ matches: true });
    assert.equal(laeufe.filter(a => a.playState === "running").length, 0, "keine Bewegung läuft weiter");
    assert.equal(breite(), 60, "Pille nach dem Abbruch neu vermessen");
    assert.ok(!alle(gruppe).some(e => /(^|\s)pille-schrift(\s|$)/.test(e.className || "")), "Schriftebene entfernt");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; delete Element.prototype.getAnimations; klonAusbauen();
  }
});

test("Stufe 2 (Codex D38-07): schnelle Sortierwechsel lassen nur die Pille der aktuellen Gruppe laufen", async () => {
  const laeufe = [];
  const lage = e => { const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(e.getAttribute("style") || ""); return m ? [Number(m[1]), Number(m[2])] : [0, 0]; };
  const index = e => e.parentNode ? e.parentNode.childNodes.indexOf(e) : 0;
  const def = (k, f) => Object.defineProperty(Element.prototype, k, { get: f, configurable: true });
  def("offsetLeft", function () { return index(this) * 100; });
  def("offsetTop", function () { return 0; });
  def("offsetWidth", function () { return 90; });
  def("offsetHeight", function () { return 44; });
  def("style", function () { return this._stil || (this._stil = {}); });
  Element.prototype.getBoundingClientRect = function () {
    const [x, y] = /(^|\s)pille(\s|$)/.test(this.className) ? lage(this) : [0, 0];
    return { left: x, top: y, width: 90, height: 44 };
  };
  Element.prototype.animate = function (kf, opt) {
    const a = { kf, opt, id: opt && opt.id, ziel: this, playState: "running", cancel() { this.playState = "idle"; } };
    laeufe.push(a); this._laeufe = (this._laeufe || []).concat([a]); return a;
  };
  Element.prototype.getAnimations = function () { return (this._laeufe || []).filter(a => a.playState !== "idle"); };
  klonEinbauen();
  try {
    const farbe = e => ({ color: e.getAttribute("aria-pressed") === "true" || e.checked ? "rgb(255, 255, 255)" : "rgb(14, 18, 24)" });
    const { dok } = await starte("#k=fernseher&s=ergebnis&b=500", BEISPIEL, null, { fenster: { getComputedStyle: farbe } });
    const sorten = () => alle(dok.body).filter(e => e.tagName === "INPUT" && e.attr.name === "sortierung");
    const werte = sorten().map(e => e.attr.value);
    assert.ok(werte.length >= 2, "mindestens zwei Sortierungen");
    for (let n = 1; n <= 5; n++) {   // ohne dass eine Bewegung endet
      const e = sorten().find(x => x.attr.value === werte[n % werte.length]);
      e.checked = true; e.ausloesen("change");
    }
    const pillen = laeufe.filter(a => a.playState === "running" && /(^|\s)pille(\s|$)/.test(a.ziel.className || ""));
    assert.equal(pillen.length, 1, "genau eine Pille läuft");
    const drin = e => { for (let x = e; x; x = x.parentNode) if (x === dok.body) return true; return false; };
    assert.ok(drin(pillen[0].ziel), "die laufende Pille hängt in der Seite");
    assert.equal(laeufe.filter(a => a.playState === "running" && !drin(a.ziel)).length, 0, "keine Bewegung an entfernten Elementen");
  } finally {
    for (const k of ["offsetLeft", "offsetTop", "offsetWidth", "offsetHeight", "style"]) delete Element.prototype[k];
    delete Element.prototype.getBoundingClientRect; delete Element.prototype.animate; delete Element.prototype.getAnimations; klonAusbauen();
  }
});

test("Stufe 2: Glasrand des Ratgebers auf nicht gewählten Auswahlflächen, Ziel behält Rand und Fläche unter der Pille", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const regel = sel => { const m = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(x => x[1].split(",").map(t => t.trim()).includes(sel)); return m.map(x => x[2]).join(";"); };
  // Ring per Maske auf allen vier Flächen
  for (const sel of [".chip::after", ".option::after", ".knopf.neben::after", ".vgl-knopf::after"]) {
    const r = regel(sel);
    assert.match(r, /background: var\(--wahl-ring\)/, sel);
    assert.match(r, /mask: linear-gradient\(#000 0 0\) content-box exclude/, sel);
  }
  // Ratgeber-Verlauf: hell .85/.9/.25/.75, dunkel .7/.22/.06/.65
  assert.match(css, /--wahl-ring: linear-gradient\(135deg, rgba\(63, 224, 214, \.85\), rgba\(255, 255, 255, \.9\) 38%, rgba\(157, 116, 255, \.25\) 62%, rgba\(157, 116, 255, \.75\)\)/);
  assert.match(css, /prefers-color-scheme: dark\)[\s\S]*?--wahl-ring: linear-gradient\(135deg, rgba\(63, 224, 214, \.7\), rgba\(255, 255, 255, \.22\) 35%, rgba\(255, 255, 255, \.06\) 60%, rgba\(157, 116, 255, \.65\)\)/);
  // Befund (1): mit Pille behält die Wahl Fläche und Ring, die Pille legt sich darüber
  assert.match(regel('.pille-an > .chip[aria-pressed="true"]::before'), /background: var\(--wahl-grund\)/);
  assert.match(regel('.pille-an > .option:has(input:checked)::before'), /background: var\(--wahl-grund\)/);
  assert.match(regel('.pille-an > .chip[aria-pressed="true"]::after'), /opacity: var\(--wahl-ring-deckung\)/);
  assert.doesNotMatch(css, /\.pille-an[^{]*::before[^{]*\{[^}]*background: transparent/, "kein rahmenloses Loch am Ziel");
  // Ring unter der Pille (z -2 < Pille z -1), Schriftebene darüber
  assert.match(regel(".chip::after"), /z-index: -2/);
  assert.match(regel(".pille-schrift"), /z-index: 1/);
  // Ausweichen: Kontrastmodus ohne Ring und Ebene, mehr Kontrast schlicht
  const block = q => [...css.matchAll(new RegExp("@media \\(" + q + "\\) \\{([\\s\\S]*?)\\n\\}", "g"))].map(m => m[1]).join("\n");
  assert.match(block("forced-colors: active"), /\.chip::after, \.option::after, \.knopf\.neben::after, \.vgl-knopf::after, \.pille-schrift \{ display: none; \}/);
  assert.match(block("prefers-contrast: more"), /--wahl-ring: linear-gradient\(var\(--ink\) 0 0\)/);
});

/* D38: Finder-Look wie die Ratgeber-Fotos (abgleich-ratgeber.md A1, A3–A6) */
const d35Css = () => fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const d35Regeln = css => [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m => ({ sel: m[1].split(",").map(t => t.trim()), rumpf: m[2] }));

test("D38/A1: Rangliste, Vergleich und Prioritäten als mattes Panel (kein Glas, kein Verlaufsring, keine Unschärfe)", async () => {
  const regeln = d35Regeln(d35Css());
  for (const sel of [".rang", ".vgl-tabelle", ".panel"]) {
    const eigene = regeln.filter(r => r.sel.includes(sel));
    assert.ok(eigene.some(r => /background: var\(--surface\)/.test(r.rumpf) && /box-shadow: var\(--schatten\)/.test(r.rumpf)), sel + " matt wie .panel.board");
    // außerhalb der Ausweichblöcke (dort setzen sie ohnehin --surface) kein Glasrezept, kein Ring, keine Unschärfe
    for (const r of eigene) {
      assert.doesNotMatch(r.rumpf, /--gh-grund|backdrop-filter: blur/, sel + " ohne Glas");
    }
    assert.ok(!regeln.some(r => r.sel.includes(sel + "::before")), sel + " ohne Verlaufsring");
  }
  // Prioritäten tragen die Panel-Klasse, Rangliste und Vergleich ihre eigenen
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=tv-b2-55~tv-c3-55");
  assert.ok(klassen(dok, "prio").some(e => e.className.split(/\s+/).includes("panel")));
  assert.ok(klassen(dok, "rang").length >= 1 && klassen(dok, "vgl-tabelle").length === 1);
});

test("D38/A3: Ranglisten-Note groß und leicht wie Ratgeber .big", () => {
  const r = d35Regeln(d35Css()).filter(x => x.sel.includes(".rang-note .zahl")).map(x => x.rumpf).join(";");
  assert.match(r, /font-size: clamp\(2rem, 3\.4vw, 2\.75rem\)/);
  assert.match(r, /font-weight: 620/);
  assert.match(r, /letter-spacing: -\.045em/);
});

test("D38/A4: „gleichauf“ in Gelb (--warn) in Rangliste und Vergleichsmarke", async () => {
  const regeln = d35Regeln(d35Css());
  const r = sel => regeln.filter(x => x.sel.includes(sel)).map(x => x.rumpf).join(";");
  assert.match(r(".rang-vorn.gleichauf"), /color: var\(--warn\)/);
  assert.match(r(".rang-vorn.gleichauf"), /font-size: \.84rem/);
  assert.match(r(".rang-vorn.gleichauf"), /font-weight: 520/);
  assert.match(r(".vgl-marke.gleichauf"), /color: var\(--warn\)/);
  const { vgl } = await dreierVergleich(ms => gleich(ms, [77, 70, 66]));
  const gesamt = alle(vgl).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  const m = alle(gesamt).find(e => e.className.split(/\s+/).includes("vgl-marke"));
  assert.equal(text(m), "gleichauf (Spannen überlappen)");
  assert.ok(m.className.split(/\s+/).includes("gleichauf"), "Marke trägt die Klasse gleichauf");
  // „Vorn“ bleibt grün, ohne gleichauf-Klasse
  const { vgl: v2 } = await dreierVergleich(ms => gleich(ms, [90, 70, 60]));
  const m2 = alle(alle(v2).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className))).find(e => e.className.split(/\s+/).includes("vgl-marke"));
  assert.deepEqual(m2.className.split(/\s+/).sort(), ["vgl-marke", "vorn"]);
});

test("D38/A5: Modellfarben wie der Ratgeber, hell und dunkel", () => {
  const css = d35Css();
  const wurzel = css.match(/:root \{([\s\S]*?)\n\}/)[1];
  assert.match(wurzel, /--c1: #9e2d52; --c2: #1a609e; --c3: #ad721c;/);
  const dunkel = css.match(/@media \(prefers-color-scheme: dark\) \{\s*:root \{([\s\S]*?)\n  \}/)[1];
  assert.match(dunkel, /--c1: #db6686; --c2: #299fcd; --c3: #a76c12;/);
});

test("D38/A6: Spanne als eigene Zeile „Spanne a–b“ in Rangliste und Vergleich, nicht in der Empfehlung", async () => {
  const rng = w => alle(w).filter(e => /(^|\s)skala-rng(\s|$)/.test(e.className));
  const d = JSON.parse(BEISPIEL);
  const kat = d.kategorien.find(k => k.id === "fernseher");
  for (const m of kat.modelle) for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = 20;
  ["tv-b2-55", "tv-c3-55", "tv-b5-55"].forEach((id, i) => { const m = kat.modelle.find(m => m.id === id); for (const k of Object.keys(m.teilpunkte)) m.teilpunkte[k] = [90, 70, 60][i]; });
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=tv-b2-55~tv-c3-55", JSON.stringify(d));
  const liste = alle(dok.body).find(e => e.className === "rang");
  const bilder = spannen(liste).slice(0, 3);
  assert.deepEqual(bilder, ["81:73-89", "64:56-72", "55:47-63"], "Probe");
  assert.deepEqual(rng(liste).slice(0, 3).map(e => e.textContent), ["Spanne 73–89", "Spanne 56–72", "Spanne 47–63"]);
  assert.ok(rng(liste).every(e => e.getAttribute("aria-hidden") === "true"), "vorgelesen wird das aria-label der Bahn");
  const gesamt = alle(dok.body).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  assert.deepEqual(rng(gesamt).map(e => e.textContent), ["Spanne 73–89", "Spanne 56–72"]);
  // Codex D38-09: im Vergleich eigene Zeile der Bahn (nicht in der schmalen Mittelspalte), CSS spannt sie über alle Spalten
  assert.ok(rng(gesamt).every(e => /(^|\s)vgl-bahn(\s|$)/.test(e.parentNode.className)), "Spanne ist Kind der Bahn");
  assert.match(fs.readFileSync(new URL("../app/finder/finder.css", import.meta.url), "utf8"), /\.vgl-rng \{ grid-column: 1 \/ -1; white-space: normal;/);
  const empf = klassen(dok, "empfehlung");
  assert.ok(empf.length && empf.every(k => rng(k).length === 0), "Empfehlung bleibt ohne Zeile");
});

/* P0 (D30, Entwurf §9.8): Router-Ziel s=methodik ohne und mit Kategorie; Zurück führt ins Ergebnis bzw. zu den Kategorien */
test("P0: Router-Ziel s=methodik ohne und mit Kategorie", async () => {
  const ohne = await starte("#s=methodik");
  assert.equal(text(ohne.dok.getElementById("inhalt").childNodes[0].childNodes.find(e => e.tagName === "H1")), "So bewerten wir");
  assert.equal(ohne.ort.hash, "#s=methodik");
  knopf(ohne.dok, "Kategorien").ausloesen("click");
  assert.equal(ohne.ort.hash, "", "zurück zur Startseite");
  assert.ok(text(ohne.dok.body).includes("Was suchst du?"));
  const mit = await starte("#k=fernseher&s=methodik&b=500&a=zweck.spiele");
  assert.ok(text(mit.dok.body).includes("So bewerten wir"));
  knopf(mit.dok, "Zurück zum Ergebnis").ausloesen("click");
  assert.match(mit.ort.hash, /^#k=fernseher&s=ergebnis&b=500&a=zweck\.spiele$/, "Zustand bleibt erhalten");
  assert.ok(text(mit.dok.body).includes("Alle passenden Modelle"));
  // unbekanntes Ziel bleibt wie bisher: Budget
  const falsch = await starte("#k=fernseher&s=unsinn");
  assert.ok(text(falsch.dok.body).includes("Wie viel möchtest du höchstens ausgeben?"));
});

/* ---------- P2b (D30): Notenblatt in drei Ebenen und Methodikseite ---------- */
// Beispieldaten mit Gewichtsfassung, Quelle und Belegen (Vorlage bleibt unverändert, Entwurf §5)
function mitBelegen() {
  const d = JSON.parse(BEISPIEL);
  const k = d.kategorien.find(x => x.id === "fernseher");
  k.gewichte_version = { nummer: 1, stand: "2026-11-26" };
  k.quellen = { hersteller: { titel: "Datenblatt <b>Hersteller</b>", url: "https://example.org/datenblatt", gelesen: "2026-11-20" } };
  for (const m of k.modelle) m.belege = Object.fromEntries(Object.keys(m.werte).map(f => [f, "hersteller"]));
  return d;
}
const empfehlung = dok => klassen(dok, "empfehlung")[0];

test("P2b: Notenblatt Ebene 2 – Anteile aus notenblatt() (Summe 100), Teilpunkte, fehlende Werte", async () => {
  const d = mitBelegen();
  for (const m of d.kategorien.find(k => k.id === "fernseher").modelle) { delete m.werte.tuner_triple; delete m.teilpunkte.tuner_triple; }
  const { dok } = await starte("#k=fernseher&s=ergebnis&a=zweck.spiele", JSON.stringify(d));
  const zeilen = alle(empfehlung(dok)).filter(e => e.className.split(/\s+/).includes("hz"));
  assert.ok(zeilen.length >= 6, "Merkmale offen und eingeklappt");
  // Anteile wie bewertung.js notenblatt (gerundet angezeigt), Summe der ungerundeten Anteile 100
  const B = bewertung();
  const daten = B.datenPruefen(JSON.parse(JSON.stringify(d)));
  const kat = daten.kategorien.find(k => k.id === "fernseher");
  const r = B.auswerten(kat, daten.regeln, { antworten: { zweck: "spiele" } });
  const nb = B.notenblatt(kat, daten.regeln, r.empfehlung, { zweck: "spiele" }, {});
  assert.equal(Math.round(nb.merkmale.reduce((s, z) => s + z.anteil, 0)), 100);
  assert.deepEqual(zeilen.map(z => text(alle(z).find(e => e.className === "hz-name"))), nb.merkmale.map(z => z.name));
  assert.deepEqual(zeilen.map(z => text(alle(z).find(e => e.className === "hz-anteil"))),
    nb.merkmale.map(z => z.anteil < 0.5 ? "zählt unter 1 %" : "zählt " + Math.round(z.anteil) + " %"));
  const fehlt = zeilen.filter(z => z.className === "hz fehlt");
  assert.ok(fehlt.length >= 1);
  for (const z of fehlt) assert.equal(alle(z).some(e => e.className === "hz-quelle"), false, "fehlender Wert ohne Quelle");
});

test("P2b: Notenblatt Ebene 3 – Quelle als Text-Link mit Lesedatum, Fassung, Methodiklink mit Zustand", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&b=900&a=zweck.spiele", JSON.stringify(mitBelegen()));
  const quellen = alle(empfehlung(dok)).filter(e => e.className === "hz-quelle");
  assert.ok(quellen.length >= 5);
  const a = alle(quellen[0]).find(e => e.tagName === "A");
  assert.equal(text(a), "Datenblatt <b>Hersteller</b>", "Titel nur als Text");
  assert.equal(a.getAttribute("href"), "https://example.org/datenblatt");
  assert.equal(a.getAttribute("rel"), "noopener noreferrer");
  assert.match(text(quellen[0]), /gelesen am 20\.11\.2026$/);
  const fuss = alle(empfehlung(dok)).find(e => e.className === "hz-methodik");
  assert.match(text(fuss), /^Gewichte: Fassung 1 vom 26\.11\.2026\. So bewerten wir$/);
  const link = alle(fuss).find(e => e.tagName === "A");
  assert.equal(link.getAttribute("href"), "#k=fernseher&s=methodik&b=900&a=zweck.spiele");
  assert.equal(link.getAttribute("target"), null, "bleibt in der Seite");
});

test("P2b: Quelle, die die Datenprüfung verwirft, erscheint nicht (fremde Daten)", async () => {
  const d = mitBelegen();
  d.kategorien.find(k => k.id === "fernseher").quellen.hersteller.url = "http://example.org/unsicher";
  const { dok } = await starte("#k=fernseher&s=ergebnis", JSON.stringify(d));
  assert.equal(alle(empfehlung(dok)).some(e => e.className === "hz-quelle"), false);
  assert.ok(alle(empfehlung(dok)).some(e => e.className.split(/\s+/).includes("hz")), "Merkmale bleiben");
});

test("P2b: „Bei anderer Antwort“ wie alternativen() ohne Rangaussage", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&a=zweck.spiele");
  const B = bewertung();
  const daten = B.datenPruefen(JSON.parse(BEISPIEL));
  const kat = daten.kategorien.find(k => k.id === "fernseher");
  const antworten = { zweck: "spiele" };
  for (const f of kat.fragen) if (!antworten[f.id] && f.antworten.some(x => x.id === "egal")) antworten[f.id] = "egal";
  const r = B.auswerten(kat, daten.regeln, { antworten });
  const alt = B.alternativen(kat, daten.regeln, r.empfehlung.modell, antworten, {});
  assert.ok(alt.length >= 1, "Beispiel braucht mindestens eine Alternative");
  const block = alle(empfehlung(dok)).find(e => e.className === "anders");
  assert.ok(block);
  const zeilen = alle(block).filter(e => e.tagName === "LI");
  assert.equal(zeilen.length, alt.length);
  zeilen.forEach((z, i) => {
    assert.ok(text(z).startsWith(alt[i].frage_text + " „" + alt[i].antwort_text + "“: "), text(z));
    const neu = alt[i].anzeige === null ? "keine Note" : alt[i].anzeige + " Punkte";
    assert.ok(text(z).includes(neu + " ") || text(z).includes(neu + "."), text(z));
    assert.ok(text(z).includes(" statt " + Math.round(r.empfehlung.note) + " Punkte."), text(z));
  });
  assert.equal(/Platz|Rang \d/.test(text(block)), false, "keine Rangaussage");
});

test("P2b: Methodikseite aus den Daten, Menü-Link, kein Fuß-Hinweis mehr", async () => {
  const html = fs.readFileSync(path.join(ORDNER, "index.html"), "utf8");
  assert.match(html, /<a class="leiste-link" id="leiste-methodik" href="#s=methodik">So bewerten wir<\/a>/);
  assert.equal(/Wie wir bewerten|class="methode"/.test(html), false, "Fuß-Hinweis entfällt (E-P2-3)");
  const d = mitBelegen();
  d.regeln.datenblatt_abschlag.anker = 40;   // Zahlen kommen aus den Daten, nicht aus dem Text
  const { dok } = await starte("#k=fernseher&s=methodik", JSON.stringify(d));
  const t = text(dok.body);
  assert.ok(t.includes("Note = 40 + (Rohwert − 40) × 0,85 − 3 − Abdeckungsabzug"), t.slice(0, 900));
  assert.ok(t.includes("Unter 70 % Abdeckung gibt es keine Note"));
  assert.ok(t.includes("etwa ± 8 Punkte"));
  assert.ok(t.includes("Der Preis zählt nie in die Note."));
  assert.ok(t.includes("steht das günstigere vorn"));
  assert.ok(t.includes("Testergebnis (60 %) mit dem Rohwert aus dem Datenblatt (40 %)"));
  const bloecke = klassen(dok, "gewichte-mehr");
  assert.equal(bloecke.length, JSON.parse(BEISPIEL).kategorien.length);
  assert.ok(text(bloecke[0]).startsWith("FernseherFassung 1 vom 26.11.2026"), "aktuelle Kategorie zuerst");
  assert.equal(bloecke[0].getAttribute("open"), "", "aktuelle Kategorie offen");
  assert.equal(bloecke[1].getAttribute("open"), null);
  assert.ok(text(bloecke[1]).includes("ohne Fassungsangabe"));
  for (const b of bloecke) assert.ok(text(b).includes("Testquelle: keine Primärquelle hinterlegt."), "F-3 a");
  // Grundgewichte wie methodik() (Summe 100)
  const B = bewertung();
  const m = B.methodik(B.datenPruefen(JSON.parse(JSON.stringify(d))));
  const g = m.kategorien.find(k => k.id === "fernseher").grundgewichte;
  assert.equal(Math.round(g.reduce((s, x) => s + x.anteil, 0)), 100);
  assert.deepEqual(alle(bloecke[0]).filter(e => e.className === "gewichte-name").map(text), g.map(x => x.name));
});

test("P2b: Testquelle, wenn hinterlegt, nur als Link mit Stand", async () => {
  const d = mitBelegen();
  d.kategorien.find(k => k.id === "fernseher").testquelle = { name: "Prüfstelle X", url: "https://example.org/test", methodik_url: "https://example.org/methodik", stand: "2026-10-01" };
  const { dok } = await starte("#s=methodik", JSON.stringify(d));
  const b = klassen(dok, "gewichte-mehr").find(e => text(e).startsWith("Fernseher"));
  assert.ok(text(b).includes("Testquelle: Prüfstelle X (Stand 01.10.2026), Methodik der Quelle"), text(b));
  const links = alle(b).filter(e => e.tagName === "A");
  assert.deepEqual(links.map(a => a.getAttribute("href")), ["https://example.org/test", "https://example.org/methodik"]);
  for (const a of links) assert.equal(a.getAttribute("rel"), "noopener noreferrer");
});

test("P2b: Leistenlink „So bewerten wir“ trägt den Zustand mit, auch beim Nachfüllen des Ergebnisses", async () => {
  const { dok, zurueck } = await starte("#k=fernseher&s=ergebnis&b=900&a=zweck.spiele");
  const l = () => dok.getElementById("leiste-methodik").getAttribute("href");
  assert.equal(l(), "#k=fernseher&s=methodik&b=900&a=zweck.spiele");
  await zurueck("#k=fernseher&s=ergebnis&b=500&a=zweck.spiele");   // gleicher Schirm, nur der Körper wird neu gefüllt
  assert.equal(l(), "#k=fernseher&s=methodik&b=500&a=zweck.spiele");
  await zurueck("#k=fernseher&s=methodik&b=500&a=zweck.spiele");
  assert.ok(text(dok.body).includes("Zurück zum Ergebnis"));
  await zurueck("");
  assert.equal(l(), "#s=methodik", "ohne Kategorie bleibt der Link schlicht");
});

test("Codex P2b-01: Leistenlink folgt Budget-Eingabe, Schnellwahl, Regler und Regler-Reset; Rückweg behält den Stand", async () => {
  const { dok, ort, hashWechsel } = await starte("#k=fernseher&s=ergebnis&b=900&a=zweck.spiele");
  const l = () => dok.getElementById("leiste-methodik").getAttribute("href");
  const soll = () => ort.hash.replace("s=ergebnis", "s=methodik");
  const feld = dok.getElementById("budget-fernseher-oben");
  feld.focus(); feld.value = "500"; feld.ausloesen("input");
  assert.match(ort.hash, /b=500/); assert.equal(l(), soll(), "nach Budget-Eingabe");
  knopf(dok, "Egal").ausloesen("click");
  assert.equal(/b=/.test(ort.hash), false); assert.equal(l(), soll(), "nach Schnellwahl Egal");
  feld.value = "700"; feld.ausloesen("input");
  const r = regler(dok)[0], fid = r.id.replace("prio-", "");
  r.value = "4"; r.ausloesen("input");
  assert.ok(ort.hash.includes("p=" + fid + ".4"), ort.hash); assert.equal(l(), soll(), "nach Regler");
  assert.ok(l().includes("b=700") && l().includes("p=" + fid + ".4"), l());
  // Rückweg über den Leistenlink und „Zurück zum Ergebnis“ zeigt den zuletzt eingestellten Stand
  await hashWechsel(l());
  assert.ok(text(dok.body).includes("Zurück zum Ergebnis"));
  knopf(dok, "Zurück zum Ergebnis").ausloesen("click");
  assert.ok(ort.hash.includes("s=ergebnis") && ort.hash.includes("b=700") && ort.hash.includes("p=" + fid + ".4"), ort.hash);
  assert.equal(dok.getElementById("budget-fernseher-oben").value, "700");
  dok.getElementById("prio-zurueck").ausloesen("click");
  assert.equal(/p=/.test(ort.hash), false); assert.equal(l(), soll(), "nach Regler-Reset");
});

test("Codex P2b-03: Methodik zeigt Regelwerte mit Nachkommastellen ungerundet, Abdeckungsfaktor aus methodik()", async () => {
  const d = mitBelegen();
  Object.assign(d.regeln.datenblatt_abschlag, { faktor: 0.854, abdeckung_mindest: 0.704, spanne_plus_minus: 7.5 });
  d.regeln.datenblatt_abschlag.getestet.mischung = { test: 0.605, datenblatt_roh: 0.395 };
  const B = bewertung();
  const m = B.methodik(B.datenPruefen(JSON.parse(JSON.stringify(d))));
  assert.equal(m.abschlag.faktor, 0.854, "Regeln von datenPruefen angenommen");
  const { dok } = await starte("#s=methodik", JSON.stringify(d));
  const t = text(dok.body);
  assert.ok(t.includes("(Rohwert − 50) × 0,854 − 3 − Abdeckungsabzug"), t.slice(0, 900));
  assert.ok(t.includes("Unter 70,4 % Abdeckung gibt es keine Note"));
  assert.ok(t.includes("etwa ± 7,5 Punkte"));
  assert.ok(t.includes("Testergebnis (60,5 %) mit dem Rohwert aus dem Datenblatt (39,5 %)"));
  assert.ok(t.includes("Der Abdeckungsabzug ist (1 − Abdeckung) × " + String(m.abschlag.abdeckung_punkte).replace(".", ",") + " Punkte."), "P2b-02");
});

test("Codex P2b-03 r2: Werte jenseits von 6 Stellen exakt, Mindestabdeckung passt zu datenblattNote", async () => {
  const d = mitBelegen();
  Object.assign(d.regeln.datenblatt_abschlag, { faktor: 0.8540004, abdeckung_mindest: 0.704000004 });
  d.regeln.datenblatt_abschlag.getestet.mischung = { test: 0.605000004, datenblatt_roh: 0.394999996 };
  const B = bewertung();
  const db = B.datenPruefen(JSON.parse(JSON.stringify(d))).regeln.datenblatt_abschlag;
  assert.equal(db.abdeckung_mindest, 0.704000004, "von datenPruefen angenommen");
  const { dok } = await starte("#s=methodik", JSON.stringify(d));
  const t = text(dok.body);
  assert.ok(t.includes("× 0,8540004 − 3"), t.slice(0, 900));
  assert.ok(t.includes("Unter 70,4000004 % Abdeckung gibt es keine Note"));
  assert.ok(t.includes("Testergebnis (60,5000004 %) mit dem Rohwert aus dem Datenblatt (39,4999996 %)"));
  // angezeigte Grenze = Rechengrenze: knapp darunter keine Note, an der Grenze eine
  assert.equal(B.datenblattNote(70, 0.704, db), null);
  assert.notEqual(B.datenblattNote(70, 0.704000004, db), null);
  // Codex P2b-03 r3: Werte unter der Stellengrenze von toLocaleString (1e-21) nicht als 0
  const d3 = mitBelegen(); Object.assign(d3.regeln.datenblatt_abschlag, { faktor: 1e-21, abdeckung_mindest: 1e-21 });
  const t3 = text((await starte("#s=methodik", JSON.stringify(d3))).dok.body);
  assert.ok(t3.includes("× 0," + "0".repeat(20) + "1 − 3") && t3.includes("Unter 0," + "0".repeat(18) + "1 % Abdeckung"), t3.slice(0, 900));
  // ganze und einstellige Anteile ohne Nachkommastellen
  const d2 = mitBelegen(); d2.regeln.datenblatt_abschlag.abdeckung_mindest = 0.7;
  d2.regeln.datenblatt_abschlag.getestet.mischung = { test: 1, datenblatt_roh: 0 };
  const t2 = text((await starte("#s=methodik", JSON.stringify(d2))).dok.body);
  assert.ok(t2.includes("Unter 70 % Abdeckung") && t2.includes("Testergebnis (100 %) mit dem Rohwert aus dem Datenblatt (0 %)"), t2.slice(0, 2000));
});

test("Codex P2b-03a: Grundgewichte nennen die Einzelrundung, wenn die Summe der Anzeige von 100 abweicht", async () => {
  const d = mitBelegen();
  d.kategorien.find(k => k.id === "fernseher").felder.find(f => f.id === "bildtechnik").gewicht = 31;
  const { dok } = await starte("#k=fernseher&s=methodik", JSON.stringify(d));
  const b = klassen(dok, "gewichte-mehr")[0];
  assert.ok(text(b).includes("Grundgewichte ohne Antworten und ohne Regler, einzeln auf ganze Prozent gerundet:"), text(b).slice(0, 300));
  assert.equal(/Summe 100 %|zusammen 100 %/.test(text(b)), false, "keine Summenangabe (Codex P2b-03a r3)");
  const summe = alle(b).filter(e => e.className === "gewichte-anteil").reduce((s, e) => s + Number(text(e).match(/\d+/)[0]), 0);
  assert.equal(summe, 101, "die sichtbaren Anteile ergeben hier 101");
});

test("Codex P2b-04: Zusatz bei passt nein/unbelegt bezieht sich auf alle Angaben, nicht auf die geänderte Antwort", async () => {
  // unbelegt: Mindestdiagonale aus der unverändert gewählten Abstandsfrage fehlt (Codex-Beleg); nein: „Spiele“ verlangt HDMI 4K120
  for (const [feld, soll] of [["diagonale_zoll", "Ob es dann alle deine Angaben erfüllt, steht nicht ganz im Datenblatt."],
                              ["hdmi_4k120_anzahl", "Das Modell passt dann aber nicht mehr zu allen deinen Angaben."]]) {
    const d = mitBelegen();
    const k = d.kategorien.find(x => x.id === "fernseher");
    for (const m of k.modelle) { if (feld === "diagonale_zoll") { delete m.werte[feld]; delete m.teilpunkte[feld]; } else m.werte[feld] = 0; }
    const { dok } = await starte("#k=fernseher&s=ergebnis&a=abstand.a_2_25", JSON.stringify(d));
    const block = alle(empfehlung(dok)).find(e => e.className === "anders");
    assert.ok(block, "Block „Bei anderer Antwort“");
    const zeilen = alle(block).filter(e => e.tagName === "LI").map(text);
    assert.ok(zeilen.some(z => z.endsWith(soll)), zeilen.join(" | "));
    assert.equal(/diese Angabe|dieser Angabe/.test(text(block)), false);
  }
});

// Codex P0-03 (r1): Der Router reagiert auf hashchange, nicht nur auf popstate
test("Codex P0-03: Hashwechsel von der geöffneten Startseite zu #s=methodik zeichnet die Methodik", async () => {
  const { dok, hashWechsel } = await starte("");
  assert.equal(text(dok.body).includes("So bewerten wir"), false);
  await hashWechsel("#s=methodik");
  const h1 = alle(dok.body).find(e => e.tagName === "H1");
  assert.equal(text(h1), "So bewerten wir");
  await hashWechsel("#k=fernseher&s=budget");
  assert.notEqual(text(alle(dok.body).find(e => e.tagName === "H1")), "So bewerten wir");
});

// Vergleichsachse bei großer Schrift (STATUS 05.12.2026): schmal steht der Name über der Bahn, die Achse sitzt im selben Raster
test("Vergleichsachse: eigene Rasterzeile unter der Bahn, schmaler Vergleich stapelt Name über Bahn und Wert", async () => {
  const { dok } = await starte("#k=fernseher&s=ergebnis&v=tv-b2-55~tv-c3-55");
  const gesamt = alle(dok.body).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  const achse = alle(gesamt).find(e => /(^|\s)vgl-achse(\s|$)/.test(e.className));
  const zeile = achse.parentNode;
  assert.ok(/(^|\s)vgl-bahn(\s|$)/.test(zeile.className) && /(^|\s)vgl-achse-zeile(\s|$)/.test(zeile.className), "Achse liegt in einer Bahnzeile");
  assert.deepEqual(zeile.childNodes.map(e => e.tagName), ["SPAN", "DIV", "SPAN"]);
  assert.equal(zeile.childNodes[1], achse, "Achse an der Stelle der Bahn");
  assert.equal(zeile.getAttribute("aria-hidden"), "true");
  assert.deepEqual(achse.childNodes.map(e => e.textContent), ["0", "50", "100"]);
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  assert.equal(/\.vgl-achse \{[^}]*calc\(/.test(css), false, "keine fest gerechneten Ränder mehr");
  assert.match(css, /\.vgl-block \{ container-type: inline-size; \}/);
  const schmal = /@container \(max-width: ([\d.]+)rem\) \{([\s\S]*?)\n\}/.exec(css);
  assert.ok(schmal, "Containerabfrage für den schmalen Vergleich");
  // 3 Spalten brauchen 6,5rem + 6,5rem + zwei Lücken; die Bahn soll dabei nie unter 5,5rem fallen
  // Codex VGL-02: genau 19,5rem. Bei 375 px und 16 px ist der Block 319 px breit und bleibt dreispaltig (19,5rem = 312 px)
  assert.equal(Number(schmal[1]), 19.5, "Schwelle");
  assert.ok(19.5 * 16 < 319 && 19.5 >= 6.5 + 6.5 + 5.5, "Schwelle zwischen 375 px/16 px und Bahn unter 5,5rem");
  // Codex VGL-01 r2: schmal Name und Wert in Zeile 1, Bahn (2. Kind) und Achse über die ganze Blockbreite
  assert.match(schmal[2], /\.vgl-bahn \{ grid-template-columns: minmax\(0, 1fr\) fit-content\(50%\); \}/);
  assert.match(schmal[2], /\.vgl-bahn-name \{ grid-row: 1; grid-column: 1; \}/);
  assert.match(schmal[2], /\.vgl-bahn-wert \{ grid-row: 1; grid-column: 2; \}/);
  assert.match(schmal[2], /\.vgl-bahn > :nth-child\(2\) \{ grid-column: 1 \/ -1; \}/);
  assert.match(schmal[2], /\.vgl-achse-zeile > span \{ display: none; \}/);
  // Codex VGL-06: In jeder Bahn (Gesamt und Merkmal) sind die Kinder Name, Bahn/leere Spur, Wert, optional Spanne
  const bahnen = alle(dok.body).filter(e => /(^|\s)vgl-bahn(\s|$)/.test(e.className) && !/vgl-achse-zeile/.test(e.className));
  assert.ok(bahnen.length > 2);
  let leer = 0, merkmal = 0;
  for (const b of bahnen) {
    const k = b.childNodes.map(e => e.className || "");
    assert.match(k[0], /(^|\s)vgl-bahn-name(\s|$)/);
    assert.match(k[1], /(^|\s)(skala|vgl-spur)(\s|$)/, "2. Kind ist die Bahn");
    assert.match(k[2], /(^|\s)vgl-bahn-wert(\s|$)/);
    assert.ok(k.length === 3 || (k.length === 4 && /(^|\s)vgl-rng(\s|$)/.test(k[3])), "höchstens Spanne als 4. Kind");
    if (/(^|\s)leer(\s|$)/.test(k[1])) leer++;
    if (/(^|\s)vgl-spur(\s|$)/.test(k[1])) merkmal++;
  }
  assert.ok(merkmal > 0 && leer > 0, "Merkmalsbahnen und leere Bahnen geprüft");
  // Codex VGL-06 r4: Gesamtbahn ohne Note eigens (eigener Zweig in vergleich.js)
  const d = JSON.parse(BEISPIEL);
  d.kategorien.find(k => k.id === "fernseher").modelle.find(m => m.id === "tv-c6-32").teilpunkte = {};
  const { dok: dok2 } = await starte("#k=fernseher&s=ergebnis&v=tv-b2-55~tv-c6-32", JSON.stringify(d));
  const gesamt2 = alle(dok2.body).find(e => /(^|\s)vgl-gesamt(\s|$)/.test(e.className));
  const g = alle(gesamt2).filter(e => /(^|\s)vgl-bahn(\s|$)/.test(e.className) && !/vgl-achse-zeile/.test(e.className))
    .map(b => b.childNodes.map(e => (e.className || "").split(/\s+/)[0]));
  assert.deepEqual(g, [["vgl-bahn-name", "skala", "vgl-bahn-wert", "skala-rng"], ["vgl-bahn-name", "vgl-spur", "vgl-bahn-wert"]], JSON.stringify(g));
  // Codex VGL-05: Spaltenabstand wächst nicht über .75rem, damit die Bahn auch bei kleiner Schrift ihren Anteil behält
  assert.match(css, /\.vgl-bahn \{ display: grid; grid-template-columns: minmax\(0, 6\.5rem\) minmax\(0, 1fr\) minmax\(0, 6\.5rem\); gap: min\(10px, \.75rem\);/);
  // Codex VGL-01 r3: unter 6rem nur die Endmarken
  assert.match(css, /@container \(max-width: 6rem\) \{\s*\.vgl-achse > span:nth-child\(2\) \{ visibility: hidden; \}/);
  // Codex VGL-03: Breitregel nur ab 34rem Blockbreite, der Bahn bleiben 34 − 11 − 9 − Lücken ≥ 12rem
  assert.match(css, /@media \(min-width: 48rem\) \{\s*@container \(min-width: 34rem\) \{\s*\.vgl-bahn \{ grid-template-columns: minmax\(0, 11rem\) minmax\(0, 1fr\) minmax\(0, 9rem\); \}/);
  assert.equal(/@media \(min-width: 48rem\) \{\s*\.vgl-bahn \{/.test(css), false, "keine Breitregel nur nach Fensterbreite");
  assert.ok(css.indexOf("@container (max-width") > css.indexOf("@media (min-width: 48rem)"), "steht nach der Breitregel");
});

test("Große Schrift: kein waagrechter Seitenüberlauf (Kopf kürzt, einspaltige Raster, Wörter trennen; Folgepunkt 09.12.2026)", () => {
  const css = fs.readFileSync(path.join(ORDNER, "finder.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
  const html = fs.readFileSync(path.join(ORDNER, "index.html"), "utf8");
  // Kopf: Wortteile einzeln ausblendbar, Schwellen in rem (wachsen mit der Schrift), Text bleibt für Vorleseprogramme
  assert.match(html, /<a class="leiste-marke"[^>]*>.*<span class="leiste-name">Kaufberatung<\/span><\/a>/);
  // Codex F1: beide Wörter in einem Textlauf (ein Flex-Item), sonst entfällt der Wortabstand am Ende des ersten Items
  assert.match(html, /<a class="leiste-link" href="ratgeber\.html"><span class="leiste-text"><span class="leiste-lang">Ausführlicher <\/span>Ratgeber<\/span><\/a>/);
  assert.match(css, /\.leiste \{ container: leiste \/ inline-size; \}/);
  assert.equal(/\.leiste-link \{[^}]*flex-wrap/.test(css), false, "keine getrennten Flex-Items im Link");
  const kopf = [...css.matchAll(/@container leiste \(max-width: calc\(47px \+ ([\d.]+)rem\)\) \{\s*\.(leiste-\w+) \{([^}]*)\}/g)].map(m => [m[2], Number(m[1]), m[3]]);
  assert.deepEqual(kopf.map(k => k[0]), ["leiste-lang", "leiste-name"]);
  // Codex F3: Schwellen nachrechnen (Inhaltsbreite = Fenster − 32 px Innenabstand). Bei 16 px auf 320/375 px bleibt der
  // volle Text, bei 32 px fällt „Ausführlicher“ weg, bei 32 px auf 375 px auch der Markenname (gemessen 09.12.2026)
  const weg = (k, w, fs) => w - 32 <= 47 + k[1] * fs;
  for (const w of [320, 375]) { assert.equal(weg(kopf[0], w, 16), false, `Ausführlicher bei ${w}/16`); assert.equal(weg(kopf[1], w, 16), false, `Marke bei ${w}/16`); }
  for (const w of [320, 375]) { assert.ok(weg(kopf[0], w, 32), `Ausführlicher weg bei ${w}/32`); assert.ok(weg(kopf[1], w, 32), `Marke weg bei ${w}/32`); }
  assert.equal(weg(kopf[0], 375, 20), false, "375/20: Link zweizeilig statt gekürzt");
  assert.ok(kopf[0][1] > kopf[1][1] && kopf[1][1] >= 6.6 + 3.6, "zuerst „Ausführlicher“; Marke erst weg, wenn Marke + „Ratgeber“ nicht passen");
  // Codex F2: Kachelspalte nie breiter als der Platz, auch mit klassischer Bildlaufleiste (15 px)
  assert.match(css, /\.kacheln \{[^}]*grid-template-columns: repeat\(auto-fill, minmax\(min\(100%, 9\.25rem\), 1fr\)\);/);
  assert.match(css, /\.kachel-name \{[^}]*max-width: 100%; hyphens: auto; overflow-wrap: anywhere;/);
  // Nachmessung: Rangliste einspaltig, wenn Nr. + Knopf „Vergleichen“ + Werte nicht nebeneinander passen.
  // Listenbreite = Fenster − Bildlaufleiste 15 − Innenabstand 32 − Liste 24; bei 16 px bleibt die gewohnte Zeile
  const rang = css.match(/@container rangliste \(max-width: calc\(28px \+ ([\d.]+)rem\)\) \{([\s\S]*?)\n\}/);
  assert.ok(rang, "Containerregel der Rangliste");
  assert.match(css, /\.rang \{ container: rangliste \/ inline-size; \}/);
  assert.match(rang[2], /\.rang-eintrag, \.rang-eintrag\.ohne-nr \{ grid-template-columns: minmax\(0, 1fr\); \}/);
  const eng = (w, fs) => w - 15 - 32 - 24 <= 28 + Number(rang[1]) * fs;
  for (const w of [320, 375]) { assert.equal(eng(w, 16), false, `Rangliste bei ${w}/16 unverändert`); assert.ok(eng(w, 32), `Rangliste bei ${w}/32 einspaltig`); }
  assert.ok(Number(rang[1]) >= 1.6 + 7.1 + 4.5, "Nr. + Knopf + Werte in rem");
  assert.match(css, /\.vgl-knopf \{ max-width: 100%; \}/);
  assert.match(css, /\.note-zahl \{[^}]*min-width: 0; max-width: 100%;/);
  assert.match(css, /\.regler-wert \{[^}]*min-width: 0; \}/);
  assert.equal(/\.regler-wert \{[^}]*nowrap/.test(css), false, "Reglerwert darf umbrechen");
  // Rebase P2b auf das Überlauf-Paket (12.12.2026): Gewichteliste der Methodik bricht bei großer Schrift um (Anteil nowrap)
  assert.match(css, /\.gewichte-liste li \{[^}]*flex-wrap: wrap;/);
  // Ablage (fest unten): Knöpfe rücken in eine zweite Zeile, der Text zählt beim Umbruch nicht mit (Grundbreite 0)
  assert.match(css, /\.ablage \{ flex-wrap: wrap; row-gap: 6px; \}/);
  assert.match(css, /\.ablage-text \{ flex: 1 1 0; min-width: 0;/);
  for (const k of kopf) { assert.match(k[2], /clip-path: inset\(50%\)/); assert.equal(/display: none|visibility/.test(k[2]), false, "Text bleibt im Barrierebaum"); }
  // Jedes Raster ohne eigene Spaltenangabe bekommt minmax(0, 1fr), sonst drückt das breiteste Kind die Seite über den Rand
  const regeln = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m => ({ sel: m[1].trim().split(/\s*,\s*/), rumpf: m[2] }));
  const spalten = new Set(regeln.filter(r => /grid-template-columns/.test(r.rumpf)).flatMap(r => r.sel));
  const ausnahmen = new Set([".vgl-reihe", ".rang-note"]);   // Spalten per .spalten-n, rechtsbündige Note
  const offen = regeln.filter(r => /display: grid/.test(r.rumpf) && !/grid-template-columns/.test(r.rumpf))
    .flatMap(r => r.sel).filter(s => !spalten.has(s) && !ausnahmen.has(s));
  assert.deepEqual(offen, [], "einspaltige Raster ohne minmax(0, 1fr)");
  for (const s of [".schirm", ".budget-blatt", ".budget-leiste", ".frage", ".vgl-tabelle", ".vgl-block", ".rang-kopf", ".karte"])
    assert.ok(regeln.some(r => r.sel.includes(s) && /grid-template-columns: minmax\(0, 1fr\)/.test(r.rumpf)), s);
  // Budgetfeld schrumpft mit, lange Wörter trennen, Sortierwahl darf in eine zweite Zeile
  assert.match(css, /\.budget-box \{[^}]*min-width: 0; max-width: 100%;/);
  assert.match(css, /\.budget-zahl \{\s*width: 12\.5rem; min-width: 0; max-width: 100%;/);
  assert.match(css, /\.vgl-feld-name \{[^}]*min-width: 0; hyphens: auto; overflow-wrap: anywhere;/);
  assert.match(css, /\.frage legend \{[^}]*hyphens: auto; overflow-wrap: anywhere;/);
  assert.match(css, /\.segment \{ flex-wrap: wrap; \}/);
  assert.match(html, /<html lang="de">/, "Silbentrennung braucht die Sprache");
});

/* Codex V-02 (Veröffentlichungsprüfung P0+P2b r1): Die Sprungmarke #inhalt („Zum Inhalt springen“) ist keine Router-Adresse.
   Kommt sie über hashchange oder popstate an, bleibt der Schirm samt Zustand, und die Adresse trägt wieder den Zustand. */
test("Codex V-02: #inhalt über hashchange/popstate lässt Schirm und Zustand stehen", async () => {
  const h1 = dok => text(alle(dok.body).find(e => e.tagName === "H1") || { textContent: "" });
  for (const [start, schirm] of [["#k=fernseher&s=methodik", "So bewerten wir"], ["#s=methodik", "So bewerten wir"],
    ["#k=fernseher&s=ergebnis&b=900", null], ["", null]]) {
    for (const weg of ["hashWechsel", "zurueck"]) {
      const t = await starte(start);
      const vorher = h1(t.dok), adresse = t.ort.hash;
      if (schirm) assert.equal(vorher, schirm, start);
      await t[weg]("#inhalt");
      assert.equal(h1(t.dok), vorher, `${weg} ${start || "(Start)"}: Schirm gewechselt`);
      assert.equal(t.ort.hash, adresse, `${weg} ${start || "(Start)"}: Adresse ohne Zustand`);
      // der Zustand gilt weiter: ein echter Wechsel danach wirkt wie gewohnt
      await t.hashWechsel("#k=fernseher&s=budget");
      assert.notEqual(h1(t.dok), "So bewerten wir");
    }
  }
});

test("Codex V-02: Klick auf den Sprunglink fokussiert #inhalt ohne Adresswechsel und Verlaufseintrag", async () => {
  // index.html: der Sprunglink trägt die id, an der finder.js den Klick abfängt
  const seite = fs.readFileSync(path.join(ORDNER, "index.html"), "utf8");
  assert.match(seite, /<a class="sprung" id="sprung" href="#inhalt">/);
  // Vorprüfung r2: focus() greift im Browser nur, wenn <main id="inhalt"> fokussierbar ist (tabindex="-1")
  assert.match(seite, /<main\b(?=[^>]*\bid="inhalt")(?=[^>]*\btabindex="-1")[^>]*>/);
  for (const start of ["#k=fernseher&s=methodik", "#k=fernseher&s=ergebnis&b=900", ""]) {
    const { dok, ort, geschichte } = await starte(start);
    const adresse = ort.hash, eintraege = geschichte.eintraege;
    const link = dok.getElementById("sprung");
    const ereignis = { target: link, verhindert: false, preventDefault() { this.verhindert = true; } };
    for (const f of link.hoerer.click || []) f(ereignis);
    assert.equal(ereignis.verhindert, true, `${start || "(Start)"}: Standardsprung nicht verhindert`);
    assert.equal(dok.activeElement, dok.getElementById("inhalt"), `${start || "(Start)"}: Fokus nicht auf #inhalt`);
    assert.equal(ort.hash, adresse);
    assert.equal(geschichte.eintraege, eintraege);
  }
});

/* Codex V-02 r2 (Nachprüfung): Der Sprunglink greift auch, solange die Daten noch laden. Der Preisabruf wird offen gehalten,
   der Link in dieser Zeit aktiviert; nach dem Laden zeigt der Finder den Schirm der Adresse, die Adresse ist unverändert. */
test("Codex V-02 r2: Sprunglink während des Ladens behält Schirm und Adresse", async () => {
  const h1 = dok => text(alle(dok.body).find(e => e.tagName === "H1") || { textContent: "" });
  for (const [start, schirm] of [["#k=fernseher&s=methodik&b=900&a=zweck.spiele", "So bewerten wir"],
    ["#k=fernseher&s=budget", "Wie viel möchtest du höchstens ausgeben?"], ["#s=methodik", "So bewerten wir"]]) {
    let freigeben;
    const offen = new Promise(r => { freigeben = r; });
    const fetch = async url => {
      if (url === "finder-daten.json") return { ok: true, json: async () => JSON.parse(BEISPIEL) };
      await offen;
      return { ok: false, status: 404 };
    };
    const { dok, ort, geschichte } = await starte(start, BEISPIEL, null, { kontext: { fetch } });
    assert.equal(h1(dok), "", `${start}: Laden nicht offen gehalten (Schirm schon gezeichnet)`);
    const link = dok.getElementById("sprung");
    const ereignis = { target: link, verhindert: false, preventDefault() { this.verhindert = true; } };
    for (const f of link.hoerer.click || []) f(ereignis);
    assert.equal(ereignis.verhindert, true, `${start}: Standardsprung während des Ladens nicht verhindert`);
    assert.equal(dok.activeElement, dok.getElementById("inhalt"));
    freigeben();
    await warte();
    assert.equal(h1(dok), schirm, start);
    assert.equal(ort.hash, start);
    assert.equal(geschichte.eintraege, 0);
  }
});

/* Codex V-03: Direkteinstieg über #inhalt wird beim Start zur Startseitenadresse. Browser-Zurück auf diesen Eintrag
   führt danach wieder zur Startseite, statt den zuletzt gezeigten Schirm festzuhalten. */
test("Codex V-03: Direkteinstieg über #inhalt → Kategorie → Zurück zeigt wieder die Startseite", async () => {
  const h1 = dok => text(alle(dok.body).find(e => e.tagName === "H1") || { textContent: "" });
  for (const kat of ["Fernseher", "Air Fryer"]) {
    const { dok, ort, zurueck } = await starte("#inhalt");
    assert.equal(ort.hash, "", "Startadresse nicht normalisiert");
    assert.equal(h1(dok), "Was suchst du?");
    const kachel = alle(dok.body).find(e => e.tagName === "BUTTON" && text(e).includes(kat));
    assert.ok(kachel, kat);
    kachel.ausloesen("click");
    await warte();
    assert.equal(h1(dok), "Wie viel möchtest du höchstens ausgeben?", kat);
    await zurueck("");   // der Browser kehrt zum (normalisierten) Starteintrag zurück
    assert.equal(h1(dok), "Was suchst du?", `${kat}: Zurück blieb auf dem Budgetschirm`);
    assert.equal(ort.hash, "");
  }
  // Nachbarvariante: ohne #inhalt bleibt die Startadresse unangetastet, eine Router-Adresse auch
  for (const start of ["", "#k=fernseher&s=budget"]) {
    const { ort } = await starte(start);
    assert.equal(ort.hash, start);
  }
});
