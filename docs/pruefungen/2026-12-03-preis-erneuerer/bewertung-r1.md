# Bewertung Codex r1 (medium, erst, Basis 60f3ed5, Stand 07bcbfa): nicht bestanden, schwer 6, mittel 3

Bericht: `codex-erst-20261203-162234.json` · eingeordnet vom Lead (Claude), Korrekturen noch offen (Übergabe).

| Befund | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| D36-01 | schwer | bestätigt: `lauf` zählt je `holen`, `shopabfrage.abrufen` kann intern wiederholen → 251 Requests möglich | Budget je Request statt je Aufruf | `grep -n "holen(" werkzeuge/preis_erneuern.py` → robots- und Seitenabruf; Wiederholung nur in `abrufen` | Test: 249 + HTTP 500 mit Wiederholung → höchstens 250 Requests; Mutante (Zählung je Aufruf) rot |
| D36-02 | schwer | bestätigt: 429/403 mit unklarem Rahmen wird als Seitenfehler gewertet, Domain bleibt offen | Sperrstatus geht in Fehlermeldung verloren | `grep -n "UnklarerRahmen\|nur_seite" werkzeuge/*.py` | Test: 429 + Rahmenfehler → Domain gesperrt |
| D36-03 | schwer | bestätigt für `Zustand …` (UnknownCondition o. ä. wird „entfällt“); PreOrder/PreSale/BackOrder/InStoreOnly: bewusste Entscheidung (nicht lieferbare Neuware beim Shop, FORMAT verlangt „lieferbar“), Besitzer kann ändern | Entfall aus Fehlertext-Präfix statt strukturiertem Merkmal | `grep -n "MARKTPLATZ\|AUSVERKAUFT" werkzeuge/preis_erneuern.py` | Test UnknownCondition → verworfen; gebraucht (UsedCondition) → entfällt bleibt |
| D36-04 | schwer | bestätigt: ein gültiges und ein ungeklärtes Angebot derselben EAN → gültiges übernommen | Mehrdeutigkeit ignoriert ungeklärte Alternativen | Z. 140–152 `bewerten` | Test 110 € + 999 € → verworfen |
| D34-01 | schwer | bestätigt: JSON-LD `seller.name: Galaxus` überspringt den RETAIL-Nachweis | Verkäufernachweis optional statt Pflicht | `grep -n "verkaeufer_nachweis" werkzeuge/shopabfrage.py` (auch Saturn/MediaMarkt prüfen) | Test Galaxus mit Seller-Name ohne `__NEXT_DATA__` → verworfen |
| D36-05 | schwer | bestätigt: unmögliche Daten (2099-99-99) und Mischeinträge (`entfaellt` + Preisfelder) werden angenommen → strikt prüfen; Bindung an Basis-URL/Korridor in der App: bewusste Entscheidung (Schranke `pruefen-preise` prüft vor jeder Veröffentlichung, App liest nur die eigene gh-pages-Datei; Besitzer kann Verdopplung in der App verlangen) | Datum nur per Regex, Eintragsform nicht exklusiv | `grep -n "DATUM" app/finder/bewertung.js` | Tests ungültiges Datum, Mischeintrag; Mutanten rot |
| D36-06 | mittel | bestätigt: abschließendes `?` wird durchgelassen | leerer Trenner | `url_pruefen` | Test `…html?` → abgelehnt |
| D36-07 | mittel | bestätigt: ohne Produktdateien `pruefen-preise` Fehler 0 | leere Grundlage gilt als gültig | `alle_pruefen` | Test leerer Produktordner → Fehler |
| D34-02 | mittel | bestätigt: Datenpflege-Hinweis Galaxus ignoriert Verfügbarkeit/Währung/Zustand | Hinweis nicht aus geprüftem Angebot | `galaxus_eigenes_angebot` in `abruf.py` | Test OutOfStock/USD → nicht nutzbar |

