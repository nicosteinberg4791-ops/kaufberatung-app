/* Methodikseite, Router-Ziel s=methodik (P0: Platzhalter, Inhalt und Menüeintrag in P2b, D25/D30). */
(function (F) {
  "use strict";
  const S = F.s;
  const { PFEIL_ZURUECK, h, katVon, symbol, titel } = F;
  const setze = F.ruf("setze");

  function schirmMethodik() {
    const kat = katVon(S.zustand.k);
    return h("section", { class: "schirm" }, [
      h("div", { class: "kopf" }, [h("button", { type: "button", class: "zurueck", on: { click: () => setze(kat ? { s: "ergebnis" } : { k: null, s: "budget" }, true) } },
        [symbol(PFEIL_ZURUECK, "sym klein"), kat ? "Zurück zum Ergebnis" : "Kategorien"])]),
      titel("So bewerten wir"),
    ]);
  }

  Object.assign(F, { schirmMethodik });
})(window.KBFinder);
