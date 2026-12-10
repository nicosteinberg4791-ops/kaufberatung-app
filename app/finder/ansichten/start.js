/* Startschirm (Kategorien in Gruppen) und leere Kategorie. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { PFEIL_ZURUECK, h, katVon, leererZustand, symbol, titel } = F;
  const setze = F.ruf("setze");

  /* Kategorien in Gruppen, mit eigenen Strichsymbolen (24er-Raster, nur Pfade, currentColor) */
  const GRUPPEN = [
    ["Wohnzimmer", ["fernseher", "soundbar"]],
    ["Küche", ["airfryer", "kuechenmaschine", "kuechenmaschine_kochen", "kuehlschrank", "geschirrspueler"]],
    ["Haushalt", ["akkusauger", "saugroboter", "waschmaschine", "trockner"]],
    ["Unterwegs", ["smartphone", "tablet", "laptop", "kopfhoerer_inear", "kopfhoerer_overear"]],
  ];
  const KASTEN = "M6 2.5h12a1.5 1.5 0 0 1 1.5 1.5v16a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 20V4A1.5 1.5 0 0 1 6 2.5z";
  const SYMBOLE = {
    fernseher: ["M3.5 4.5h17a1.5 1.5 0 0 1 1.5 1.5v9.5a1.5 1.5 0 0 1-1.5 1.5h-17A1.5 1.5 0 0 1 2 15.5V6a1.5 1.5 0 0 1 1.5-1.5z", "M8 20.5h8", "M12 17v3.5"],
    soundbar: ["M3.5 9h17a1.5 1.5 0 0 1 1.5 1.5v3a1.5 1.5 0 0 1-1.5 1.5h-17A1.5 1.5 0 0 1 2 13.5v-3A1.5 1.5 0 0 1 3.5 9z", "M7 12h.01", "M12 12h.01", "M17 12h.01", "M6 18.5h12"],
    airfryer: ["M7 3.5h10a2.5 2.5 0 0 1 2.5 2.5v12a2.5 2.5 0 0 1-2.5 2.5H7A2.5 2.5 0 0 1 4.5 18V6A2.5 2.5 0 0 1 7 3.5z", "M4.5 10h15", "M9.5 14.5h5", "M8.5 6.8h.01"],
    kuechenmaschine: ["M4.5 20.5h15", "M6.5 20.5V6a2.5 2.5 0 0 1 2.5-2.5h8a2.5 2.5 0 0 1 2.5 2.5v2.5h-13", "M9.5 12h9l-1.2 5.5h-6.6z", "M14 8.5V12"],
    kuechenmaschine_kochen: ["M4.5 20.5h15", "M6.5 9.5h11", "M7.5 9.5l1 8h7l1-8", "M10.5 7h3", "M10 3.5c-.6.8.6 1.4 0 2.2", "M14 3.5c-.6.8.6 1.4 0 2.2"],
    kuehlschrank: [KASTEN, "M4.5 9h15", "M8 5v2", "M8 11.5v3.5"],
    geschirrspueler: [KASTEN, "M4.5 7h15", "M7.5 4.8h3", "M7.5 12.5h9", "M7.5 16.5h9", "M9.5 12.5v4", "M14.5 12.5v4"],
    akkusauger: ["M15.5 2.5l-4.2 14.5", "M6 17h7.5a2 2 0 0 1 2 2v1.5H6a1 1 0 0 1-1-1V18a1 1 0 0 1 1-1z", "M13.6 6.6l2.9 1v3.2l-3.8-.3"],
    saugroboter: ["M12 3a9 9 0 1 1 0 18a9 9 0 1 1 0-18z", "M8 8.5h8", "M12 12.5a2.2 2.2 0 1 1 0 4.4a2.2 2.2 0 1 1 0-4.4z"],
    waschmaschine: [KASTEN, "M4.5 7h15", "M7.5 4.8h2", "M12 10a4.5 4.5 0 1 1 0 9a4.5 4.5 0 1 1 0-9z", "M10 15.2c.8-.8 1.6.8 2.4 0s1.6-.8 1.6-.8"],
    trockner: [KASTEN, "M4.5 7h15", "M7.5 4.8h2", "M12 10a4.5 4.5 0 1 1 0 9a4.5 4.5 0 1 1 0-9z", "M10.4 13.2c-.6.9.6 1.6 0 2.6", "M13.6 13.2c-.6.9.6 1.6 0 2.6"],
    smartphone: ["M8 2.5h8A1.5 1.5 0 0 1 17.5 4v16a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 20V4A1.5 1.5 0 0 1 8 2.5z", "M11 18.5h2"],
    tablet: ["M5 3h14a1.5 1.5 0 0 1 1.5 1.5v15A1.5 1.5 0 0 1 19 21H5a1.5 1.5 0 0 1-1.5-1.5v-15A1.5 1.5 0 0 1 5 3z", "M11 18h2"],
    laptop: ["M5 5h14a1 1 0 0 1 1 1v9.5H4V6a1 1 0 0 1 1-1z", "M2 18.5h20", "M4 15.5l-2 3", "M20 15.5l2 3"],
    kopfhoerer_inear: ["M8.5 5.5a3.2 3.2 0 1 0 0 6.4", "M8.5 11.9V19", "M15.5 5.5a3.2 3.2 0 1 1 0 6.4", "M15.5 11.9V19"],
    kopfhoerer_overear: ["M4 15v-3a8 8 0 0 1 16 0v3", "M4 14h3v6.5H5a1 1 0 0 1-1-1z", "M20 14h-3v6.5h2a1 1 0 0 0 1-1z"],
  };
  /* ---------- Schirm 1: Kategorie ---------- */
  function schirmKategorien() {
    const teile = [
      titel("Was suchst du?"),
      h("p", { class: "lead" }, ["Kategorie antippen, Budget nennen, ein paar Fragen beantworten. Dann siehst du, welches Modell für dich am besten passt."]),
    ];
    const bekannt = new Set();
    for (const [gruppe, ids] of GRUPPEN) {
      const kats = ids.map(katVon).filter(Boolean);
      if (!kats.length) continue;
      kats.forEach(k => bekannt.add(k.id));
      teile.push(kachelGruppe(gruppe, kats));
    }
    const rest = S.daten.kategorien.filter(k => !bekannt.has(k.id));
    if (rest.length) teile.push(kachelGruppe("Weitere", rest));
    return h("section", { class: "schirm" }, teile);
  }
  function kachelGruppe(name, kats) {
    const gid = "gruppe-" + name.toLowerCase().replace(/[^a-z]/g, "");
    return h("section", { class: "gruppe", "aria-labelledby": gid }, [
      h("h2", { id: gid, class: "gruppe-name" }, [name]),
      h("ul", { class: "kacheln" }, kats.map(k => {
        const n = k.modelle.length;
        return h("li", null, [h("button", { type: "button", class: "kachel" + (n ? "" : " leer"),
          on: { click: () => { S.teurereZeigen = false; setze(Object.assign(leererZustand(), { k: k.id }), true); } } }, [
          symbol(SYMBOLE[k.id] || SYMBOLE.tablet, "sym kachel-sym"),
          h("span", { class: "kachel-name", text: k.name }),
          h("span", { class: "kachel-zahl", text: n ? n + (n === 1 ? " Modell" : " Modelle") : "bald" }),
        ])]);
      })),
    ]);
  }

  /* ---------- Leere Kategorie ---------- */
  function schirmLeer(kat) {
    return h("section", { class: "schirm" }, [
      h("div", { class: "kopf" }, [h("button", { type: "button", class: "zurueck", on: { click: () => setze({ k: null }, true) } },
        [symbol(PFEIL_ZURUECK, "sym klein"), "Kategorien"])]),
      titel(kat.name),
      h("div", { class: "karte leise" }, [
        h("p", { class: "gross" }, ["Hier kommen bald Modelle."]),
        h("p", null, ["Wir tragen gerade Datenblätter zusammen. Bis dahin hilft der ausführliche Ratgeber."]),
        h("a", { href: "ratgeber.html", class: "knopf neben" }, ["Zum Ratgeber"]),
      ]),
    ]);
  }

  Object.assign(F, { schirmKategorien, schirmLeer });
})(window.KBFinder);
