# Nachprüfauftrag r2 Finder D38 (nur Korrekturstellen)

**Ziel:** Prüfen, ob die Korrekturen zu D38-03/04/05 greifen, die Einordnung von D38-01/02 trägt und keine weiteren Fälle derselben Klassen übrig sind.

**Prüfgegenstand:** Diff ab Basis 041f9f2 (Stand r1). Der Branch ist auf 709d8a5 zu einem Commit zusammengefasst; der Diff zu 041f9f2 enthält nur die Korrekturen.

## Fertigkriterien
- `node --test tests/test_finder_dom.mjs tests/test_finder_app.mjs` → 71/71
- `powershell -File tests/alle-tests.ps1` → Fehler 0 · Warnungen 0 (Commit-Hook)
- Keine Namen, lokalen Pfade oder Mailadressen in `git diff 709d8a5..HEAD` und `git log 709d8a5..HEAD`

## Korrekturstellen
- `app/finder/finder.js` `pillSetzen` (Abräumen vor der Zielprüfung, Filter `finished`/`idle`), `schriftWeg` (bricht die Ebene ab)
- `app/finder/finder-app.js` `dichteGeaendert`/`dichteBeobachten`
- `tests/test_finder_dom.mjs` Test „Stufe 2 (Codex D38-04)“, `tests/test_finder_app.mjs` Test „Nebelhimmel D38-05“ samt `meldeDichte`
- `docs/pruefungen/2026-12-03-finder-bewegung/abgleich-ratgeber.md` (Namen ersetzt), `bewertung-r1.md`

## Selbstprüfung
- 71/71; beide neuen Tests rot gegen den alten Code; D38-02 gerendert (Headless-Chrome, `forced-colors: active`, hell und dunkel): gewählte Kachel mit Highlight-Fläche

## Prüffragen
1. Kann das neue Abräumen in `pillSetzen` eine gerade gestartete Bewegung einer anderen Gruppe oder den ResizeObserver-Pfad (`gleiten = false` bei laufender Bewegung) stören?
2. Tragen die Begründungen zu D38-01 (Breite/Höhe der absolut gesetzten Pille) und D38-02 (`finder.css` Z. 363) in `bewertung-r1.md`?
3. Weitere Fälle der Klassen „Animation ohne Aufräumen“ und „Medienabfrage nur beim Neuaufbau erneuert“ im Finder?
