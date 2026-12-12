# Prüfauftrag Sperrseitenerkennung (SZ-N01, SZ-N02) – Nachprüfung Runde 1

**Ziel:** Prüfen, ob die Korrekturen zu SZ-N01-01, SZ-N02-01 und SZ-ALT-01 die Befunde schließen und `ist_challenge` keine Seite als abrufbar einstuft, deren Sperrmerkmal der Browser zeigt oder ausführt.

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `8ed38f6`, Bewertung `docs/pruefungen/2026-12-12-sperrseite/bewertung-r1.md`.

**Korrekturen:**
- SZ-N01-01 – `werkzeuge/shopabfrage.py` (`_ATTR_LEER`, `_js_typ`, `next_zustand`, `_Seitenteile.handle_starttag`) – CR aus Zeichenreferenz am Typrand – Suche und Probe: Spalten in der Bewertung.
- SZ-N02-01 – `tests/test_shopabfrage.py` (`test_sz_n02_nachweise_bei_abbruch_gesperrt`) – Probe deckte die Abbruchprüfung nicht – Suche und Probe: Spalten in der Bewertung.
- SZ-ALT-01 – `werkzeuge/shopabfrage.py` (`_Seitenteile.handle_startendtag`, `LEER_ELEMENTE`) – `<script />` nicht als Skript gelesen – Suche und Probe: Spalten in der Bewertung.

**Fertigkriterien:** `powershell -File tests/alle-tests.ps1` → Fehler 0 · `python -X utf8 -m unittest test_shopabfrage.SperrseiteSZN` (in `tests/`) → OK.

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse? Verändert die Behandlung von „/>“ an nicht leeren Elementen (Vorlage, noscript, Titel, Stil) die übrigen Merkmale von `ist_challenge` in die unsichere Richtung?
