# Nachprüfung r2: Vergleichsachse

**Ziel:** VGL-01 und VGL-02 aus r1 sind behoben, ohne neue Fehler in derselben Klasse.

**Prüfgegenstand:** Diff ab 3e4e2a3 (Korrekturcommit). Einordnung: `bewertung-r1.md`.

## Korrekturstellen

- `app/finder/finder.css` Z. 532–536: im gestapelten Raster `minmax(0, 1fr) minmax(0, min(6.5rem, 40%))`.
- `tests/test_finder_dom.mjs`, letzter Test: Schwelle genau 19,5rem, gestapeltes Raster mit `min(6.5rem, 40%)`.

## Selbstprüfung

- DOM-Tests 69/69 grün. Mutanten: `minmax(0, 6.5rem)` rot, `max-width: 20rem` rot.
- Browser (iframe mit fester Breite, gebaute App). Bahnbreite und kleinster Markenabstand:
  - 320 px/32 px: Bahn 189 px, Abstand 41 px.
  - 320 px/20 px: Bahn 148 px.
  - 320 px/16 px: Bahn 150 px.
  - 375 px/20 px: Bahn 182 px.
  - 375 px/16 px: Bahn 91 px, dreispaltig wie vorher.
  - In allen Fällen ist die Achse bündig mit der Bahn.

## Prüffragen

1. Behebt die 40-%-Grenze VGL-01 für alle Breiten unter 19,5rem Blockbreite, einschließlich 250 % Schrift?
2. Gibt es weitere Stellen derselben Klasse (feste rem-Spalte neben einer schrumpfenden Bahn), etwa in der Rangliste (`.rang-achse`, `.skala-marken`)?
