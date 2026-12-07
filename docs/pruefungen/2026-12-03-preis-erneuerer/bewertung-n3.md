# Bewertung Codex-Nachprüfung n3 (Runde 6, Commit a97dff6, Basis ba51e5d)

Bericht: `codex-nach-20261205-165055.json` · Codex gpt-6.2-sol medium · Urteil nicht bestanden (schwer 4) · geschlossen: keiner (die konkreten Fälle aus Runde 5 sind laut Prüfer behoben, die Klassen nicht) · Runde 6 über dem Rundenlimit 3 (KERN §3): Der Besitzer entscheidet. Echte Vorlagen: Alle sieben liefern dieselben Ergebnisse wie auf ba51e5d (laut Prüfer). Die Fälle stammen aus der Gegenprobe des Prüfers; selbst nachgestellt habe ich sie nicht, sie sind aber am Code nachvollziehbar.

| Befund | Einordnung | Klasse | Suche | Vorschlag Korrektur |
|---|---|---|---|---|
| N1-01 502 mit abgeschnittenem Body (Content-Length 9, 1 Byte), Chunked ohne Abschluss, `Content-Length : nope` → Wiederholung | bestätigt (am Code: `abrufen` wiederholt 5xx im `HTTPError`-Zweig, bevor der Body gelesen ist) | Wiederholung nach 5xx ohne vollständig geprüften Rahmen | `grep -n "e.code >= 500" werkzeuge/shopabfrage.py` → 1 Stelle | Strukturell: 5xx gar nicht mehr wiederholen (jeder 5xx = Sperre für den Lauf). Ändert die bestehende Regel „5xx einmal wiederholen“ → Besitzer |
| N1-02 `<p title="<style>"><!--><template/>--></style>` | bestätigt (am Code: `_ROH_OEFFNER` erkennt Öffner auch im Attributwert) | Rohtext-Scanner bildet den HTML-Tokenizer nicht nach (Attribute, Kommentarformen, Rohtext-Elemente) | `grep -n "_ROH_OEFFNER" werkzeuge/shopabfrage.py` → `_vorlauf_frei` | Strukturell statt Einzelfall: entweder vollständiger Tokenizer (groß) oder Vorlauf nur mit einer engen Positivliste zulassen bzw. Shops mit Seitenzustand-Nachweis (Galaxus, Saturn/MediaMarkt) im Erneuerer aussetzen → Besitzer |
| N1-03a Datenpflege: zweites Produkt gleicher EAN ohne SKU mit `offers: null` übersehen | bestätigt | Aufrufer ordnen Produkte verschieden zu (SKU gegen EAN) | `grep -n "sku" werkzeuge/datenpflege/abruf.py` → `_angebot_nutzbar` | In `_angebot_nutzbar` alle Produkte mit passender EAN des SKU-Artikels einbeziehen, auch ohne SKU |
| N1-03b `itemCondition: false/null/0/[]/""` → Preis; `UsedCondition` + `availability: " InStock "` → entfällt | bestätigt | Vorhandene, aber ungültige Schema-Werte werden wie fehlende behandelt; Entfallzweig vor Lieferbarkeitsprüfung | `grep -n "_schema_wert(o.get" werkzeuge/shopabfrage.py` → 2 Stellen (`pruefe_angebot`) | Vorhandener Schlüssel muss exakt ein bekannter Wert sein, sonst ungeklärt; beide Werte vor jedem Entfall prüfen |

Muster (Runden 4 bis 6): Jede Runde schließt die gemeldeten Fälle und findet neue Formen derselben vier Klassen. Bei N1-03a und N1-03b ist eine strenge Korrektur absehbar vollständig. N1-01 und N1-02 hängen an Grundsatzfragen (Wiederholungsregel, Rohtext statt Tokenizer). Nach systematic-debugging Phase 4.5 gehören sie zur Architektur, nicht in eine weitere Einzelkorrektur.

## Entscheidung Besitzer (06.12.2026): „Paket neu schneiden“

| Befund | Korrektur | Probe (Mutante rot, Original grün) |
|---|---|---|
| N1-01 | `shopabfrage.abrufen`: 5xx wird nie wiederholt, jeder 5xx sperrt die Domain für den Lauf (der Inhalt einer Fehlerantwort wird nicht gelesen, ihr Rahmen ist nie belegt). Wiederholung nur noch bei Netzfehler oder Zeitüberschreitung ohne gelesenen Status | `D36Abruf.test_n3_01_fuenfhundert_nie_wiederholt` (502 abgeschnitten, Chunked ohne Abschluss, `Content-Length : nope`, 500 vollständig, ungültige Länge; je 1 Abruf, Sperre); `test_d36_01` umgestellt (Budget je Request über Netzfehler-Wiederholung) |
| N1-02 | `preis_erneuern.kandidaten`: Shops mit `verkaeufer_nachweis` (Galaxus, Saturn, MediaMarkt) → Status „ausgesetzt“, kein Abruf, alter Preis bleibt | `test_n3_seitenzustand_shops_ausgesetzt`; `test_kandidaten` und `test_ausgabe_besteht_schranke` angepasst („entfällt“ jetzt über Alternate) |
| N1-03a | `abruf._angebot_nutzbar`: zusätzlich alle Produkte mit EAN des SKU-Artikels, auch ohne SKU | `test_n3_03a_datenpflege_ean_ohne_sku` (gleiche EAN, mit führender Null; Gegenprobe fremde EAN) |
| N1-03b | `pruefe_angebot`: vorhandenes `itemCondition` bzw. `availability` muss genau ein Schema-Text sein, sonst ungeklärt – vor jedem Entfall und jeder Preisfreigabe; fehlender Zustand bleibt Neuware | `test_n3_03b_schema_werte_vorhanden_exakt` (false, null, 0, [], "", Leerraum, Liste, Objekt; UsedCondition neben ungeklärter Lieferbarkeit; Gegenproben) |

Mutantenprobe n3 4/4 rot, r3 15/15 weiter rot. Nicht mehr rot (überdeckt, Prüfungen bleiben als Absicherung im Code): n1 „Kopfende“ und n2 „Länge“ (5xx sperrt jetzt ohnehin ohne Wiederholung, 4xx bleibt Seitenfehler) sowie n2 „Werte“ (`_schema_wert` mit `.strip()` wird von der neuen Wertprüfung vorher abgefangen).

Bekannte Grenze (außerhalb dieses Pakets): Shopabfrage (Workflow `pilot-preise`) und Datenpflege werten Galaxus/Saturn/MediaMarkt weiter über den Seitenzustand aus (D34, Rohtextprüfung aus R3). Für sie gilt die Klasse N1-02 weiter; Folgeaufgabe: Seitenzustand wie im Browser zerlegen oder dort ebenfalls aussetzen.
