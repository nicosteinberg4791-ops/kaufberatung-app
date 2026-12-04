# Bewertung der Codex-Veröffentlichungsprüfung r1 (Finder D38, Basis c555065, Stand 770e31a)

Bericht: `codex-erst-20261204-043112.json` · Codex gpt-6.2-sol high · Urteil: bestanden mit Hinweisen (kritisch 0, schwer 0, mittel 2) · Lead: Claude, 04.12.2026 · Der Besitzer hat das Live-Stellen nach bestandener Prüfung freigegeben.

| ID | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| D38-08 | mittel | bewusste Entscheidung (außerhalb dieses Release, nachgezogen nach der Teilung von finder.js): Der Fehler tritt nur auf, wenn sich während des Gleitens die Größe ändert und danach reduzierte Bewegung eingeschaltet wird; dann bleibt die Pille in der alten Breite bis zur nächsten Größen- oder Auswahländerung. Das ist selten und reine Darstellung, ohne Datenfehler. `finder.js` wird gerade in der Sitzung P0/P2b (D30) in Module geteilt. Eine Änderung jetzt würde dort einen Konflikt erzeugen. Die Korrektur folgt nach der Teilung, abgestimmt mit dieser Sitzung. | Messung nach Abbruch nicht nachgeholt | `pillenStoppen(` beim Wechsel der reduzierten Bewegung → 1 Stelle | offen | – |
| D38-09 | mittel | bestätigt: Bei 375 px und 20 px Grundschrift ragte die Zeile „Spanne a–b“ im Vergleich aus der schmalen Mittelspalte. | Beschriftung in schmaler Rasterspalte mit `nowrap` | `skala-rng` → Rangliste (volle Breite, nicht betroffen), Vergleich (betroffen), Empfehlung (ohne Zeile) | Im Vergleich ist die Spanne eine eigene Zeile der Bahn (`.vgl-rng`, `grid-column: 1 / -1`, darf umbrechen); die Bahn selbst bekommt sie nicht mehr | `test_finder_dom.mjs` „D38/A6“: Die Spanne ist ein Kind der Bahn, und die CSS-Regel ist vorhanden. Ohne Korrektur rot („Spanne ist Kind der Bahn“), mit Korrektur grün. Im Browser bei 375 px und 20 px Grundschrift: Die Zeile reicht von Bahnrand zu Bahnrand, ohne Überlauf. |

Keine Nachprüfung: Es gibt keinen Blocker. D38-09 ist durch die Probe gedeckt.

Beobachtung am Rand (vor D38 vorhanden, nicht Teil des Diffs): Bei 20 px Grundschrift und 375 px ist die Mittelspalte im Vergleich sehr schmal. Die Achse „0 50 100“ läuft dann zusammen. Das gehört als eigener Punkt nach `docs/offene-punkte.md`.
