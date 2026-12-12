# Bewertung Codex nach (Runde 3) – Sperrseitenerkennung

Bericht: `codex-nach-20261212-121042.json` · Prüfstand `23920f7` (Vorrunde `046f18e`) · Codex gpt-6.2-sol medium · Urteil: nicht bestanden. Geschlossen: SZ-NACH-R2-02.

| ID | Schwere | Einordnung |
|---|---|---|
| SZ-NACH-R2-01 | schwer | ungeklärt → Besitzer: `<title/><template></title><p>Access Denied</p>` blendet den Absatz aus; ebenso schon `<title><template></title>…` in `d7a7059`. Ursache: `_Seitenteile` (html.parser) kennt RCDATA für `title` nicht. |
| SZ-NACH-R2-03 | schwer | ungeklärt → Besitzer: Bricht `browser_skripte` vor dem Skript ab (`<select>`, `<math>`, Markup in Vorlage), prüft nur noch html.parser, der doppelt maskierte Skripte zu früh beendet (schon in `d7a7059`). |
| SZ-NACH-R3-01 | mittel | bewusste Entscheidung (sichere Richtung): `html.unescape` entfernt `&#1;`, ein inertes Skript gilt als aktiv → Fehlsperre, kein falscher Nachweis. |
| SZ-NACH-R3-02 | mittel (außerhalb) | bestätigt, offen: JSON-LD-Typ mit `&#13;` gilt durch `_ATTR_LEER` als JSON-LD und unterdrückt schwache Merkmale (seit `046f18e`). Vorschlag: JSON-LD-Vergleich wieder ohne CR (strenger). |

Klasse aller offenen Befunde: Die Sichtbarkeits- und Skriptlogik von `ist_challenge` beruht auf html.parser, nicht auf dem Tokenizer der Norm. Jede Runde fand neue Randfälle (R1: 3, R2: 3, R3: 4). Grundsatzentscheidung nötig, siehe STATUS.md.

## Behebung SZ-NACH-R3-02 (Besitzer 12.12.2026; SZ-NACH-R2-01/-03 als Grenze angenommen, O32)

| ID | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|
| SZ-NACH-R3-02 | Typvergleich, der Sperrmerkmale unterdrückt, ist lockerer als nötig | `grep -n "_ATTR_LEER" werkzeuge/` → 790 (`_js_typ`, macht Skripte aktiv: streng), 906/1133 (`__NEXT_DATA__`: Next.js liest per ID unabhängig vom Typ, unterdrückt keine Sperrmerkmale), 1130 JSON-LD → nur diese Fundstelle | JSON-LD-Vergleich `strip(_LEER)` ohne CR | `test_sz_n01_01_codierter_wagenruecklauf_am_typrand`: `application/ld+json&#13;`, `&#13;application/ld+json`, `&#x0d; application/ld+json`, `&#13;&#13;…&#13;` → gesperrt (Mutante `_ATTR_LEER`: alle 4 rot); greift nicht: `\n…`, wörtliches CR (wird beim Einlesen LF), `&#9;`, `&#12;` → JSON-LD |
