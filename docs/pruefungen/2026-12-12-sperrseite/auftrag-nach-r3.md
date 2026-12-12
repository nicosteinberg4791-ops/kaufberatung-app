# Prüfauftrag Sperrseitenerkennung (SZ-N01, SZ-N02) – Nachprüfung Runde 3

**Ziel:** Prüfen, ob die Korrekturen zu SZ-NACH-R2-01 bis SZ-NACH-R2-03 die Befunde schließen und `ist_challenge` keine Seite als abrufbar einstuft, deren Sperrmerkmal der Browser zeigt oder ausführt.

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `046f18e`, Bewertung `docs/pruefungen/2026-12-12-sperrseite/bewertung-r3.md`.

**Korrekturen:**
- SZ-NACH-R2-01 – `werkzeuge/shopabfrage.py` (`_Seitenteile.handle_startendtag`) – Titel nach `<title/>` – Suche und Probe: Spalten in der Bewertung.
- SZ-NACH-R2-02, SZ-NACH-R2-03 – `werkzeuge/shopabfrage.py` (`_sperrskript_browser`, `browser_skripte(text, funde)`) – kodierter Typ, Abbruch nach erkanntem Skript – Suche und Probe: Spalten in der Bewertung.

**Fertigkriterien:** `powershell -File tests/alle-tests.ps1` → Fehler 0 · `python -X utf8 -m unittest test_shopabfrage.SperrseiteSZN` (in `tests/`) → OK.

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse? Kann die ergänzende Prüfung über `browser_skripte` eine Seite durchlassen, die `8ed38f6` gesperrt hätte?
