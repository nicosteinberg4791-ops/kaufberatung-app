# Nachprüfung r2 Preis-Erneuerer (Basis 07bcbfa → Korrektur-Commit)

Ziel: Prüfen, ob die neun bestätigten r1-Befunde (D36-01..07, D34-01/02) samt ihrer Fehlerklasse behoben sind, ohne neue Fehler an den Korrekturstellen.

Fertigkriterien:
- `python -X utf8 -m unittest tests.test_preis_erneuern tests.test_shopabfrage` → OK
- `node --test tests/test_bewertung.mjs` → fail 0
- `python -I werkzeuge/datenbank.py pruefen` → Fehler 0
- Je Befund die Korrektur und Probe laut Tabelle „Korrekturen“ in `bewertung-r1.md`.

Betroffene Stellen (Diff ab 07bcbfa): `werkzeuge/shopabfrage.py` (`pruefe_angebot`, `UnklarerRahmen`, `abrufen`, `url_erlaubt`, ENTFALL_*), `werkzeuge/preis_erneuern.py` (`nur_seite`, `bewerten`, `lauf`/`budget`), `werkzeuge/datenbank.py` (`alle_pruefen`, `preise_datei_fehler`), `werkzeuge/datenpflege/abruf.py` (`eigenes_angebot`, `_angebot_nutzbar`), `app/finder/bewertung.js` (`datumOk`, `preiseUeberlagern`), Tests dazu.

Selbstprüfung: Testdateien oben grün; `tests/alle-tests.ps1` (Ergebnis im Commit-Protokoll); Mutantenprobe 13/13 rot, Original grün.

Bekannte Grenzen / Besitzerentscheidungen (03.12.2026, keine Befunde): PreOrder/PreSale/BackOrder = entfällt; App prüft URL/Korridor nicht selbst (Schranke `pruefen-preise`); HTTP 404/410 = verworfen. Workflow bleibt nur `workflow_dispatch`, kein Push.

Prüffragen:
1. Kann irgendein Pfad (robots.txt, Seite, Wiederholung, `--zeige`) mehr als `GRENZE` Requests je Domain auslösen?
2. Geht ein Sperrstatus (401/403/429/503) auf irgendeinem Weg in eine Seitenfehler-Meldung über?
3. Gibt es noch eine Stelle, an der „entfällt“ ohne strukturiertes Merkmal entsteht, oder ein gültiger Preis trotz ungeklärtem Angebot derselben EAN übernommen wird?
4. Kann bei Saturn/MediaMarkt/Galaxus ein Angebot ohne Seitenzustand-Nachweis gültig werden?
5. Nimmt die App noch ein ungültiges Datum oder einen Mischeintrag an; lässt `url_erlaubt`/`url_pruefen` noch einen leeren Trenner durch?
