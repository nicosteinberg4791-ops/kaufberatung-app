# Prüfung Runde 5 Preis-Erneuerer (Basis 1ae76c7 → Commit „n1 streng“)

Ziel: Prüfen, ob die strengen Korrekturen N1-01 bis N1-05 die Befunde samt Klasse schließen, ohne neue Fehler an den geänderten Stellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-n1.md`.

Betroffene Stellen (Diff ab 1ae76c7): `werkzeuge/shopabfrage.py` (`angebote_von`, `verkaeufer_alle`, `VERKAEUFER_UNKLAR`, `pruefe_angebot` Galaxus-Zweig, `_vorlauf_frei`, `_ZeilenMerker`, `_StrengeAntwort.begin`); Tests `NachpruefungR3.test_n1_*`, `D36Abruf.test_n1_01_*`, drei angepasste Erwartungen.

Selbstprüfung: Mutantenprobe N1 6/6 rot, R3 15/15 rot, Original grün; Commit-Hook `alle-tests` (Python und Node).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): PreOrder/PreSale/BackOrder = entfällt; Galaxus MARKETPLACE = entfällt (D36 E5b); ein vollständiger 5xx (außer 503) wird einmal wiederholt (bestehende Regel); App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: Jede unklare Form ergibt keinen Preis (verworfen), nie einen falschen Preis oder ein falsches „entfällt“. Eine Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Gibt es eine Form von `offers` oder `seller`, die nicht ausdrücklich zugelassen ist und trotzdem einen Preis oder ein „entfällt“ ergibt?
2. Kann ein Kopf ohne Abschluss oder ein anderer Rahmenfehler nach Sperr- oder 5xx-Status zu einer Wiederholung oder einem Seitenfehler führen (`abrufen`, `einmal_abrufen`)?
3. Kann der Seitenzustand aus einem Bereich kommen, den ein Browser nicht als Skript an dieser Stelle ausführt?
4. Brechen die strengeren Regeln echte Seiten (Vorlagen in `tests/vorlagen/`)?
