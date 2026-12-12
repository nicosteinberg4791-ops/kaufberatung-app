# Bewertung Codex-Nachprüfung n5 (Runde 8, Commit de4c2a1, Basis c4ca1c2)

Bericht: `codex-nach-20261209-115052.json` · Codex gpt-6.2-sol medium · Urteil nicht bestanden (schwer 1) · geschlossen: N1-03b (Positivlisten vollständig laut Prüfer) · Runde 8 über dem Rundenlimit 3 (KERN §3): Der Besitzer entscheidet. Prüfgrenze: 153 Tests mit Ersatz-Temp-Ordner OK; beide neuen Proben rot auf c4ca1c2; sieben Vorlagen unverändert.

| Befund | Einordnung | Klasse | Suche | Vorschlag Korrektur |
|---|---|---|---|---|
| N1-03a Kopie des Galaxus-Produkts mit SKU `037855289` erbt den Nachweis von `37855289` (202,54 € nutzbar) | bestätigt (am Code: `galaxus_angebot` lässt führende Nullen zu und vergleicht über `int(sku)`) | SKU wird vor dem Vergleich normalisiert, zwei verschiedene SKU-Texte treffen dasselbe Objekt | `grep -n "int(sku)\|praefix}{sku}" werkzeuge/shopabfrage.py` → nur `galaxus_angebot` (MMS vergleicht den Text unverändert) | `galaxus_angebot`: nur kanonische SKU (`[1-9][0-9]{0,11}`), sonst kein Nachweis; Probe mit führender Null, Leerraum, Vorzeichen |

## Entscheidung Besitzer (09.12.2026)

„Korrigieren, Runde 9“. Umgesetzt in `galaxus_angebot` (`werkzeuge/shopabfrage.py`): SKU nur kanonisch (`[1-9][0-9]{0,11}`); ein Objekt im Seitenzustand mit gleichem Zahlenwert, aber nicht ganzzahligem `databaseId` (z. B. `37855289.0`, beim Lesen derselben Stelle gefunden, gleiche Klasse) ergibt keinen Nachweis statt eines Treffers. Probe `test_n5_03a_galaxus_sku_kanonisch` (führende Null, Leerraum, Zeilenende, Vorzeichen, Kommazahl, „0“; Kopie in der Datenpflege; Gegenprobe kanonische SKU). Mutanten n5 2/2 rot (alte Regex, alter Typvergleich), Original grün.
