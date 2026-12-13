/* Methodikseite, Router-Ziel s=methodik (P2b, D25/D30, E-P2-3): erreichbar aus der Leiste und aus dem Notenblatt,
   ersetzt den Fuß-Hinweis „Wie wir bewerten“. Zahlen nur aus den geprüften Daten (KBBewertung.methodik, Regeln),
   nichts Erfundenes: Abschlag, Abdeckung, Spanne, Gleichstand, Preis nie in der Note, Gewichtsfassung und
   Grundgewichte je Kategorie, Testquelle je Kategorie (heute „keine Primärquelle hinterlegt“, F-3 a). */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, PFEIL_ZURUECK, anteilText, datum, h, katVon, link, symbol, titel } = F;
  const setze = F.ruf("setze");

  // Codex P2b-03 (r1, r2): Regelwerte in ihrer kürzesten exakten Dezimalform (ICU), sonst ließe sich die Note nicht nachrechnen.
  // Prozente durch Verschieben des Kommas im Dezimaltext, nicht durch × 100 (0.704 → „70,4“, 0.704000004 → „70,4000004“)
  // String(x) ist die kürzeste exakte Form; Exponentschreibweise (1e-21) wird ohne Stellengrenze aufgelöst (Codex P2b-03 r3)
  function dezimal(x) {
    const s = String(x), m = /^(-?)(\d)(?:\.(\d+))?e([+-]\d+)$/.exec(s);
    if (!m) return s;
    const ziffern = m[2] + (m[3] || ""), e = Number(m[4]);
    if (e < 0) return m[1] + "0." + "0".repeat(-e - 1) + ziffern;
    return m[1] + ziffern + "0".repeat(Math.max(0, e - ziffern.length + 1));
  }
  const zahl = x => dezimal(x).replace(".", ",");
  function prozent(x) {
    const [ganz, rest = ""] = dezimal(x).split(".");
    const b = rest.padEnd(2, "0");
    return (ganz + b.slice(0, 2)).replace(/^0+(?=\d)/, "") + (b.length > 2 ? "," + b.slice(2) : "");
  }

  function abschnitt(id, ueberschrift, kinder) {
    return h("section", { class: "glas-blatt methodik-teil", "aria-labelledby": id }, [h("h2", { id, class: "methodik-titel" }, [ueberschrift])].concat(kinder));
  }

  /* Testquelle der Kategorie nur als Link mit Stand (D13); fehlt sie, steht das ausdrücklich da (F-3 a) */
  function testquelle(t) {
    if (!t) return h("p", { class: "hilfe" }, ["Testquelle: keine Primärquelle hinterlegt."]);
    const a = link(t.url, t.name, "textlink"), m = link(t.methodik_url, "Methodik der Quelle", "textlink");
    return h("p", { class: "hilfe" }, ["Testquelle: ", a, " (Stand " + datum(t.stand) + ")", m ? ", " : null, m]);
  }

  function kategorieBlock(k, aktuell) {
    const fassung = k.fassung ? "Fassung " + k.fassung.nummer + " vom " + datum(k.fassung.stand) : "ohne Fassungsangabe";
    const liste = h("ul", { class: "gewichte-liste" }, k.grundgewichte.map(g => h("li", null, [
      h("span", { class: "gewichte-name", text: g.name }), h("span", { class: "gewichte-anteil", text: anteilText(g.anteil) })])));
    return h("details", { class: "gewichte-mehr", open: aktuell }, [
      h("summary", { "data-fokus": "gewichte-" + k.id }, [h("span", { text: k.name }), h("span", { class: "gewichte-fassung", text: fassung })]),
      h("p", { class: "hilfe" }, ["Grundgewichte ohne Antworten und ohne Regler, einzeln auf ganze Prozent gerundet:"]),
      liste,
      testquelle(k.testquelle),
    ]);
  }

  function schirmMethodik() {
    const kat = katVon(S.zustand.k);
    const m = B.methodik(S.daten);
    const a = m.abschlag;
    const db = S.daten.regeln.datenblatt_abschlag;
    const mischung = db.getestet && db.getestet.mischung;
    const mindest = prozent(a.abdeckung_mindest);
    const kats = m.kategorien.slice().sort((x, y) => (y.id === (kat && kat.id)) - (x.id === (kat && kat.id)));
    return h("section", { class: "schirm methodik" }, [
      h("div", { class: "kopf" }, [h("button", { type: "button", class: "zurueck", on: { click: () => setze(kat ? { s: "ergebnis" } : { k: null, s: "budget" }, true) } },
        [symbol(PFEIL_ZURUECK, "sym klein"), kat ? "Zurück zum Ergebnis" : "Kategorien"])]),
      titel("So bewerten wir"),
      h("p", { class: "lead" }, ["Die Punkte kommen aus Herstellerangaben: Datenblatt und EU-Energielabel. Es sind keine Testnoten."]),
      abschnitt("m-teilpunkte", "Teilpunkte und Gewichte", [
        h("p", null, ["Jedes Merkmal bekommt 0 bis 100 Teilpunkte. Deine Antworten und die Regler „Deine Prioritäten verschieben“ legen fest, wie stark es zählt. "
          + "Aus den Teilpunkten der belegten Merkmale entsteht ein gewichtetes Mittel, der Rohwert."]),
        h("p", null, ["Der Preis zählt nie in die Note."]),
      ]),
      abschnitt("m-abschlag", "Abschlag für Datenblatt-Noten", [
        h("p", null, ["Ein Datenblatt zeigt die Ausstattung, aber nicht, wie gut Bild, Ton oder Saugen wirklich sind. Deshalb ziehen wir Datenblatt-Noten zur Mitte hin und ziehen etwas ab:"]),
        h("p", { class: "formel" }, ["Note = " + zahl(a.anker) + " + (Rohwert − " + zahl(a.anker) + ") × " + zahl(a.faktor) + " − " + zahl(a.abzug) + " − Abdeckungsabzug"]),
        h("p", null, ["Abdeckung heißt: welcher Anteil der Gewichte, die für dich zählen, einen belegten Datenblattwert hat. Der Abdeckungsabzug ist (1 − Abdeckung) × " + zahl(a.abdeckung_punkte) + " Punkte. "
          + "Die Note bleibt zwischen 0 und 100. Unter " + mindest + " % Abdeckung gibt es keine Note („zu wenig Daten“)."]),
        h("p", null, ["Eine Datenblatt-Note ist unsicher. Die Spanne um den Punkt zeigt etwa ± " + zahl(a.spanne_plus_minus) + " Punkte."]),
      ]),
      abschnitt("m-reihenfolge", "Reihenfolge und Empfehlung", [
        h("p", null, ["Sortiert nach „Beste Note“, zählt die angezeigte, gerundete Note. Haben zwei Modelle dieselbe Punktzahl, steht das günstigere vorn."]),
        h("p", null, ["Empfohlen wird nur ein Modell mit bekanntem Preis. Preise sind ohne Gewähr. Wir nennen Händler und Datum der Abfrage; seitdem kann sich der Preis geändert haben."]),
      ]),
      abschnitt("m-getestet", "Was „getestet“ hieße", [
        h("p", null, [mischung
          ? "Eine Note „mit unabhängigem Test“ mischte ein Testergebnis (" + prozent(mischung.test) + " %) mit dem Rohwert aus dem Datenblatt (" + prozent(mischung.datenblatt_roh) + " %), ohne Abschlag. "
          : "Eine Note „mit unabhängigem Test“ mischte ein Testergebnis mit den Datenblattwerten. ",
        "Testberichte anderer verlinken wir nur; sie gehen nicht in die Punkte ein. Je Kategorie steht unten, ob eine Testquelle hinterlegt ist."]),
      ]),
      abschnitt("m-kategorien", "Gewichte je Kategorie", [
        h("p", null, ["Das Notenblatt der Empfehlung nennt die Gewichtsfassung. Ändern sich Gewichte, Kurven oder der Abschlag, bekommt die Kategorie eine neue Fassung."]),
      ].concat(kats.map(k => kategorieBlock(k, !!kat && k.id === kat.id)))),
    ]);
  }

  Object.assign(F, { schirmMethodik });
})(window.KBFinder);
