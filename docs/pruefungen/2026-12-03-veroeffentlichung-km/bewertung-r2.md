# Bewertung Runde 2 (Codex medium, nach, Basis 60f3ed5, Bericht `codex-nach-20261204-002741.json`)

Geschlossen laut Prüfer: KM-01 bis KM-05.

| Befund | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| KM-R2-01 | schwer | bestätigt: Feldbeleg `schneidzubehoer` der Pakete KCL96.424BK/KCL95.424SI zeigte auf den Zubehör-Ratgeber (`kenwood-multizerkleinerer`), nicht auf den Lieferumfang der Variante. | Feldbeleg nicht variantengenau | `git grep -n "kenwood-multizerkleinerer"` in `daten/` → nur diese zwei Feldbelege; übrige `schneidzubehoer`-Belege der Kenwood-Varianten zeigen auf die jeweilige Produktseite | Beleg je Variante auf die Produktseite mit Lieferumfang: neue Quelle `kenwood-kcl96-424bk-seite` (URL wie Varianten-URL), `kenwood-kcl95-424si-seite` (Titel nennt Multi-Zerkleinerer); Ratgeber-Quelle entfernt (unbenutzt) | `datenbank.py pruefen --gegen 60f3ed5…` Fehler 0 · Warnungen 83 (wie vorher); `git grep kenwood-multizerkleinerer -- daten` → 0 Treffer |
| PW-R2-01 | mittel | außerhalb des Umfangs (2a7bc04, andere Sitzung): Rückfallanzeige 01.12.2026 im Ratgeber stammt aus dem Quell-Artifact; Änderung nur dort möglich (harte Regel Ratgeber-Inhalt). An Besitzer/Sitzung Preiswecker weitergegeben. | – | – | – | – |
| PW-R2-02 | mittel | außerhalb des Umfangs (2a7bc04): `test_ohne_laufzeitgrenze` wird ab 31.12.2027 rot (Zeitbombe). Zurückgestellt, an die Sitzung des Commits weitergegeben. | – | – | – | – |

Belegquelle für den Lieferumfang: Produktseiten KCL96.424BK und KCL95.424SI (vom Prüfer in Runde 2 selbst verlinkt und als Lieferumfangsbeleg genannt; Titel der früheren Quelle „im Lieferumfang … laut Produktseiten“, gelesen 03.12.2026). Nicht erneut selbst abgerufen.
