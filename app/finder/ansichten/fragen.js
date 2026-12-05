/* Schirm Fragen. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { antwortenWirksam, h, kopf, titel } = F;
  const mitPille = F.ruf("mitPille");
  const setze = F.ruf("setze");

  /* ---------- Schirm 3: Fragen ---------- */
  function schirmFragen(kat) {
    const wirksam = antwortenWirksam(kat);
    const fragen = kat.fragen.map(f => {
      const name = "frage-" + f.id;
      const hatEgal = f.antworten.some(x => x.id === "egal");
      const optionen = (hatEgal ? [] : [{ id: "", text: "Egal / weiß nicht" }]).concat(f.antworten.map(a => ({ id: a.id, text: a.text })));
      return h("fieldset", { class: "frage glas-blatt" }, [
        h("legend", null, [f.text]),
        mitPille(h("div", { class: "optionen" }, optionen.map(o => {
          const oid = name + "-" + (o.id || "egal");
          const an = (wirksam[f.id] || "") === o.id;
          return h("label", { class: "option", for: oid }, [
            h("input", { type: "radio", id: oid, name, value: o.id, checked: an, "data-fokus": oid,
              on: { change: () => {
                const a = Object.assign({}, S.zustand.a);
                if (o.id && o.id !== "egal") a[f.id] = o.id; else delete a[f.id];
                setze({ a }, false);
              } } }),
            h("span", { text: o.text }),
          ]);
        })), name),
      ]);
    });
    return h("section", { class: "schirm" }, [
      kopf(kat, "fragen"),
      titel("Noch " + (kat.fragen.length === 1 ? "eine kurze Frage" : kat.fragen.length + " kurze Fragen")),
      h("p", { class: "lead" }, ["Jede Antwort verschiebt, was zählt. Was du nicht weißt, lässt du auf „egal“."]),
    ].concat(fragen, [h("div", { class: "weiter" }, [
      h("button", { type: "button", class: "knopf haupt", on: { click: () => setze({ s: "ergebnis" }, true) } }, ["Ergebnis zeigen"]),
    ])]));
  }

  Object.assign(F, { schirmFragen });
})(window.KBFinder);
