/* Bewegung: FLIP der Rangliste und gleitende Pille (Stufe 2, docs/DESIGN.md). (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const { alleKnoten, h, reduziert } = F;

  /* FLIP (240 ms, nur transform): Einträge der Rangliste gleiten an ihren neuen Platz; reduziert: sofort */
  function rangLagen(teil) {
    const lagen = new Map();
    if (!teil || reduziert()) return lagen;
    for (const li of alleKnoten(teil)) {
      const id = li.getAttribute && li.getAttribute("data-modell");
      if (id && li.getBoundingClientRect) lagen.set(id, li.getBoundingClientRect().top - teil.getBoundingClientRect().top);
    }
    return lagen;
  }
  // G1-R2-02: laufende Gleitbewegungen, damit sie bei eingeschalteter Bewegungsreduktion sofort enden
  let gleitend = [];
  function gleitenStoppen() {
    for (const a of gleitend) { try { a.cancel(); } catch (e) { /* schon beendet */ } }
    gleitend = [];
  }
  /* Stufe 2 Bewegung (Pauli-Muster, 03.12.2026, docs/DESIGN.md „Bewegung Stufe 2“): gleitende Pille.
     Einzelwahl-Gruppen (Sortierung, Antworten, Budget-Schnellwahl, Größe, Bauart) tragen data-pille="<Schlüssel>" und
     eine .pille hinter ihren Einträgen. Die Seite baut nach jeder Wahl neu, darum FLIP: vor dem Neuaufbau die sichtbare
     Lage der alten Pille merken (auch mitten im Gleiten), danach gleitet die neue von dort an ihren Platz. Nur wenn die
     Messung gelingt, bekommt die Gruppe „pille-an“; sonst zeigt der gewählte Eintrag wie bisher seine eigene Fläche. */
  const PILLE_MS = 430, PILLE_KURVE = "cubic-bezier(.65, 0, .2, 1)";   // = --t-pille, --kurve-pille (finder.css)
  // Abbruch mitten im Gleiten: ohne langsamen Anlauf weiter, sonst hing die Pille aus dem Stand zwischen den Zeilen
  // über dem Nachbarn (Befund Besitzer 03.12.2026; Motion-Review r3: ~70 ms Stocken)
  const PILLE_KURVE_ABBRUCH = "cubic-bezier(.25, .8, .25, 1)";
  const pillenVorher = new Map(), pillGruppen = new Set();
  const kontrast = () => { try { return window.matchMedia("(forced-colors: active)").matches; } catch (e) { return false; } };
  let pillLauf = [], pillBeobachter = null;
  const pillGruppeVon = new WeakMap();   // Pillenbewegung → ihre Gruppe (D38-08)
  const istPille = k => /(^|\s)pille(\s|$)/.test(k.className || "");
  function mitPille(e, schluessel) {
    e.setAttribute("data-pille", schluessel);
    e.appendChild(h("span", { class: "pille", "aria-hidden": "true" }));
    return e;
  }
  function pillenIn(teile) {
    const l = [];
    for (const t of teile) if (t) for (const k of [t].concat(alleKnoten(t))) if (k.getAttribute && k.getAttribute("data-pille")) l.push(k);
    return l;
  }
  const pillVon = g => Array.from(g.childNodes).find(k => k.nodeType === 1 && istPille(k)) || null;
  const istSchrift = k => /(^|\s)pille-schrift(\s|$)/.test(k.className || "");
  const pillEintraege = g => Array.from(g.childNodes).filter(k => k.nodeType === 1 && !istPille(k) && !istSchrift(k));
  function pillGewaehlt(g) {
    return pillEintraege(g).findIndex(k => k.getAttribute("aria-pressed") === "true" || alleKnoten(k).some(x => x.tagName === "INPUT" && x.checked));
  }
  const endlich = l => [l.x, l.y, l.w, l.h].every(v => typeof v === "number" && isFinite(v)) && l.w > 0 && l.h > 0 ? l : null;
  // Ziel aus Layoutwerten (ohne transform): ein gerade gedrückter, noch zurückfedernder Eintrag verfälscht die Lage nicht
  function pillZiel(g, i) {
    const k = pillEintraege(g)[i];
    return k ? endlich({ x: k.offsetLeft, y: k.offsetTop, w: k.offsetWidth, h: k.offsetHeight }) : null;
  }
  // sichtbare Lage der Pille (mit laufender Bewegung) relativ zur Innenkante der Gruppe
  function pillSicht(p, g) {
    if (!p.getBoundingClientRect || !g.getBoundingClientRect) return null;
    const a = p.getBoundingClientRect(), b = g.getBoundingClientRect();
    return endlich({ x: a.left - b.left - (g.clientLeft || 0), y: a.top - b.top - (g.clientTop || 0), w: a.width, h: a.height });
  }
  const unsere = e => e && e.getAnimations ? e.getAnimations().filter(a => a.id === "pille") : [];
  function pillenMerken(teile) {
    for (const g of pillenIn(teile)) {
      const p = pillVon(g);
      if (!p || !g.classList.contains("pille-an")) continue;
      const l = pillSicht(p, g);
      if (!l) continue;
      l.i = Number(g.getAttribute("data-pille-i"));
      // Abbruch: die Pille war noch unterwegs (Befund Besitzer 03.12.2026, abbruch-gleiten t 180–360 ms)
      l.lief = unsere(p).some(a => a.playState === "running");
      pillenVorher.set(g.getAttribute("data-pille"), l);
    }
  }
  /* Gruppen, die gleich ersetzt werden (Teilneuaufbau): ihre Bewegungen nach dem Merken abbrechen und austragen, sonst
     liefen überholte Pillen an entfernten Elementen bis zum Ende weiter (Codex D38-07). Stehenbleibende Gruppen
     (Budget-Schnellwahl) gehen nicht hier durch; dort räumt pillSetzen ab. */
  function pillenAbraeumen(teile) {
    for (const g of pillenIn(teile)) {
      for (const a of unsere(pillVon(g))) a.cancel();
      for (const k of pillEintraege(g)) for (const a of unsere(k)) a.cancel();
      schriftWeg(g);
    }
    pillLauf = pillLauf.filter(x => x.playState !== "finished" && x.playState !== "idle");
  }
  /* Codex D38-08: Abbruch ruft onfinish nicht auf. Gruppen, deren Pille noch lief, sofort ohne Bewegung neu vermessen,
     sonst behält die Pille eine während des Gleitens übersprungene Größenänderung (pillSetzen, laufende Bewegung). */
  function pillenStoppen() {
    const nach = new Set();
    for (const a of pillLauf) {
      const g = pillGruppeVon.get(a);
      try { a.cancel(); } catch (e) { /* schon beendet */ }
      if (g && g.isConnected !== false) nach.add(g);
    }
    pillLauf = [];
    for (const g of nach) pillSetzen(g, false);
  }
  function pillenSetzen(teile, gleiten) {
    // Erst alle Gruppen auf pille-an, dann messen: schon die erste Messung (offset*) berechnet den Stil der ganzen Seite.
    // Eine Gruppe ohne die Klasse bekäme ihre Wahl dabei hell gezeichnet, die dann per Transition ausblendet (Doppelpille,
    // Messung Bild für Bild 03.12.2026). pillSetzen nimmt die Klasse wieder weg, wenn die Messung scheitert.
    const gruppen = pillenIn(teile);
    for (const g of gruppen) if (pillVon(g)) g.classList.toggle("pille-an", true);
    for (const g of gruppen) { pillGruppen.add(g); pillSetzen(g, gleiten); }
    pillenVorher.clear();   // nur innerhalb eines Neuaufbaus gültig
    for (const g of Array.from(pillGruppen)) if (g.isConnected === false) pillGruppen.delete(g);
    // Größenänderung (Fenster, Schrift, nachgeladene Schrift): Pille ohne Bewegung nachziehen
    if (typeof ResizeObserver !== "function") return;
    if (!pillBeobachter) pillBeobachter = new ResizeObserver(eintraege => {
      for (const x of eintraege) {
        const g = x.target.getAttribute("data-pille") ? x.target : x.target.parentNode;
        if (g && g.isConnected) pillSetzen(g, false);
      }
    });
    pillBeobachter.disconnect();
    for (const g of pillGruppen) { pillBeobachter.observe(g); for (const k of pillEintraege(g)) pillBeobachter.observe(k); }
  }
  function pillSetzen(g, gleiten) {
    const p = pillVon(g);
    if (!p) return;
    const alt = gleiten ? pillenVorher.get(g.getAttribute("data-pille")) : null;
    const laeuft = unsere(p);
    if (!gleiten && laeuft.length) return;   // eine laufende Bewegung setzt am Ende selbst nach
    // pille-an vor dem Messen (bei Neuaufbau setzt pillenSetzen sie schon für alle Gruppen): offset* erzwingt die
    // Stilberechnung; ohne die Klasse startete die eigene Fläche der Wahl sichtbar (Doppelpille). Layout ändert sie nicht.
    g.classList.toggle("pille-an", true);
    const i = pillGewaehlt(g), z = i >= 0 ? pillZiel(g, i) : null;
    // Alte Bewegung der Gruppe immer abräumen (Pille, Farbsperren der Einträge, Schriftebene), auch wenn kein Ziel
    // gemessen wird (freier Betrag ohne passenden Chip: sonst blieb die Schriftebene stehen, Codex D38-04)
    for (const a of laeuft) a.cancel();
    for (const k of pillEintraege(g)) for (const a of unsere(k)) a.cancel();
    schriftWeg(g);
    pillLauf = pillLauf.filter(x => x.playState !== "finished" && x.playState !== "idle");   // abgebrochen = idle
    if (!z) { g.classList.toggle("pille-an", false); return; }
    const lage = l => "translate(" + l.x + "px, " + l.y + "px)";
    p.setAttribute("style", "transform: " + lage(z) + "; width: " + z.w + "px; height: " + z.h + "px");
    g.classList.toggle("pille-an", true);
    g.setAttribute("data-pille-i", String(i));
    // Kontrastmodus: Pille unsichtbar (finder.css), die Wahl zeigt Highlight sofort; ein Schrifttausch käme nur verspätet
    if (!alt || reduziert() || kontrast() || !p.animate) return;
    if (Math.abs(alt.x - z.x) < 1 && Math.abs(alt.y - z.y) < 1 && Math.abs(alt.w - z.w) < 1 && Math.abs(alt.h - z.h) < 1) return;
    const kurve = alt.lief ? PILLE_KURVE_ABBRUCH : PILLE_KURVE;
    const a = p.animate([
      { transform: lage(alt), width: alt.w + "px", height: alt.h + "px" },
      { transform: lage(z), width: z.w + "px", height: z.h + "px" },
    ], { duration: PILLE_MS, easing: kurve, id: "pille" });
    if (!a) return;
    pillLauf.push(a);
    pillGruppeVon.set(a, g);
    a.onfinish = () => { if (g.isConnected) pillSetzen(g, false); };
    schriftEbene(g, p, i, alt, z, kurve);
  }
  /* Schrift unter der Pille (Befund Besitzer 03.12.2026: helle Schrift passierter Einträge verschwand unter der weißen
     Pille). Statt die Farbe einzelner Einträge zu tauschen, liegt während des Gleitens eine Schriftebene über der Gruppe:
     ein Abbild der Einträge in der Wahlfarbe, per clip-path genau auf die Pille beschnitten und mit derselben Kurve
     bewegt. Wo die Pille ist, steht die Schrift in Wahlfarbe, daneben in Ruhefarbe – auch bei Einträgen, über die sie nur
     hinweggleitet. Die echten Einträge zeigen dabei alle die Ruhefarbe; die neue Wahl nimmt ihre Farbe am Ende an, wenn
     die Pille sie ganz deckt. */
  function schriftWeg(g) {
    for (const k of Array.from(g.childNodes)) if (k.nodeType === 1 && istSchrift(k)) { for (const a of unsere(k)) a.cancel(); g.removeChild(k); }
  }
  function schriftEbene(g, p, i, alt, z, kurve) {
    const e = pillEintraege(g), neu = e[i], ruhig = e.find(k => k !== neu);
    if (!neu || !ruhig || !neu.animate || typeof window.getComputedStyle !== "function") return;
    for (const k of e) for (const a of unsere(k)) a.cancel();
    // Endfarben lesen: Einträge, die stehen bleiben (Budget-Schnellwahl), sind mitten in ihrer CSS-Transition und
    // lieferten sonst die Startfarben (Tausch verkehrt herum). transition: none bricht sie ab; die Farbe führt jetzt WAAPI.
    const still = an => { for (const k of e) if (k.style) k.style.transition = an ? "none" : ""; };
    still(true);
    const weg = e[alt.i];
    const cNeu = window.getComputedStyle(neu).color, cRuhe = window.getComputedStyle(ruhig).color;
    const cWeg = weg && weg !== neu ? window.getComputedStyle(weg).color : null;
    still(false);
    if (cNeu === cRuhe) return;   // Segment: Wahl und Ruhe in derselben Farbe, die Pille verdeckt keine Schrift
    // Die neue Wahl bleibt bis zur Ankunft in Ruhefarbe, die verlassene steht sofort in ihrer (auch mitten in ihrer
    // CSS-Transition); auf der Pille zeigt beide die Schriftebene in Wahlfarbe.
    pillLauf.push(neu.animate([{ color: cRuhe }, { color: cRuhe }], { duration: PILLE_MS, id: "pille" }));
    if (cWeg) pillLauf.push(weg.animate([{ color: cWeg }, { color: cWeg }], { duration: PILLE_MS, id: "pille" }));
    if (typeof g.cloneNode !== "function") return;
    const s = g.cloneNode(true);
    // Abbild säubern, bevor es ins Dokument kommt: ein Radio mit gleichem Namen nähme dem echten die Wahl ab
    for (const k of [s].concat(alleKnoten(s))) {
      if (!k.removeAttribute) continue;
      // Kennungen, Namen, Daten- und ARIA-Merkmale weg: Abfragen und Vorlesen finden nur die echten Einträge
      for (const n of Array.from(k.attributes || []).map(x => x.name)) if (/^(id|name|for|data-.*|aria-.*)$/.test(n)) k.removeAttribute(n);
      if (k.tagName === "INPUT" || k.tagName === "BUTTON") { k.setAttribute("tabindex", "-1"); k.disabled = true; }
    }
    for (const k of Array.from(s.childNodes)) if (k.nodeType === 1 && istPille(k)) s.removeChild(k);
    s.className = (s.className || "").split(/\s+/).filter(c => c && c !== "pille-an").concat(["pille-schrift"]).join(" ");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("inert", "");
    // Wahl im Abbild: gleiche Schriftstärke wie im Original (Chips per Klasse, Wahlkacheln per input:checked)
    const sk = pillEintraege(s)[i];
    if (sk) sk.classList.add("pille-schrift-wahl");
    const r = window.getComputedStyle(p).borderRadius || "0px";
    const bw = g.clientWidth, bh = g.clientHeight;
    const clip = l => "inset(" + l.y + "px " + (bw - l.x - l.w) + "px " + (bh - l.y - l.h) + "px " + l.x + "px round " + r + ")";
    s.setAttribute("style", "--ps-farbe: " + cNeu + "; clip-path: " + clip(z));
    g.appendChild(s);
    const a = s.animate ? s.animate([{ clipPath: clip(alt) }, { clipPath: clip(z) }], { duration: PILLE_MS, easing: kurve, id: "pille" }) : null;
    if (!a) { g.removeChild(s); return; }
    pillLauf.push(a);
    a.onfinish = a.oncancel = () => { if (s.parentNode) s.parentNode.removeChild(s); };
  }

  function rangGleiten(teil, vorher) {
    gleitenStoppen();   // alte Einträge sind ersetzt; ihre Bewegung endet jetzt
    if (!vorher.size || reduziert()) return;
    for (const li of alleKnoten(teil)) {
      const id = li.getAttribute && li.getAttribute("data-modell");
      if (!id || !vorher.has(id) || !li.animate) continue;
      const dy = vorher.get(id) - (li.getBoundingClientRect().top - teil.getBoundingClientRect().top);
      if (Math.abs(dy) < 1) continue;
      const a = li.animate([{ transform: "translateY(" + Math.round(dy) + "px)" }, { transform: "none" }], { duration: 240, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
      if (a && a.cancel) gleitend.push(a);
    }
  }

  Object.assign(F, { rangLagen, gleitenStoppen, istPille, mitPille, pillenMerken, pillenAbraeumen, pillenStoppen, pillenSetzen, rangGleiten });
})(window.KBFinder);
