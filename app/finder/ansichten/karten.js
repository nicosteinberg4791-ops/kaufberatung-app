/* Karten: Notenskala, Note, Preis, Empfehlung, Tests anderer, Hinweise. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { datum, eur, h, link, modellName, note, prozent, varianteText } = F;
  const notenblatt = F.ruf("notenblatt");
  const vergleichSchalter = F.ruf("vergleichSchalter");

  /* D12/G1: Punktbahn 0–100 ohne Klassenbänder und ohne Kappung; die Spanne zeigt, wie unsicher eine Datenblatt-Note ist.
     opt.achse: Marken 0/50/100 darunter · opt.farbe: Vergleichsfarbe 1–3 (sonst Tinte)
     opt.rng: Spanne als eigene Zeile „Spanne a–b“ darunter (D38/A6 wie Ratgeber .rng; vorgelesen über aria-label) */
  function notenSkala(e, opt) {
    const o = opt || {};
    const n = prozent(e.note);
    // D32-03: Zeichnung, Beschreibung und Marke nutzen dieselben gerundeten Enden (spanneAngezeigt)
    const spanne = spanneAngezeigt(e);
    const beschr = "Note " + Math.round(n) + " von 100" + (spanne ? ", Spanne etwa " + spanne[0] + " bis " + spanne[1] : "");
    const bahn = h("div", { class: "skala-bahn" });
    if (spanne) bahn.appendChild(h("span", { class: "skala-spanne", style: "left:" + spanne[0] + "%;width:" + (spanne[1] - spanne[0]) + "%" }));
    bahn.appendChild(h("span", { class: "skala-punkt", style: "left:" + n + "%" }));
    return h("div", { class: "skala" + (o.farbe ? " farbe-" + o.farbe : ""), role: "img", "aria-label": (o.name ? o.name + ": " : "") + beschr },
      [bahn, o.rng && spanne ? h("p", { class: "skala-rng", "aria-hidden": "true", text: "Spanne " + spanne[0] + "–" + spanne[1] }) : null, o.achse ? achse() : null]);
  }
  function achse(klasse) {
    return h("div", { class: klasse || "skala-marken", "aria-hidden": "true" }, [0, 50, 100].map(x => h("span", { style: "left:" + x + "%", text: String(x) })));
  }
  /* Note mit Herkunft; die Rechnung ist eingeklappt (08 F) */
  function notenBlock(e) {
    if (e.note === null) return h("p", { class: "note-zeile marke" }, [e.art === "keine_merkmale" ? "Keine Note: kein Merkmal zählt" : "Keine Note: zu wenig Daten"]);
    const spanne = e.spanne ? " Die Zahl ist deshalb unsicher, etwa " + Math.round(Math.max(0, e.note - e.spanne)) + " bis " + Math.round(Math.min(100, e.note + e.spanne)) + "." : "";
    const erklaerung = e.art === "getestet"
      ? "Die Note mischt ein unabhängiges Testergebnis (60 %) mit den Datenblattwerten (40 %), gewichtet nach deinen Antworten."
      : "Die Punkte zählen die Ausstattung laut Hersteller (Datenblatt, EU-Label), gewichtet nach deinen Antworten. Wie gut Bild, Ton oder Saugen wirklich sind, steht in keinem Datenblatt." + spanne
        + " Belegt sind " + Math.round(prozent(e.abdeckung * 100)) + " % der Merkmale, die für dich zählen.";
    return h("div", { class: "note-block" }, [
      h("div", { class: "note-zeile" }, [
        h("p", { class: "note-zahl" }, [h("span", { class: "zahl", text: note(e.note) }), h("span", { class: "von" }, [" von 100"])]),
        h("p", { class: "marke" }, [e.art === "getestet" ? "mit unabhängigem Test" : "aus dem Datenblatt, kein Test"]),
      ]),
      notenSkala(e, { achse: true }),
      h("details", { class: "note-herkunft" }, [
        h("summary", { "data-fokus": "mehr-note" }, ["So kommt die Note zustande"]),
        h("p", { class: "hilfe" }, [erklaerung]),
      ]),
    ]);
  }

  function preisBlock(e, gross) {
    const p = e.modell.preis;
    if (!p) return h("div", { class: "preis" }, [h("p", { class: "preis-betrag leise-text" }, ["Preis unbekannt"])]);
    return h("div", { class: "preis" }, [
      h("p", { class: gross ? "preis-betrag" : "preis-betrag klein" }, [eur(p.eur)]),
      h("p", { class: "preis-quelle" }, ["bei " + p.haendler + ", Stand " + datum(p.stand)]),
    ]);
  }

  function empfehlungsKarte(kat, r) {
    const e = r.empfehlung, m = e.modell;
    const felder = Object.fromEntries(kat.felder.map(f => [f.id, f]));
    let kopfText = S.zustand.b ? "Passt am besten zu dir bis " + eur(S.zustand.b) : "Passt am besten zu dir";
    let warnung = null;
    if (r.status === "ueber_budget") {
      kopfText = "Im Budget passt nichts";
      warnung = "Das beste passende Modell kostet " + eur(e.preis) + ", also " + eur(Math.round(e.preis - S.zustand.b)) + " mehr als geplant.";
    } else if (r.status === "ohne_note") {
      kopfText = S.zustand.b ? "Im Budget bis " + eur(S.zustand.b) + ": Modell ohne Note" : "Passendes Modell ohne Note";
      warnung = (e.art === "keine_merkmale" ? "Für deine Angaben zählt gerade kein Merkmal in die Note." : "Für eine Note fehlen Datenblattwerte.") + " Das Modell erfüllt deine Angaben" + (e.unbelegt.length ? " soweit belegt" : "")
        + ", ist aber nicht mit anderen vergleichbar bewertet. Prüfe es vor dem Kauf.";
    } else if (r.status === "unbelegt") {
      warnung = "Nicht im Datenblatt belegt: " + e.unbelegt.map(u => (felder[u.feld] || { name: u.feld }).name).join(", ") + ". Prüfe das vor dem Kauf.";
    }
    const angebot = m.preis ? link(m.preis.url, "Zum Angebot", "knopf haupt") : null;
    if (angebot) angebot.setAttribute("aria-label", "Zum Angebot: " + modellName(m) + " bei " + m.preis.haendler + " (öffnet neues Fenster)");
    const variante = varianteText(m);
    // 08 F: Preis und Knopf oben, die Note darunter
    return h("article", { class: "karte empfehlung", "aria-labelledby": "empf-name" }, [
      h("p", { class: "karte-kopf" + (r.status === "ueber_budget" || r.status === "ohne_note" ? " warn" : "") }, [kopfText]),
      h("p", { class: "hersteller", text: m.hersteller }),
      h("h2", { id: "empf-name", class: "modell" }, [m.name]),
      variante ? h("p", { class: "variante", text: variante }) : null,
      h("div", { class: "kauf" }, [preisBlock(e, true), angebot]),
      warnung ? h("p", { class: "warnung" }, [warnung]) : null,
      notenBlock(e),
      notenblatt(e, kat, felder),
      testLinks(m),
      vergleichSchalter(m, "empf"),
    ]);
  }
  /* Testberichte anderer nur als Link (D13); die Datenprüfung lässt nur https-Links mit Titel durch */
  function testLinks(m) {
    const links = (m.tests || []).slice(0, 3).map(t => {
      const a = link(t.url, t.titel, "textlink");
      if (a) a.setAttribute("aria-label", t.titel + " (Testbericht, öffnet neues Fenster)");
      return a;
    }).filter(Boolean);
    if (!links.length) return null;
    return h("div", { class: "tests" }, [h("h3", null, ["Tests anderer"]), h("ul", null, links.map(a => h("li", null, [a])))]);
  }

  function hinweisKarte(art, ueberschrift, text, e) {
    const m = e.modell;
    const angebot = m.preis ? link(m.preis.url, "Zum Angebot", "knopf neben") : null;
    if (angebot) angebot.setAttribute("aria-label", "Zum Angebot: " + modellName(m) + " (öffnet neues Fenster)");
    return h("aside", { class: "karte hinweis glas-hin " + art, "aria-label": ueberschrift }, [
      h("p", { class: "hinweis-text", text }),
      h("p", { class: "hinweis-modell" }, [m.hersteller + " " + modellName(m) + ", " + note(e.note) + " Punkte, " + (e.preis !== null ? eur(e.preis) : "Preis unbekannt")]),
      h("div", { class: "hinweis-knoepfe" }, [angebot, vergleichSchalter(m, art)]),
    ]);
  }
  /* D32: angezeigte Spanne einer Note (gerundete Enden wie in notenSkala), sonst null */
  function spanneAngezeigt(e) {
    if (!e.spanne || e.note === null) return null;
    const n = prozent(e.note);
    return [Math.round(Math.max(0, n - e.spanne)), Math.round(Math.min(100, n + e.spanne))];
  }

  Object.assign(F, { notenSkala, achse, empfehlungsKarte, hinweisKarte, spanneAngezeigt });
})(window.KBFinder);
