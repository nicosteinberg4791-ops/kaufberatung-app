# Bewertung Codex P2b r2 (medium, nach, Basis ef3ed1f, Prüfstand c409bd8)

Geschlossen laut Codex: P2b-01, P2b-04, P2b-05 (Fehlalarm trägt).

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| P2b-02 | schwer | bewusste Entscheidung: „0 bis 100 Teilpunkte“ und „Die Note bleibt zwischen 0 und 100“ beschreiben die Punkteskala der ganzen App (Schema der Teilpunkte, Balken in %, Vergleichsachse 0/50/100, `docs/punkteschema.md`), keinen Regelwert. Eine andere Skala änderte Daten, Schema und Anzeige zugleich, nicht nur `bewertung.js:119`. Das Fertigkriterium „keine Zahl fest im Text“ im Auftrag r2 war zu weit gefasst; gemeint sind die Regelwerte aus `regeln.datenblatt_abschlag` und der Abdeckungsfaktor, die jetzt alle aus `methodik()` kommen. | – | – | – |
| P2b-03 | schwer | bestätigt, behoben: 6 Stellen reichten nicht. `zahl()` gibt jetzt die kürzeste exakte Dezimalform aus (ICU, `maximumFractionDigits: 20`), `prozent()` verschiebt das Komma im Dezimaltext statt × 100 zu rechnen (0.704000004 → „70,4000004“, 0.7 → „70“, 1 → „100“). | Rundung in der Anzeige | `grep -n "Math.round\|maximumFractionDigits" app/finder/ansichten/methodik.js` → nur `dezimal()` mit 20 | Test „Codex P2b-03 r2“ (0.8540004, 0.704000004, 0.605000004/0.394999996, Grenze gegen `datenblattNote`, ganze Werte 70/100/0); Mutanten „6 Stellen“ und „Prozent per × 100“ rot |
| P2b-03a | mittel | bestätigt, behoben: Einzelrundung kann 99 oder 101 ergeben. Text jetzt „zusammen 100 % (einzeln auf ganze Prozent gerundet)“; `anteilText` bleibt einheitlich mit Notenblatt und Reglern. | Summenangabe über gerundeten Werten | `grep -rn "Summe 100" app/finder --include=*.js` → nur Kommentare (Rechnung normiert auf 100), keine Anzeige | Test „Codex P2b-03a“ (Bildtechnik-Gewicht 31); Mutante mit altem Text rot |

Pruefgrenze Codex: P2a-2 (37) dort mit EPERM nicht gelaufen; lokal im Commit-Hook grün (c409bd8, Fehler 0).
Nachprüfung: nötig (P2b-03 schwer behoben), Codex medium `-Art nach` r3, nur P2b-03/03a und die Einordnung P2b-02.
