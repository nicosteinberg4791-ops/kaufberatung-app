# Nachprüfung Runde 3: KM-R2-01 (Feldbelege Kenwood-Pakete)

**Ziel:** KM-R2-01 ist samt Klasse („Feldbeleg nicht variantengenau“) behoben; sonst kein Blocker offen.

**Prüfgegenstand:** Diff Basis..HEAD (ein Korrekturcommit). Einordnung: `bewertung-r2.md` (daneben).

**Fertigkriterien**
- `python -I werkzeuge/datenbank.py pruefen --gegen 60f3ed536a0c109ceefbdc42d21d9e7216414082` → `Fehler 0`, Warnungen 83
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0` (Commit-Hook)

**Korrekturstellen:** `daten/produkte/kuechenmaschine_kochen.json`: Quellen `kenwood-kcl96-424bk-seite` (neu), `kenwood-kcl95-424si-seite` (Titel), `kenwood-multizerkleinerer` (entfernt); Varianten `kenwood-kcl96-424bk`, `kenwood-kcl95-424si` Feldbeleg `schneidzubehoer`.

**Bekannte Grenzen:** PW-R2-01/02 (mittel, Commit 2a7bc04 einer anderen Sitzung) bewusst außerhalb, siehe Bewertung.

**Prüffragen**
1. Belegen die verlinkten Produktseiten je Variante den Multi-Zerkleinerer im Lieferumfang?
2. Gibt es in `daten/produkte/kuechenmaschine*.json` weitere Feldbelege, die nicht auf eine Seite der jeweiligen Variante bzw. des Modells zeigen?
