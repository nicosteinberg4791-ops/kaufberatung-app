# Bewertung Codex nach (Runde 4) – Sperrseitenerkennung

Bericht: `codex-nach-20261212-201640.json` · Prüfstand `7beb661` (Vorrunde `23920f7`) · Codex gpt-6.2-sol medium · Urteil: bestanden mit Hinweisen. Geschlossen: SZ-NACH-R3-02. Codex hatte kein Python, Befund statisch belegt.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| SZ-NACH-R4-01 | mittel | bestätigt, behoben: `application/ld+json&#1;` – `html.unescape` entfernt U+0001, der Browser behält es; der Typ galt als JSON-LD und unterdrückte das schwache Merkmal. Korrektur: JSON-LD nur, wenn der rohe Starttag keine Zeichenreferenz enthält, die `html.unescape` ersatzlos entfernt (`_ref_verschluckt`, strenger). | Typvergleich, der Sperrmerkmale unterdrückt, ist lockerer als der Browser | `grep -n "a.get(\"type\")\|_ATTR_LEER" werkzeuge/shopabfrage.py` → nur der JSON-LD-Vergleich unterdrückt Merkmale; `_js_typ` (Skript wird aktiv: sichere Richtung, SZ-NACH-R3-01), `__NEXT_DATA__` (Nachweis, kein Unterdrücken) | `test_sz_nach_r4_01_verschluckte_zeichenreferenz_im_jsonld_typ`: `&#1;`, `&#x7f;`, `&#xFDD0;`, `&#8` ohne Semikolon → gesperrt (Mutante ohne Prüfung: alle 4 rot); greift nicht: `&#32;`, `&#97;`, `&#47;` → JSON-LD |

Keine weitere Codex-Runde: Hinweis nicht blockierend (KERN §3), Runde 5 läge über dem Rundenlimit.
