/* Notenblatt der Empfehlung in drei Ebenen (P2b, D25/D30; Entwurf §4, §9.5, §9.8).
   Ebene 1: Zahl auf der Karte (karten.js, notenBlock). Ebene 2: je Merkmal Teilpunkte als Balken mit „zählt x %“
   (anteil aus KBBewertung.notenblatt, Summe 100), fehlende als „nicht angegeben“, und „Bei anderer Antwort“ (nur
   dieses Modell neu gerechnet, keine Rangaussage). Ebene 3: Wert mit Quelle (Titel als Link) und Lesedatum,
   Gewichtsfassung und Link zur Methodikseite. Alles aus der bewerteten Zeile, keine zweite Rechnung. */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, PRIO_OFFEN, anteilText, antwortenWirksam, datum, h, link, prioFaktoren, prozent, wertText } = F;
  const alsAdresse = F.ruf("alsAdresse");

  /* Ebene 2 und 3 je Merkmal; G1-02: fehlende Werte zählen nicht als 0 Teilpunkte */
  function merkmalZeile(z, felder) {
    const f = felder[z.feld] || { name: z.name, typ: "stufe", einheit: z.einheit };
    const fehlt = !z.belegt;
    const tp = fehlt ? 0 : prozent(z.teilpunkte);
    const quelle = !fehlt && z.beleg ? link(z.beleg.url, z.beleg.titel, "textlink") : null;
    if (quelle) quelle.setAttribute("aria-label", "Quelle für " + f.name + ": " + z.beleg.titel + " (öffnet neues Fenster)");
    return h("li", { class: "hz" + (fehlt ? " fehlt" : "") }, [
      h("p", { class: "hz-kopf" }, [h("span", { class: "hz-name", text: f.name }), h("span", { class: "hz-anteil", text: anteilText(z.anteil) })]),
      h("div", { class: "hz-bahn", role: "img", "aria-label": fehlt ? "nicht angegeben" : Math.round(tp) + " von 100 Teilpunkten" },
        fehlt ? [] : [h("span", { class: "hz-balken", style: "width:" + tp + "%" })]),
      h("p", { class: "hz-fuss" }, [h("span", { class: "hz-wert", text: fehlt ? "nicht angegeben" : wertText(f, z.wert) }),
        h("span", { class: "hz-punkte", "aria-hidden": "true", text: fehlt ? "–" : String(Math.round(tp)) })]),
      quelle ? h("p", { class: "hz-quelle" }, ["Quelle: ", quelle, z.beleg.gelesen ? ", gelesen am " + datum(z.beleg.gelesen) : null]) : null,
    ]);
  }

  /* „Bei anderer Antwort“: Note dieses Modells, wenn genau eine Antwort anders wäre (bewertung.js alternativen) */
  function andereZeile(a, jetzt) {
    const neu = a.anzeige === null ? (a.art === "keine_merkmale" ? "keine Note (kein Merkmal zählt)" : "keine Note (zu wenig Daten)")
      : a.anzeige + " Punkte";
    const alt = jetzt === null ? "keine Note" : jetzt + " Punkte";
    const zusatz = a.passt === "nein" ? " Das Modell passt dann aber nicht mehr zu allen deinen Angaben."
      : a.passt === "unbelegt" ? " Ob es dann alle deine Angaben erfüllt, steht nicht ganz im Datenblatt." : "";
    return h("li", null, [h("span", { class: "anders-frage", text: a.frage_text }), " „" + a.antwort_text + "“: ",
      h("strong", { text: neu }), " statt " + alt + "." + zusatz]);
  }

  function notenblatt(e, kat, felder) {
    const nb = B.notenblatt(kat, S.daten.regeln, e, antwortenWirksam(kat), prioFaktoren());
    if (!nb.merkmale.length) return null;
    const offen = nb.merkmale.slice(0, PRIO_OFFEN), rest = nb.merkmale.slice(PRIO_OFFEN);
    const fassung = nb.fassung ? "Gewichte: Fassung " + nb.fassung.nummer + " vom " + datum(nb.fassung.stand) : "Gewichte ohne Fassungsangabe";
    // Link mit Adresse (Router-Ziel s=methodik, Zustand bleibt): öffnen in neuem Tab und Zurück funktionieren
    const methodik = h("a", { href: alsAdresse(Object.assign({}, S.zustand, { s: "methodik" })), class: "textlink", "data-fokus": "zur-methodik" },
      ["So bewerten wir"]);
    return h("section", { class: "herkunft", "aria-labelledby": "herkunft-titel" }, [
      h("h3", { id: "herkunft-titel" }, ["Woher die Punkte kommen"]),
      h("p", { class: "hilfe hz-erklaerung" }, ["Balken: Teilpunkte von 0 bis 100 je Merkmal. „zählt x %“: so stark zählt das Merkmal für deine Angaben"
        + (nb.persoenlich ? " und deine Prioritäten." : ".")]),
      h("ul", { class: "hz-liste" }, offen.map(z => merkmalZeile(z, felder))),
      rest.length ? h("details", { class: "hz-mehr" }, [h("summary", { "data-fokus": "mehr-herkunft" }, ["Alle Merkmale (" + nb.merkmale.length + ")"]),
        h("ul", { class: "hz-liste" }, rest.map(z => merkmalZeile(z, felder)))]) : null,
      nb.alternativen.length ? h("div", { class: "anders" }, [
        h("h4", { class: "anders-titel" }, ["Bei anderer Antwort"]),
        h("ul", { class: "anders-liste" }, nb.alternativen.map(a => andereZeile(a, nb.anzeige))),
        h("p", { class: "hilfe" }, ["Nur dieses Modell neu gerechnet. Ob es dann noch vorn läge, hängt von den anderen Modellen ab."]),
      ]) : null,
      h("p", { class: "hz-methodik" }, [fassung + ". ", methodik]),
    ]);
  }

  Object.assign(F, { notenblatt });
})(window.KBFinder);
