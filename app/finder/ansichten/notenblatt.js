/* Notenblatt der Empfehlung (D25). P0: Aufrufplatz notenblatt(), darin die Punkteherkunft aus finder.js unverändert;
   P2b füllt die drei Ebenen (Entwurf §9.8). */
(function (F) {
  "use strict";
  const { PRIO_OFFEN, anteilText, h, prozent, wertText } = F;

  /* G1: „Woher die Punkte kommen“: je wirksamem Merkmal (Beiträge und fehlende, nach Gewicht) Name, Anteil, Wert und
     Teilpunkte als Balken in Tinte; fehlende Werte gestrichelt. Die 5 schwersten offen, der Rest eingeklappt. */
  function punkteHerkunft(e, felder) {
    const zeilen = (e.beitraege || []).map(b => ({ feld: b.feld, gewicht: b.gewicht, tp: b.teilpunkte }))
      .concat((e.fehlend || []).map(f => ({ feld: f.feld, gewicht: f.gewicht, tp: null })))
      .sort((a, b) => b.gewicht - a.gewicht);
    if (!zeilen.length) return null;
    const zeile = z => {
      const f = felder[z.feld] || { name: z.feld, typ: "stufe" };
      const fehlt = z.tp === null;
      const tp = fehlt ? 0 : prozent(z.tp);
      return h("li", { class: "hz" + (fehlt ? " fehlt" : "") }, [
        h("p", { class: "hz-kopf" }, [h("span", { class: "hz-name", text: f.name }), h("span", { class: "hz-anteil", text: anteilText(z.gewicht) })]),
        // G1-02: fehlende Werte zählen nicht als 0 Teilpunkte (bewertung.js nimmt sie aus dem Mittel)
        h("div", { class: "hz-bahn", role: "img", "aria-label": fehlt ? "nicht angegeben" : Math.round(tp) + " von 100 Teilpunkten" },
          fehlt ? [] : [h("span", { class: "hz-balken", style: "width:" + tp + "%" })]),
        h("p", { class: "hz-fuss" }, [h("span", { class: "hz-wert", text: fehlt ? "nicht angegeben" : wertText(f, (e.modell.werte || {})[z.feld]) }),
          h("span", { class: "hz-punkte", "aria-hidden": "true", text: fehlt ? "–" : String(Math.round(tp)) })]),
      ]);
    };
    const offen = zeilen.slice(0, PRIO_OFFEN), rest = zeilen.slice(PRIO_OFFEN);
    return h("section", { class: "herkunft", "aria-labelledby": "herkunft-titel" }, [
      h("h3", { id: "herkunft-titel" }, ["Woher die Punkte kommen"]),
      h("ul", { class: "hz-liste" }, offen.map(zeile)),
      rest.length ? h("details", { class: "hz-mehr" }, [h("summary", { "data-fokus": "mehr-herkunft" }, ["Alle Merkmale (" + zeilen.length + ")"]), h("ul", { class: "hz-liste" }, rest.map(zeile))]) : null,
    ]);
  }

  /* Aufrufplatz für die Empfehlungskarte (Entwurf §9.8): P2b ruft hier KBBewertung.notenblatt(…) auf */
  function notenblatt(e, kat, felder) { return punkteHerkunft(e, felder); }

  Object.assign(F, { notenblatt });
})(window.KBFinder);
