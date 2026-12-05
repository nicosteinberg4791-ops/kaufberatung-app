/* Ergebnisschirm: Aufbau, Prioritäten-Regler, Neurechnen des Körpers, Angaben, Glas-Hinweise. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, GROESSEN, PFEIL_ZURUECK, PRIO_NAMEN, PRIO_NORMAL, PRIO_OFFEN, alleKnoten, anhaengen, anteilText, antwortenWirksam, bereicheOeffnen, filterWirksam, findeFokus, fokusFreilegen, h, leeren, modellName, note, offeneBereiche, prioFaktoren, stufeText, symbol, titel } = F;
  const alsAdresse = F.ruf("alsAdresse");
  const budgetChips = F.ruf("budgetChips");
  const budgetFeld = F.ruf("budgetFeld");
  const empfehlungsKarte = F.ruf("empfehlungsKarte");
  const hinweisKarte = F.ruf("hinweisKarte");
  const pillenAbraeumen = F.ruf("pillenAbraeumen");
  const pillenMerken = F.ruf("pillenMerken");
  const pillenSetzen = F.ruf("pillenSetzen");
  const rangGleiten = F.ruf("rangGleiten");
  const rangLagen = F.ruf("rangLagen");
  const rangliste = F.ruf("rangliste");
  const setze = F.ruf("setze");
  const vergleich = F.ruf("vergleich");
  const zeichneAblage = F.ruf("zeichneAblage");

  let reglerTeile = [];      // G1: Prioritäten-Regler des aktuellen Ergebnisschirms ({fid, eingabe, ausgabe})
  let reglerZurueck = null;  // G1: Knopf „Zurück auf deine Antworten“
  let ergebnisTeile = null;  // G1: {unten, prio} des aktuellen Ergebnisschirms (vor dem Einhängen nicht per id auffindbar)

  /* ---------- Ergebnis ---------- */
  function schirmErgebnis(kat) {
    // G1: Empfehlung oben, Regler dazwischen (bleibt beim Neurechnen stehen, damit Ziehen nicht abbricht), Liste unten
    const koerper = h("div", { id: "ergebnis-koerper", class: "ergebnis-teil" });
    const unten = h("div", { id: "ergebnis-unten", class: "ergebnis-teil" });
    reglerTeile = []; reglerZurueck = null;
    const prioPanel = reglerPanel(kat);
    ergebnisTeile = { unten, prio: prioPanel };
    const s = h("section", { class: "schirm ergebnis" }, [
      h("div", { class: "kopf" }, [
        h("button", { type: "button", class: "zurueck", on: { click: () => setze({ s: kat.fragen.length ? "fragen" : "budget" }, true) } },
          [symbol(PFEIL_ZURUECK, "sym klein"), "Antworten ändern"]),
        h("button", { type: "button", class: "zurueck rechts", on: { click: () => setze({ k: null }, true) } }, ["Andere Kategorie"]),
      ]),
      titel(kat.name),
      h("div", { class: "budget-leiste" }, [budgetFeld(kat, true), budgetChips(kat, true)]),
      h("p", { id: "ergebnis-status", class: "visuell-weg", role: "status" }),
      koerper,
      prioPanel,
      unten,
    ]);
    fuelleErgebnis(kat, koerper);
    return s;
  }

  /* ---------- G1: Prioritäten-Regler „Deine Prioritäten verschieben“ ---------- */
  // Reihenfolge nach dem Gewicht aus den Antworten (ohne Regler), damit die Liste beim Ziehen nicht springt
  function reglerFelder(kat) {
    const basis = B.gewichte(kat, antwortenWirksam(kat));
    return kat.felder.filter(f => basis[f.id] > 0).sort((a, b) => basis[b.id] - basis[a.id]);
  }
  // G1-01: welche Regler stehen gerade; ändert sich die Feldauswahl (Adresse, Zurück), wird das Panel neu gebaut
  const reglerSchluessel = felder => felder.map(f => f.id).join("~");
  function reglerPanel(kat) {
    const felder = reglerFelder(kat);
    S.reglerStand = reglerSchluessel(felder);
    const panel = h("section", { id: "prio", class: "panel prio", "aria-labelledby": "prio-titel", hidden: !felder.length });
    if (!felder.length) return panel;
    const zeile = f => {
      const id = "prio-" + f.id;
      const s = Object.prototype.hasOwnProperty.call(S.zustand.p, f.id) ? S.zustand.p[f.id] : PRIO_NORMAL;
      const ausgabe = h("output", { id: id + "-wert", for: id, class: "regler-wert" });
      const eingabe = h("input", { type: "range", id, min: "0", max: "4", step: "1", value: String(s), class: "regler-spur", "data-fokus": id,
        on: { input: e => prioSetzen(kat, f.id, Number(e.target.value)) } });
      reglerTeile.push({ fid: f.id, eingabe, ausgabe });
      return h("div", { class: "regler" }, [h("label", { for: id, class: "regler-name", text: f.name }), ausgabe, eingabe]);
    };
    const offen = felder.slice(0, PRIO_OFFEN), rest = felder.slice(PRIO_OFFEN);
    anhaengen(panel, [
      h("h2", { id: "prio-titel", class: "prio-titel", tabindex: "-1" }, ["Deine Prioritäten verschieben"]),
      h("p", { class: "hilfe" }, ["Je Merkmal fünf Stufen von „aus“ bis „viel mehr“. Die Liste darunter rechnet sofort neu. Der Preis zählt nie in die Note."]),
      h("div", { class: "regler-liste" }, offen.map(zeile)),
      rest.length ? h("details", { class: "regler-mehr" }, [h("summary", { "data-fokus": "mehr-regler" }, ["Alle Merkmale (" + felder.length + ")"]), h("div", { class: "regler-liste" }, rest.map(zeile))]) : null,
      reglerZurueck = h("button", { type: "button", id: "prio-zurueck", class: "knopf neben", "data-fokus": "prio-zurueck", on: { click: () => {
        S.zustand = Object.assign({}, S.zustand, { p: {} });
        try { history.replaceState(null, "", alsAdresse(S.zustand)); } catch (e) { /* ohne Verlauf */ }
        reglerAnzeigen(kat);
        fuelleErgebnis(kat, document.getElementById("ergebnis-koerper"), true);
        const erster = reglerTeile[0] && reglerTeile[0].eingabe;
        if (erster && erster.focus) erster.focus();
      } } }, ["Zurück auf deine Antworten"]),
    ]);
    reglerAnzeigen(kat);
    return panel;
  }
  /* Regler, Anteile und Zurück-Knopf auf den Zustand setzen (ohne Neuaufbau, Ziehen und Fokus bleiben) */
  function reglerAnzeigen(kat) {
    if (!reglerTeile.length) return;
    const gew = B.gewichte(kat, antwortenWirksam(kat), prioFaktoren());
    for (const t of reglerTeile) {
      const s = Object.prototype.hasOwnProperty.call(S.zustand.p, t.fid) ? S.zustand.p[t.fid] : PRIO_NORMAL;
      if (String(t.eingabe.value) !== String(s)) t.eingabe.value = String(s);
      const text = PRIO_NAMEN[s] + ", " + anteilText(gew[t.fid]);
      t.ausgabe.textContent = text;
      t.eingabe.setAttribute("aria-valuetext", text);
      t.eingabe.setAttribute("style", "--fill:" + s * 25 + "%");
    }
    if (reglerZurueck) reglerZurueck.hidden = !Object.keys(S.zustand.p).length;
  }
  function prioSetzen(kat, fid, s) {
    if (!(s >= 0 && s <= 4)) return;
    const p = Object.assign({}, S.zustand.p);
    if (s === PRIO_NORMAL) delete p[fid]; else p[fid] = Math.round(s);
    S.zustand = Object.assign({}, S.zustand, { p });
    try { history.replaceState(null, "", alsAdresse(S.zustand)); } catch (e) { /* ohne Verlauf */ }
    reglerAnzeigen(kat);
    fuelleErgebnis(kat, document.getElementById("ergebnis-koerper"), true);
  }
  function fuelleErgebnis(kat, koerper, gleiten) {
    const unten = ergebnisTeile ? ergebnisTeile.unten : null;
    const fokus = document.activeElement && document.activeElement.getAttribute ? document.activeElement.getAttribute("data-fokus") : null;
    const fokusDrin = fokus && (findeFokus(koerper, fokus) || findeFokus(unten, fokus));
    const vorher = gleiten ? rangLagen(unten) : new Map();
    const offen = offeneBereiche([koerper, unten]);
    pillenMerken([koerper, unten]);
    pillenAbraeumen([koerper, unten]);
    leeren(koerper);
    if (unten) leeren(unten);
    const ziel = unten || koerper;
    const r = B.auswerten(kat, S.daten.regeln, { antworten: antwortenWirksam(kat), budget: S.zustand.b, filter: filterWirksam(kat), sortierung: S.zustand.o, prioritaeten: prioFaktoren() });
    const prio = ergebnisTeile ? ergebnisTeile.prio : null;
    if (prio) prio.hidden = !r.rang.length || !reglerTeile.length;
    anhaengen(koerper, [auswahlZeile(kat)]);
    if (!r.rang.length) {
      anhaengen(koerper, [h("div", { class: "karte leise" }, [
        h("p", { class: "gross" }, ["Kein Modell passt zu allen Antworten."]),
        h("p", null, [r.ausgeschlossen + " von " + r.anzahl + " Modellen fallen durch eine Antwort oder einen Filter heraus. Lockere eine Antwort, dann erscheinen sie wieder."]),
        h("button", { type: "button", class: "knopf neben", on: { click: () => setze({ s: kat.fragen.length ? "fragen" : "budget" }, true) } }, ["Antworten ändern"]),
      ])]);
    } else {
      if (r.empfehlung) anhaengen(koerper, [empfehlungsKarte(kat, r)]);
      else anhaengen(koerper, [h("div", { class: "karte leise" }, [h("p", null, [ohneEmpfehlungText(r)])])]);
      if (r.aufpreis) anhaengen(koerper, [hinweisKarte("mehr", "Lohnt sich mehr?", r.aufpreis.text, r.aufpreis.modell)]);
      if (r.spar) anhaengen(koerper, [hinweisKarte("weniger", "Geht es günstiger?", r.spar.text, r.spar.modell)]);
      anhaengen(ziel, [rangliste(kat, r), vergleich(kat, r, prioFaktoren())]);
    }
    zeichneAblage(kat);
    glasBeobachten(koerper);
    bereicheOeffnen([koerper, unten], offen);
    if (unten) rangGleiten(unten, vorher);
    pillenSetzen([koerper, unten], true);
    const status = document.getElementById("ergebnis-status");
    if (status) status.textContent = r.rang.length
      ? r.rang.length + (r.rang.length === 1 ? " Modell passt" : " Modelle passen") + (!r.empfehlung ? "." : r.empfehlung.note === null
        ? ". Modell ohne Note: " + r.empfehlung.modell.hersteller + " " + modellName(r.empfehlung.modell) + (r.empfehlung.art === "keine_merkmale" ? ", kein Merkmal zählt in die Note." : ", für eine Note fehlen Datenblattwerte.")   // R2-09, P1-04
        : ". Passt am besten: " + r.empfehlung.modell.hersteller + " " + modellName(r.empfehlung.modell) + ", " + note(r.empfehlung.note) + " Punkte.")
      : "Kein Modell passt.";
    if (fokusDrin) { const f = findeFokus(koerper, fokus) || findeFokus(unten, fokus); if (f && f.focus) { fokusFreilegen(f); f.focus(); } }
  }

  /* P1-03/P1-04 (r2): Grund für die fehlende Empfehlung aus den tatsächlichen Kombinationen von Note, Preis und Budget.
     Ohne Empfehlung gilt (bewertung.js auswerten): kein Modell mit Preis im Budget, und kein Modell mit Note hat einen Preis.
     Satz 1 nennt den Notengrund, Satz 2 den Preisgrund; gemischte Ursachen werden beide genannt. */
  function ohneEmpfehlungText(r) {
    const ende = " Deshalb empfehlen wir keins. Die Liste unten zeigt sie trotzdem.";
    const ohneNote = r.rang.filter(e => e.note === null);
    const mitPreis = r.rang.filter(e => e.preis !== null).length;
    // Notengrund einer Gruppe ohne Note: Datenblatt, kein Merkmal oder beides
    const grund = l => { const k = l.filter(e => e.art === "keine_merkmale").length;
      return k === 0 ? "Datenblattwerte fehlen" : k === l.length ? "für deine Angaben kein Merkmal zählt" : "Datenblattwerte fehlen oder für deine Angaben kein Merkmal zählt"; };
    if (ohneNote.length < r.rang.length) {
      // 08 G: ohne bekannten Preis keine Empfehlung
      if (!mitPreis) return "Für die passenden Modelle kennen wir gerade keinen Preis." + ende;
      // P1-03/P1-04 r3: Modelle mit Preis haben hier nie eine Note (sonst gäbe es eine Empfehlung); Grund nennen
      return "Für die Modelle mit Note kennen wir gerade keinen Preis, und die Modelle mit Preis liegen über deinem Budget und haben keine Note, weil "
        + grund(r.rang.filter(e => e.preis !== null)) + "." + ende;
    }
    const km = ohneNote.filter(e => e.art === "keine_merkmale").length;
    const note = km === 0 ? "Für keins der passenden Modelle reichen die Datenblattangaben für eine Note."
      : km === ohneNote.length ? "Für deine Angaben zählt gerade kein Merkmal in die Note."
      : "Keins der passenden Modelle hat eine Note: Bei einigen fehlen Datenblattwerte, bei den anderen zählt für deine Angaben kein Merkmal.";
    const preis = !mitPreis ? " Einen Preis kennen wir für keins."
      : mitPreis === r.rang.length ? " Alle liegen über deinem Budget."
      : " Die Modelle mit Preis liegen über deinem Budget, für die übrigen kennen wir keinen Preis.";
    return note + preis + ende;
  }

  /* Deine Angaben mit Fragetext (08 F): „Antwort“ allein (z. B. „Ja“) sagt ohne Frage nichts */
  function auswahlZeile(kat) {
    const zeilen = [];
    const wirksam = antwortenWirksam(kat);
    for (const f of kat.fragen) {
      const a = f.antworten.find(x => x.id === wirksam[f.id]);
      if (a && a.id !== "egal") zeilen.push([f.text, a.text]);
    }
    if (S.zustand.g) zeilen.push(["Größe", (GROESSEN.find(g => g.id === S.zustand.g) || {}).text]);
    if (S.zustand.ba) zeilen.push(["Bauart", stufeText(S.zustand.ba)]);
    if (!zeilen.length) return h("p", { class: "auswahl" }, ["Ohne Angaben zu deiner Nutzung bewertet."]);
    const liste = h("dl", { class: "angaben-liste" });
    for (const [frage, antwort] of zeilen) anhaengen(liste, [h("dt", { text: frage }), h("dd", { text: antwort })]);
    return h("section", { class: "angaben", "aria-labelledby": "angaben-titel" }, [
      h("h2", { id: "angaben-titel", class: "angaben-titel" }, ["Deine Angaben"]), liste]);
  }
  /* Glas-Hinweise: Lichtstreif nur, solange die Karte sichtbar ist (reduziert steht er, CSS) */
  function glasBeobachten(teil) {
    // G1-04: alte Karten immer abmelden, auch wenn keine neuen kommen
    if (S.glasBeobachter) S.glasBeobachter.disconnect();
    const karten = alleKnoten(teil).filter(k => k.classList && k.classList.contains("glas-hin"));
    if (!karten.length) return;
    if (!S.glasBeobachter && typeof IntersectionObserver === "function") {
      S.glasBeobachter = new IntersectionObserver(eintraege => {
        for (const x of eintraege) x.target.classList.toggle("is-sicht", x.isIntersecting);
      });
    }
    for (const k of karten) { if (S.glasBeobachter) S.glasBeobachter.observe(k); else k.classList.add("is-sicht"); }
  }

  Object.assign(F, { schirmErgebnis, reglerFelder, reglerSchluessel, reglerAnzeigen, fuelleErgebnis });
})(window.KBFinder);
