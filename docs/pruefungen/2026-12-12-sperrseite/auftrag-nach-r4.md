# Prüfauftrag Sperrseitenerkennung (SZ-N01, SZ-N02) – Nachprüfung Runde 4

**Ziel:** Prüfen, ob die Korrektur zu SZ-NACH-R3-02 den Befund schließt, ohne neue Fehler einzuführen.

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `23920f7`, Bewertung `docs/pruefungen/2026-12-12-sperrseite/bewertung-r4.md`. SZ-NACH-R2-01 und SZ-NACH-R2-03 hat der Besitzer als bekannte Grenze angenommen (`docs/offene-punkte.md` O32); nicht erneut melden. Nur Dokumentation geändert: `STATUS.md`, `docs/offene-punkte.md`.

**Korrekturen:**
- SZ-NACH-R3-02 – `werkzeuge/shopabfrage.py` (`_Seitenteile.handle_starttag`, JSON-LD-Typvergleich) – Klasse, Suche und Probe: Abschnitt „Behebung“ in der Bewertung.

**Fertigkriterien:** `powershell -File tests/alle-tests.ps1` → Fehler 0 · `python -X utf8 -m unittest test_shopabfrage.SperrseiteSZN` (in `tests/`) → OK.

**Klassenfrage:** Gibt es weitere Typvergleiche, deren lockere Lesart Sperrmerkmale unterdrückt?
