/* Startseite „Finden & Vergleichen“: Router und Zustand (P0, D25/D30). Kategorie → Budget → Fragen → Ergebnis.
   Zustand in der Adresse (#k=…&b=…), Zeichnen je Schirm über die Ansichtsmodule in ansichten/ (window.KBFinder),
   Rechnung in bewertung.js (window.KBBewertung).
   Sicherheit: Daten aus finder-daten.json / finder-preise.json sind fremde Daten. Ausgabe nur per textContent und
   setAttribute, nie innerHTML; Links nur https mit rel="noopener noreferrer" und target="_blank". */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, GROESSEN, ID, PRIO_NORMAL, SCHRITTE, SORTEN, bereicheOeffnen, datum, findeFokus, fokusFreilegen, h, katVon, leeren, leererZustand, offeneBereiche, titel } = F;
  const budgetAnzeigen = F.ruf("budgetAnzeigen");
  const fuelleErgebnis = F.ruf("fuelleErgebnis");
  const gleitenStoppen = F.ruf("gleitenStoppen");
  const pillenMerken = F.ruf("pillenMerken");
  const pillenSetzen = F.ruf("pillenSetzen");
  const pillenStoppen = F.ruf("pillenStoppen");
  const reglerAnzeigen = F.ruf("reglerAnzeigen");
  const reglerFelder = F.ruf("reglerFelder");
  const reglerSchluessel = F.ruf("reglerSchluessel");
  const schirmBudget = F.ruf("schirmBudget");
  const schirmErgebnis = F.ruf("schirmErgebnis");
  const schirmFragen = F.ruf("schirmFragen");
  const schirmKategorien = F.ruf("schirmKategorien");
  const schirmLeer = F.ruf("schirmLeer");
  const schirmMethodik = F.ruf("schirmMethodik");
  const zeichneAblage = F.ruf("zeichneAblage");

  const METHODIK = "methodik";   // Router-Ziel der Methodikseite (P0, D30; Entwurf §9.8)
  let letzterSchirm = "";
  const wurzel = document.getElementById("inhalt");
  const fuss = document.getElementById("datenstand");
  function ausAdresse() {
    const z = leererZustand();
    let p;
    try { p = new URLSearchParams(String(location.hash || "").replace(/^#/, "")); } catch (e) { return z; }
    const kat = katVon(p.get("k"));
    const s = p.get("s");
    // P0 (D30): Methodik ist auch ohne Kategorie erreichbar (#s=methodik); mit Kategorie führt Zurück ins Ergebnis
    if (s === METHODIK) z.s = s;
    if (!kat) return z;
    z.k = kat.id;
    if (SCHRITTE.indexOf(s) >= 0) z.s = s;
    const b = Number(p.get("b"));
    if (isFinite(b) && b >= 1 && b <= 100000) z.b = Math.round(b);
    if (GROESSEN.some(g => g.id === p.get("g"))) z.g = p.get("g");
    const ba = p.get("ba");
    if (ba && ID.test(ba)) z.ba = ba;
    for (const teil of String(p.get("a") || "").split("~")) {
      const [fid, aid] = teil.split(".");
      const frage = kat.fragen.find(f => f.id === fid);
      if (frage && frage.antworten.some(x => x.id === aid)) z.a[fid] = aid;
    }
    const o = p.get("o");
    if (SORTEN.some(x => x[0] === o)) z.o = o;
    const ids = new Set(kat.modelle.map(m => m.id));
    z.v = String(p.get("v") || "").split("~").filter(x => ids.has(x)).filter((x, i, l) => l.indexOf(x) === i).slice(0, 3);
    // G1: p=feld.stufe~… nur bewertete Felder der Kategorie (Gewicht > 0) und Stufe 0–4 außer „normal“
    const bewertbar = new Set(kat.felder.filter(f => f.gewicht > 0).map(f => f.id));
    z.p = {};
    for (const teil of String(p.get("p") || "").split("~")) {
      const m = /^([a-z0-9_-]{1,80})\.([0-4])$/.exec(teil);
      if (m && ID.test(m[1]) && bewertbar.has(m[1]) && Number(m[2]) !== PRIO_NORMAL && !(m[1] in z.p)) z.p[m[1]] = Number(m[2]);
    }
    return z;
  }
  function alsAdresse(z) {
    if (!z.k) return z.s === METHODIK ? "#s=" + METHODIK : "";
    const teile = ["k=" + z.k, "s=" + z.s];
    if (z.b) teile.push("b=" + z.b);
    if (z.g) teile.push("g=" + z.g);
    if (z.ba) teile.push("ba=" + encodeURIComponent(z.ba));
    const a = Object.entries(z.a).map(([f, x]) => f + "." + x).join("~");
    if (a) teile.push("a=" + encodeURIComponent(a).replace(/%7E/gi, "~"));
    if (z.o !== "note") teile.push("o=" + z.o);
    if (z.v.length) teile.push("v=" + z.v.join("~"));
    const p = Object.entries(z.p || {}).filter(([, s]) => s !== PRIO_NORMAL).map(([f, s]) => f + "." + s).join("~");
    if (p) teile.push("p=" + p);
    return "#" + teile.join("&");
  }
  /* Codex P2b-01: einzige Stelle, die den Zustand in die Adresse schreibt. Zieht den Leistenlink „So bewerten wir“
     mit, auch wenn Budget-Eingabe oder Regler nur das Ergebnis neu füllen (ohne zeichne()). */
  function adresseSchreiben(neuerEintrag) {
    const ziel = alsAdresse(S.zustand) || location.pathname + location.search;
    try {
      if (neuerEintrag) history.pushState(null, "", ziel);
      else history.replaceState(null, "", ziel);
    } catch (e) { /* ohne Verlauf (z. B. file:) bleibt die Seite bedienbar */ }
    leisteNachziehen();
  }
  /* P2b: Leistenlink trägt den Zustand mit (wie der Link im Notenblatt), damit Zurück ins Ergebnis führt */
  function leisteNachziehen() {
    const methodikLink = document.getElementById("leiste-methodik");
    if (methodikLink) methodikLink.setAttribute("href", alsAdresse(Object.assign({}, S.zustand, { s: METHODIK })));
  }
  function setze(aenderung, neuerEintrag) {
    S.zustand = Object.assign({}, S.zustand, aenderung);
    adresseSchreiben(neuerEintrag);
    zeichne();
  }
  /* ---------- Zeichnen ---------- */
  function zeichne() {
    if (!S.daten) return;
    const kat = katVon(S.zustand.k);
    leisteNachziehen();   // auch nach hashchange/popstate, die die Adresse nicht selbst schreiben
    let schluessel = "kategorien";
    if (S.zustand.s === METHODIK) schluessel = METHODIK + ":" + (kat ? kat.id : "");
    else if (kat && !kat.modelle.length) schluessel = "leer:" + kat.id;
    else if (kat) schluessel = (S.zustand.s === "fragen" && !kat.fragen.length ? "ergebnis" : S.zustand.s) + ":" + kat.id;
    // Im Ergebnis nur den Körper neu füllen, damit Budgetfeld, Schreibmarke und Fokus bleiben
    const koerper = document.getElementById("ergebnis-koerper");
    if (schluessel === letzterSchirm && schluessel.indexOf("ergebnis:") === 0 && koerper && reglerSchluessel(reglerFelder(kat)) === S.reglerStand) {
      // Budget kann sich über die Adresse geändert haben (Zurück, Link): Feld und Schnellwahl nachziehen,
      // ein Feld, in dem gerade getippt wird, behält seinen Text
      budgetAnzeigen(S.zustand.b, document.activeElement);
      reglerAnzeigen(kat);
      fuelleErgebnis(kat, koerper);
      return;
    }
    const fokus = document.activeElement && document.activeElement.getAttribute ? document.activeElement.getAttribute("data-fokus") : null;
    // Stufe 2: gleicher Schirm neu gebaut (Antwort, Größe, Bauart) → Pillen gleiten von ihrer sichtbaren Lage weiter
    if (schluessel === letzterSchirm) pillenMerken([wurzel]);
    if (S.glasBeobachter) S.glasBeobachter.disconnect();   // G1-04: der alte Schirm verschwindet ganz
    gleitenStoppen();   // G1-R3-02: ebenso seine Gleitbewegungen
    pillenStoppen();
    S.budgetTeile = [];
    const offen = schluessel === letzterSchirm ? offeneBereiche([wurzel]) : new Set();
    let schirm;
    if (S.zustand.s === METHODIK) schirm = schirmMethodik();
    else if (!kat) schirm = schirmKategorien();
    else if (!kat.modelle.length) schirm = schirmLeer(kat);
    else if (schluessel.indexOf("ergebnis:") === 0) schirm = schirmErgebnis(kat);
    else if (S.zustand.s === "fragen") schirm = schirmFragen(kat);
    else schirm = schirmBudget(kat);
    leeren(wurzel);
    bereicheOeffnen([schirm], offen);
    wurzel.appendChild(schirm);
    pillenSetzen([schirm], true);
    if (schluessel.indexOf("ergebnis:") !== 0) zeichneAblage(null);
    document.title = kat ? kat.name + " finden – Kaufberatung" : "Finden & Vergleichen – Kaufberatung";
    if (schluessel !== letzterSchirm) schirm.classList.add("neu");
    if (schluessel !== letzterSchirm) {
      const t = findeTitel(schirm);
      if (letzterSchirm && t) { t.focus(); try { window.scrollTo(0, 0); } catch (e) { /* ohne Fenster */ } }
      letzterSchirm = schluessel;
    } else if (fokus) {
      const f = findeFokus(schirm, fokus);
      if (f && f.focus) { fokusFreilegen(f); f.focus(); }
    }
  }
  function findeTitel(k) {
    if (k.tagName === "H1") return k;
    for (const c of Array.from(k.childNodes || [])) { const t = c.nodeType === 1 ? findeTitel(c) : null; if (t) return t; }
    return null;
  }

  function fusszeile() {
    if (!fuss) return;
    leeren(fuss);
    const preisStaende = [];
    for (const k of S.daten.kategorien) for (const m of k.modelle) if (m.preis && m.preis.stand) preisStaende.push(m.preis.stand);
    preisStaende.sort();
    const teile = [];
    if (S.daten.stand) teile.push("Datenblätter: Stand " + datum(S.daten.stand));
    if (preisStaende.length) teile.push("Preise: " + (preisStaende[0] === preisStaende[preisStaende.length - 1] ? "Stand " + datum(preisStaende[0]) : "Stand " + datum(preisStaende[0]) + " bis " + datum(preisStaende[preisStaende.length - 1])));
    fuss.textContent = teile.join(". ") + (teile.length ? "." : "");
  }

  function zeigeFehler(text) {
    leeren(wurzel);
    wurzel.removeAttribute("aria-busy");
    wurzel.appendChild(h("section", { class: "schirm" }, [
      titel("Die Produktdaten fehlen gerade"),
      h("div", { class: "karte leise", role: "alert" }, [
        h("p", null, [text]),
        h("button", { type: "button", class: "knopf haupt", on: { click: () => location.reload() } }, ["Neu laden"]),
        h("a", { href: "ratgeber.html", class: "knopf neben" }, ["Zum Ratgeber"]),
      ]),
    ]));
  }

  async function laden() {
    let roh;
    try {
      const r = await fetch("finder-daten.json", { cache: "no-cache" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      roh = await r.json();
    } catch (e) {
      zeigeFehler("Die Seite konnte die Modellliste nicht laden. Prüfe die Internetverbindung und lade neu. Wenn du die App schon einmal geöffnet hattest, klappt es danach auch ohne Netz.");
      return;
    }
    try { S.daten = B.datenPruefen(roh); } catch (e) {
      zeigeFehler("Die Modellliste ist beschädigt und kann nicht angezeigt werden. Lade die Seite später neu.");
      return;
    }
    try {
      const r = await fetch("finder-preise.json", { cache: "no-cache" });
      if (r.ok) B.preiseUeberlagern(S.daten, await r.json());
    } catch (e) { /* optional: ohne aktuelle Preise gelten die Preise aus finder-daten.json */ }
    wurzel.removeAttribute("aria-busy");
    fusszeile();
    S.zustand = ausAdresse();
    zeichne();
    // G1-R2-02: Bewegungsreduktion bei offener Seite eingeschaltet → laufende Gleitbewegung sofort beenden
    try {
      const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
      const wechsel = e => { if (e && e.matches) { gleitenStoppen(); pillenStoppen(); } };
      if (mq && mq.addEventListener) mq.addEventListener("change", wechsel);
      else if (mq && mq.addListener) mq.addListener(wechsel);
    } catch (e) { /* ohne matchMedia */ }
    window.addEventListener("popstate", () => { if (istSprungmarke()) { adresseSchreiben(false); return; } S.zustand = ausAdresse(); zeichne(); });
    window.addEventListener("hashchange", () => {
      if (istSprungmarke()) { adresseSchreiben(false); return; }
      const z = ausAdresse(); if (alsAdresse(z) !== alsAdresse(S.zustand)) { S.zustand = z; zeichne(); }
    });
  }
  /* Codex V-02: #inhalt ist die Sprungmarke „Zum Inhalt springen“, keine Router-Adresse. Kommt sie trotzdem an
     (Link ohne Skript-Abfang, Zurück auf einen alten Eintrag), bleibt der Schirm und die Adresse trägt wieder den Zustand. */
  function istSprungmarke() { return String(location.hash || "") === "#inhalt"; }

  Object.assign(F, { adresseSchreiben, alsAdresse, setze, zeichne });

  if (!B || !wurzel) return;
  /* Codex V-02 (r2): Der Sprunglink springt ohne Adresswechsel (kein Verlaufseintrag, Zustand bleibt in der Adresse).
     Der Abfang steht vor den Datenabrufen, damit er auch während des Ladens greift. */
  const sprung = document.getElementById("sprung");
  if (sprung) sprung.addEventListener("click", e => { e.preventDefault(); wurzel.focus(); if (wurzel.scrollIntoView) wurzel.scrollIntoView(); });
  /* Codex V-03: Direkteinstieg über #inhalt → dieser Eintrag wird zur Startseitenadresse, damit Browser-Zurück
     später dorthin führt (sonst hielte der popstate-Abfang den zuletzt gezeigten Schirm fest). */
  if (istSprungmarke()) { try { history.replaceState(null, "", location.pathname + location.search); } catch (e) { /* ohne Verlauf */ } }
  laden();
})(window.KBFinder);
