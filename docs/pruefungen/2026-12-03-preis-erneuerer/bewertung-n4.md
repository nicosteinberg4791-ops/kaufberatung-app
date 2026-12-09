# Bewertung Codex-Nachprüfung n4 (Runde 7, Commit c4ca1c2, Basis a97dff6)

Bericht: `codex-nach-20261207-133207.json` · Codex gpt-6.2-sol medium · Urteil nicht bestanden (schwer 2) · geschlossen: N1-01 (5xx nie wiederholt), N1-02 (Seitenzustand-Shops ausgesetzt) · Runde 7 über dem Rundenlimit 3 (KERN §3): Der Besitzer entscheidet. Prüfgrenze laut Prüfer: Der reguläre Unittest-Lauf war in seiner Umgebung blockiert (Temp-Ordner nicht beschreibbar); 150 Tests liefen mit Ersatz. Die sieben echten Vorlagen ergeben dieselben Ergebnisse wie auf a97dff6.

| Befund | Einordnung | Klasse | Suche | Vorschlag Korrektur |
|---|---|---|---|---|
| N1-03a Datenpflege: EAN-Treffer ohne bzw. mit anderer SKU wird mit der SKU aus der URL geprüft und erbt so den Verkäufernachweis des ersten Produkts (Galaxus 202,54 € „nutzbar“) | bestätigt (am Code: `abruf._angebot_nutzbar` übergibt `sku` aus der URL für jedes Angebot) | Verkäufernachweis über den Seitenzustand wird nicht dem eigenen Produkt zugeordnet | `grep -n "pruefe_angebot(" werkzeuge/` → abruf.py (1 Stelle), shopabfrage.auswerten_seite, preis_erneuern (Seitenzustand-Shops dort ausgesetzt) | Jedes Angebot mit der SKU seines eigenen Produkts prüfen; ohne SKU kein Seitenzustand-Nachweis, also nicht nutzbar |
| N1-03b `UsedCondition` + `availability: "InStok"` bzw. `"https://schema.org/NewCondition"` → entfällt | bestätigt (am Code: `_SCHEMA_WERT` prüft nur die Schreibform, der Zustandszweig setzt den Entfall vor der Lieferbarkeitsprüfung) | Schema-Werte ohne feldspezifische Positivliste | `grep -n "_SCHEMA_WERT" werkzeuge/shopabfrage.py` → nur `pruefe_angebot` | Feldspezifische Positivlisten (Zustand: schema.org OfferItemCondition; Lieferbarkeit: schema.org ItemAvailability); ein vorhandener Wert außerhalb seiner Liste ist ungeklärt, geprüft vor jedem Entfall |

Beide Korrekturen sind klein und vollständig absehbar (je eine Stelle, Positivliste statt Schreibform). Keine Grundsatzfrage offen.

## Entscheidung Besitzer (09.12.2026): „Korrigieren, Runde 8“

| Befund | Korrektur | Probe (Mutante rot, Original grün) |
|---|---|---|
| N1-03a | `abruf._angebot_nutzbar`: jedes Angebot mit der SKU seines eigenen Produkts (`str(p.get("sku") or "")`); ohne SKU kein Seitenzustand-Nachweis, also nicht nutzbar | `test_n4_03a_datenpflege_sku_je_produkt` (gleiches gültiges Produkt ohne SKU, mit anderer, leerer, null-SKU; Gegenprobe dasselbe Produkt mit gleicher SKU doppelt bleibt nutzbar) |
| N1-03b | `shopabfrage.SCHEMA_FELDWERTE`: Positivliste je Feld (Zustand: New/Used/Refurbished/DamagedCondition; Lieferbarkeit: schema.org ItemAvailability); `pruefe_angebot` prüft beide vorhandenen Werte vor jedem Entfall | `test_n4_03b_feldwerte_positivliste` (Tippfehler, Wert aus dem anderen Feld in Kurz- und Langform, unbekannter Name; je mit und ohne Entfallmerkmal; Gegenproben gebraucht/ausverkauft = entfällt, LimitedAvailability = verworfen, NewCondition = Preis) |

Mutantenprobe n4 2/2 rot, n3 4/4 und r3 15/15 weiter rot. Tests Erneuerer und Shopabfrage 153 OK; `datenbank.py pruefen` Fehler 0.
