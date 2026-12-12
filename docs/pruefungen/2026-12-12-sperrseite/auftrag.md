# Prüfauftrag Sperrseitenerkennung so streng wie die Seitenzustand-Zerlegung (SZ-N01, SZ-N02) – erst

**Ziel:** Prüfen, ob die Sperrseitenerkennung `ist_challenge` (Shopabfrage, Datenpflege) Skripttypen wie die Seitenzustand-Zerlegung auswertet und eine vorzeitig abgebrochene Zerlegung nicht mehr als abrufbare Seite durchlässt.

**Umfang:** Diff ab `d7a7059` (origin/main, enthält die Seitenzustand-Prüfung mit den Hinweisen SZ-N01/N02 in `docs/pruefungen/2026-12-10-seitenzustand/codex-nach-20261210-201706.json`). Befunde außerhalb nach KERN §3 (Altcode).

**Fertigkriterien:**
1. `powershell -File tests/alle-tests.ps1` → Fehler 0
2. `python -X utf8 -m unittest test_shopabfrage.SperrseiteSZN` (in `tests/`) → OK; jede Probe ist ohne Korrektur rot.
3. Klassische und Modulskripte werden in `_Seitenteile` und `_ausfuehrbar` über dieselbe Typauswertung `_js_typ` bestimmt; `JS_TYPEN` enthält alle JavaScript-MIME-Typen der Norm; Typvergleiche für JSON-LD und `__NEXT_DATA__` entfernen nur ASCII-Rand-Leerraum.
4. Jeder Abbruch von `seitenzerlegung` wird vermerkt (`abgebrochen`); `ist_challenge` wertet ihn als Sperre, `mms_zustand` und `next_zustand` liefern dann keinen Nachweis.

**Betroffene Dateien:** `werkzeuge/shopabfrage.py` (`JS_TYPEN`, `_ausfuehrbar`, `_js_typ`, `_Seitenteile`, `seitenzerlegung`, `ist_challenge`, `mms_zustand`, `next_zustand`), `tests/test_shopabfrage.py` (Klasse `SperrseiteSZN`), `STATUS.md`.

**Selbstprüfung:** Gesamtlauf siehe Commit · Mutantenprobe gegen `d7a7059`: alle 24 neuen Varianten (6 inerte Typen, 9 JavaScript-Typen, 3 JSON-LD-Typen, 6 Zeichenreferenz-Stellen) rot, mit Korrektur grün · Vorprüfung (Sonnet) fand die fehlenden JavaScript-Typen und den Python-strip() bei JSON-LD; beides mitbehoben · Browser (Chromium 156, 12.12.2026): „ module “, „module “, „\tmodule“, „ “, NBSP-Typen, „text/javascript1.6“, Typ mit Parameter und language=vbscript nicht ausgeführt; alle Typen der Norm-Liste ausgeführt · Aufrufer gesucht: `ist_challenge` in `shopabfrage.abrufen` und `datenpflege/abruf.py`; der Erneuerer ruft es nicht direkt auf.

**Bekannte Grenzen / Entscheidungen (keine Befunde):** Sichere Richtung ist gewollt: Ein Abbruch sperrt die Antwort auch ohne erkennbares Sperrmerkmal (kein Angebot statt ungeprüfter Seite). Das Attribut `language` bleibt in der Sperrseitenerkennung unbeachtet (Skript gilt als aktiv, also sichere Richtung); `_ausfuehrbar` lehnt es weiter ab. Die Typregel „module nur ohne Rand“ stammt aus SZ-01 und ist hier nur übernommen. `werkzeuge/preis_erneuern.py` ändert eine andere Sitzung parallel und ist nicht Teil dieses Stands.

**Prüffragen:**
1. Gibt es eine Seite, die `ist_challenge` jetzt als abrufbar einstuft, obwohl der Browser ein Sperrmerkmal sichtbar zeigt oder ein Skript mit Sperrmerkmal ausführt (Typwerte, Zeichenreferenzen, sonstige Parserabbrüche)?
2. Ist jede Ausnahme in `seitenzerlegung` abgedeckt, und lesen alle Verbraucher der Zerlegung den Abbruchvermerk, wo ein Teilstand zu einem falschen Ergebnis führen könnte?
3. Weicht `_js_typ` irgendwo von der Norm (WHATWG, prepare the script element) in die unsichere Richtung ab?
4. Bleiben die übrigen Merkmale von `ist_challenge` (schwache Merkmale, robots.txt, JSON-LD außer dem ASCII-Rand) unverändert, und bleiben die Nachweise für MMS und Galaxus mit der erweiterten `JS_TYPEN` mindestens so streng?
