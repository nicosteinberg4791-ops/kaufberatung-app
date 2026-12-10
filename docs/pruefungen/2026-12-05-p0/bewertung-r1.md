# Bewertung Codex P0 r1 (medium, Basis 51adcaf, Prüfstand 6a802f4)

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| P0-01 | schwer | bestätigt (nur Prüfauftrag): Der Aufruf `python -I -m unittest tests.test_app` aus `tests/` ist falsch formuliert, der Code ist nicht betroffen. Der Commit-Hook führt `unittest discover -s tests -t tests -p 'test_*.py'` aus und meldet für 6a802f4 „OK unittest tests/test_*.py“. Künftige Aufträge nennen die Discovery-Variante. | Auftragsangabe | `grep -rn "unittest tests.test_app" docs/pruefungen` → nur dieser Auftrag | entfällt (kein Code) |
| P0-02 | mittel | bewusste Entscheidung: Ab P2b zeigt die Methodikseite nur Zahlen aus den geprüften Daten (`KBBewertung.methodik(S.daten)`, Regeln). Ohne `finder-daten.json` ist die Fehlermeldung mit „Neu laden“ deshalb richtig; ein Platzhalter mit Text ohne Daten widerspräche „nichts Erfundenes“ (AGENTS.md). | – | – | – |
| P0-03 | mittel | bestätigt, behoben im P2b-Commit: neuer Test „Codex P0-03“ löst `hashchange` von der geöffneten Startseite zu `#s=methodik` aus und prüft die Überschrift. | Testlücke Router | `grep -n "hashchange" tests/test_finder_dom.mjs` → nur der neue Test | Codex-Mutante `alsAdresse` ohne Kategorie → `""`: neuer Test rot (dazu P2b-Leistenlinktest), Original 74/74 grün |

Nachprüfung: kein Blocker im Code. P0-01 betrifft nur den Auftrag. Die Korrektur zu P0-03 prüft Codex mit P2b (Prüffrage im P2b-Auftrag).
