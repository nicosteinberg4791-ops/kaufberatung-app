# Nachprüfauftrag r2: Veröffentlichung D32, nur Korrekturen zu D32-01…05

**Ziel:** Prüfen, ob die Korrekturen zu D32-01 (schwer) und D32-02…05 aus r1 vollständig und ohne neue Fehler sind; Einordnung in `bewertung-r1.md` (gleicher Ordner).

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → „Fehler: 0 · Warnungen: 0“ (Commit-Hook am Korrektur-Commit).
- D32-01: Der Grund „Spannen überlappen“ steht in Vergleich (Note-Zeile) und Ranglistenzeile genau dann, wenn mindestens ein weiteres Mitglied der Spitzengruppe die Spitze über seine angezeigte Spanne (bzw. seinen Punkt in der Spanne eines Besten) erreicht; gemischte Gruppen behalten den Grund.
- D32-02: Hilfetext bezieht die Regel auf die Spanne des Besten.
- D32-03: `notenSkala` zeichnet, beschreibt und bewertet dieselben gerundeten Enden (`spanneAngezeigt`).
- D32-04: Test prüft ungewählte Empfehlungs- und Hinweiskarte ausdrücklich (Existenz, deaktiviert, Beschriftung).
- D32-05: STATUS führt Bau und offene Nachprüfung richtig.

**Prüfgegenstand:** Diff `-Basis` f365d26 bis HEAD: `app/finder/finder.js` (`spitzengruppe`, `notenSkala`, Hilfetext in `vergleich`), `tests/test_finder_dom.mjs` (Tests „D32-01“, D32-Note-Test, D32 (c), D29-01), `STATUS.md`, Prüfausgaben r1.

**Selbstprüfung:** DOM-Tests 50/50; Mutanten rot: alter Grund, Grund immer bei Spanne, alter Hilfetext, ungerundet gezeichnet, Kartenknöpfe aktiv, Grenze `>=`→`>`, ohne Spannen-Regel. Browser (`dist/`, App 75cdef59ffc2, SW abgemeldet): gezeichnete Spannen ganzzahlig („left:75%;width:16%“), Marke „gleichauf (Spannen überlappen)“.

**Bekannte Grenzen:** Mit globaler Spanne ±8 ist D32-01 heute nicht erreichbar (nur bei Spanne < 3). Hinweis „Vergleich voll“ erscheint auch bei durch den Budgetfilter ausgeblendeten gewählten Modellen (Ausweg „Leeren“, wie bei den Karten).

**Prüffragen**
1. Ist die Klasse „Begründung einer Gruppe aus Teilbedingungen“ in `spitzengruppe` vollständig behoben (gleiche Bestnote, Bester ohne Spanne, Spanne nur beim Zurückliegenden, Spanne 0)?
2. Weichen Zeichnung, Beschreibung und Marke an irgendeiner Stelle noch voneinander ab (Kappung 0/100)?
3. Ist der neue Hilfetext für alle möglichen Note-Marken richtig?
