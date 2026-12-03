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
  const leinwaende = [], stil = {}, beobachtet = [];
  const k2d = new Proxy({}, { get: (z, n) => n in z ? z[n] : () => ({ addColorStop() {} }), set: (z, n, v) => { z[n] = v; return true; } });
  const leiste = { getBoundingClientRect: () => ({ height: leisteHoehe }) };
  const mq = m => ({ matches: m, addEventListener() {} });
  const kontext = {
    location: { hash: "", replace() {} }, navigator: {}, console, innerWidth: 1920, innerHeight: 1080, devicePixelRatio: 2,
    window: { addEventListener() {} }, addEventListener() {}, setTimeout, clearTimeout,
    requestAnimationFrame: () => 1, cancelAnimationFrame() {},
    matchMedia: q => q.includes("color-scheme") ? mq(dunkel) : mq(ruhig),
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
  return { haupt: leinwaende[0], stil, beobachtet };
}

test("Nebelhimmel: hell und im verdeckten Tab kein großer Puffer, dunkel volle Größe", () => {
  assert.equal(seite({ dunkel: false }).haupt.width, 0, "hell");
  assert.equal(seite({ dunkel: true, hidden: true }).haupt.width, 0, "verdeckt");
  const d = seite({ dunkel: true }).haupt;
  assert.deepEqual([d.width, d.height], [3840, 2160], "dunkel");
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
