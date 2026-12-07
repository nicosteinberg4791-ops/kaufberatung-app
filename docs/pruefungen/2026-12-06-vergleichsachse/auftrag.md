# Prüfauftrag: Vergleichsachse bei großer Schrift

**Ziel:** Im Finder-Vergleich läuft die Achse „0 50 100“ bei schmaler Breite oder großer Grundschrift nicht mehr zusammen, ohne das Bild bei 375 px/16 px und auf dem Desktop zu ändern.

**Prüfgegenstand:** Diff ab Basis 620f953 (ein Commit).

## Fertigkriterien

- `node --test tests/test_finder_dom.mjs` → alle grün, darunter der Test „Vergleichsachse: …“.
- Test „Vergleichsachse“ wird rot, wenn `app/finder/finder.css` oder `app/finder/ansichten/vergleich.js` auf 620f953 zurückgesetzt wird.
- Die Achse ist eine eigene Rasterzeile (`.vgl-bahn.vgl-achse-zeile`) und steht in jedem Layout genau unter der Bahnspalte.
- Ist der Vergleichsblock schmaler als 19,5rem, steht der Name über der Bahn; Bahn und Wert teilen sich die Breite.

## Betroffene Dateien

- `app/finder/finder.css` (Abschnitt `.vgl-bahn` bis `@container`, etwa Z. 505–535)
- `app/finder/ansichten/vergleich.js` (Gesamtblock, etwa Z. 86–90)
- `tests/test_finder_dom.mjs` (letzter Test)

## Selbstprüfung

- DOM-Tests 69/69 grün; beide Mutanten (CSS alt, JS alt) rot.
- Browser (gebaute App, Service Worker abgemeldet), alle 16 Kategorien mit drei Modellen: Bei 375 px/16 px ist die Bahn 91 px breit wie vorher, bei 375 px/20 px 179 px (vorher 39 px). Die Marken überlappen nicht, die Achse ist bündig mit der Bahn, kein waagrechter Überlauf. Bei 320 px/16 px ist die Achse 150 px breit. Desktop 1024 px: Spalten 176/436/144 px wie vorher. Konsole ohne Fehler.

## Bekannte Grenzen

- Browser ohne Container-Abfragen (vor Chrome 105 / Safari 16) behalten das alte Dreispaltenbild.
- Es wurde kein echtes Android-Gerät geprüft.

## Prüffragen

1. Kann die Achse in irgendeinem Zustand (Modell ohne Note = `.vgl-spur.leer`, eine bis drei Modelle, Breitregel ab 48rem zusammen mit der Container-Abfrage) gegen die Bahn verrutschen?
2. Hat `container-type: inline-size` auf `.vgl-block` Nebenwirkungen (Breitenberechnung, Bewegungs- oder FLIP-Code, Hochkontrastregeln)?
3. Wird die leere Achsenzeile vorgelesen, oder stört sie die Tastaturreihenfolge?
