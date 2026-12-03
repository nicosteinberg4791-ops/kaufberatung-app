// Hülle der Startseite (app/finder/finder-app.js): alte Ratgeber-Sprungmarken führen auf ratgeber.html, Finder-Zustand
// (#k=…) und die eigene Sprungmarke #inhalt bleiben. Aufruf: node --test tests/test_finder_app.mjs
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const QUELLE = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "app", "finder", "finder-app.js"), "utf8");

function lauf(hash) {
  const ziele = [], hoerer = {};
  const ort = { hash, replace: u => ziele.push(u) };
  const kontext = {
    location: ort, navigator: {}, console,
    window: { addEventListener: (t, f) => { (hoerer[t] = hoerer[t] || []).push(f); } },
    document: { readyState: "complete", addEventListener() {}, getElementById: () => null },
  };
  vm.createContext(kontext);
  vm.runInContext(QUELLE, kontext);
  return { ziele, ort, hashchange: h => { ort.hash = h; for (const f of hoerer.hashchange || []) f(); } };
}

test("Ratgeber-Sprungmarken werden umgeleitet", () => {
  for (const h of ["#preiswecker", "#besitzer", "#kein-besitzer", "#tv-empfehlung"]) {
    assert.deepEqual(lauf(h).ziele, ["ratgeber.html" + h], h);
  }
});

test("Finder-Zustand, leere Adresse und #inhalt bleiben", () => {
  for (const h of ["", "#k=fernseher&s=ergebnis&b=700", "#inhalt", "#<script>"]) {
    assert.deepEqual(lauf(h).ziele, [], h);
  }
});

// Nachgebildetes DOM für Nebelhimmel und Glasleiste (Codex F03/F04, 02.12.2026)
function seite({ dunkel, ruhig = true, hidden = false, leisteHoehe = 97.3, resizeObserver = true }) {
  const leinwaende = [], stil = {}, beobachtet = [], hoerer = {};
  const k2d = new Proxy({}, { get: (z, n) => n in z ? z[n] : () => ({ addColorStop() {} }), set: (z, n, v) => { z[n] = v; return true; } });
  const leiste = { getBoundingClientRect: () => ({ height: leisteHoehe }) };
  // Medienabfragen mit veränderbarem Zustand; „melde(teil)“ löst change bei allen Abfragen aus, die teil enthalten
  const lage = { dunkel, ruhig };
  const mq = q => ({ q, get matches() { return q.includes("color-scheme") ? lage.dunkel : q.includes("reduced-motion") ? lage.ruhig : false; },
    addEventListener: (t, f) => { (hoerer[q] = hoerer[q] || []).push(f); }, removeEventListener: (t, f) => { hoerer[q] = (hoerer[q] || []).filter(x => x !== f); } });
  const fensterHoerer = {};
  const kontext = {
    location: { hash: "", replace() {} }, navigator: {}, console, innerWidth: 1920, innerHeight: 1080, devicePixelRatio: 2,
    window: { addEventListener() {} }, addEventListener: (t, f) => { (fensterHoerer[t] = fensterHoerer[t] || []).push(f); },
    setTimeout: f => { f(); return 1; }, clearTimeout() {},
    requestAnimationFrame: () => 1, cancelAnimationFrame() {},
    matchMedia: mq,
    document: {
      readyState: "complete", hidden, addEventListener() {}, getElementById: () => null,
      querySelector: s => s === ".leiste-band" ? leiste : null,
      documentElement: { style: { setProperty: (n, v) => { stil[n] = v; } } },
      body: { firstChild: null, insertBefore() {} },
      createElement: () => { const c = { width: 0, height: 0, setAttribute() {}, getContext: () => k2d }; leinwaende.push(c); return c; },
    },
  };
  if (resizeObserver) kontext.ResizeObserver = class { constructor(f) { this.f = f; } observe(el) { beobachtet.push(el); } };
  vm.createContext(kontext);
  vm.runInContext(QUELLE, kontext);
  const melde = teil => { for (const [q, fs] of Object.entries(hoerer)) if (q.includes(teil)) for (const f of fs.slice()) f({ matches: true }); };
  // nur die Abfragen melden, deren Ergebnis wechselt (wie im Browser): q enthält die Dichte, die jetzt gilt bzw. galt
  const meldeDichte = (alt, neu) => { for (const [q, fs] of Object.entries(hoerer)) if (q.includes("resolution: " + alt + "dppx") || q.includes("resolution: " + neu + "dppx")) for (const f of fs.slice()) f({}); };
  const dichteAbfragen = () => Object.entries(hoerer).filter(([q, fs]) => q.includes("resolution") && fs.length).map(([q]) => q);
  return { get haupt() { return leinwaende[0]; }, leinwaende, stil, beobachtet, lage, kontext, melde, meldeDichte, dichteAbfragen,
    groesse: () => { for (const f of fensterHoerer.resize || []) f(); } };
}

