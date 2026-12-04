# Prüfauftrag: Veröffentlichung Finder D38 (Risikoklasse kritisch)

Ziel: Klären, ob der Stand c555065..770e31a (Finder Stufe 2: Bewegung und Farbbild wie der Ratgeber, D38) auf gh-pages veröffentlicht werden kann. Der Besitzer hat das Live-Stellen nach bestandener Prüfung freigegeben.

## Fertigkriterien
- `powershell -File tests/alle-tests.ps1` → Die Fehler kommen nur aus „P2a-2 (37)“ in `tests/test_bewertung.mjs`. Das ist ein bekannter Fremdbefund aus dem Küchenmaschinen-Release, nicht Teil dieses Diffs, und wird vor dem Push von der KM-Sitzung behoben.
- `node --test tests/test_finder_dom.mjs tests/test_finder_app.mjs` → 0 Fehler.
- `python -I werkzeuge/app_bauen.py` → Exit 0; `ratgeber.html` ist im Diff nicht verändert.
- Versionierte Dateien im Diff: keine Zugangsdaten, keine persönlichen Daten (Personennamen, private Mailadressen, lokale Pfade, Konto-URLs).
- Bewegungen: `prefers-reduced-motion` wird beachtet. Beim Neuaufbau und beim Teilneuaufbau (`fuelleErgebnis`) laufen keine Animationen an entfernten Elementen weiter.
- Fremde Werte werden nur als Text ausgegeben (kein `innerHTML` mit Daten).

## Betroffene Dateien
`git diff --stat c555065..770e31a`. Schwerpunkt: `app/finder/finder.js` (Pille, `pillLauf`, `pillenMerken`, `pillenAbraeumen`, `fuelleErgebnis`), `app/finder/finder.css`, `tests/test_finder_dom.mjs`, `docs/DESIGN.md`.

## Selbstprüfung
- Codex medium r1 und r2 sind gelaufen (`docs/pruefungen/2026-12-03-finder-bewegung/`). D38-02 bis D38-05 sind geschlossen, D38-07 ist mit Probe behoben (Test „Stufe 2 (Codex D38-07)“, rot ohne Korrektur).
- `alle-tests` auf 770e31a: nur P2a-2 (37) rot, siehe oben.

## Lead-Entscheidungen (bitte nicht erneut als Befund melden, nur bei neuer Begründung)
- D38-01: Die Pille bewegt ihre Lage per `transform` und ihre Abmessungen auf der eigenen Ebene. Die Geschwister haben keine Layoutwirkung. Begründung: `bewertung-r2.md`.
- D38-06: Der `Co-Authored-By`-Trailer nennt die noreply-Adresse des Werkzeugs. Das ist keine persönliche Angabe und auf main üblich.

## Prüffragen
1. Kann ein Nutzer bei schnellem Wechsel von Sortierung, Budget, Kategorie oder Stufe eine hängende oder doppelte Pille, Flackern oder einen JS-Fehler auslösen?
2. Bleibt der Finder bei 375 px Breite und ohne Bewegung (reduced motion) voll bedienbar und lesbar?
3. Gibt es Regressionen gegenüber c555065 in Ergebnisliste, Preiswecker oder Kategorienwahl?
4. Ist der Stand veröffentlichungsfähig (Service-Worker-Cache, keine toten Verweise)?
