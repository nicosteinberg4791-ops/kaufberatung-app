# Bewertung r1 – Veröffentlichung D32 (Codex gpt-6.2-sol high, Erstprüfung, Basis 082c6a9 bis f365d26)

Urteil Codex: nicht bestanden (schwer 1, mittel 3, gering 1). Bericht: `codex-erst-20261130-145517.json`.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| D32-01 | schwer | bestätigt: gemischte Gruppe (zwei Spannen überlappen, drittes Modell nur über 3 Punkte) verlor den Grund „Spannen überlappen“; heute mit ±8 nicht erreichbar, bei Spanne < 3 schon. Korrektur: Grund, sobald ein weiteres Gruppenmitglied die Spitze über Spanne erreicht (`spitzengruppe`) | Begründung einer Gruppe aus Teilbedingungen | `grep -n "wegenSpanne" app/finder/finder.js` → nur `spitzengruppe`, genutzt von `vornZeile` und `spitzenMarke` (beide Ansichten mit derselben Korrektur) | Test „D32-01: gemischte Spitzengruppe …“ (Vergleich und Rangliste, Spanne 0,6, Noten 70/69/68); Mutanten „alter Grund“ und „Grund immer bei Spanne“ rot |
| D32-02 | mittel | bestätigt: Hilfetext ließ offen, dass die Spanne die des Besten erreichen muss. Neuer Wortlaut nennt „die Spanne des Besten“ | Erklärtext zu Regel | `grep -n "Spannen" app/finder/finder.js` → nur Hilfetext im Vergleich; `docs/DESIGN.md` beschreibt die Regel richtig | Test D29-01 erweitert (`/Spanne des Besten/`); Mutante alter Text rot |
| D32-03 | mittel | bestätigt: `notenSkala` zeichnete ungerundete Grenzen, Marke und Beschreibung rechnen gerundet. Zeichnung nutzt jetzt `spanneAngezeigt` | Anzeige und Regel aus verschiedenen Werten | `grep -n "e.spanne" app/finder/finder.js` → `spanneAngezeigt`, Notenkarte (Erklärtext rundet ebenfalls) | D32-Note-Test prüft `style` der Spanne gegen die angezeigten Zahlen; Mutante „ungerundet gezeichnet“ rot |
| D32-04 | mittel | bestätigt: Test filterte vorab auf `disabled`. Neu: ungewählte Empfehlungs- und Hinweiskarte, Existenz, deaktiviert und Beschriftung je Knopf | Test mit Vorfilter | `grep -n "e.disabled)" tests/test_finder_dom.mjs` → keine weitere Stelle mit `every` nach Vorfilter | Mutante „Kartenknöpfe aktiv“ (`disabled: false`) rot |
| D32-05 | gering | bestätigt: STATUS führte den Bau als offen; nachgezogen | Status | – | – |

Hinweis „unversionierte Prüfausgaben“: werden mit dieser Bewertung committet, damit `veroeffentlichen.py` einen sauberen Baum sieht.

Selbst geprüft nach Korrektur: DOM-Tests 50/50; alle Mutanten oben rot; Grenze `>=`→`>` und „ohne Spannen-Regel“ weiterhin rot.
