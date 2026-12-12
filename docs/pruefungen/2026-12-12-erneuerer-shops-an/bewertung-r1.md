# Bewertung Codex erst r1 – Erneuerer: Seitenzustand-Shops wieder an

Bericht: `codex-erst-20261212-070645.json` · Stand bcc519d, Basis d7a7059 · Codex medium · Urteil: bestanden mit Hinweisen (kritisch 0, schwer 0, mittel 1).

| Befund | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| EA-01 Verkäufernachweis fehlt im vollständigen Testlauf bis zur Ausgabeschranke | mittel | bestätigt: Lauftest prüfte nur Saturn und ohne `db.preise_datei_fehler`; Galaxus/MediaMarkt nur als Kandidat | Testlücke Integration Seitenzustand-Shops | `grep -n "laufen(jobs" tests/test_preis_erneuern.py` → nur `test_seitenzustand_shop_im_lauf` betrifft Seitenzustand-Shops | `test_seitenzustand_shop_im_lauf` je Shop (Saturn, MediaMarkt, Galaxus): gültig → `erneuert`, Ausgabe und Schranke ohne Fehler; Gegenproben (Kommentar, Typ nur Leerraum, text/plain bzw. andere id) je lieferbar und `OutOfStock` → kein Preis, kein „entfällt“, leere Ausgabe besteht die Schranke | M1 `_ausfuehrbar` immer wahr → 4 Untertests rot (Saturn/MediaMarkt „Typ nur Leerraum“); M2 Bewertung ohne `verkaeufer_nachweis` → 3 rot (alle „gültig“); M3 Kommentar wie Text → nicht rot (Ursache nicht untersucht, Kommentarfälle zusätzlich in `test_seitenzustand.py`) |

Nachprüfung: nicht nötig (kein Blocker, KERN §3); Korrektur nur selbst geprüft.
