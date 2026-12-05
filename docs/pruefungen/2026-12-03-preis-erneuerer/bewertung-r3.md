# Bewertung Codex r3 (medium, nach, Basis f1ced37, Stand 13d07f4): nicht bestanden, schwer 4, mittel 1

Bericht: `codex-nach-20261203-234606.json` · eingeordnet vom Lead (Claude). Geschlossen laut Prüfer: D36-03, D36-05, D36-06 (zuvor D36-01, D36-07). Runde 3 war die letzte gültige Runde (KERN §3): über die offenen Blocker entscheidet der Besitzer.

| Befund | Schwere | Einordnung | Klasse | Suche | Probe (vorgeschlagen) |
|---|---|---|---|---|---|
| R3-01 | schwer | bestätigt (Code): `begin` rettet den Status nur bei `HTTPException`; ein Timeout beim Header-Lesen nach 429 ist `OSError` → Wiederholung, 404 der Wiederholung gilt als Seitenfehler | Rest D36-02: Status nur für eine Ausnahmeart gesichert | `grep -n "except (urllib.error.URLError, TimeoutError, OSError)" werkzeuge/shopabfrage.py` | Server: 429, dann Header-Stillstand → Sperre, genau 1 Request |
| R3-02 | schwer | bestätigt (nachgestellt): `<textarea/>…</textarea>` und `<noscript/>` um das Skript → erneuert; selbstschließendes `<script data-x="__NEXT_DATA__" />` übersehen | Rest D34-01: `html.parser` weicht bei selbstschließenden Nicht-Void-Elementen vom Browser ab | betrifft auch `mms_zustand` (gleicher Parser) | textarea/, noscript/, selbstschließendes Fremdskript |
| R3-03 | schwer | bestätigt (nachgestellt): preisführendes inneres `AggregateOffer` mit `#offer2` und `offers: false` → erneuert | Rest D36-04/D34-02: `angebote_von` löst nur eine Ebene und prüft `offers` auf Wahrheitswert | `angebote_von` (Erneuerer, Shopabfrage, Datenpflege) | verschachtelt, `false`, `0`, in beiden Verbrauchern |
| R3-04 | schwer | bestätigt (nachgestellt): Verkäuferliste am `AggregateOffer` geht beim Auflösen verloren → erneuert | Rest R2-01: Verkäufer nur am Kind-Angebot geprüft | `angebote_von`/`verkaeufer_alle` | fremder Verkäufer am Aggregat |
| R3-05 | mittel | bestätigt (nachgestellt): Alternate OutOfStock + fremder zweiter Verkäufer → entfällt | Rest R2-01: Verkäuferprüfung nach dem Entfallzweig | `pruefe_angebot` Reihenfolge | OutOfStock mit zwei Verkäufern → verworfen |

## Einschätzung (Lead)

Die Reste kommen nicht aus neuen Mechanismen, sondern aus zwei Ansätzen, die Fall für Fall nachgebessert wurden (KERN §4: nach zwei Fehlversuchen Ansatz neu bewerten):

1. **Angebote (R3-03/04/05):** statt Normalisieren beliebiger Formen eine Positivliste: `offers` ist ein `Offer` oder eine Liste von `Offer`, oder ein `AggregateOffer` ohne eigenen Preis und Verkäufer, dessen `offers` eine Liste von `Offer` ist. Jede andere Form zur Ziel-EAN → ungeklärt (verworfen). Verkäufer werden vor jedem Entfallmerkmal geprüft.
2. **Seitenzustand (R3-02):** zusätzlich zur Parserprüfung muss der Rohtext `__NEXT_DATA__` genau einmal enthalten, und zwar im erkannten Skript-Tag; jede andere Fundstelle → kein Nachweis. Analog `__PRELOADED_STATE__` für MMS prüfen.
3. **Abruf (R3-01):** in `begin` jede Ausnahme nach gelesenem Sperr- oder 5xx-Status als Sperre melden, ohne Wiederholung.

Vorschlag: Variante A = Korrektur nach diesem Ansatz als neues Paket (Rundenzählung nach KERN §3 durch den Besitzer); Variante B = Stufe 1 bleibt auf dem Branch, Workflow ohnehin nur manuell (`workflow_dispatch`, kein Push), Blocker als bekannte Grenzen.

## Entscheidung Besitzer (04.12.2026): Variante A, Neuansatz als Paket

| Befund | Korrektur (Neuansatz) | Probe (Mutante rot / Original grün) |
|---|---|---|
| R3-03 | `angebote_von` nach Positivliste: `Offer` (Typ genau `Offer` bzw. `http(s)://schema.org/Offer`, ohne `offers`) oder Liste davon; `AggregateOffer` nur mit Zusammenfassungsschlüsseln (`AGGREGAT_SCHLUESSEL`) und `offers` = Offer oder nicht leere Liste; alles andere `{}` (ungeklärt) | `NachpruefungR3.test_r3_03_positivliste_angebotsformen`, `test_r3_03_datenpflege_verschachtelt` (4 Mutanten) |
| R3-04 | Verkäufer, Preis, Zustand oder Lieferbarkeit am Aggregat sind keine Zusammenfassungsschlüssel → ungeklärt | `test_r3_04_verkaeufer_am_aggregat` |
| R3-05 | `pruefe_angebot`: fremder Verkäufer verwirft bei allen Shops vor jedem Entfallmerkmal; „gebraucht“/„ausverkauft“ nur mit belegtem Shop-Verkäufer (Name erlaubt oder Seitenzustand) | `test_r3_05_verkaeufer_vor_entfall` (3 Mutanten) |
| R3-02 | `zustand_roh`: Merkmal (`__NEXT_DATA__`, `__PRELOADED_STATE__`) im Rohtext genau einmal, im Starttag oder Inhalt eines geschlossenen Skripts; `_vorlauf_frei`: davor kein offener Kommentar, kein offenes textarea/title/style/xmp/iframe/noembed/noframes/noscript/template/script, kein plaintext, kein Skript mit `<!--`; Parser und Rohtext müssen denselben Inhalt liefern | `test_r3_02_seitenzustand_rohtext`, `test_r3_02_mms_rohtext` (6 Mutanten) |
| R3-01 | `_StrengeAntwort.begin`: jede Ausnahme nach gelesenem Sperr- oder 5xx-Status → `UnklarerRahmen(status)` → Sperre ohne Wiederholung; Datenpflege `einmal_abrufen` behandelt `HTTPException` wie `abrufen` (Suche: einziger weiterer Nutzer von `_OPENER`) | `D36Abruf.test_r3_01_stillstand_nach_sperrstatus`, `test_r3_01_datenpflege_stillstand` (2 Mutanten) |

Bewusst verschärft (Gegenproben angepasst): eine zweite Fundstelle des Merkmals, auch im Kommentar oder Datenskript, verwirft jetzt den Nachweis (vorher Nachweis bleibt). Mutantenprobe: 16/16 rot, Original vor und nach jeder Mutante grün (Skript außerhalb des Repos).
