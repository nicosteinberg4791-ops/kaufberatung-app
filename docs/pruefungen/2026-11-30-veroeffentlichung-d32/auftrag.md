# Prüfauftrag: Veröffentlichung Kritik-P2 (D32) `main` → origin/main und gh-pages (kritisch), Erstprüfung

**Ziel:** Prüfen, ob der Stand `main` bis HEAD (Kritik-P2 nach D32) gefahrlos auf das öffentliche origin/main und per `werkzeuge/veroeffentlichen.py --stand <HEAD>` auf GitHub Pages gehen kann. Live ist App 5744e775c1db aus 082c6a9.

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → „Fehler: 0 · Warnungen: 0“.
- D32 (a): Note-Zeile im Vergleich (`spitzenMarke` mit `spanneAngezeigt`) und Ranglistenzeile (`vornZeile`) zeigen „Vorn“ nur, wenn sich die angezeigten Spannen (gerundete Enden aus Note ± `spanne_plus_minus`, wie `notenSkala`) nicht überlappen; Enden berühren sich = Überlappung → Spitzengruppe mit Grund „Spannen überlappen“. Ohne Spanne nur die 3-Punkte-Regel (D29). Merkmale unverändert D29.
- D32 (b): Vorsprung in der Marke als „+n Punkte“ (Note und Merkmale).
- D32 (c): Rangliste bei vollem Vergleich (3): nicht gewählte Zeilen ohne Knopf, einmal oben „Vergleich voll – erst eins entfernen“; Hinweiskarten und Empfehlungskarte unverändert (deaktiviert „Vergleich voll (3)“).
- Hilfetext im Vergleich erklärt die Spannen-Regel samt Grenze; `docs/DESIGN.md` Z. 14–16 beschreibt D32.
- Fremde Werte (Modellnamen) nur als Text; öffentliches Repo ohne Zugangsdaten, persönliche Daten, lokale Pfade, Konto-URLs.

**Prüfgegenstand:** Diff `-Basis` 082c6a9 bis HEAD. Code: `app/finder/finder.js` (`spanneAngezeigt`, `spitzengruppe`, `vornZeile`, `spitzenMarke`, `vergleichVoll`, `rangZeile`, `rangliste`, Hilfetext in `vergleich`), `tests/test_finder_dom.mjs` (Tests „D32“, angepasste „D29“, „G1“, „G1-03“). Doku: `docs/DESIGN.md`, `docs/entscheidungen.md` (D32), `STATUS.md`, `docs/status-verlauf.md` nur auf persönliche Daten und Widersprüche.

**Selbstprüfung:** DOM-Tests 49/49; Vorprüfung (Sonnet, lesend): Grund „Spannen überlappen“ stand bei Spanne < 3 auch ohne Überlappung → behoben (`spitzengruppe`, Test „Grund … nur, wenn“, Mutante rot); Hinweis „Vergleich voll“ erscheint auch, wenn die gewählten Modelle durch den Budgetfilter ausgeblendet sind (Ausweg „Leeren“ in der Ablage, wie bei den Karten) – belassen. Neun Mutanten rot (Grenze `>=`→`>`, Spannen-Regel weg, Einheit weg, Spanne in Rangliste/Note-Zeile weg, Knöpfe bleiben, Hinweis weg, Spanne bei Merkmalen). Commit-Hook (Sammellauf) am Bau-Commit: Ergebnis im Commit-Protokoll. Browser 375 px (`dist/`, App 3cccd7ab949c, SW abgemeldet, Caches geleert): voller Vergleich → drei Knöpfe, ein Hinweis, Note-Marke „gleichauf (Spannen überlappen)“, Merkmal „Vorn: … +15 Punkte“; 200 Zeichen lange Namen in Marke und Ranglistenzeile: Seitenbreite 375 px; Konsole ohne App-Fehler.

**Bekannte Grenzen (nicht neu aufrollen):** D29 und Veröffentlichung G1 geprüft (`docs/pruefungen/2026-11-29-veroeffentlichung-g1/bewertung-r1.md`). Mit echten Daten (Spanne ±8) steht die Ranglistenzeile fast immer in der Gruppe („… und n weitere“) – so von D32 gewollt. Spannen sind global (`spanne_plus_minus`), getestete Modelle haben keine. Veröffentlichungsweg unverändert. Nicht auf echtem Android-Gerät geprüft.

**Prüffragen**
1. Stimmt die Spannen-Regel an allen Rändern (Berühren, Spanne bei 0/100 abgeschnitten, gleiche Bestnote, ein Modell ohne Spanne/getestet, Note null, `spanne_plus_minus` 0)? Passt sie genau zu dem, was `notenSkala` anzeigt?
2. Ist der Grund „Spannen überlappen“ nur dann gesetzt, wenn er stimmt, und ist der Hilfetext für alle möglichen Marken richtig und vollständig?
3. D32 (c): Bleiben Fokus und Bedienung intakt (Knopf verschwindet nach Auswahl des dritten Modells, `data-fokus`), auch in der Gruppe „Noch nicht bewertbar“?
4. Steht im Diff etwas, das im öffentlichen Repo nicht stehen darf?
5. Kann die neue Fassung einen installierten Client (alter Service Worker, alter Cache) kaputt oder dauerhaft veraltet lassen?
