# Prüfauftrag Sperrseitenerkennung (SZ-N01, SZ-N02) – Nachprüfung Runde 2

**Ziel:** Prüfen, ob die Korrekturen zu SZ-NACH-01 bis SZ-NACH-03 die Befunde schließen und `ist_challenge` keine Seite als abrufbar einstuft, deren Sperrmerkmal der Browser zeigt oder ausführt.

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `e09e380`, Bewertung `docs/pruefungen/2026-12-12-sperrseite/bewertung-r2.md`.

**Korrekturen:**
- SZ-NACH-01, SZ-NACH-02 – `werkzeuge/shopabfrage.py` (`_Seitenteile.handle_startendtag`) – Rücknahme der `/>`-Behandlung aus Runde 1 – Suche und Probe: Spalten in der Bewertung.
- SZ-NACH-03 – `werkzeuge/shopabfrage.py` (`_sperrskript_browser`, Aufruf in `ist_challenge`) – Skripte zusätzlich aus `browser_skripte` – Suche und Probe: Spalten in der Bewertung.

**Fertigkriterien:** `powershell -File tests/alle-tests.ps1` → Fehler 0 · `python -X utf8 -m unittest test_shopabfrage.SperrseiteSZN` (in `tests/`) → OK.

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse? Kann die ergänzende Prüfung über `browser_skripte` eine Seite durchlassen, die `8ed38f6` gesperrt hätte?
