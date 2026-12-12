# Prüfung Runde 8 Preis-Erneuerer (Basis c4ca1c2 → Commit „Codex n4 korrigiert“)

Ziel: Prüfen, ob die Korrekturen zu N1-03a und N1-03b (Runde 7) die Befunde samt Klasse schließen, ohne neue Fehler an den geänderten Stellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-n4.md`.

Betroffene Stellen (Diff ab c4ca1c2): `werkzeuge/datenpflege/abruf.py` (`_angebot_nutzbar`: SKU je Produkt), `werkzeuge/shopabfrage.py` (`SCHEMA_FELDWERTE`, Wertprüfung in `pruefe_angebot`), Tests `test_n4_*` in `tests/test_preis_erneuern.py`.

Selbstprüfung: Mutantenprobe n4 2/2, n3 4/4, r3 15/15 rot, Original grün; Commit-Hook `alle-tests` (Python und Node).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): Galaxus, Saturn, MediaMarkt sind im Erneuerer ausgesetzt; Shopabfrage und Datenpflege werten den Seitenzustand dieser Shops per Rohtextprüfung aus (D34, außerhalb dieses Pakets, Folgeaufgabe). 5xx wird nie wiederholt. PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: Jede unklare Form ergibt keinen Preis (verworfen), nie einen falschen Preis oder ein falsches „entfällt“. Eine Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Kann die Datenpflege einen Preis als nutzbar melden, obwohl ein Angebot passender EAN keinen eigenen, zur eigenen SKU gehörenden Verkäufernachweis hat?
2. Gibt es einen vorhandenen Zustands- oder Lieferbarkeitswert außerhalb der Liste seines Feldes, der einen Preis oder ein „entfällt“ ergibt?
3. Lehnt die neue Positivliste einen gültigen schema.org-Wert ab, der bisher einen Preis oder ein „entfällt“ ergab?
4. Brechen die Änderungen echte Seiten (Vorlagen in `tests/vorlagen/`) oder die Schranke `pruefen-preise`?
