# Prüfung Runde 7 Preis-Erneuerer (Basis a97dff6 → Commit „n3 neu geschnitten“)

Ziel: Prüfen, ob der neue Zuschnitt (Besitzer 06.12.2026) die Befunde der Runde 6 samt Klasse für den Preis-Erneuerer schließt, ohne neue Fehler an den geänderten Stellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-n3.md`.

Betroffene Stellen (Diff ab a97dff6): `werkzeuge/shopabfrage.py` (`abrufen` ohne 5xx-Wiederholung, `pruefe_angebot` Wertprüfung), `werkzeuge/preis_erneuern.py` (`kandidaten`: Status „ausgesetzt“, Kopfkommentar), `werkzeuge/datenpflege/abruf.py` (`_angebot_nutzbar`), Tests `test_n3_*`, `D36Abruf.test_n3_01_*`, angepasst `test_d36_01`, `test_kandidaten`, `test_ausgabe_besteht_schranke`, `test_n2_01` (Gegenprobe).

Selbstprüfung: Mutantenprobe n3 4/4, r3 15/15 rot, Original grün (drei ältere n1/n2-Mutanten überdeckt, siehe Bewertung); Commit-Hook `alle-tests` (Python und Node).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): Galaxus, Saturn, MediaMarkt sind im Erneuerer ausgesetzt (kein Abruf, alter Preis bleibt); Shopabfrage und Datenpflege werten den Seitenzustand dieser Shops weiter aus (D34, außerhalb dieses Pakets, Folgeaufgabe). 5xx wird nie wiederholt (ersetzt die alte Regel). PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: Jede unklare Form ergibt keinen Preis (verworfen), nie einen falschen Preis oder ein falsches „entfällt“. Eine Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Kann der Erneuerer nach einem gelesenen Sperr- oder 5xx-Status noch einen weiteren Request an dieselbe Domain senden oder den Fehler als Seitenfehler werten?
2. Kann der Erneuerer eine Seite eines Shops mit Seitenzustand-Nachweis abrufen oder daraus einen Preis bzw. „entfällt“ übernehmen?
3. Werten Erneuerer, Shopabfrage und Datenpflege ein ungeklärtes Angebot passender EAN noch verschieden?
4. Gibt es einen vorhandenen Zustands- oder Lieferbarkeitswert außerhalb der exakten Schema-Form, der einen Preis oder ein „entfällt“ ergibt?
5. Brechen die Änderungen echte Seiten (Vorlagen in `tests/vorlagen/`) oder die Schranke `pruefen-preise`?
