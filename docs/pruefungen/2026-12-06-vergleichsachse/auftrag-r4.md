# Nachprüfung r4: Vergleichsachse

**Ziel:** VGL-01, VGL-05 und VGL-06 aus r3 sind behoben, ohne neue Fehler derselben Klasse. Einordnung: `bewertung-r3.md`.

**Prüfgegenstand:** Diff ab 409cfd6.

## Korrekturstellen

- `app/finder/finder.css`:
  - `.vgl-bahn` mit `gap: min(10px, .75rem)`.
  - Neue Regel `@container (max-width: 6rem)`: Sie blendet die mittlere Achsenmarke aus.
- `tests/test_finder_dom.mjs`, letzter Test:
  - Er prüft die Kinder jeder Bahn (Gesamt, Merkmal, leer).
  - Er sichert den Abstand und die 6rem-Regel ab.

## Selbstprüfung

- DOM-Tests 69/69 grün.
- Mutanten rot: `gap: 10px`; ohne 6rem-Regel; Name und Spur in der Merkmalsbahn vertauscht.
- Browser: Werte stehen in `bewertung-r3.md`.

## Prüffragen

1. Bleiben die Marken „0“ und „100“ unter 6rem Blockbreite für alle erreichbaren Blockbreiten lesbar? Das Fenster ist mindestens 320 px breit.
2. Gibt es weitere feste px-Werte im Raster der Vergleichsbahn, die den Anteil der Bahn bei sehr großer oder sehr kleiner Schrift verschieben?
