# Prüfauftrag D38-08 (Finder, Pille nach Abbruch durch Bewegungsreduktion)

**Ziel:** Bricht die eingeschaltete Bewegungsreduktion eine gleitende Pille ab, wird die Pille sofort ohne Bewegung neu vermessen. Eine während des Gleitens übersprungene Größenänderung geht dabei nicht verloren (Befund D38-08 aus `docs/pruefungen/2026-12-04-finder-release/`).

## Fertigkriterien

- `node --test tests/test_finder_dom.mjs` → 0 fail; Test „Stufe 2 (Codex D38-08)“ grün.
- Ohne die Korrektur (`pillenStoppen` wie in der Basis) ist derselbe Test rot: „Pille nach dem Abbruch neu vermessen“, 90 statt 60.
- Der Teilneuaufbau (`finder.js` `zeichne`, Aufruf `pillenStoppen()` nach `pillenMerken`) gleitet weiter von der gemerkten Lage: D38-07 und die Abbruch-Tests bleiben grün.
- Keine neue Bewegung bei reduzierter Bewegung, im Kontrastmodus keine Pille sichtbar (unverändert).
- O15 ist nur Doku: `docs/offene-punkte.md` (Zeile O15) und `STATUS.md` (Nachtrag 05.12.2026).

## Betroffene Dateien

- `app/finder/ansichten/bewegung.js`: `pillGruppeVon` (um Z. 34), `pillenStoppen` (um Z. 88–99), `pillSetzen` (um Z. 150).
- `tests/test_finder_dom.mjs`: neuer Test „Stufe 2 (Codex D38-08)“ vor dem Test zu D38-07.
- `STATUS.md`, `docs/offene-punkte.md`: nur Text.

## Selbstprüfung

- Alle Finder-Tests per `node --test`: 68/68. Probe rot/grün wie oben. Commit-Hook `alle-tests` auf diesem Stand: Ergebnis im Commit-Lauf.
- Nicht im Browser geprüft: Der Ablauf (Größenänderung mitten im Gleiten, dann Wechsel der Systemeinstellung) lässt sich im Browserbereich nicht zuverlässig auslösen.

## Bekannte Grenzen

- `pillenStoppen` vermisst jetzt auch beim Teilneuaufbau Gruppen, deren Pille noch lief, kurz bevor sie ersetzt werden. Das kostet eine zusätzliche Messung, die Gleitlage kommt aus `pillenMerken`, das vorher läuft.

## Prüffragen

1. Kann das Nachmessen in `pillenStoppen` beim Teilneuaufbau die gemerkte Lage (`pillenVorher`) oder die Abbruchkurve verfälschen?
2. Bleibt nach dem Abbruch irgendeine Farbsperre oder Schriftebene stehen?
3. Gibt es weitere Wege, auf denen eine laufende Pillenbewegung ohne `onfinish` endet und die Messung ausfällt (Klasse „Messung nach Abbruch nicht nachgeholt“)?
