# Nachprüfung r3: Vergleichsachse

**Ziel:** VGL-01 und VGL-03 aus r2 sind behoben, ohne neue Fehler derselben Klasse. Die Einordnung von VGL-04 steht in `bewertung-r2.md`.

**Prüfgegenstand:** Diff ab 67df7db.

## Korrekturstellen

- `app/finder/finder.css`, Abschnitt nach `.vgl-achse`:
  - Breitregel jetzt `@media (min-width: 48rem)` mit `@container (min-width: 34rem)`.
  - Schmales Raster: Name und Wert in Zeile 1, Bahn (2. Kind) und Achse über die ganze Breite, leere Achsen-Spans ausgeblendet.
- `tests/test_finder_dom.mjs`, letzter Test: neue Muster dazu, Bahn ist 2. Kind.

## Selbstprüfung

- DOM-Tests 69/69 grün. Mutanten rot: Raster aus r1; `@container (min-width: 1rem)`.
- Browser (gebaute App, iframe ohne Bildlaufleiste), Werte für Fernseher:
  - 375 px/16 px: Block 319 px, Bahn 91 px, dreispaltig wie vorher.
  - 375 px/20 px: Bahn 319 px.
  - 320 px/40 px: Bahn 410 px.
  - 1024 px/16 px: Bahn 436 px wie vorher.
  - 1024 px/40 px: Bahn 679 px, mittleres Raster.
  - Achse in allen Fällen bündig, keine Überdeckung von Name und Wert.
- Lauf über alle 16 Kategorien bei 375/16, 375/20 und 320/40 px: siehe `bewertung-r2.md`.

## Prüffragen

1. Kann die Bahn in irgendeinem der drei Raster bei beliebiger Schriftgröße schmaler als etwa 5rem werden?
2. Stimmt die Platzierung im schmalen Raster für alle Kinder? Geprüft werden sollen Name, Bahn bzw. `.vgl-spur.leer`, Wert und `.vgl-rng`, in der Gesamt- und der Merkmalsbahn.
