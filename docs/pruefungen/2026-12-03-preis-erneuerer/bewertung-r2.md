# Bewertung Codex r2 (medium, nach, Basis 07bcbfa, Stand f1ced37): nicht bestanden, schwer 5, mittel 3

Bericht: `codex-nach-20261203-223038.json` · eingeordnet vom Lead (Claude). Geschlossen laut Prüfer: D36-01, D36-07.

| Befund | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| D36-02 | schwer | bestätigt: Headerfehler in `super().begin()` (101 Header) nach gelesenem 429 verliert den Status | Sperrstatus geht verloren, wenn der Rahmenfehler aus dem Headerparser kommt | `grep -n "raise UnklarerRahmen\|super().begin" werkzeuge/shopabfrage.py` → nur `begin` | Server 429/404 mit 101 Headern |
| D36-03 | schwer | bestätigt: `_endung` schneidet jeden Namensraum ab (`https://example.org/UsedCondition` → entfällt) | Wert ohne Namensraumprüfung | `grep -n "_endung(" werkzeuge/*.py` → Zustand, Lieferbarkeit (Entscheidung); `priceType` und `--zeige` nur Anzeige/Ausschluss | fremder Namensraum bei Zustand und Lieferbarkeit |
| D36-04 | schwer | bestätigt: `angebote_von` verwirft nicht-Objekt-Einträge (Verweis als Text) still | unauflösbare Angebote fallen weg statt ungeklärt | `angebote_von` einziger Normalisierer (Erneuerer, Shopabfrage, Datenpflege) | AggregateOffer/Liste mit Text, Zahl, Liste |
| D34-01 | schwer | bestätigt: `next_zustand` sucht im Rohtext (Kommentar zählt), `\bid` trifft `data-id` | Seitenzustand per Regex statt HTML-Parser | `mms_zustand` nutzt schon `seitenzerlegung` (Kommentar, template, noscript ausgeschlossen) | Kommentar, template, noscript, data-id, ID, type, ungeschlossen, fremdes Zusatzskript |
| R2-01 | mittel | bestätigt: `verkaeufer_von` liest nur den ersten Listeneintrag | Verkäuferliste nur teilweise geprüft | auch Nicht-Nachweis-Shops (Alternate/Proshop) betroffen, dort mit korrigiert | Galaxus und Alternate mit zwei Verkäufern |
| D36-05 | schwer | bestätigt: Dateistand ungeprüft, Zusatzschlüssel im Preiseintrag angenommen | Eintragsform nicht exklusiv (Datei, Preiseintrag) | `preiseUeberlagern` einzige Leseseite (`finder.js:1148`) | ungültiger/fehlender Dateistand, Dateischlüssel, Preis-Zusatzschlüssel |
| D36-06 | mittel | bestätigt: `url_erlaubt` lässt `…#` durch (nur `url_pruefen` sperrt) | leerer Trenner nur an einer Stelle | `url_erlaubt` auch direkt in `shopabfrage.py` genutzt | `#`, `#x`, `?#` |
| D34-02 | mittel | bestätigt: gleiche Ursache wie D36-04 im Datenpflege-Hinweis | wie D36-04 | `_angebot_nutzbar` nutzt `angebote_von` | Galaxus mit Verweis in AggregateOffer |

## Korrekturen r2 (gebündelt)

| Befund | Korrektur | Probe (Mutante rot / Original grün) |
|---|---|---|
| D36-02 | `_StrengeAntwort.begin` reicht den gelesenen Status an jede HTTPException aus `super().begin()` weiter | `D36Abruf.test_d36_02_…` (+ `/429_kopf`, `/404_kopf`) |
| D36-03 | `_schema_wert`: nur `Wert` oder `http(s)://schema.org/Wert`; Fremdes bleibt ungeklärt (verworfen) | `NachpruefungR2.test_d36_03_fremder_namensraum` |
| D36-04, D34-02 | `angebote_von`: vorhandener, nicht auflösbarer Eintrag wird `{}` → „kein Preis“ → ungeklärt | `test_d36_04_unaufgeloester_verweis`, `test_d34_02_datenpflege_unaufgeloest` (3 Mutanten) |
| D34-01 | `next_zustand` über `seitenzerlegung`: nur echtes Skriptelement mit `id` genau `__NEXT_DATA__` und `type` `application/json`; anders deklariertes Skript mit `__NEXT_DATA__` verwirft | `test_d34_01_seitenzustand_nur_echtes_skript` (2 Mutanten) |
| R2-01 | `verkaeufer_alle`: jeder genannte Verkäufer muss erlaubt sein (Nachweis-Shops und übrige) | `test_r2_01_alle_verkaeufer` (2 Mutanten) |
| D36-05 | Datei genau `{stand, preise}` mit gültigem `stand`; Preiseintrag genau `{eur, haendler, url, stand}` | `test_bewertung.mjs` „R2 (D36-05)“ (2 Mutanten) |
| D36-06 | `url_erlaubt` sperrt auch jedes `#` | `D36Abruf.test_d36_06_…` (+ `#`, `#x`, `?#`) |

Mutantenprobe r2: 12/12 rot, Original vor und nach jeder Mutante grün (Skript außerhalb des Repos). Runde 3 ist die letzte (KERN §3); über offene Blocker danach entscheidet der Besitzer.
