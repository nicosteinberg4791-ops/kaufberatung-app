/* Vergleich: Umschaltknopf, Marken, Bahnen, Ablage unten. (P0: aus finder.js geteilt, Inhalt unverändert) */
(function (F) {
  "use strict";
  const S = F.s;
  const { B, anhaengen, anteilText, antwortenWirksam, eur, h, leeren, modellName, note, prozent, reduziert, wertText } = F;
  const achse = F.ruf("achse");
  const notenSkala = F.ruf("notenSkala");
  const setze = F.ruf("setze");
  const spanneAngezeigt = F.ruf("spanneAngezeigt");
  const spitzengruppe = F.ruf("spitzengruppe");

  function vergleichVoll() { return S.zustand.v.length >= 3; }

  /* G1: Umschaltknopf statt Kontrollkästchen (aria-pressed); voll: deaktiviert mit Grund (Karten; Rangliste: D32 c) */
  function vergleichSchalter(m, ort) {
    const an = S.zustand.v.indexOf(m.id) >= 0;
    const voll = !an && S.zustand.v.length >= 3;
    const id = "vgl-" + ort + "-" + m.id;
    const knopf = h("button", { type: "button", id, class: "vgl-knopf", "aria-pressed": an ? "true" : "false", disabled: voll, "data-fokus": id,
      on: { click: () => {
        const v = S.zustand.v.filter(x => x !== m.id);
        if (!an) v.push(m.id);
        setze({ v: v.slice(0, 3) }, false);
      } } }, [
        voll ? null : h("span", { class: "vgl-zeichen", "aria-hidden": "true", text: an ? "✓" : "＋" }),
        voll ? "Vergleich voll (3)" : an ? "Im Vergleich" : "Vergleichen",
        h("span", { class: "visuell-weg", text: ": " + modellName(m) }),
      ]);
    return knopf;
  }
  /* D29 (c): Marke je Vergleichszeile nach der Ratgeber-Regel, aus den angezeigten (gerundeten) Zahlen.
     Spitzengruppe = Modelle mit Wert, weniger als 3 Punkte hinter dem Besten.
     Allein vorn → „Vorn: X +n“ (n = Abstand zum Zweiten, also ab 3); alle gewählten Modelle in der Gruppe → „gleichauf“;
     sonst die Gruppe mit Namen: „Gleichauf vorn: A und B“, wenn ein Modell mit Wert zurückliegt, sonst „Gleichauf: A und B“. */
  /* D32: spanne(e) liefert die angezeigte Spanne (nur Note-Zeile), sonst gilt nur die 3-Punkte-Regel; Vorsprung als „+n Punkte“. */
  function spitzenMarke(gewaehlt, wert, spanne) {
    const mit = gewaehlt.map(e => ({ e, w: wert(e), sp: spanne ? spanne(e) : null })).filter(x => x.w !== null);
    if (mit.length < 2) return { marke: null, vorneId: null };
    const { best, gruppe, wegenSpanne } = spitzengruppe(mit);
    if (gruppe.length === 1) {
      const zweit = Math.max(...mit.filter(x => x !== gruppe[0]).map(x => x.w));
      return { marke: h("span", { class: "vgl-marke vorn" }, ["Vorn: " + modellName(gruppe[0].e.modell) + " +" + (best - zweit) + " Punkte"]),
        vorneId: gruppe[0].e.modell.id };
    }
    const grund = wegenSpanne ? " (Spannen überlappen)" : "";
    if (gruppe.length === gewaehlt.length) return { marke: h("span", { class: "vgl-marke gleichauf" }, ["gleichauf" + grund]), vorneId: null };
    const namen = gruppe.map(x => modellName(x.e.modell));
    const liste = namen.slice(0, -1).join(", ") + " und " + namen[namen.length - 1];
    return { marke: h("span", { class: "vgl-marke" }, [(mit.length > gruppe.length ? "Gleichauf vorn: " : "Gleichauf: ") + liste + grund]), vorneId: null };
  }

  /* G1: Vergleich als Bahnen. Farbe je Platz in der Auswahl (farbe-1..3, nur Punkte und Spannen), Name immer als Text.
     Marke je Zeile (Note und jedes zählende Merkmal) nach spitzenMarke. */
  function vergleich(kat, r, prio) {
    const gewaehlt = S.zustand.v.map(id => r.rang.find(e => e.modell.id === id)).filter(Boolean);
    const abschnitt = h("section", { class: "abschnitt", id: "vergleich", "aria-labelledby": "vgl-titel" }, [
      h("h2", { id: "vgl-titel", tabindex: "-1" }, ["Vergleich"]),
    ]);
    if (gewaehlt.length < 2) {
      abschnitt.appendChild(h("p", { class: "hilfe" }, ["Tippe bei bis zu drei Modellen auf „Vergleichen“, dann stehen sie hier untereinander."]));
      return abschnitt;
    }
    const farbe = e => S.zustand.v.indexOf(e.modell.id) + 1;
    const gew = B.gewichte(kat, antwortenWirksam(kat), prio);
    const reihen = kat.felder.slice().sort((a, b) => (gew[b.id] || 0) - (gew[a.id] || 0));
    const spalten = "spalten-" + gewaehlt.length;
    const kopfzeile = h("div", { class: "vgl-reihe vgl-modelle " + spalten }, gewaehlt.map(e => h("div", { class: "vgl-zelle farbe-" + farbe(e) }, [
      h("p", { class: "vgl-name" }, [h("span", { class: "vgl-farbe", "aria-hidden": "true" }), e.modell.hersteller + " " + modellName(e.modell)]),
      h("p", { class: "vgl-note" }, [h("span", { class: "zahl", text: note(e.note) }), e.note === null ? " keine Note" : " Punkte"]),
      h("p", { class: "vgl-preis", text: e.preis !== null ? eur(e.preis) : "Preis unbekannt" }),
    ])));
    // Gesamtnote je Modell als Punktbahn mit Spanne; Marke wie bei den Merkmalen (D29)
    const notenSpitze = spitzenMarke(gewaehlt, e => e.note === null ? null : Math.round(e.note), spanneAngezeigt);
    const gesamt = h("div", { class: "vgl-block vgl-gesamt" }, [
      h("p", { class: "vgl-feld" }, [h("span", { class: "vgl-feld-name", text: "Note" }), notenSpitze.marke]),
      h("div", { class: "vgl-bahnen" }, gewaehlt.map(e => {
        const vorn = notenSpitze.vorneId === e.modell.id;
        // Codex D38-09: Spanne als eigene Zeile über die ganze Bahn, sonst ragt sie bei 375 px und großer Schrift aus der Mittelspalte
        const sp = e.note === null ? null : spanneAngezeigt(e);
        return h("div", { class: "vgl-bahn farbe-" + farbe(e) + (vorn ? " vorn" : "") }, [
          h("span", { class: "vgl-bahn-name", text: modellName(e.modell) }),
          e.note === null ? h("span", { class: "vgl-spur leer", "aria-hidden": "true" }) : notenSkala(e, { farbe: farbe(e), name: modellName(e.modell) }),
          h("span", { class: "vgl-bahn-wert" }, [e.note === null ? "keine Note" : note(e.note),
            vorn ? h("span", { class: "visuell-weg", text: " (vorn)" }) : null]),
          sp ? h("p", { class: "skala-rng vgl-rng", "aria-hidden": "true", text: "Spanne " + sp[0] + "–" + sp[1] }) : null,
        ]);
      })),
      // Achse als eigene Zeile im Raster der Bahnen: steht immer genau unter der Mittelspalte, auch wenn diese schrumpft
      h("div", { class: "vgl-bahn vgl-achse-zeile", "aria-hidden": "true" }, [h("span"), achse("rang-achse vgl-achse"), h("span")]),
    ]);
    const bloecke = reihen.map(f => {
      const zaehlt = gew[f.id] > 0;
      // G1-03: „Vorn/gleichauf“ aus den angezeigten (gerundeten) Teilpunkten, wie in der Rangliste
      const tpVon = e => { const t = (e.modell.teilpunkte || {})[f.id]; return typeof t === "number" && isFinite(t) ? Math.round(prozent(t)) : null; };
      const { marke, vorneId } = zaehlt ? spitzenMarke(gewaehlt, tpVon) : { marke: null, vorneId: null };
      return h("div", { class: "vgl-block" }, [
        h("p", { class: "vgl-feld" }, [
          h("span", { class: "vgl-feld-name", text: f.name }),
          h("span", { class: "vgl-feld-anteil", text: f.gewicht === 0 ? "Filter, zählt nicht in die Note" : anteilText(gew[f.id]) }),
          marke,
        ]),
        h("div", { class: "vgl-bahnen" }, gewaehlt.map(e => {
          const w = e.modell.werte[f.id];
          const tp = tpVon(e);
          const vorn = vorneId === e.modell.id;
          const mitPunkt = zaehlt && tp !== null;
          return h("div", { class: "vgl-bahn farbe-" + farbe(e) + (vorn ? " vorn" : "") + (w === undefined ? " fehlt" : "") }, [
            h("span", { class: "vgl-bahn-name", text: modellName(e.modell) }),
            h("span", { class: "vgl-spur" + (mitPunkt ? "" : " leer"), "aria-hidden": "true" },
              mitPunkt ? [h("span", { class: "vgl-punkt", style: "left:" + prozent(tp) + "%" })] : []),
            h("span", { class: "vgl-bahn-wert" }, [wertText(f, w),
              mitPunkt ? h("span", { class: "visuell-weg", text: ", " + Math.round(prozent(tp)) + " von 100 Teilpunkten" }) : null,
              vorn ? h("span", { class: "visuell-weg", text: " (vorn)" }) : null]),
          ]);
        })),
      ]);
    });
    abschnitt.appendChild(h("div", { class: "vgl-tabelle" }, [kopfzeile, gesamt].concat(bloecke)));
    abschnitt.appendChild(h("p", { class: "hilfe" }, ["Punkt auf der Bahn: Teilpunkte von 0 bis 100 im Merkmal. Die Marke rechnet mit den angezeigten Zahlen. „Vorn“ steht bei mindestens 3 Punkten Vorsprung vor allen anderen Modellen mit Wert. "
      + "Liegen mehrere höchstens 2 Punkte hinter dem Besten, stehen sie gemeinsam vorn: „gleichauf“, wenn alle gewählten Modelle dazugehören, "
      + "„Gleichauf vorn“ mit Namen, wenn ein weiteres Modell zurückliegt, und „Gleichauf“ mit Namen, wenn den übrigen der Wert fehlt. "
      + "Bei der Note zählen zusätzlich die Spannen (der helle Bereich um den Punkt): Reicht die Spanne (oder der Punkt) eines Modells bis an die Spanne (oder den Punkt) des Besten, "
      + "steht es mit vorn, auch wenn es weiter zurückliegt, und die Marke trägt den Zusatz „Spannen überlappen“. Schon wenn sich die beiden Enden berühren, zählt das. "
      + "„Vorn“ steht bei der Note also nur, wenn keine andere Spanne die des Besten erreicht. "
      + "Die Merkmale stehen in der Reihenfolge, wie stark sie für dich zählen."]));
    return abschnitt;
  }

  /* Ablage unten: wie viele Modelle zum Vergleich gewählt sind */
  function zeichneAblage(kat) {
    const ablage = document.getElementById("ablage");
    if (!ablage) return;
    leeren(ablage);
    const zeigen = !!(kat && S.zustand.v.length);
    // 07 B12: unten Platz in Höhe der Ablage lassen, damit sie keinen Inhalt verdeckt
    if (document.body && document.body.classList && document.body.classList.toggle) document.body.classList.toggle("mit-ablage", zeigen);
    if (!zeigen) { ablage.hidden = true; return; }
    ablage.hidden = false;
    anhaengen(ablage, [
      h("p", { class: "ablage-text" }, [S.zustand.v.length + " von 3 gewählt"]),
      h("button", { type: "button", class: "knopf neben", on: { click: () => setze({ v: [] }, false) } }, ["Leeren"]),
      h("button", { type: "button", class: "knopf haupt", disabled: S.zustand.v.length < 2, on: { click: () => {
        const z = document.getElementById("vgl-titel");
        if (z) { if (z.scrollIntoView) z.scrollIntoView({ behavior: reduziert() ? "auto" : "smooth", block: "start" }); z.focus({ preventScroll: true }); }
      } } }, ["Vergleichen"]),
    ]);
  }

  Object.assign(F, { vergleichVoll, vergleichSchalter, vergleich, zeichneAblage });
})(window.KBFinder);
