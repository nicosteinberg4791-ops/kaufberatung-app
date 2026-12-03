# Prüfauftrag Finder Stufe 2 Bewegung + Farbbild D38 (Hüllenänderung, normal)

**Ziel:** Prüfen, ob Bewegungsmuster und Farbangleichung (D38) der Startseite (Finder, `app/finder/`) korrekt, unterbrechbar, zugänglich und ohne Funktionsverlust umgesetzt sind.

**Prüfgegenstand:** zwei Commits (D38 + Audit-Korrektur), auf `main` 709d8a5 rebased, Diff ab Basis 709d8a5. Nur `app/finder/`, zwei Testdateien, `docs/DESIGN.md` Z. 11 und 21, `docs/entscheidungen.md` (Zeile D38), dieser Ordner.

## Fertigkriterien
- `powershell -File tests/alle-tests.ps1` → Fehler 0 · Warnungen 0
- `node --test tests/test_finder_dom.mjs tests/test_finder_app.mjs` → 69/69
- Nur Darstellung geändert: Bewertung, Rangfolge, Adresse (`#k=…&s=…`), Auswahl-Logik unverändert; Küchen-Hunks aus 60f3ed5 in `finder.js` unverändert; Preiswecker 2a7bc04 und Testkorrektur 709d8a5 nicht berührt
- Pille gleitet nur per `transform` (WAAPI, `id: "pille"`), unterbrechbar mitten im Gleiten; ohne Messung trägt die Wahl ihre eigene Fläche
- `prefers-reduced-motion`: Pille springt, kein Heben/Druck; `forced-colors: active`: Pille aus, Wahl = `Highlight`, keine Pillen-/Schriftbewegung
- D38: Rangliste/Vergleich/Prioritäten matt (kein `backdrop-filter`), „gleichauf“ in `--warn`, Modellfarben `--c1..--c3` hell/dunkel wie DESIGN.md Z. 11, Spanne als eigene Zeile mit Vorlesetext
- Keine persönlichen Daten, lokalen Pfade oder Zugangsdaten in versionierten Dateien

## Betroffene Dateien
- `app/finder/finder.js` Z. 335–420 (Druck/Feder), 545–700 (Pille/FLIP: `pillenMerken`, `pillenSetzen`, `schriftTauschen`, `kontrast()`), 829 ff. (`notenSkala` `rng`)
- `app/finder/finder.css` Z. 17–35 (Tokens, Modellfarben), 136–270 (Pille, Kachel, Feder), 320, 376–490 (D38 A1/A3/A4/A6), Kontrastmodus- und reduziert-Blöcke ab Z. 600
- `app/finder/finder-app.js` Z. 58–165 (Himmel-Canvas F04/F05)
- `tests/test_finder_dom.mjs` ab Z. 1067, `tests/test_finder_app.mjs` Z. 39–92

## Selbstprüfung
- Tests wie oben (69/69; 12 Mutanten zu D38 rot); Headless-Chrome 375 px dunkel/hell, Animationen 5× verlangsamt, Bild für Bild; Motion-Review (Impeccable) Runde 4: ship mit Hinweisen, keine Material Fixes; Impeccable critique + audit: kein offener P0/P1 (ein P1 behoben, Test rot ohne Korrektur); Bilder vom Besitzer freigegeben (03.12.2026).

## Bekannte Grenzen
- Nicht auf echtem Android-Gerät, Kontrastmodus nur emuliert (keine Aufnahme); Abbruch nur in der Richtungsumkehr aufgenommen.
- `linear()`-Feder fällt in alten Browsern auf `--ease-out` zurück. Pillen-Anlauf (430 ms, `.65,0,.2,1`) bewusst, Besitzer.

## Prüffragen
1. Kann ein Neuaufbau während laufender Animationen Pillen, Schriftfarben oder Listener verwaist zurücklassen?
2. Greift jede Ausweichregel (reduziert, Kontrastmodus, weniger Transparenz) auch gegen spezifischere Grundregeln, die neuen matten Panels und die WAAPI-Pfade? (Audit fand `.pille-an .segment-wahl input:checked + span` > Kontrastregel; Korrektur im Folgecommit – weitere Fälle dieser Klasse?)
3. Bleiben Tastatur- und Screenreader-Bedienung unverändert (Fokus, `checked`, `aria-*`, Vorlesetext der Spanne)?
4. ResizeObserver/Canvas: Endlosschleifen, Arbeit im verdeckten Tab, Pixeldichtewechsel? Kontraste der neuen Farben (`--warn`, `--c1..3`) hell/dunkel ausreichend?
