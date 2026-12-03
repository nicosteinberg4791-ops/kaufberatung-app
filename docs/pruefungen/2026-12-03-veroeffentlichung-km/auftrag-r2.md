# Nachprüfung Runde 2: Korrekturen KM-01 bis KM-05 (Veröffentlichung Küchenmaschinen)

**Ziel:** Die Korrekturen zu KM-01–KM-05 aus Runde 1 sind richtig und vollständig je Klasse; damit steht einem Push nichts mehr im Weg.

**Prüfgegenstand:** Diff 60f3ed5..HEAD (ein Korrekturcommit). Einordnung je Befund: `bewertung-r1.md` (daneben).

**Fertigkriterien**
- `python -I werkzeuge/datenbank.py pruefen` → `Fehler 0` (16 Dateien, 369 Modelle, Warnungen 83 wie in Runde 1)
- `python -I -m unittest discover -s tests -p test_fragen_schema.py` → 3 Tests OK
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0`
- Bau `python -I werkzeuge/app_bauen.py` → Exit 0, 16 Kategorien

**Korrekturstellen**
- `daten/produkte/kuechenmaschine_kochen.json`: Quellen `kenwood-multizerkleinerer` (neu), `kenwood-kcl95-anleitung`, `kenwood-kcl96-anleitung` (konkrete Kenwood-PDFs mit Seitenangabe), `kenwood-kcl95-004si-seite`; Modell `kenwood-kcl95` Beleg `schneidzubehoer`; Varianten `kenwood-kcl96-424bk`, `kenwood-kcl95-424si` (`schneidzubehoer: true`).
- `daten/produkte/kuechenmaschine.json`: Quellen `kenwood-easyweigh-kap00`, `kenwood-kvl4110s-anleitung` (neu); `kenwood-khc29a` `waage: false`; `kenwood-kvl4110s` Beleg `spuelmaschinenfest`.
- `daten/schema/kategorien.json` Frage `kuechenmaschine_kochen/abo`; `docs/punkteschema.md` §5.14 (Fragenzeile); neuer Test `tests/test_fragen_schema.py`.

**Bekannte Grenzen:** KM-03 als Fehlalarm eingeordnet (Herstelleranleitung TYPE KVL40, Deutsch S. 53: Rührelemente und Spritzschutz von Hand); nur der Beleg wurde umgestellt. Die DOM-Probe zu KM-05 lief mit dem Harness aus `tests/test_finder_dom.mjs` gegen die gebauten Daten, ist aber nicht versioniert. Finder-Look F04–F06 bleiben bewusst offen.

**Prüffragen**
1. Stimmen die neuen Werte und Belege mit den verlinkten Kenwood-Quellen überein (Lieferumfang je Variante, EasyWeigh als Zubehör, 3 Liter in den Anleitungen KCL95/KCL96, Reinigung KVL40)?
2. Gibt es weitere Instanzen derselben Klassen (Paket-Lieferumfang, Zubehör als eingebaut gezählt, nicht modellgenaue Belege, nicht neutral beschriftete `egal`-Vorgaben), die die Suchen in `bewertung-r1.md` übersehen haben?
3. Ist die Einordnung von KM-03 als Fehlalarm tragfähig?
4. Enthält der Korrekturcommit persönliche Daten, lokale Pfade oder Konto-URLs?
