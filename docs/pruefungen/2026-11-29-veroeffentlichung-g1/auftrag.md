# Prüfauftrag: Veröffentlichung G1-Korrektur `main` → origin/main und gh-pages (kritisch), Erstprüfung

**Ziel:** Prüfen, ob der Stand `main` bis HEAD (G1-Korrektur D29, Hinweise D29-01…04 behoben in cb04039, Merge der Datenpflege ba51146) gefahrlos auf das öffentliche origin/main und per `werkzeuge/veroeffentlichen.py --stand <HEAD>` auf GitHub Pages gehen kann. Live ist App cd6f226225dc aus 8a41085, Finder-Daten aus ba51146.

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → „Fehler: 0 · Warnungen: 0“; `python -I werkzeuge/datenbank.py pruefen --gegen` → „Fehler 0“.
- `python -I werkzeuge/veroeffentlichen.py --trocken` läuft ohne Abbruch (Herkunft ba51146 ist in HEAD enthalten).
- Der Client gibt fremde Werte (Modellnamen aus finder-daten.json in den Marken `spitzenMarke`/`vornZeile` und im Hilfetext) nur als Text aus.
- Öffentliches Repo: keine Zugangsdaten, persönlichen Daten, lokalen Pfade oder Konto-URLs im Diff, auch nicht in Prüfberichten, Fotos-Bericht und Vorlagen (AGENTS.md, harte Regeln).

**Prüfgegenstand:** Diff `-Basis` 8a41085 bis HEAD ohne `daten/produkte/*.json` (kam per Datenpflege-Routine, nur über die Schranke). Code: `app/finder/finder.js` (`vornZeile`, `spitzenMarke`, `vergleich`, Hilfetext), `app/finder/finder.css` (Winkel `summary::after`, reduzierte Bewegung, `@media (forced-colors: active)`), `tests/test_finder_dom.mjs` (Tests „D29“, „D29-01“…„D29-04“). Doku/Berichte: `docs/**`, `STATUS.md` nur auf persönliche Daten und Widersprüche.

**Selbstprüfung:** Commit-Hooks (Sammellauf) an 2293245 … 047fc4a, am Merge 2506489, an cb04039 und am Commit dieses Auftrags: Fehler 0 · Warnungen 0. D29-01…04: sieben Mutanten rot, mit Korrektur grün. `datenbank.py pruefen --gegen` (30.11.): 339 Modelle, Fehler 0 (62 Abdeckungswarnungen, bekannt). `veroeffentlichen.py --trocken` (30.11.): App e62f534cf898, Inhalt Version 30, Baum geprüft, nichts committet. Geheimnis-Scan `--historie` (30.11.): 2146 Dateistände, 0 Funde. Suche im Diff 8a41085..HEAD nach Namen, E-Mail, Profil- und Laufwerkspfaden: nur Platzhalter (`<vorname>`, `<konto>`) und Fehlalarme (`https:` in Händler-URLs), 0 echte Treffer.

**Bekannte Grenzen (nicht neu aufrollen):** G1-Korrektur einzeln geprüft (Codex medium bestanden mit Hinweisen); D29-01…04 behoben in cb04039, Einordnung `docs/pruefungen/2026-11-28-g1-korrektur/bewertung-r1.md`, nicht nachgeprüft (kein Blocker, KERN §3). Hilfetext-Wortlaut vom Besitzer freigegeben (30.11.2026). Windows-Kontrastmodus nicht im echten Browser eingeschaltet (nur Quelltext und geladene Regel geprüft). Veröffentlichungsweg r3 bestanden (`docs/pruefungen/2026-11-28-veroeffentlichung/`), seitdem unverändert. VER-02 angenommen. Nicht auf echtem Android-Gerät geprüft.

**Prüffragen**
1. Steht im Diff etwas, das im öffentlichen Repo nicht stehen darf (auch in eingebetteten Codex-Aufträgen, `bericht.json`, Vorlagen)?
2. Kann die neue Fassung einen installierten Client (alter Service Worker, alter Cache) kaputt oder dauerhaft veraltet lassen?
3. Kann ein Modellname aus den Daten in den Marken oder im Hilfetext als HTML wirken oder die Seite stören (leer, sehr lang, fehlender Wert)?
4. Sind die Korrekturen D29-01…04 in cb04039 vollständig und ohne neue Fehler (Hilfetext deckt alle vier Marken, Grenzwerttest 3 Punkte, Winkellage offen/zu, Kontrastregel greift für alle Winkel)?
5. Passt der Merge der Datenpflege (nur `daten/produkte/`) zum Bau und zur Herkunftsprüfung?
