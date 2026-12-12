# Prüfung Runde 6 Preis-Erneuerer (Basis ba51e5d → Commit „n2 korrigiert“)

Ziel: Prüfen, ob die Korrekturen N1-01, N1-02, N1-03a und N1-03b die Befunde der Runde 5 samt Klasse schließen, ohne neue Fehler an den geänderten Stellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Abschnitt „Entscheidung Besitzer“ in `bewertung-n2.md`.

Betroffene Stellen (Diff ab ba51e5d): `werkzeuge/shopabfrage.py` (`_genau_typ`, `_schema_wert`, `_vorlauf_frei`, `auswerten_seite`, `_StrengeAntwort.begin`); Tests `NachpruefungR3.test_n2_*`, `D36Abruf.test_n2_01_*` samt Serverpfad `/laenge_*`.

Selbstprüfung: Mutantenprobe n2 6/6, n1 6/6, r3 15/15 rot, Original grün; Commit-Hook `alle-tests` (Python und Node).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): PreOrder/PreSale/BackOrder = entfällt; Galaxus MARKETPLACE = entfällt (D36 E5b); ein vollständiger 5xx (außer 503) mit eindeutigem Rahmen wird einmal wiederholt (bestehende Regel); App prüft URL/Korridor nicht selbst; HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Sichere Richtung ist gewollt: Jede unklare Form ergibt keinen Preis (verworfen), nie einen falschen Preis oder ein falsches „entfällt“. Eine Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Kann ein Rahmenfehler (Kopf, Länge, Transfer-Encoding) nach Sperr- oder 5xx-Status noch zu einer Wiederholung oder einem Seitenfehler führen (`abrufen`, `einmal_abrufen`)?
2. Kann ein Kommentar oder eine andere Rohtextform vor dem Seitenzustand vom Browser anders begrenzt werden als von `_vorlauf_frei`, sodass ein inaktiver Zustand als Nachweis gilt?
3. Werten Erneuerer, Shopabfrage und Datenpflege eine Seite mit ungeklärtem Angebot passender EAN noch verschieden?
4. Gibt es einen Typ- oder Schema-Wert außerhalb der exakten Schreibweisen, der einen Preis oder ein „entfällt“ ergibt?
5. Brechen die strengeren Regeln echte Seiten (Vorlagen in `tests/vorlagen/`)?
