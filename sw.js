/* Service Worker der Kaufberatungs-App. Der Build setzt VERSION und DATEIEN ein (werkzeuge/app_bauen.py).
   Seiten: index.html = Finder, ratgeber.html = Kaufberatung (Artifact-Inhalt); Navigation je Pfad aus dem Cache.
   Strategie: App-Dateien aus dem versionierten Cache (offline); preise.json, finder-daten.json und finder-preise.json
   zuerst vom Netz (frisch, sonst letzter gültiger Stand aus dem Cache),
   Google-Schrift aus dem Laufzeit-Cache (veraltet-und-erneuern). Neue Fassung wartet, bis die Seite "jetzt" sagt. */
"use strict";
const VERSION = "68882a89a2e6";
const APP = "kb-app-" + VERSION;
const LAUFZEIT = "kb-laufzeit";
const DATEN = "kb-daten";            // preise.json, finder-*.json, Wunschpreise (Spiegel aus der Seite), gemeldete Treffer
const DATEIEN = ["./", "index.html", "ratgeber.html", "app.js?v=68882a89a2e6", "app.css?v=68882a89a2e6", "finder.css?v=68882a89a2e6", "bewertung.js?v=68882a89a2e6", "finder-app.js?v=68882a89a2e6", "grundlage.js?v=68882a89a2e6", "ansichten/bewegung.js?v=68882a89a2e6", "ansichten/start.js?v=68882a89a2e6", "ansichten/budget.js?v=68882a89a2e6", "ansichten/fragen.js?v=68882a89a2e6", "ansichten/karten.js?v=68882a89a2e6", "ansichten/notenblatt.js?v=68882a89a2e6", "ansichten/rangliste.js?v=68882a89a2e6", "ansichten/vergleich.js?v=68882a89a2e6", "ansichten/ergebnis.js?v=68882a89a2e6", "ansichten/methodik.js?v=68882a89a2e6", "finder.js?v=68882a89a2e6", "manifest.webmanifest", "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-192.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png"];
const SCHRIFT = ["https://fonts.googleapis.com", "https://fonts.gstatic.com"];
// Dieselbe Strukturprüfung wie die Seite (F-08): eine beschädigte finder-daten.json ersetzt die Cachekopie nicht
importScripts("bewertung.js?v=" + VERSION);

self.addEventListener("install", e => {
  e.waitUntil(caches.open(APP).then(c => c.addAll(DATEIEN.map(d => new Request(d, { cache: "reload" })))));
});

self.addEventListener("activate", e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("kb-app-") && k !== APP) await caches.delete(k);
    await self.clients.claim();
    // Beim ersten Besuch lädt die Seite preise.json noch ohne Worker: einmal selbst holen, damit offline Preise da sind
    for (const n of Object.keys(NETZ)) await netzZuerst(new Request(n), n).catch(() => {});
  })());
});

self.addEventListener("message", e => {
  if (e.data === "jetzt") self.skipWaiting();
});

const zahlOk = x => typeof x === "number" && isFinite(x) && x > 0 && x < 100000;
const istObjekt = x => !!x && typeof x === "object" && !Array.isArray(x);
// Nur gültige Daten ersetzen den letzten verwendbaren Stand (z. B. keine HTML-Fehlerseite mit Status 200)
const NETZ = {
  "preise.json": j => {
    const eintraege = istObjekt(j) && istObjekt(j.preise) ? Object.values(j.preise) : [];
    return eintraege.length > 0 && eintraege.every(p => istObjekt(p) && p.aktuell && zahlOk(p.aktuell.gesamt));
  },
  // Volle Strukturprüfung der Seite (bewertung.js datenPruefen, an einer Kopie); wirft = ungültig
  "finder-daten.json": j => {
    if (!istObjekt(j) || !Array.isArray(j.kategorien) || j.kategorien.length === 0) return false;
    try { self.KBBewertung.datenPruefen(JSON.parse(JSON.stringify(j))); return true; } catch (err) { return false; }
  },
  "finder-preise.json": j => istObjekt(j) && istObjekt(j.preise)
};

async function netzZuerst(req, name) {
  const c = await caches.open(DATEN);
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 6000);
    const r = await fetch(req, { cache: "no-store", signal: ctl.signal });
    clearTimeout(t);
    if (!r.ok) throw new Error("HTTP " + r.status);
    if (!NETZ[name](await r.clone().json())) throw new Error("ungültig");
    await c.put(name, r.clone());
    return r;
  } catch (err) {
    const alt = await c.match(name);
    return alt || new Response("{}", { status: 503, headers: { "Content-Type": "application/json" } });
  }
}

async function schriftCache(req) {
  const c = await caches.open(LAUFZEIT);
  const alt = await c.match(req);
  const neu = fetch(req).then(r => { if (r.ok || r.type === "opaque") c.put(req, r.clone()); return r; }).catch(() => alt);
  return alt || neu;
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin) {
    const name = url.pathname.slice(url.pathname.lastIndexOf("/") + 1);
    if (Object.prototype.hasOwnProperty.call(NETZ, name)) { e.respondWith(netzZuerst(req, name)); return; }
    e.respondWith((async () => {
      const c = await caches.open(APP);
      if (req.mode === "navigate") return (await c.match(name === "ratgeber.html" ? "ratgeber.html" : "./")) || fetch(req);
      return (await c.match(req, { ignoreSearch: true })) || fetch(req);
    })());
    return;
  }
  if (SCHRIFT.includes(url.origin)) e.respondWith(schriftCache(req));
});

