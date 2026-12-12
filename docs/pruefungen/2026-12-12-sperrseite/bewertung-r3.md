# Bewertung Codex nach (Runde 2) – Sperrseitenerkennung

Bericht: `codex-nach-20261212-115453.json` · Prüfstand `046f18e` (Vorrunde `e09e380`) · Codex gpt-6.2-sol medium · Urteil: nicht bestanden. Geschlossen: SZ-NACH-01 bis SZ-NACH-03.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| SZ-NACH-R2-01 | schwer | bestätigt (schon in `d7a7059`): `<title/>` öffnete keine Titelerfassung. Korrektur: `handle_startendtag` beginnt für `title` die Titelerfassung, sonst unverändert. RCDATA für `title` (Markup im Titel, z. B. `<title><template></title>`) bildet `_Seitenteile` weiterhin nicht nach → Folgeaufgabe, Altcode. | `/>` an RCDATA-Element | `grep -n "handle_startendtag" werkzeuge/` → nur `_Seitenteile` | `test_sz_nach_r2` (3 Titelschreibweisen, rot gegen `046f18e`) |
| SZ-NACH-R2-02 | schwer | bestätigt: `_tag` liefert Attributwerte roh. Korrektur: `_sperrskript_browser` löst Zeichenreferenzen im Typ mit `html.unescape` auf (ValueError → als ausführbar werten). | Rohe Attributwerte | `grep -n "\"attribute\"\]" werkzeuge/` → `_sperrskript_browser`; `zustand_browser`/Nachweise vergleichen roh (sichere Richtung: kein Nachweis) | `test_sz_nach_r2` (4 kodierte Typen, rot) |
| SZ-NACH-R2-03 | schwer | bestätigt: `_Unsicher` verwarf schon gelesene Skripte. Korrektur: `browser_skripte(text, funde)` füllt die Liste bis zum Abbruch, `_sperrskript_browser` prüft sie. | Abbruch verwirft Teilergebnis | `grep -n "browser_skripte(" werkzeuge/` → `zustand_browser` (verwirft zu Recht), `_sperrskript_browser` | `test_sz_nach_r2` (template, select, math danach, rot) |
| SZ-NACH-R2-04 | mittel | bewusste Entscheidung (sichere Richtung, schon in `d7a7059`): `<style/>` mit Sperrtext im CSS sperrt fälschlich (kein Angebot statt falschem Nachweis). Gegenprobe SVG-Stil bleibt sperrend. | – | – | – |

Selbst geprüft: `python -X utf8 -m unittest discover -s tests -t tests -p "test_s*.py"` → 128 OK; Gesamtlauf siehe Commit.
