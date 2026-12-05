# Prüfauftrag: Veröffentlichung Finder P0 + P2b (D30, Risikoklasse kritisch)

Ziel: Klären, ob der Stand 51adcaf..HEAD (P0: `finder.js` geteilt in `grundlage.js`, zehn Ansichtsmodule und Router; P2b: Notenblatt in drei Ebenen, Methodikseite) auf gh-pages veröffentlicht werden kann. Live ist App-Code aus 2bb6f47, in `app/` identisch mit 51adcaf; P0 ist auf origin/main, aber nicht live.

## Fertigkriterien
- `powershell -File tests/alle-tests.ps1` → Fehler 0.
- `node --test tests/test_finder_dom.mjs tests/test_bewertung.mjs` → 0 Fehler.
- `python -I werkzeuge/app_bauen.py` → Exit 0; `dist/` enthält alle Skripte aus `app/finder/index.html` (inkl. `ansichten/*.js`) mit `?v=`; `ratgeber.html` im Diff unverändert.
- Versionierte Dateien im Diff: keine Zugangsdaten, keine persönlichen Daten (Personennamen, private Mailadressen, lokale Pfade, Konto-URLs).
- Fremde Werte (Daten, Adresse, localStorage) nur als Text, Links nur https mit `rel="noopener noreferrer"`.

## Betroffene Dateien
`git diff --stat 51adcaf..HEAD -- app werkzeuge tests`. Schwerpunkt: `app/finder/finder.js` (Router), `app/finder/grundlage.js`, `app/finder/ansichten/*.js` (besonders `methodik.js`, `notenblatt.js`, `ergebnis.js`), `app/finder/index.html`, `app/finder/finder.css`, `app/finder/bewertung.js` (`methodik()`, `ABDECKUNG_PUNKTE`), `werkzeuge/app_bauen.py` (`FINDER`-Liste).

## Selbstprüfung
- P0: Codex medium r1 (`docs/pruefungen/2026-12-05-p0/bewertung-r1.md`), P0-03 behoben. P2b: Codex medium r1–r4, r4 bestanden mit 0 Befunden (`docs/pruefungen/2026-12-05-p2b/bewertung-r4.md`).
- Branch auf origin/main (1d45461) rebased; Inhalt = vorheriger Prüfstand ff47da2 plus eine Kommentarzeile. Finder-DOM + Bewertung 147/147 grün.

## Lead-Entscheidungen (nicht erneut melden, nur bei neuer Begründung)
- P0-02: Methodik ohne `finder-daten.json` zeigt die Fehlermeldung, keinen Platzhalter.
- P2b-02: Skala 0–100 bleibt Text. P2b-03b: `EPS = 1e-9` in `bewertung.js` ist Gleitkommatoleranz, keine zweite Grenze.
- D38-08 (mittel, Pillenbreite nach Größenänderung + reduced motion) ist bekannt, offen und liegt bei der D38-Sitzung.
- `Co-Authored-By`-Trailer mit noreply-Adresse des Werkzeugs ist keine persönliche Angabe.

## Prüffragen
1. Lädt die gebaute Seite alle Module in der richtigen Reihenfolge, auch nach Service-Worker-Update (Cache-Liste, `?v=`), ohne tote Verweise?
2. Gibt es Regressionen gegenüber 51adcaf in Kategorienwahl, Budget, Fragen, Ergebnis, Vergleich, Rangliste oder Preiswecker durch die Teilung?
3. Funktionieren Router-Ziel `s=methodik`, Leistenlink und Zurück (Browser-Zurück, `hashchange`) ohne Zustandsverlust oder JS-Fehler?
4. Bleiben Finder und Methodik bei 375 px und ohne Bewegung (reduced motion) bedienbar und lesbar?
