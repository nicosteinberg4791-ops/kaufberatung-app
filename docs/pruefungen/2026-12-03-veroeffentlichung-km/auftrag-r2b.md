# Nachprüfung Runde 2 (ergänzt): Korrekturen KM-01 bis KM-05 und Mitläufer bis zum Push

**Ziel:** Die Korrekturen zu KM-01–KM-05 aus Runde 1 sind richtig und vollständig je Klasse, und die übrigen Änderungen seit 60f3ed5 stehen einem Push nicht im Weg.

**Prüfgegenstand:** Diff 60f3ed5..HEAD = drei Commits: 2a7bc04 (Preiswecker ohne Laufzeitgrenze, andere Sitzung), 709d8a5 (Test Preise: Pfade maskieren, andere Sitzung) und der rebaste Korrekturcommit KM. Die Finder-Bewegung (D38) ist nicht enthalten und geht nicht mit. Der Auftrag `auftrag-r2.md` (daneben) gilt weiter; hier nur die Ergänzungen.

**Ergänzungen gegenüber auftrag-r2.md**
- `daten/schema/kategorien.json`: `kuechenmaschine_kochen.gewichte_version` = `{nummer 2, stand 2026-12-04}`. Grund: KM-05 ändert die Antwortgewichte der Abo-Frage gegenüber 60f3ed5; die Freigabeschranke (`werkzeuge/datenbank.py`, Referenzvergleich, Test `test_freigabe.Lokal.test_cli_gegen_commit`) verlangt dann höhere Nummer und neuen Stand. Die Kategorie ist noch nicht live (Live-Herkunft 3d7083e). Besitzerentscheidung 03.12.2026.
- `tests/test_datenbank.py`: `FASSUNG_SPAETER`, `als_erstfassung` (Altschema-Vergleiche mit Erstfassung); Mutante „Schema Fassung 1“ rot.
- 709d8a5: `tests/test_app.py` maskiert eigene Pfade vor der Spurensuche (nur Test).
- 2a7bc04: `.github/workflows/preise.yml` (Laufzeitschritt entfernt), `werkzeuge/preiswecker.py` (`ENDE` nur Anzeige, 2027-12-31), `tests/test_app.py` (`test_ohne_laufzeitgrenze`). Besitzerentscheidung laut Commit-Nachricht.

**Fertigkriterien**
- `python -I werkzeuge/datenbank.py pruefen --gegen 60f3ed536a0c109ceefbdc42d21d9e7216414082` → `Fehler 0`
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0` (lief als Commit-Hook)
- Bau `python -I werkzeuge/app_bauen.py` → Exit 0, 16 Kategorien

**Prüffragen (zusätzlich zu auftrag-r2.md)**
5. Ist Fassung 2 für eine noch nicht veröffentlichte Kategorie mit der Schranke und der Veröffentlichung (`werkzeuge/veroeffentlichen.py`, Referenz Live-Herkunft) verträglich, ohne dass irgendwo Fassung 1 erwartet wird?
6. Kann 2a7bc04 nach dem Push den täglichen Preiswecker in einen Fehlerzustand bringen (Workflow-Bedingungen, Anzeige `ENDE` im Ratgeber)?