test("Nebelhimmel F04: hell und im verdeckten Tab entsteht kein Canvas, dunkel volle Größe", () => {
  assert.equal(seite({ dunkel: false }).leinwaende.length, 0, "hell");
  assert.equal(seite({ dunkel: true, hidden: true }).leinwaende.length, 0, "verdeckt");
  const d = seite({ dunkel: true }).haupt;
  assert.deepEqual([d.width, d.height], [3840, 2160], "dunkel");
  // hell gestartet, später dunkel: Canvas entsteht erst jetzt
  const s = seite({ dunkel: false });
  s.lage.dunkel = true; s.melde("color-scheme");
  assert.deepEqual([s.haupt.width, s.haupt.height], [3840, 2160], "nach Wechsel auf dunkel");
});

test("Nebelhimmel F05: Größe und Pixeldichte werden vor jedem Zeichnen geprüft", () => {
  // Größe im hellen Thema geändert, dann dunkel: erstes Bild schon in der neuen Auflösung
  const s = seite({ dunkel: true });
  s.lage.dunkel = false; s.melde("color-scheme");
  s.kontext.innerWidth = 1280; s.kontext.innerHeight = 720; s.groesse();
  s.lage.dunkel = true; s.melde("color-scheme");
  assert.deepEqual([s.haupt.width, s.haupt.height], [2560, 1440], "neue Größe ab dem ersten dunklen Bild");
  // nur die Pixeldichte ändert sich (anderer Bildschirm), kein resize
  s.kontext.devicePixelRatio = 1; s.melde("resolution");
  assert.deepEqual([s.haupt.width, s.haupt.height], [1280, 720], "neue Dichte ohne Größenänderung");
  // kleine Höhenänderung (Adressleiste) baut nicht neu auf
  s.kontext.innerHeight = 660; s.groesse();
  assert.equal(s.haupt.height, 720, "Adressleiste");
});

test("Nebelhimmel D38-05: Folge von Dichtewechseln über der Obergrenze, Abfrage folgt jeder Dichte", () => {
  const s = seite({ dunkel: true });                       // 1920 × 1080, Dichte 2
  s.kontext.devicePixelRatio = 3; s.meldeDichte(2, 3);      // Puffer bleibt (Obergrenze 2), Abfrage muss trotzdem auf 3
  assert.deepEqual(s.dichteAbfragen(), ["(resolution: 3dppx)"], "nach 2 → 3");
  assert.equal(s.haupt.width, 3840);
  s.kontext.devicePixelRatio = 2.5; s.meldeDichte(3, 2.5);
  assert.deepEqual(s.dichteAbfragen(), ["(resolution: 2.5dppx)"], "nach 3 → 2,5");
  s.kontext.devicePixelRatio = 1.5; s.meldeDichte(2.5, 1.5);
  assert.deepEqual([s.haupt.width, s.haupt.height], [2880, 1620], "nach 2,5 → 1,5 neue Puffergröße ohne resize");
  assert.deepEqual(s.dichteAbfragen(), ["(resolution: 1.5dppx)"]);
});

test("Glasleiste: gemessene Höhe ersetzt den festen Wert, ohne ResizeObserver bleibt der CSS-Wert", () => {
  const s = seite({ dunkel: false });
  assert.equal(s.stil["--leiste-h"], "98px");
  assert.equal(s.beobachtet.length, 1);
  assert.equal(seite({ dunkel: false, resizeObserver: false }).stil["--leiste-h"], undefined);
});

test("Hash-Wechsel in der offenen Seite leitet ebenfalls um", () => {
  const l = lauf("#k=airfryer&s=budget");
  l.hashchange("#inhalt");
  assert.deepEqual(l.ziele, []);
  l.hashchange("#preiswecker");
  assert.deepEqual(l.ziele, ["ratgeber.html#preiswecker"]);
});
