/* Grundlage des Finders: Konstanten, gemeinsamer Zustand (F.s), DOM-Helfer, Formate und abgeleitete Werte
   des Zustands. Lädt nach bewertung.js und vor allen Ansichten; legt window.KBFinder an.
   Sicherheit wie bisher (finder.js): Ausgabe nur per textContent und setAttribute, nie innerHTML. */
(function () {
  "use strict";
  const F = window.KBFinder = {};
  // gemeinsamer veränderlicher Zustand aller Module (vorher let-Werte in finder.js)
  F.s = { daten: null, zustand: null, teurereZeigen: false, budgetTeile: [], glasBeobachter: null, reglerStand: null };
  const S = F.s;
  // spät gebundener Aufruf einer Funktion eines anderen Moduls (Module laden nacheinander, rufen sich gegenseitig)
  F.ruf = name => (...a) => F[name](...a);
  // Zurück-Knopf im Kopf (kopf) springt über den Router in finder.js (nach der P0-Teilung fehlte die Bindung)
  const setze = F.ruf("setze");

  const B = window.KBBewertung;
  const SVGNS = "http://www.w3.org/2000/svg";
  const SCHRITTE = ["budget", "fragen", "ergebnis"];
  const SORTEN = [["note", "Beste Note"], ["preis", "Günstigste"], ["effizienz", "Punkte je Euro"]];
  const ID = /^[a-z0-9_-]{1,80}$/;
  const PFEIL_ZURUECK = ["M14.5 6l-6 6l6 6"];
  /* Fernseher: Größe als Filter auf diagonale_zoll */
  const GROESSEN = [
    { id: "bis43", text: "bis 43 Zoll", f: { hoechst: 43 } },
    { id: "50-55", text: "50 bis 55 Zoll", f: { mindest: 48, hoechst: 55 } },
    { id: "65", text: "um 65 Zoll", f: { mindest: 58, hoechst: 68 } },
    { id: "ab75", text: "75 Zoll und mehr", f: { mindest: 70 } },
  ];

  /* Lesbare Namen für Stufenwerte; Unbekanntes: Unterstriche zu Leerzeichen */
  const STUFEN = {
    oled: "OLED", miniled: "Mini-LED", lcd_local_dimming: "LCD mit Local Dimming", lcd_quantum_dot: "LCD mit Quantum Dot (QLED)", lcd: "LCD",
    nur_hdr10: "nur HDR10", dolby_vision: "Dolby Vision", hdr10plus: "HDR10+", beide: "Dolby Vision und HDR10+",
    hd: "HD", fullhd: "Full HD", "4k": "4K", "8k": "8K",
    hepa_h13_oder_besser: "HEPA H13 oder besser", hepa_ohne_klasse: "HEPA ohne Klasse", kein_hepa: "kein HEPA",
    lidar: "Laser (LiDAR)", kamera_vslam: "Kamera", gyroskop: "Gyroskop", zufall: "Zufallsfahrt",
    kamera_ki: "Kamera mit KI", strukturiertes_licht: "strukturiertes Licht", nur_stossfaenger: "nur Stoßfänger",
    rotierend_oder_walze: "rotierende Mopps oder Walze", vibrierend: "vibrierende Platte", statisches_tuch: "festes Tuch", keines: "keines",
    edelstahl: "Edelstahl", keramik: "Keramik", ptfe: "PTFE-Beschichtung",
    android: "Android", ios: "iOS", windows: "Windows", macos: "macOS", chromeos: "ChromeOS", linux: "Linux", ohne: "ohne",
    ips: "IPS", va: "VA", tn: "TN", wifi5: "Wi-Fi 5", wifi6: "Wi-Fi 6", wifi6e: "Wi-Fi 6E", wifi7: "Wi-Fi 7",
    sbc: "SBC", aac: "AAC", aptx: "aptX", aptx_adaptive: "aptX Adaptive", ldac: "LDAC", lc3: "LC3",
    integriert: "eingebaut", extern_kabel: "extern mit Kabel", extern_kabellos: "extern ohne Kabel", keiner: "keiner",
    vollschutz: "Vollschutz", teilschutz: "Teilschutz",
    frontlader: "Frontlader", toplader: "Toplader", einbau: "Einbau", stand: "frei stehend", unterbau: "Unterbau",
    side_by_side: "Side-by-Side", vollintegriert: "vollintegriert", teilintegriert: "teilintegriert", freistehend: "frei stehend", tisch: "Tischgerät",
    spuel_alles: "Schüssel und alle Werkzeuge", spuel_teilweise: "teilweise", spuel_schuessel: "nur die Schüssel", spuel_nein: "nein",
    alle_kostenlos: "alle Rezepte ohne Abo", grundbestand_abo: "Grundbestand frei, mehr nur im Abo",
  };
  // G1-05: bei jeder Bewegung neu fragen, damit eine geänderte Einstellung ohne Neuladen gilt
  const reduziert = () => { try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; } };
  /* G1: fünf Stufen je Merkmal; Faktoren in bewertung.js (PRIO_FAKTOREN), „normal“ (2) steht nie in der Adresse */
  const PRIO_NAMEN = ["aus", "weniger", "normal", "mehr", "viel mehr"];
  const PRIO_NORMAL = 2;
  const PRIO_OFFEN = 5;      // so viele Regler stehen offen, der Rest ist eingeklappt

  function leererZustand() { return { k: null, s: "budget", b: null, g: null, ba: null, a: {}, o: "note", v: [], p: {} }; }
  /* ---------- DOM-Helfer (nur textContent / setAttribute) ---------- */
  function h(tag, props, kinder) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = String(v);
      else if (k === "on") for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
      else if (k === "hidden") e.hidden = true;
      else e.setAttribute(k, v === true ? "" : String(v));
    }
    anhaengen(e, kinder);
    return e;
  }
  function anhaengen(e, kinder) {
    for (const k of [].concat(kinder || [])) {
      if (k === null || k === undefined || k === false) continue;
      e.appendChild(typeof k === "string" ? document.createTextNode(k) : k);
    }
    return e;
  }
  function symbol(pfade, klasse) {
    const s = document.createElementNS(SVGNS, "svg");
    s.setAttribute("viewBox", "0 0 24 24");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("focusable", "false");
    s.setAttribute("class", klasse || "sym");
    for (const d of pfade) {
      const p = document.createElementNS(SVGNS, "path");
      p.setAttribute("d", d);
      s.appendChild(p);
    }
    return s;
  }
  function leeren(e) { while (e.firstChild) e.removeChild(e.firstChild); }
  function link(url, text, klasse) {
    const u = B.sichereUrl(url);
    if (!u) return null;
    return h("a", { href: u, target: "_blank", rel: "noopener noreferrer", class: klasse || null }, [text]);
  }
  function findeFokus(knoten, schluessel) {
    if (!knoten || !schluessel) return null;
    if (knoten.getAttribute && knoten.getAttribute("data-fokus") === schluessel) return knoten;
    for (const k of Array.from(knoten.childNodes || [])) { const f = findeFokus(k, schluessel); if (f) return f; }
    return null;
  }

  /* ---------- Formate ---------- */
  function eur(v) {
    return v.toLocaleString("de-DE", { minimumFractionDigits: Number.isInteger(v) ? 0 : 2, maximumFractionDigits: 2 }) + " €";
  }
  function datum(iso) {
    const m = typeof iso === "string" ? /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso) : null;
    return m ? `${m[3]}.${m[2]}.${m[1]}` : "";
  }
  function stufeText(w) { return Object.prototype.hasOwnProperty.call(STUFEN, w) ? STUFEN[w] : String(w).replace(/_/g, " "); }
  function wertText(feld, w) {
    if (w === undefined || w === null) return "nicht angegeben";
    if (feld.typ === "bool" || typeof w === "boolean") return w ? "ja" : "nein";
    if (feld.typ === "zahl" && typeof w === "number") {
      const z = w.toLocaleString("de-DE", { maximumFractionDigits: 2 });
      if (feld.einheit === "fach") return z + "-fach";
      return feld.einheit ? z + " " + feld.einheit : z;
    }
    return stufeText(w);
  }
  /* Variante nur zeigen, wenn sie etwas sagt (07 B08): nicht „Standard“ und nicht schon im Modellnamen enthalten */
  const flach = t => String(t || "").toLowerCase().replace(/[^a-z0-9äöüß]/g, "");
  function varianteText(m) {
    const v = typeof m.variante === "string" ? m.variante.trim() : "";
    if (!v || /^standard$/i.test(v)) return "";
    const fv = flach(v);
    return fv && flach(m.name).indexOf(fv) >= 0 ? "" : v;
  }
  function modellName(m) { return [m.name, varianteText(m)].filter(Boolean).join(", "); }
  function note(n) { return n === null ? "–" : String(Math.round(n)); }
  /* ---------- Zustand <-> Adresse ---------- */
  function katVon(id) { return S.daten && S.daten.kategorien.find(k => k.id === id) || null; }
  /* G1: Stufen aus der Adresse als Faktoren für bewertung.js */
  function prioFaktoren() {
    const aus = {};
    for (const [fid, s] of Object.entries(S.zustand.p || {})) aus[fid] = B.PRIO_FAKTOREN[s];
    return aus;
  }
  /* Wirksame Antworten: Fragen mit eigener Antwort „egal“ starten dort; sonst fehlt die Antwort (= egal) */
  function antwortenWirksam(kat) {
    const a = {};
    for (const f of kat.fragen) {
      if (S.zustand.a[f.id]) a[f.id] = S.zustand.a[f.id];
      else if (f.antworten.some(x => x.id === "egal")) a[f.id] = "egal";
    }
    return a;
  }
  function bauartWerte(kat) {
    if (!kat.felder.some(f => f.id === "bauart")) return [];
    const perFrage = kat.fragen.some(f => f.antworten.some(x => x.mindest && "bauart" in x.mindest));
    if (perFrage) return [];
    const w = kat.modelle.map(m => m.werte.bauart).filter(x => typeof x === "string" && ID.test(x));
    return w.filter((x, i) => w.indexOf(x) === i).sort();
  }
  function filterWirksam(kat) {
    const f = {};
    if (kat.id === "fernseher" && S.zustand.g) {
      const g = GROESSEN.find(x => x.id === S.zustand.g);
      if (g) f.diagonale_zoll = g.f;
    }
    if (S.zustand.ba && bauartWerte(kat).indexOf(S.zustand.ba) >= 0) f.bauart = { liste: [S.zustand.ba] };
    return f;
  }
  /* ---------- Bausteine ---------- */
  function kopf(kat, schritt) {
    const nr = SCHRITTE.indexOf(schritt) + 1;
    const zurueck = schritt === "budget" ? { k: null, s: "budget" } : { s: SCHRITTE[nr - 2] };
    return h("div", { class: "kopf" }, [
      h("button", { type: "button", class: "zurueck", on: { click: () => setze(zurueck, true) } },
        [symbol(PFEIL_ZURUECK, "sym klein"), schritt === "budget" ? "Kategorien" : "Zurück"]),
      h("p", { class: "schritt" }, [h("span", { text: kat.name }), " – Schritt " + nr + " von 3"]),
    ]);
  }
  function chip(text, gewaehlt, onClick, extra) {
    return h("button", Object.assign({ type: "button", class: "chip", "aria-pressed": gewaehlt ? "true" : "false", on: { click: onClick } }, extra || {}), [text]);
  }
  function titel(text) { return h("h1", { tabindex: "-1", class: "titel" }, [text]); }
  function anteilText(g) {
    if (!(g > 0)) return "zählt nicht";
    return g < 0.5 ? "zählt unter 1 %" : "zählt " + Math.round(g) + " %";
  }
  /* G1-R2-01: aufgeklappte Bereiche (<details>, nach Klasse) überstehen einen Neuaufbau; ein Fokusziel in einem
     zugeklappten Bereich wird freigelegt, sonst nimmt der Browser den Fokus nicht an */
  function offeneBereiche(teile) {
    const offen = new Set();
    for (const t of teile) if (t) for (const k of alleKnoten(t)) if (k.tagName === "DETAILS" && k.open && k.className) offen.add(k.className);
    return offen;
  }
  function bereicheOeffnen(teile, offen) {
    if (!offen.size) return;
    for (const t of teile) if (t) for (const k of alleKnoten(t)) if (k.tagName === "DETAILS" && offen.has(k.className)) k.open = true;
  }
  function fokusFreilegen(f) {
    // G1-R3-01: eine fokussierte Bereichsüberschrift (summary) öffnet ihren eigenen Bereich nicht
    const start = f && f.tagName === "SUMMARY" && f.parentNode ? f.parentNode.parentNode : f && f.parentNode;
    for (let k = start; k; k = k.parentNode) if (k.tagName === "DETAILS" && !k.open) k.open = true;
  }
  function alleKnoten(k, l) {
    l = l || [];
    for (const c of Array.from(k.childNodes || [])) if (c.nodeType === 1) { l.push(c); alleKnoten(c, l); }
    return l;
  }
  /* Prozentwert für style: nur endliche Zahlen, auf 0..100 begrenzt (F-09; datenPruefen prüft die Regeln vorher). */
  function prozent(x) { const z = typeof x === "number" && isFinite(x) ? x : 0; return Math.max(0, Math.min(100, z)); }

  S.zustand = leererZustand();

  Object.assign(F, { B, SVGNS, SCHRITTE, SORTEN, ID, PFEIL_ZURUECK, GROESSEN, STUFEN, reduziert, PRIO_NAMEN, PRIO_NORMAL, PRIO_OFFEN, leererZustand, h, anhaengen, symbol, leeren, link, findeFokus, eur, datum, stufeText, wertText, flach, varianteText, modellName, note, katVon, prioFaktoren, antwortenWirksam, bauartWerte, filterWirksam, kopf, chip, titel, anteilText, offeneBereiche, bereicheOeffnen, fokusFreilegen, alleKnoten, prozent });
})();
