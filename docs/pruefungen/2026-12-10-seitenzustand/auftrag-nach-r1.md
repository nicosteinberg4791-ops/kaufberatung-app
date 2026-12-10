# Prüfauftrag Seitenzustand wie im Browser – Nachprüfung Runde 1

**Ziel:** Prüfen, ob die Korrekturen zu SZ-01 bis SZ-03 die Befunde schließen und keine Seitenform einen Verkäufernachweis ergibt, den der Browser nicht hätte.

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `fbe3988`, Bewertung `docs/pruefungen/2026-12-10-seitenzustand/bewertung-r1.md`.

**Korrekturen:**
- SZ-01 – `werkzeuge/shopabfrage.py:765` (`_ausfuehrbar`) – Skripttyp anders gelesen als der Browser – Suche und Probe: Spalten in der Bewertung.
- SZ-02 – `werkzeuge/shopabfrage.py:750` (`zustand_browser`), `werkzeuge/datenpflege/abruf.py:452` (`zeichen_aufloesen`), `werkzeuge/preiswecker.py:123` (`versand`) – Zeichenreferenz bricht Auswertung ab – Suche und Probe: Spalten in der Bewertung.
- SZ-03 – `werkzeuge/shopabfrage.py:659` (`browser_skripte`) – CDATA im SVG-Integrationspunkt – Suche und Probe: Spalten in der Bewertung.

**Fertigkriterien:** `powershell -File tests/alle-tests.ps1` → Fehler 0 · `python -X utf8 -I -m unittest discover -s tests -t tests -p test_seitenzustand.py` → OK.

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse?
