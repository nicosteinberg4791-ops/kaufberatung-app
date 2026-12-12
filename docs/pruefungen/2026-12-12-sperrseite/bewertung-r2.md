# Bewertung Codex nach (Runde 1) – Sperrseitenerkennung

Bericht: `codex-nach-20261212-113837.json` · Prüfstand `e09e380` (Vorrunde `8ed38f6`) · Codex gpt-6.2-sol medium · Urteil: nicht bestanden. Geschlossen: SZ-N01-01, SZ-N02-01, SZ-ALT-01.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| SZ-NACH-01 | schwer | bestätigt: Die `/>`-Korrektur aus Runde 1 (`handle_startendtag` als Starttag) blendete nach `<svg><style/>` sichtbaren Text aus. Korrektur zurückgenommen; `_Seitenteile` wieder wie `8ed38f6`. | Sichtbarkeitslogik durch `/>`-Behandlung verändert | `grep -n "handle_startendtag\|set_cdata_mode" werkzeuge/` → nur `_Seitenteile`, zurückgenommen | `test_sz_nach_sichtbarer_text_nach_schraegstrich_bleibt` (rot gegen `e09e380`) |
| SZ-NACH-02 | schwer | bestätigt, gleiche Ursache und Korrektur wie SZ-NACH-01 (`<title/>`, `<noscript/>` vor scheinbarer Vorlage). | wie SZ-NACH-01 | wie SZ-NACH-01 | dieselbe Probe, Varianten Titel und noscript, je mit und ohne Produktseite (rot gegen `e09e380`) |
| SZ-NACH-03 | schwer | bestätigt, auch ohne `/>` und schon in `8ed38f6` (html.parser beendet jedes Skript am ersten `</script>`). Korrektur: `ist_challenge` prüft zusätzlich die Skripte von `browser_skripte` (Skriptdatenzustände der Norm, `<script />` wie im Browser); nur ergänzend, jedes Merkmal sperrt. Grenze: verlässt die Seite die Positivliste (`_Unsicher`), bleibt es bei `_Seitenteile`. | Skriptende/Skriptbeginn anders als im Browser | `grep -n "SPERRE_SKRIPT" werkzeuge/` → nur `ist_challenge` | `test_sz_alt_01_skript_mit_schraegstrich` (4 Schreibweisen `/>`, doppelt maskiert mit und ohne `/>`, rot gegen `8ed38f6`; greift nicht: Datenblock, src, Vorlage, `<br/>`) |

Selbst geprüft: `python -X utf8 -m unittest discover -s tests -t tests -p "test_s*.py"` → 127 OK; Gesamtlauf siehe Commit. Nicht mehr abgedeckt gegenüber `e09e380`: `<title/>Just a moment...</title>` (Titel im RCDATA nach `/>`); `_Seitenteile` kennt RCDATA für `title` generell nicht (Altcode, Folgeaufgabe).
