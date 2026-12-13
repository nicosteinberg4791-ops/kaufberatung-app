# Bewertung Codex Veröffentlichung P0 + P2b r1 (high, erst, Basis 51adcaf, Prüfstand 2007c04)

**Urteil Codex:** nicht bestanden. Im Umfang offen: kritisch 0, schwer 1, mittel 1, gering 0.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| V-01 | schwer | bestätigt: `docs/pruefungen/2026-12-05-p2b/codex-erst-20261205-084840.stderr.txt` Zeile 3 enthält den lokalen Pfad zum Prüfskript (mit Benutzerordner) aus einer PowerShell-Fehlermeldung von `pruefe.ps1`. Sie liegt nicht im App-Code, ist aber nach AGENTS.md im öffentlichen Repo verboten. Die Datei steht nur in unveröffentlichten Branch-Commits (ab dem P2b-r1-Commit); eine Korrektur muss deshalb auch den Verlauf bereinigen (Commit umschreiben oder beim Übernehmen zusammenfassen), nicht nur den Stand. | lokaler Pfad in mitversionierten Prüfprotokollen (`*.stderr.txt`) | `git grep -lE '[A-Za-z]:\\Users\\|C:/Users/' HEAD` → nur diese Datei; auf origin/main kein Treffer | offen |
| V-02 | mittel | bestätigt, Altbestand: Der Sprunglink `#inhalt` (`app/finder/index.html:18`) löst `hashchange` aus, und der Router liest „inhalt“ als leere Adresse und zeigt die Startseite. Dieselben Listener (`popstate`/`hashchange`) gab es schon in 51adcaf (`finder.js` 1352–1353), dort ging der Zustand von Ergebnis, Budget und Fragen genauso verloren. Gegenüber dem Live-Stand also keine Regression; neu betroffen ist nur die Methodikseite. | Sprunglink ändert den Routing-Hash | `grep -n 'href="#' app/finder/index.html` → nur der Sprunglink | offen |

Selbst geprüft vor dem Lauf (a4191d5): `tests/alle-tests.ps1` mit Fehler 0 und Warnungen 0; `app_bauen.py` mit Exit 0 (App bc873d78b2f3); 14 Skripte mit `?v=` in `dist/index.html`. Der Hook des Auftragscommits 2007c04 meldete Fehler 0.

Prüfgrenzen laut Codex: Gesamtsuite und Python-Bau sind dort nicht gelaufen (Schreibzugriff, kein Python); fünf Node-Tests brachen mit EPERM auf Temp ab; einen Browsertest bei 375 px und mit reduzierter Bewegung hat Codex nicht gemacht. Tokens r1: 814.060 Eingabe (101.868 ungecacht), 10.017 Ausgabe.

Nächster Schritt: Der Besitzer entscheidet, ob V-01 (mit Verlaufsbereinigung) und V-02 vor dem Push behoben werden. Danach folgt eine Nachprüfung, die nur die Korrekturstellen umfasst.
