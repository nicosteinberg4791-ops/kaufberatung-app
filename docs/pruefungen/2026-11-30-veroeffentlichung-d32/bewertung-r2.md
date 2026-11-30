# Bewertung r2 – Nachprüfung Veröffentlichung D32 (Codex medium, Basis f365d26 bis 8df1ec8)

Urteil Codex: bestanden mit Hinweisen (schwer 0, mittel 3). Geschlossen: D32-01, D32-03, D32-04, D32-05. Bericht: `codex-nach-20261130-152008.json`. Ende nach KERN §3 (kein schwerer Befund offen), keine weitere Nachprüfung.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| D32-02 | mittel | bestätigt: Hilfe nannte nur Spanne an Spanne, die Regel gilt auch für Punkt in Spanne. Neuer Wortlaut „Reicht die Spanne (oder der Punkt) eines Modells bis an die Spanne (oder den Punkt) des Besten …“ | Erklärtext zu Regel | `grep -n "Spanne (oder" app/finder/finder.js` → nur Hilfetext | Test D29-01 prüft den Wortlaut; Mutante alter Text rot |
| D32-R2-01 | mittel | bestätigt: Ranglistenzeile schrieb in gemischter Gruppe allen die Überlappung zu. Neu: „Ihre Spannen überlappen oder sie liegen weniger als 3 Punkte auseinander.“ (`gemischt` aus `spitzengruppe`); Vergleichsmarke bleibt „(Spannen überlappen)“, der Hilfetext erklärt beide Wege | Begründung einer Gruppe aus Teilbedingungen | `grep -n "wegenSpanne\|gemischt" app/finder/finder.js` → `spitzengruppe`, `vornZeile`, `spitzenMarke` | Test D32-01 (Rangliste) erwartet den neuen Wortlaut; Mutante „gemischt aus“ rot |
| D32-R2-02 | mittel | bewusste Entscheidung (außerhalb des Umfangs): Spanne rundet nur bei `spanne_plus_minus` < 1 auf einen Punkt; heute global 8 (`daten/schema/kategorien.json`). Bei Änderung der Spanne neu bewerten | – | – | – |

Selbst geprüft: DOM-Tests 50/50; Mutanten „gemischt aus“ und „Hilfetext alt“ rot.
