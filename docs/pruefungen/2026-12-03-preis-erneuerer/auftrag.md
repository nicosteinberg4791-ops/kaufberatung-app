# Prüfauftrag: Preisquellen D34 und Preis-Erneuerer Stufe 1 D36, Erstprüfung

**Ziel:** MediaMarkt/Galaxus als Preisquellen (D34) und der KI-freie Preis-Erneuerer mit Schranke und App-Überlagerung (D36) halten die Regeln aus `docs/preise-automatisch-plan.md` §2 und D7/D34 ein, ohne Lücke in Schranke, Abrufregeln oder App.

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0`; `python -I werkzeuge/datenbank.py pruefen` → `Fehler 0`
- `pruefen-preise` lehnt jeden Eintrag ab, der nicht genau die `preis.url`/den Händler der Datenpflege hat, außerhalb 0,5–1,5 × Basispreis liegt, zu einer Variante ohne Preis auf einem freigegebenen Shop gehört oder ein entfällt-Eintrag mit anderen Schlüsseln ist
- Erneuerer: EAN Pflicht, robots.txt vor dem ersten Abruf je Domain, 10 s Takt je Domain, ≤ 250 Abrufe je Domain (inkl. robots.txt), 401/403/429/503/Challenge sperren die Domain für den Lauf, nie Umgehung
- „entfällt“ nur bei eindeutig ausverkauft/Marktplatz/gebraucht; alles Unklare → verworfen, alter Preis bleibt
- App: entfällt-Eintrag blendet nur einen älteren Preis aus, ungültige Einträge ändern nichts
- Workflow nur `workflow_dispatch`, `contents: read`, kein Push

**Betroffene Dateien** (Diff ab Basis, zwei Commits D34 und D36): `werkzeuge/datenbank.py` (PREIS_SHOPS Z. 36–37; KORRIDOR Z. 46–50; `im_korridor`/`preise_datei_fehler` Z. 687–750; `main` Z. 804–822), `werkzeuge/preis_erneuern.py` (ganz), `werkzeuge/shopabfrage.py` (Kopf Z. 21–25, `next_zustand`/`galaxus_angebot` Z. 379–438, `pruefe_angebot` Z. 459–469), `werkzeuge/datenpflege/abruf.py` Z. 485–494, `app/finder/bewertung.js` Z. 465–485, `daten/quellen.json`, `daten/pilot_modelle.json`, `.github/workflows/finder-preise.yml`, Tests `tests/test_preis_erneuern.py`, `tests/test_shopabfrage.py` (Klasse NeueQuellenD34), `tests/test_datenbank.py` (`test_preisquellen_d34`, Klasse PreisDatei), `tests/test_bewertung.mjs` (Test „entfällt-Eintrag (D36)“), Doku D34/D36/D37 in `docs/entscheidungen.md`, `werkzeuge/datenpflege/ANLEITUNG.md`, `daten/produkte/FORMAT.md`, O14.

**Selbstprüfung:** alle-tests (siehe Bewertung); `test_preis_erneuern.py` 20/20, PreisDatei 4/4, `test_bewertung.mjs` 69/69, `test_shopabfrage.py` 94/94; Mutanten Erneuerer 33/37 rot (3 gleichwertig bzw. vom Korridor überdeckt, 1 Endlosschleife), Hülle 5/5 rot, Galaxus-Nachweis 6/6 rot. Live `--zeige`: Alternate und Proshop je eine Variante, daraus gebaute Datei `pruefen-preise` Fehler 0, mit 9,90 € Fehler 1. MediaMarkt (S90H, AF500EU, Dreame Z30 eigen; S26 Ultra Marktplatz verworfen), Galaxus AF500 RETAIL.

**Bekannte Grenzen:** Kein Gesamtlauf (Saturn 125 Seiten), Workflow nie in Actions gelaufen; 404/410 bewusst „verworfen“ statt „entfällt“; Übernahme alter Einträge bei Domainsperre (`--bisher`) erst vor der Push-Phase; Hülle nur per Unit-Test, nicht im Browser; Smeg bewusst keine Preisquelle (D37).

**Prüffragen**
1. Gibt es einen Weg, mit dem `finder-preise.json` einen Preis an eine andere Adresse, einen anderen Händler oder eine Variante ohne zulässigen Basispreis bringt, oder `pruefen-preise` bei kaputten Produktdaten trotzdem 0 meldet?
2. Kann der Erneuerer eine gesperrte Domain weiter abrufen, den Takt unterschreiten, die Grenze überschreiten oder robots.txt übergehen (auch nach Weiterleitung, bei Query/Fragment, Hostwechsel)?
3. Kann ein unklarer Zustand (Teiltreffer, mehrere Angebote, fehlende EAN, Seitenzustand fehlt) zu „entfällt“ oder zu einem übernommenen Preis führen?
4. Ist der Galaxus-Nachweis (`shopOfferType` RETAIL überall und gleicher Preis wie JSON-LD) und der MediaMarkt-Nachweis (MMS-Preisfeld) so eng wie bei Saturn?
5. Überlagert `bewertung.js` nur gültige, neuere Einträge und gibt alle fremden Werte als Text aus?
6. Persönliche Daten, lokale Pfade, Konto-URLs in den versionierten Dateien?
