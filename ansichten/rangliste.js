/* Rangliste mit Spitzengruppe und Gruppe „Noch nicht bewertbar“. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { SORTEN, eur, h, link, modellName, note } = F;
  const achse = F.ruf("achse");
  const mitPille = F.ruf("mitPille");
  const notenSkala = F.ruf("notenSkala");
  const setze = F.ruf("setze");
  const spanneAngezeigt = F.ruf("spanneAngezeigt");
  const vergleichSchalter = F.ruf("vergleichSchalter");
  const vergleichVoll = F.ruf("vergleichVoll");
  const zeichne = F.ruf("zeichne");

  function rangZeile(e, nr, r, felder) {
    const m = e.modell;
    const marken = [];
    if (e.note === null && e.art === "keine_merkmale") marken.push("kein Merkmal zählt in die Note");
    else if (e.note === null && e.fehlend && e.fehlend.length) marken.push("fehlt: " + e.fehlend.slice(0, 3).map(f => (felder[f.feld] || { name: f.feld }).name).join(", "));
    if (e.imBudget === false) marken.push("über Budget");
    if (e.imBudget === null && S.zustand.b) marken.push("Preis unbekannt");
    if (e.unbelegt.length) marken.push("nicht belegt: " + e.unbelegt.map(u => (felder[u.feld] || { name: u.feld }).name).join(", "));
    const angebot = m.preis ? link(m.preis.url, "Angebot", "textlink") : null;
    if (angebot) angebot.setAttribute("aria-label", "Angebot für " + modellName(m) + " (öffnet neues Fenster)");
    return h("li", { class: "rang-eintrag" + (nr === null ? " ohne-nr" : "") + (e === r.empfehlung ? " erste" : ""), "data-modell": m.id }, [
      nr === null ? null : h("span", { class: "rang-nr", "aria-hidden": "true", text: String(nr) }),
      h("div", { class: "rang-haupt" }, [
        h("p", { class: "rang-name" }, [h("span", { class: "hersteller-inline", text: m.hersteller + " " }), modellName(m)]),
        marken.length ? h("p", { class: "rang-marken", text: marken.join("; ") }) : null,
        // D32 (c): bei vollem Vergleich nur die gewählten Zeilen mit Knopf; der Hinweis steht einmal über der Liste
        h("div", { class: "rang-aktionen" }, [angebot, vergleichVoll() && S.zustand.v.indexOf(m.id) < 0 ? null : vergleichSchalter(m, "rang")]),
      ]),
      h("div", { class: "rang-werte" }, [
        e.note === null ? null : h("p", { class: "rang-note" }, [h("span", { class: "zahl", text: note(e.note) })]),
        h("p", { class: "rang-preis", text: e.preis !== null ? eur(e.preis) : "–" }),
      ]),
      e.note === null ? null : h("div", { class: "rang-bahn" }, [notenSkala(e, { name: modellName(m), rng: true })]),
    ]);
  }
  /* D29/D32: Spitzengruppe aus angezeigten Zahlen. mit = [{ e, w, sp }] (w gerundet, sp = [unten, oben] oder null).
     D29: weniger als 3 Punkte hinter dem Besten. D32 (nur Note): zur Gruppe gehört auch, wessen angezeigte Spanne
     die eines Besten erreicht (Enden berühren sich = Überlappung); ohne Spannen bleibt nur die 3-Punkte-Regel.
     wegenSpanne: Gruppe mit mehreren Modellen, bei der Spannen im Spiel sind → Grund „Spannen überlappen“. */
  function spitzengruppe(mit) {
    const best = Math.max(...mit.map(x => x.w));
    const unten = x => x.sp ? x.sp[0] : x.w, oben = x => x.sp ? x.sp[1] : x.w;
    const spitzeUnten = Math.min(...mit.filter(x => x.w === best).map(unten));
    const gruppe = mit.filter(x => best - x.w < 3 || oben(x) >= spitzeUnten);
    // Grund „Spannen überlappen“ nur, wenn er stimmt (D32-01): mindestens ein weiteres Gruppenmitglied erreicht mit seiner Spanne
    // (oder seinem Punkt in der Spanne eines Besten) die Spitze; die übrigen können über die 3-Punkte-Regel dazugehören.
    const spitzeMitSpanne = mit.some(x => x.w === best && x.sp);
    const ersterBester = gruppe.find(x => x.w === best);
    const ueber = x => x !== ersterBester && (x.sp || spitzeMitSpanne) && oben(x) >= spitzeUnten;
    const wegenSpanne = gruppe.some(ueber);
    // D32-R2-01: gemischt = einige nur über die 3-Punkte-Regel (Ranglistenzeile nennt dann beide Gründe)
    const gemischt = wegenSpanne && gruppe.some(x => x !== ersterBester && !ueber(x));
    return { best, gruppe, wegenSpanne, gemischt };
  }

  /* G1/D29/D32: Spitzengruppe der Rangliste wie die Note-Zeile im Vergleich (angezeigte Noten und Spannen).
     Allein vorn → „Vorn: X mit n Punkten vor Y.“; sonst die ganze Gruppe („Gleichauf vorn:“, wenn ein Modell zurückliegt),
     ab vier Modellen die drei ersten Namen und „n weitere“; Grund: Spannen überlappen bzw. weniger als 3 Punkte. Rangnummern bleiben (P1-01). */
  function vornZeile(bewertet) {
    if (bewertet.length < 2) return null;
    const mit = bewertet.map(e => ({ e, w: Math.round(e.note), sp: spanneAngezeigt(e) })).sort((a, b) => b.w - a.w);
    const { best, gruppe, wegenSpanne, gemischt } = spitzengruppe(mit);
    const n = x => x.e.modell.hersteller + " " + modellName(x.e.modell);
    if (gruppe.length === 1) {
      return h("p", { class: "rang-vorn" }, ["Vorn: " + n(mit[0]) + " mit " + (best - mit[1].w) + " Punkten vor " + n(mit[1]) + "."]);
    }
    const namen = gruppe.length > 3 ? gruppe.slice(0, 3).map(n).concat([(gruppe.length - 3) + " weitere"]) : gruppe.map(n);
    const liste = namen.slice(0, -1).join(", ") + " und " + namen[namen.length - 1];
    return h("p", { class: "rang-vorn gleichauf" }, [(gruppe.length < mit.length ? "Gleichauf vorn: " : "Gleichauf: ") + liste
      + (gemischt ? ". Ihre Spannen überlappen oder sie liegen weniger als 3 Punkte auseinander."
        : wegenSpanne ? ". Ihre Spannen überlappen, der Abstand ist also nicht sicher." : " liegen weniger als 3 Punkte auseinander.")]);
  }

  /* P1-04: Grund der Gruppe „Noch nicht bewertbar“ nur nennen, wenn er für die Modelle zutrifft */
  function offenText(offen) {
    const keine = offen.filter(e => e.art === "keine_merkmale").length;
    const ende = " Die Modelle passen zu deinen Antworten, stehen aber ohne Rang hier.";
    if (keine === offen.length) return "Für deine Angaben zählt gerade kein Merkmal in die Note." + ende;
    if (keine === 0) return "Für eine Note fehlen zu viele Datenblattwerte." + ende;
    return "Für eine Note fehlen zu viele Datenblattwerte, oder es zählt kein Merkmal in die Note." + ende;
  }

  function rangliste(kat, r) {
    const felder = Object.fromEntries(kat.felder.map(f => [f.id, f]));
    const imBudget = r.rang.filter(e => e.imBudget === true);
    const sonst = r.rang.filter(e => e.imBudget !== true);
    const zeigen = S.zustand.b && !S.teurereZeigen ? imBudget : r.rang;
    // 07 B10: Modelle ohne Note stehen in einer eigenen Gruppe ohne Rangnummer
    const bewertet = zeigen.filter(e => e.note !== null), offen = zeigen.filter(e => e.note === null);
    // 07 B15 / P1-01: Rang = Notenrang aus der angezeigten Zahl, unabhängig von der Sortierung
    // (gleiche angezeigte Note → gleicher Rang; Rang = 1 + Anzahl der Modelle mit höherer angezeigter Note)
    const nummern = bewertet.map(e => 1 + bewertet.filter(x => Math.round(x.note) > Math.round(e.note)).length);
    const sortierung = mitPille(h("div", { class: "segment", role: "radiogroup", "aria-label": "Sortieren nach" }, SORTEN.map(([id, text]) =>
      h("label", { class: "segment-wahl" }, [
        h("input", { type: "radio", name: "sortierung", value: id, checked: S.zustand.o === id, "data-fokus": "sort-" + id,
          on: { change: () => setze({ o: id }, false) } }),
        h("span", { text }),
      ]))), "sortierung");
    const teile = [
      h("div", { class: "rang-kopf" }, [h("h2", { id: "rang-titel" }, ["Alle passenden Modelle"]), sortierung]),
      vornZeile(bewertet),
      vergleichVoll() ? h("p", { class: "hilfe rang-voll" }, ["Vergleich voll – erst eins entfernen"]) : null,
      bewertet.length ? achse("rang-achse") : null,
      bewertet.length ? h("ol", { class: "rang" }, bewertet.map((e, i) => rangZeile(e, nummern[i], r, felder))) : null,
    ];
    if (offen.length) {
      teile.push(h("section", { class: "offen", "aria-labelledby": "offen-titel" }, [
        h("h3", { id: "offen-titel", class: "offen-titel" }, ["Noch nicht bewertbar (" + offen.length + ")"]),
        h("p", { class: "hilfe" }, [offenText(offen)]),
        h("ul", { class: "rang" }, offen.map(e => rangZeile(e, null, r, felder))),
      ]));
    }
    if (S.zustand.b && sonst.length) {
      teile.push(h("button", { type: "button", class: "knopf neben breit", "data-fokus": "teurer", "aria-expanded": S.teurereZeigen ? "true" : "false",
        on: { click: () => { S.teurereZeigen = !S.teurereZeigen; zeichne(); } } },
      [S.teurereZeigen ? "Nur Modelle im Budget zeigen" : "Auch teurere und ohne Preis zeigen (" + sonst.length + ")"]));
    }
    if (r.ausgeschlossen) {
      teile.push(h("p", { class: "hilfe" }, [r.ausgeschlossen + (r.ausgeschlossen === 1 ? " Modell passt" : " Modelle passen") + " nicht zu deinen Antworten und " + (r.ausgeschlossen === 1 ? "ist" : "sind") + " ausgeblendet."]));
    }
    return h("section", { class: "abschnitt", "aria-labelledby": "rang-titel" }, teile);
  }

  Object.assign(F, { spitzengruppe, rangliste });
})(window.KBFinder);
