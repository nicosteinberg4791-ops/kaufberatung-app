# Prüfauftrag: Küchenmaschinen ins Schema (D33), Erstprüfung

**Ziel:** Zwei neue Finder-Kategorien `kuechenmaschine` und `kuechenmaschine_kochen` samt Daten, Schranke und Oberfläche sind korrekt, belegt und ohne Rückwirkung auf die übrigen 14 Kategorien.

**Fertigkriterien**
- `python -I werkzeuge/datenbank.py pruefen` → `Fehler 0` (16 Dateien)
- ≥ 20 Modelle mit Note (Abdeckung ≥ 70 %) über beide Kategorien; Kochkategorie hat Modelle mit Preis
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0`
- Jeder Wert in `daten/produkte/kuechenmaschine*.json` hat einen Beleg auf eine Herstellerquelle; Preise nur aus den in D33 freigegebenen Herstellershops bzw. Saturn/Alternate/Proshop
- Keine persönlichen Daten, keine URL-Parameter, keine Konto-URLs in den neuen Dateien

**Betroffene Dateien** (Diff ab Basis): `daten/schema/kategorien.json` (neue Kategorien), `daten/produkte/kuechenmaschine.json`, `daten/produkte/kuechenmaschine_kochen.json`, `werkzeuge/datenbank.py` (HERSTELLERSHOPS, Z. 36–42), `werkzeuge/entdeckung.py` (KATEGORIEN, Z. 50–56), `app/finder/finder.js` (nur GRUPPEN Z. 13–19, Symbole Z. 22–27, Stufennamen Z. 63–68; der Rest der Datei gehört zu einem anderen Paket und ist nicht Prüfgegenstand), `tests/test_app.py` Z. 153, `tests/test_bewertung.mjs`, `tests/test_datenbank.py`, `docs/punkteschema.md` §5.14, `docs/entscheidungen.md` D33.

**Selbstprüfung:** pruefen Fehler 0 (369 Modelle); alle-tests Fehler 0 · Warnungen 0; Bau App 6ff94c3cba89; Stichproben gegen Herstellerseiten (Kenwood KVC85/KVL4110S, Thermomix TM7, Monsieur Cuisine smart/compact, KitchenAid 5KSM175PS, Bosch MUMS6EW13D) stimmen; Browser 375 px beide Kategorien bis Ergebnis, Konsole ohne Fehler.

**Bekannte Grenzen:** Herstellerseiten nur stichprobenartig gegengelesen; Ankarsrum-Garantie (7 Jahre, Produktseite sagt „Motor“) und Shop-Umleitung auf `www2.ankarsrum.com` sind offene Besitzerfragen (KM4); Fragen-Schwellen ohne Beleg (KM3); Bosch MUMS6EW13D Aktionspreis; Smeg SMF02/SMF03 ohne zulässigen Preis (preis null, ohne Note); Cooking Chef `schneidzubehoer` false, weil der Multi-Zerkleinerer keine Scheiben hat (Auslegung).

**Prüffragen**
1. Hält die Schranke (`datenbank.py`) die neuen Herstellershops eng genug (Marke ↔ Domain, z. B. `silvercrest` nur `www.lidl.de`)? Lässt sie einen Preis einer fremden Marke auf diesen Domains durch?
2. Sind Feldtypen, Stufen und Gewichte in `kategorien.json` konsistent mit `docs/punkteschema.md` §5.14 und mit den Werten in den Daten (z. B. `spuelmaschinenfest`-Stufen, `rezepte`)?
3. Verletzen Lieferumfang-`false`-Werte die Regel „false nur bei vollständig gelistetem Lieferumfang“ erkennbar (Belegquelle passt nicht)?
4. Ändern die Testanpassungen (`NEU_NACH_FASSUNG1`, `NEU_D33`) den Regressionsschutz der alten 14 Kategorien?
5. Gleiche Modelle doppelt, IDs ohne Herstellerpräfix, Varianten ohne Preisbeleg?
