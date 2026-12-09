# Prüfung Runde 9 Preis-Erneuerer (Basis de4c2a1 → Commit „Codex n5 korrigiert“)

Ziel: Prüfen, ob die Korrektur zu N1-03a (Runde 8) den Befund samt Klasse schließt, ohne neue Fehler an der geänderten Stelle.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-n5.md`.

Betroffene Stellen (Diff ab de4c2a1): `werkzeuge/shopabfrage.py` (`galaxus_angebot`: SKU-Muster, Typprüfung `databaseId`), Test `test_n5_03a_galaxus_sku_kanonisch` in `tests/test_preis_erneuern.py`.

Selbstprüfung: Mutantenprobe n5 2/2, n4 2/2, n3 4/4, r3 15/15 rot, Original grün; Commit-Hook `alle-tests` (Python und Node).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): Galaxus, Saturn, MediaMarkt sind im Erneuerer ausgesetzt; Shopabfrage und Datenpflege werten den Seitenzustand dieser Shops per Rohtextprüfung aus (D34, außerhalb dieses Pakets, Folgeaufgabe). 5xx wird nie wiederholt. PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: Jede unklare Form ergibt keinen Preis (verworfen), nie einen falschen Preis oder ein falsches „entfällt“. Eine Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Gibt es einen SKU-Text ungleich der kanonischen URL-SKU, der in `galaxus_angebot` oder über die Datenpflege denselben Verkäufernachweis erhält?
2. Gibt es eine Darstellung von `databaseId` im Seitenzustand (Typ, Form), die einen Nachweis ergibt, obwohl sie nicht genau die Ganzzahl der SKU ist?
3. Lehnt die Änderung eine echte Galaxus-SKU ab, die bisher einen Nachweis ergab (Vorlagen in `tests/vorlagen/`)?
4. Brechen die Änderungen echte Seiten oder die Schranke `pruefen-preise`?
