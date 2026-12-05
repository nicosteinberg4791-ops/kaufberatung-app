/* Schirm Budget, Größe, Bauart; Budgetfeld und Schnellwahl auch im Ergebnis. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, GROESSEN, bauartWerte, chip, eur, h, katVon, kopf, stufeText, titel } = F;
  const alsAdresse = F.ruf("alsAdresse");
  const fuelleErgebnis = F.ruf("fuelleErgebnis");
  const istPille = F.ruf("istPille");
  const mitPille = F.ruf("mitPille");
  const pillenMerken = F.ruf("pillenMerken");
  const pillenSetzen = F.ruf("pillenSetzen");
  const setze = F.ruf("setze");

  /* ---------- Schirm 2: Budget, Größe, Bauart ---------- */
  function budgetFeld(kat, sofort) {
    const id = "budget-" + kat.id + (sofort ? "-oben" : "");
    const eingabe = h("input", {
      id, type: "number", inputmode: "numeric", min: "1", max: "100000", step: "1", class: "budget-zahl",
      placeholder: "egal", value: S.zustand.b ? String(S.zustand.b) : null, "aria-describedby": sofort ? null : id + "-hilfe", "data-fokus": "budget",
      on: { input: e => {
        const v = Number(e.target.value);
        budgetSetzen(e.target.value !== "" && isFinite(v) && v >= 1 ? Math.min(100000, Math.round(v)) : null, e.target);
      } },
    });
    S.budgetTeile.push(eingabe);
    return h("div", { class: "budget-zeile" }, [
      h("label", { for: id, class: sofort ? "budget-label klein" : "budget-label visuell-weg" }, ["Höchstens"]),
      h("span", { class: "budget-box" }, [eingabe, h("span", { class: "euro", "aria-hidden": "true" }, ["€"])]),
    ]);
  }
  function budgetChips(kat, sofort) {
    const stufen = B.budgetStufen(kat.modelle);
    const auswahl = mitPille(h("div", { class: sofort ? "chips kompakt" : "chips", role: "group", "aria-label": "Schnellwahl Budget" },
      stufen.map(s => chip("bis " + eur(s), S.zustand.b === s, () => budgetSetzen(s, null), { "data-budget": String(s), "data-fokus": "chip-b" + s }))
        .concat([chip("Egal", !S.zustand.b, () => budgetSetzen(null, null), { "data-budget": "egal", "data-fokus": "chip-egal" })])), "budget");
    S.budgetTeile.push(auswahl);
    return auswahl;
  }
  /* Budget ändern, ohne Eingabefeld und Schnellwahl neu zu bauen (Fokus und Schreibmarke bleiben) */
  function budgetSetzen(b, quelle) {
    S.zustand = Object.assign({}, S.zustand, { b });
    try { history.replaceState(null, "", alsAdresse(S.zustand)); } catch (e) { /* ohne Verlauf */ }
    budgetAnzeigen(b, quelle);
    const kat = katVon(S.zustand.k);
    const koerper = document.getElementById("ergebnis-koerper");
    if (kat && koerper && S.zustand.s === "ergebnis") fuelleErgebnis(kat, koerper);
  }
  /* Eingabefeld (außer der gerade tippenden Quelle) und Schnellwahl auf Budget b setzen */
  function budgetAnzeigen(b, quelle) {
    const gruppen = S.budgetTeile.filter(t => t.tagName !== "INPUT");
    pillenMerken(gruppen);   // Schnellwahl bleibt stehen: dieselbe Pille gleitet
    for (const t of S.budgetTeile) {
      if (t.tagName === "INPUT") { if (t !== quelle) t.value = b ? String(b) : ""; continue; }
      for (const c of Array.from(t.childNodes)) {
        if (istPille(c)) continue;
        const w = c.getAttribute("data-budget");
        c.setAttribute("aria-pressed", (w === "egal" ? !b : w === String(b)) ? "true" : "false");
      }
    }
    pillenSetzen(gruppen, true);
  }
  function schirmBudget(kat) {
    const teile = [
      kopf(kat, "budget"),
      titel("Wie viel möchtest du höchstens ausgeben?"),
      // Look-Angleichung 01.12.2026: jede Frage steht in einem Glasblatt wie die Einstiegsfragen im Ratgeber
      h("div", { class: "glas-blatt budget-blatt" }, [
        budgetFeld(kat, false),
        h("p", { id: "budget-" + kat.id + "-hilfe", class: "hilfe" }, ["Betrag in Euro eintippen oder unten wählen. Leer lassen heißt: egal."]),
        budgetChips(kat, false),
      ]),
    ];
    if (kat.id === "fernseher") {
      teile.push(h("fieldset", { class: "frage glas-blatt" }, [
        h("legend", null, ["Welche Größe soll er haben?"]),
        mitPille(h("div", { class: "chips" }, [chip("Egal", !S.zustand.g, () => setze({ g: null }, false), { "data-fokus": "g-egal" })]
          .concat(GROESSEN.map(g => chip(g.text, S.zustand.g === g.id, () => setze({ g: g.id }, false), { "data-fokus": "g-" + g.id })))), "groesse"),
      ]));
    }
    const bauarten = bauartWerte(kat);
    if (bauarten.length > 1) {
      teile.push(h("fieldset", { class: "frage glas-blatt" }, [
        h("legend", null, ["Welche Bauart?"]),
        mitPille(h("div", { class: "chips" }, [chip("Egal", !S.zustand.ba, () => setze({ ba: null }, false), { "data-fokus": "ba-egal" })]
          .concat(bauarten.map(b => chip(stufeText(b), S.zustand.ba === b, () => setze({ ba: b }, false), { "data-fokus": "ba-" + b })))), "bauart"),
      ]));
    }
    teile.push(h("div", { class: "weiter" }, [
      h("button", { type: "button", class: "knopf haupt", on: { click: () => setze({ s: kat.fragen.length ? "fragen" : "ergebnis" }, true) } },
        [kat.fragen.length ? "Weiter zu den Fragen" : "Ergebnis zeigen"]),
    ]));
    return h("section", { class: "schirm" }, teile);
  }

  Object.assign(F, { budgetFeld, budgetChips, budgetAnzeigen, schirmBudget });
})(window.KBFinder);
