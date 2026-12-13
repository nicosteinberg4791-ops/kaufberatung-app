# Prüfauftrag Erneuerer: Seitenzustand-Shops wieder abfragen – erst

**Ziel:** Prüfen, ob der Preis-Erneuerer Galaxus, Saturn und MediaMarkt wieder abfragen kann, ohne dass ein Preis ohne Verkäufernachweis aus dem Seitenzustand (wie im Browser zerlegt) in `preise.json` gelangt.

**Umfang:** Diff ab `d7a7059` (main, enthält Erneuerer Codex n6 und Seitenzustand Codex nach R1 bestanden). Befunde außerhalb nach KERN §3 (Altcode); bekannte offene Hinweise SZ-N01/N02 (`ist_challenge`) sind eine eigene Folgeaufgabe.

**Fertigkriterien:**
1. `powershell -File tests/alle-tests.ps1` → Fehler 0
2. `python -X utf8 -I -m unittest discover -s tests -t tests -p test_preis_erneuern.py` → OK
3. Für Quellen mit `verkaeufer_nachweis` entsteht ein Preis im Erneuerer nur über `shopabfrage.pruefe_angebot` mit dem Seitentext, also mit `zustand_browser`-Nachweis.

**Betroffene Dateien:** `werkzeuge/preis_erneuern.py` (`kandidaten`, Kopfkommentar), `tests/test_preis_erneuern.py` (`test_seitenzustand_shops_wieder_abgefragt`, `test_seitenzustand_shop_im_lauf`, `test_kandidaten`, `test_ausgabe_besteht_schranke`), `docs/entscheidungen.md` (D34-Nachtrag), `STATUS.md`.

**Selbstprüfung:** `test_preis_erneuern.py` 53 OK · Mutante Aussetzung zurück → 3 rot · Mutante `_ausfuehrbar` immer wahr → Gegenprobe „Typ nur Leerraum“ rot · alle-tests über Commit-Hook.

**Bekannte Grenzen / Entscheidungen (keine Befunde):** Besitzerentscheidung 12.12.2026 „Alle drei wieder an“. MediaMarkt antwortete am 10.12. mit 403; eine Sperre sperrt die Domain für den Lauf, alter Preis bleibt. Kein Livelauf in diesem Paket.

**Prüffragen:**
1. Gibt es im Erneuerer einen Weg (Bewertung, Lauf, Ausgabe, Datenpflege-Hinweis, Workflow), auf dem für Galaxus/Saturn/MediaMarkt ein Preis ohne Seitenzustand-Nachweis übernommen oder ein Preis fälschlich als „entfällt“ markiert wird?
2. Hing außer `kandidaten` noch Code an der Aussetzung (Status „ausgesetzt“, Zähler, Berichte, Workflow-Ausgaben), der jetzt toten oder falschen Zustand hat?
3. Decken die neuen Tests den Nachweis im ganzen Lauf ab (Kandidat → Abruf → Bewertung → Ausgabe → Schranke), auch für Galaxus und MediaMarkt?
