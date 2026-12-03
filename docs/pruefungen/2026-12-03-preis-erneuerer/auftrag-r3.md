# Nachprüfung r3 Preis-Erneuerer (Basis f1ced37 → Korrektur-Commit r2)

Ziel: Prüfen, ob die r2-Befunde (D36-02, D36-03, D36-04, D34-01, R2-01, D36-05, D36-06, D34-02) samt Klasse behoben sind, ohne neue Fehler an den Korrekturstellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `node --test tests/test_bewertung.mjs` → fail 0
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund Korrektur und Probe laut Tabelle „Korrekturen r2“ in `bewertung-r2.md`.

Betroffene Stellen (Diff ab f1ced37): `werkzeuge/shopabfrage.py` (`angebote_von`, `_schema_wert`, `verkaeufer_alle`, `pruefe_angebot`, `next_zustand`, `_Seitenteile`, `_StrengeAntwort.begin`, `url_erlaubt`), `app/finder/bewertung.js` (`genauSchluessel`, `preiseUeberlagern`), Tests (`NachpruefungR2`, `D36Abruf`, „R2 (D36-05)“).

Selbstprüfung: Testdateien oben grün (130 Python, 71 Node); Mutantenprobe 12/12 rot, Original grün; Commit-Hook `alle-tests` (Ergebnis im Commit-Protokoll).

Bekannte Grenzen / Besitzerentscheidungen (keine Befunde): PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst (Schranke `pruefen-preise`); HTTP 404/410 = verworfen; Workflow nur `workflow_dispatch`. Testumgebung ohne beschreibbares Temp-Verzeichnis ist kein Befund.

Prüffragen:
1. Kann ein bereits gelesener Sperrstatus (401/403/429/503) auf irgendeinem Weg aus `abrufen` als Seitenfehler herauskommen?
2. Entsteht „entfällt“ noch aus einem Wert außerhalb `Wert`/`http(s)://schema.org/Wert` oder ohne Merkmal?
3. Kann ein vorhandener Angebotseintrag still wegfallen, sodass ein gültiger Preis neben ihm übernommen oder als nutzbar gemeldet wird?
4. Kann der Galaxus-Nachweis aus etwas anderem als genau einem echten, geschlossenen `__NEXT_DATA__`-Skript kommen; prüft jeder Pfad alle genannten Verkäufer?
5. Nimmt `preiseUeberlagern` noch eine Datei oder einen Eintrag außerhalb der genauen Form an; lässt `url_erlaubt` einen leeren Trenner durch?