/* Preiswecker im Hintergrund (nur installierte App in Chrome, Zeitpunkt bestimmt der Browser, ohne Gewähr) */
async function pruefePreise() {
  const c = await caches.open(DATEN);
  let preise = null, wunsch = {}, gemeldet = {};
  try { const r = await netzZuerst(new Request("preise.json"), "preise.json"); preise = await r.json(); } catch (e) { return; }
  try { wunsch = (await (await c.match("wunsch.json")).json()) || {}; } catch (e) { wunsch = {}; }
  try { gemeldet = (await (await c.match("gemeldet.json")).json()) || {}; } catch (e) { gemeldet = {}; }
  // R4-07: nur gültige IDs aus dem Cache; Meldesignaturen in einer Tabelle ohne Prototyp (kein geerbter Setter, z. B. __proto__)
  const ID_OK = /^[a-z0-9][a-z0-9_-]{0,63}$/;
  const eigen = (o, k) => o !== null && typeof o === "object" && Object.prototype.hasOwnProperty.call(o, k);
  const merk = Object.create(null);
  if (gemeldet && typeof gemeldet === "object" && !Array.isArray(gemeldet))
    for (const [id, sig] of Object.entries(gemeldet)) if (ID_OK.test(id) && typeof sig === "string") merk[id] = sig;
  gemeldet = merk;
  const treffer = [], namen = [];
  for (const [id, w] of Object.entries(wunsch && typeof wunsch === "object" ? wunsch : {})) {
    if (!ID_OK.test(id)) continue;
    const p = preise && eigen(preise.preise, id) ? preise.preise[id] : null;
    const g = p && p.aktuell && p.aktuell.gesamt;
    const wp = w && w.preis;
    if (typeof g !== "number" || typeof wp !== "number" || !(g <= wp)) continue;
    const sig = g + "|" + wp;
    if (gemeldet[id] === sig) continue;
    gemeldet[id] = sig;
    namen.push(typeof p.name === "string" ? p.name.slice(0, 40) : id);
    treffer.push(namen[namen.length - 1] + ": " + g.toLocaleString("de-DE") + " €");
  }
  if (!treffer.length) return;
  await c.put("gemeldet.json", new Response(JSON.stringify(gemeldet), { headers: { "Content-Type": "application/json" } }));
  if (self.Notification && Notification.permission === "granted") {
    const titel = treffer.length === 1 ? "Preisalarm: " + namen[0] + " ist unter deinem Wunschpreis"
      : "Preisalarm: " + treffer.length + " Modelle unter deinem Wunschpreis";
    await self.registration.showNotification(titel, {
      body: treffer.join(" · ").slice(0, 180), icon: "icons/icon-192.png", badge: "icons/icon-maskable-192.png",
      tag: "kb-preiswecker", data: { ziel: "ratgeber.html#preiswecker" }
    });
  }
}

self.addEventListener("periodicsync", e => {
  if (e.tag === "kb-preise") e.waitUntil(pruefePreise());
});

/* Web Push aus der täglichen Abfrage (werkzeuge/webpush.mjs). Chrome verlangt zu jeder Push-Nachricht eine sichtbare
   Benachrichtigung (userVisibleOnly), daher immer showNotification innerhalb von waitUntil. */
self.addEventListener("push", e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { text: e.data ? e.data.text() : "" }; }
  if (!d || typeof d !== "object") d = {};
  const titel = typeof d.titel === "string" && d.titel.trim() ? d.titel.slice(0, 60) : "Kaufberatung";
  const text = typeof d.text === "string" && d.text.trim() ? d.text.slice(0, 1000) : "Neue Meldung aus der Preisabfrage.";
  // Ziele der Abfrage heißen "./#abschnitt" (Ratgeber-Abschnitt, D8: Ratgeber liegt jetzt auf ratgeber.html)
  const m = typeof d.ziel === "string" ? /^\.\/(#[A-Za-z0-9_-]+)?$/.exec(d.ziel) : null;
  const ziel = m ? (m[1] ? "ratgeber.html" + m[1] : "./") : "ratgeber.html#preiswecker";
  // Treffer ohne Tag: jede Meldung bleibt einzeln stehen; nur Tests ersetzen einander (Codex B3)
  const opt = { body: text, icon: "icons/icon-192.png", badge: "icons/icon-maskable-192.png", data: { ziel } };
  if (d.art === "test") { opt.tag = "kb-push-test"; opt.renotify = true; }
  e.waitUntil(self.registration.showNotification(titel, opt));
});

// Chrome hat das Abo ersetzt oder entzogen: das hinterlegte Abo passt nicht mehr, Push muss neu eingerichtet werden.
// Nur Geräte mit Push-Abo bekommen dieses Ereignis (Abo entsteht nur über „Push einrichten“ mit Besitzer-Merker).
self.addEventListener("pushsubscriptionchange", e => {
  e.waitUntil(self.registration.showNotification("Push neu einrichten", {
    body: "Die Push-Anmeldung dieses Geräts wurde erneuert. App öffnen → Preiswecker → „Push einrichten“.",
    icon: "icons/icon-192.png", badge: "icons/icon-maskable-192.png", tag: "kb-push-abo", data: { ziel: "ratgeber.html#preiswecker" }
  }).catch(() => {}));
});

self.addEventListener("notificationclick", e => {
  e.notification.close();
  const ziel = new URL((e.notification.data && e.notification.data.ziel) || "./", self.registration.scope).href;
  e.waitUntil((async () => {
    const alle = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const k of alle) { if ("focus" in k) { await k.navigate(ziel).catch(() => {}); return k.focus(); } }
    return self.clients.openWindow(ziel);
  })());
});
