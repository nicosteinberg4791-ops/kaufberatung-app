# Bewertung Codex P2b r3 (medium, nach, Basis c409bd8, Prüfstand a1771d9)

Geschlossen laut Codex: P2b-02 (Skala 0–100 als bewusste Entscheidung bestätigt).

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| P2b-03 | schwer | bestätigt, behoben: `toLocaleString` begrenzt auf 20 Stellen, 1e-21 erschien als 0. `dezimal()` nimmt jetzt `String(x)` (kürzeste exakte Form) und löst Exponentschreibweise ohne Stellengrenze auf. Praktisch heute ohne Wirkung (Regeln 0,85/0,7/0,6), Fehlerklasse aber geschlossen. | Rundung in der Anzeige | `grep -n "toLocaleString" app/finder/ansichten/methodik.js` → keine Treffer | Test „Codex P2b-03 r2“ um 1e-21 (Faktor, Mindestabdeckung) erweitert; Mutante „toLocaleString 20“ rot |
| P2b-03b | schwer | bewusste Entscheidung: `EPS = 1e-9` in `bewertung.js:117` ist die Gleitkommatoleranz derselben Grenze (Abdeckung ist ein Quotient aus Gewichten; ohne Toleranz fiele ein Modell mit genau 70 % durch Rechenrauschen unter die Grenze). Es ist keine zweite, fachliche Grenze; die Methodik nennt den Regelwert. Abweichungen unter 1e-9 (10⁻⁷ Prozentpunkte) sind für Lesende ohne Bedeutung. Entstanden durch das zu weit gefasste Kriterium „angezeigte Mindestabdeckung = Grenze in `datenblattNote`“ im Auftrag r3. | – | – | – |
| P2b-03a | schwer | bestätigt, behoben: Summenangabe gestrichen, Text jetzt „Grundgewichte ohne Antworten und ohne Regler, einzeln auf ganze Prozent gerundet:“. | Summenangabe über gerundeten Werten | `grep -rn "zusammen 100\|Summe 100 %" app/finder --include=*.js` → keine Anzeige | Test „Codex P2b-03a“ prüft sichtbare 101 % und den Hinweis ohne Summe; Mutante mit Summenangabe rot |

Runden: P2b-03 ist nach r1, r2 und r3 dreimal korrigiert worden, damit ist die Schwelle aus KERN §4 erreicht. Die Randfälle wurden von Runde zu Runde enger (6 Stellen → 20 Stellen → 1e-21) und kamen aus Kriterien im Auftrag, die zu weit gefasst waren. Ob es eine Nachprüfung r4 gibt (Codex medium, nur `dezimal()` und Summentext), entscheidet der Lead bzw. der Besitzer.
