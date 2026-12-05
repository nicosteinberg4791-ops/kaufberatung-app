# Prüfung Neuansatz Preis-Erneuerer (Basis 2f86d18 → Commit „Neuansatz“)

Ziel: Prüfen, ob der Neuansatz die r3-Befunde (R3-01 bis R3-05) samt Klasse schließt, ohne neue Fehler an den geänderten Stellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-r3.md`.

Betroffene Stellen (Diff ab 2f86d18 = r3-Stand 13d07f4, auf `main` 770e31a rebased; r3-Bericht nennt noch 13d07f4): `werkzeuge/shopabfrage.py` (`_genau_typ`, `AGGREGAT_SCHLUESSEL`, `_einzelangebot`, `angebote_von`, `pruefe_angebot`, `_vorlauf_frei`, `zustand_roh`, `mms_zustand`, `next_zustand`, `_StrengeAntwort.begin`), `werkzeuge/datenpflege/abruf.py` (`einmal_abrufen`), Tests (`NachpruefungR3`, `D36Abruf.test_r3_01_*`, zwei angepasste Gegenproben).

Selbstprüfung: alle Python-Tests 397 OK; Mutantenprobe 16/16 rot, Original grün; Commit-Hook `alle-tests` (Python und Node) grün nach dem Rebase.

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: jede unklare Form → kein Preis (verworfen), nie ein falscher Preis oder ein falsches „entfällt“. Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Gibt es eine Angebotsform, die nicht `Offer`/Liste/zusammenfassendes `AggregateOffer` ist und trotzdem einen Preis oder ein „entfällt“ ergibt (Erneuerer, Shopabfrage, Datenpflege)?
2. Kann „entfällt“ entstehen, ohne dass der Verkäufer als der Shop selbst belegt ist, oder neben einem fremden Verkäufer?
3. Kann der Seitenzustand aus etwas kommen, das ein Browser nicht als ausführbares bzw. Datenskript an dieser Stelle liest (Rohtext-Vorlauf, Parserabweichung)?
4. Kann ein gelesener Sperr- oder 5xx-Status auf irgendeinem Weg zu einer Wiederholung oder einem Seitenfehler führen (`abrufen`, `einmal_abrufen`)?