Besitzer (03.12.2026, „Ja, korrigieren“): PreOrder/PreSale/BackOrder = entfällt, App prüft URL/Korridor nicht selbst (Schranke), 404/410 = verworfen – eingetragen in D36 (Nachtrag).

## Korrekturen (gebündelt, ein Commit nach 07bcbfa)

| Befund | Korrektur (Klasse) | Probe (Mutante rot / Original grün) |
|---|---|---|
| D36-01 | `shopabfrage.abrufen(url, vor_versuch)` ruft den Zähler vor jedem Request, auch vor der Wiederholung; `lauf` zählt nur dort, Grenze erreicht → `Obergrenze`, „nicht_abgefragt“, keine Sperre | `test_d36_01_budget_je_request` (Grenze 2/3, 249 + Wiederholung → 250), `D36Abruf.test_d36_01_vor_versuch_je_request` (lokaler Server, HTTP 500): 2 Mutanten rot |
| D36-02 | `UnklarerRahmen` trägt den Status; 401/403/429/503/5xx mit unklarem Rahmen → `HTTP <n> (Rahmen unklar)`; `nur_seite` liest den Status auch mit Zusatz | `test_d36_02_sperrstatus_mit_unklarem_rahmen` (429/403/502 sperren, 404 nicht), `test_nur_seite` |
| D36-03 | Merkmal `daten["entfall"]` in `pruefe_angebot` (Positivlisten `ENTFALL_LIEFERBAR`, `ENTFALL_ZUSTAND`, `ENTFALL_GALAXUS`); `bewerten` liest nur das Merkmal, nie den Fehlertext | `test_d36_03_entfall_nur_mit_merkmal` (UnknownCondition, unbekannter Galaxus-Typ → verworfen) |
| D36-04 | gültiges Angebot neben ungeklärtem derselben EAN → verworfen „mehrdeutig“; eindeutig weggefallene Angebote und andere EAN stören nicht | `test_d36_04_gueltig_neben_ungeklaert` (999 €, USD, LimitedAvailability) |
| D34-01 | bei `verkaeufer_nachweis` ist der Seitenzustand Pflicht; JSON-LD-Name ersetzt ihn nie, fremder Name verwirft (Saturn/MediaMarkt mit, dort unverändert streng) | `test_d34_01_galaxus_nachweis_pflicht` |
| D36-05 | `datumOk` (echtes Kalenderdatum) für alle Datumsfelder; Eintrag mit Schlüssel `entfaellt` zählt nur als genaue entfällt-Form, nie als Preis | `test_bewertung.mjs` „D36-05“ (2099-99-99, 30.02., Mischeinträge): 2 Mutanten rot |
| D36-06 | `url_erlaubt`: jedes `?` in der URL verboten | `test_d36_06_leeres_query`, `test_url_regeln_ohne_abruf` (`…html?`, `…html?#`) |
| D36-07 | `alle_pruefen` ohne Produktdateien → Fehler (damit `pruefen`, `pruefen-preise`, `grundlagen`); `preise_datei_fehler` ohne Daten → Fehler | `LeereGrundlage` (2 Tests): 2 Mutanten rot |
| D34-02 | `abruf.eigenes_angebot`: `als_preis_nutzbar` nur, wenn alle Angebote des Artikels `pruefe_angebot` bestehen und genau ein Preis bleibt; gleiche Klasse beim Saturn/MediaMarkt-Hinweis mit korrigiert; `gruende` ausgegeben | `DatenpflegeHinweis` (OutOfStock, USD, gebraucht, fremder Verkäufer): 2 Mutanten rot |

Mutantenprobe: 13/13 rot, Original vor und nach jeder Mutante grün (Skript außerhalb des Repos). Nächster Schritt: Nachprüfung `-Art nach -Vorbericht codex-erst-20261203-162234.json -Bewertung bewertung-r1.md -Basis 07bcbfa`.
