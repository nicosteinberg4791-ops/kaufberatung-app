# Plan: Preise automatisch aktuell halten (Entwurf zur Freigabe)

Stand: 03.12.2026 · Auftrag Besitzer: alle Preise automatisch aktuell halten, deterministisches Skript, keine KI im täglichen Lauf. Dieses Dokument ist nur der Plan; gebaut wird erst nach Freigabe (Entscheidungen E1–E6 am Ende).
Grundlagen: `docs/recherche-eigene-preissuche.md` §8–9, D7, D11, D28, D34, O12, O14, `werkzeuge/shopabfrage.py`, `werkzeuge/datenbank.py`, `.github/workflows/*.yml`, `app/finder/bewertung.js` (Preisüberlagerung).
Nachgeprüft 03.12.2026 (zweite Sitzung): Zählungen in §1 neu gezählt (491 Varianten, 387 Preise, Stände und Domains gleich), `preise.yml`-Ende und Läufe 02./03.12. (`gh run list`), Sperrbeleg Actions (Lauf 45004369763, `docs/pruefungen/2026-11-21-pilot-bestpreis/messung.md`), Saturn lokal 26.11. (`docs/vorlagen/2026-11-28-o12-pilot-bestpreis.md`), Abrufregeln (`shopabfrage.py` Kopf, `abruf.py` 61 s), Überlagerung ersetzt nur (`bewertung.js` `preiseUeberlagern`), Quellen §3 gegen Recherche §9 und D34.
Dritte Nachprüfung 03.12.2026 (Sitzung Preisquellen-Plan): 491 Varianten / 387 Preise und Domainzählung neu gezählt (gleich), `preise.yml` Laufzeitende 01.12., Abrufregeln im Kopf von `shopabfrage.py` (3 s, 25 s, 403/429/503/Captcha), `preis_shops`/`preisquelle_fehler` in `datenbank.py`, `preiseUeberlagern` und Leser von `finder-preise.json` (`finder.js`), Recherche §8–9 und D28: stimmen mit dem Plan. Inhaltlich nichts geändert.

## 1. Bestandsaufnahme: was heute automatisch läuft

Zahlen gezählt am 03.12.2026 aus `daten/produkte/*.json` (unkommittierter Stand, 16 Dateien): **491 Varianten, 387 mit Preis.** Preisstand: 258 vom 21.11., 69 vom 22.–29.11., 60 vom 03.12.

| Quelle / Weg | Heute automatisch? | Wo | Anmerkung |
|---|---|---|---|
| heise-Preisvergleich → `preise.json` (Fernseher, Preiswecker) | **nein, seit 02.12.** | `.github/workflows/preise.yml` (Actions, 3× täglich) + `werkzeuge/preise_aktualisieren.py` → gh-pages | Workflow läuft noch an, beendet sich aber im ersten Schritt („lief bis 01.12.2026“); Läufe 02./03.12. grün ohne Abruf (`gh run list`). |
| Pilot Bestpreis (Saturn, Alternate, Proshop, MediaMarkt, Galaxus, heise) → `pilot-preise.json` | **nein** (nur manuell) | `.github/workflows/pilot-preise.yml` (`workflow_dispatch`, Ergebnis nur Artefakt); lokal `werkzeuge/shopabfrage.py` | Nur 5 Pilotmodelle (`daten/pilot_modelle.json`); D28: Actions nur Alternate + heise; Saturn/Proshop sperren Actions-IPs (403). |
| `preis`-Felder in `daten/produkte/*.json` (Finder) | **nein** | Datenpflege-Agenten (KI) mit `werkzeuge/datenpflege/abruf.py`, Heimrechner, auf Zuruf | Einziger Weg, über den Finder-Preise heute entstehen. Danach Schranke `datenbank.py pruefen` und `finder-daten.yml` (Push auf main → Bau → gh-pages). |
| `finder-preise.json` (Überlagerung im Finder) | **nein** | gh-pages; App liest sie (`bewertung.js` `preiseUeberlagern`), `veroeffentlichen.py`/`app_bauen.py` lassen sie unberührt | Steht seit Einführung auf Startstand `{"stand": null, "preise": {}}`; **es gibt noch keinen Schreiber.** Fertiger Andockpunkt für diesen Plan. |
| Herstellershops (Samsung, LG, Bosch, KitchenAid, …) | nein | nur Datenpflege | 113 Preise; Domains nicht in `daten/quellen.json`, also keine dokumentierte Quellenprüfung für automatischen Abruf. |
| idealo, Coolblue, MEDIMAX, EP:, billiger.de | nein (nur Link) | – | idealo verbietet Scraping (AGB 10.2), Coolblue ohne EAN, Rest O14. |

Preise je Domain (387): Saturn 165 · Alternate 82 · Proshop 27 · Samsung 26 · KitchenAid 19 · Bosch 13 · Ankarsrum 13 · Kenwood 13 · LG 8 · Ecovacs 8 · Lidl 4 · Sonos 4 · SharkNinja 3 · Vorwerk 1 · Bose 1. MediaMarkt und Galaxus: noch 0 (erst ab dem nächsten Datenpflege-Lauf).
Davon auf freigegebenen Shops (`PREIS_SHOPS`) 274, davon 210 mit EAN in der Variante; auf Herstellershops 113, davon 62 mit EAN.

**Kurz:** Heute läuft keine Preisquelle automatisch. Alle Finder-Preise sind Momentaufnahmen der Datenpflege (bis zu 12 Tage alt), der Fernseher-Preiswecker ist am 01.12. planmäßig ausgelaufen.

## 2. Entwurf Preis-Erneuerer

### 2.1 Was er tut

Neues Skript `werkzeuge/preis_erneuern.py` (nur Standardbibliothek, keine KI). Je Variante mit `preis.url` liest es genau diese eine Produktseite neu und übernimmt den Preis nur, wenn alle Regeln von `shopabfrage.py` erfüllt sind. Er sucht **keine neuen Angebote** und wechselt **nie den Händler**: neue Händler/URLs bleiben Sache der Datenpflege (D11).

Wiederverwendung (importiert, nicht kopiert): aus `shopabfrage.py` `abrufen`, `ist_challenge`, `robots_fuer`, `url_erlaubt`, `jsonld_bloecke`, `produkte`, `eans`, `angebote_von`, `pruefe_angebot`, `versand_von`; aus `datenbank.py` `preis_shops`, `preisquelle_fehler`, `kanon_host`, `json_streng`. `pruefe_angebot` erwartet ein Modell mit `korridor`; der Erneuerer bildet es je Variante (siehe 2.3). Kleine Umbauten in `shopabfrage.py` nur, wenn ein Import sonst nicht geht (dann eigener Test).

### 2.2 Ablauf eines Laufs

1. Liste bauen: alle Varianten aus `daten/produkte/*.json` mit `preis.url`, deren Host in `preis_shops()` steht (Stufe 1: Saturn, Alternate, Proshop, MediaMarkt, Galaxus). Herstellershops erst ab Stufe 2 (E4).
2. Je Domain einmal `robots.txt` live lesen (`robots_fuer`); nicht lesbar oder Pfad verboten → Domain für diesen Lauf „nicht abrufbar“. Nur `https`, Host gleich Quelle, URL ohne Query (wie `url_erlaubt`); Saturn-/MediaMarkt-Pfadsperren aus `abruf.py` gelten zusätzlich.
3. Abruf mit ehrlichem User-Agent `Kaufberatung-Preispilot`, Timeout 25 s, höchstens 6 MB.
4. **Takt je Domain:** fester Abstand je Domain, Domains reihum verschachtelt (nie zwei Abrufe gleichzeitig auf dieselbe Domain). Vorschlag **10 s** (Pilot: 3 s; Datenpflege: 61 s wegen vieler paralleler Agenten). Zeitbedarf bei 10 s: Saturn 165 Seiten ≈ 28 min, Lauf gesamt ≈ 30 min. Obergrenze je Domain und Lauf: 250 Abrufe.
5. **Abbruch je Domain** bei 401/403/429/503, Captcha- oder Challenge-Seite (`ist_challenge`): Domain für den Rest des Laufs gesperrt, keine Wiederholung, kein anderer User-Agent, keine andere IP. Wiederholung nur einmal bei Zeitüberschreitung oder 5xx außer 503 (wie `shopabfrage.py`). Bricht eine Domain ab, behalten ihre Varianten den bisherigen Preis.
6. Auswertung je Seite: Produkt mit passender EAN (Variante `ean`), `pruefe_angebot` (Neuware, `InStock`, EUR, Verkäufer = Shop bzw. MMS-Preisfeld / Galaxus `RETAIL`, Korridor). Ergebnis je Variante: `erneuert` (neuer Preis), `bestaetigt` (gleicher Preis, neues `stand`), `nicht_lieferbar`, `verworfen` (Grund), `nicht_abrufbar`.
7. Ausgabe schreiben (2.4), Schranke (2.5), erst dann veröffentlichen (2.6).

### 2.3 Regeln, die für Finder-Daten neu festzulegen sind

- **EAN Pflicht.** 64 Shop-Preise haben keine Variante-EAN: diese werden nicht erneuert (Bericht „EAN fehlt“), bis die Datenpflege die EAN belegt. Kein Abgleich über Namen oder MPN.
- **Korridor** (Pilotmodelle haben einen festen, Finder-Varianten nicht): 0,5 × bis 1,5 × des letzten von der Datenpflege belegten Preises. Außerhalb → `verworfen`, alter Preis bleibt, Bericht. Grund: schützt vor Zubehör-/Bundle-Preisen auf derselben Seite, ohne echte Aktionen bis −50 % zu verlieren. Bezug ist immer der Datenpflege-Preis, nie ein früherer Erneuerer-Preis (sonst wandert der Korridor).
- **Nicht lieferbar / Marktplatz:** Die Überlagerung kann heute einen Preis nur ersetzen, nicht entfernen (`preiseUeberlagern`). Ohne Änderung bleibt bei einem ausverkauften Artikel der alte Preis mit altem Datum stehen. Zwei Wege (E5): (a) so lassen, das Datum `stand` zeigt das Alter; (b) neuer Eintrag `{"entfaellt": true, "stand": …}`, App blendet den Preis dann aus (Hüllenänderung in `bewertung.js`, Test, Codex-Prüfung).
- **Versand:** wie bisher nicht Teil des Finder-Preises (Format `{eur, haendler, url, stand}`); keine Formatänderung.

### 2.4 Ausgabe: `finder-preise.json` auf gh-pages (empfohlen)

Form wie von der App erwartet: `{"stand": "JJJJ-MM-TT", "preise": {"<varianten-id>": {"eur", "haendler", "url", "stand"}}}`. Vorteile: die Datei ist für genau diesen Zweck vorgesehen, App und Service Worker lesen sie schon, `app_bauen.py`/`veroeffentlichen.py` überschreiben sie nie, kein täglicher Commit auf `main`, die Datenpflege bleibt Herrin von `daten/produkte/`.
Alternative (nicht empfohlen): Preise direkt in `daten/produkte/*.json` zurückschreiben und auf `main` pushen. Das löst bei jedem Lauf `finder-daten.yml` aus, vermischt Datenpflege und Automatik in einer Datei und braucht täglich Schreibrecht auf `main`.
Zusätzlich lokal (nie versioniert): Laufbericht mit Zählern je Domain und Status, Gründe der Verwerfungen; nur Varianten-IDs, Domains und Zahlen, keine Pfade.

### 2.5 Weg durch die Schranke

`finder-preise.json` läuft heute **nicht** durch `datenbank.py pruefen`; die App prüft nur die Form (`preisOk`). Deshalb neu: Unterbefehl `python -I werkzeuge/datenbank.py pruefen-preise <datei>` mit denselben Regeln wie für `preis`-Felder:
- Schlüssel genau `PREIS_SCHLUESSEL`, `eur` 1…100000 endlich, `stand` Datum, nicht in der Zukunft.
- Varianten-ID existiert in `daten/produkte/`; `preisquelle_fehler(p, hersteller, preis_shops())` ist `None` (Domain freigegeben, Händlername passt).
- `url` gleich der `preis.url` der Variante in der Datenbank (der Erneuerer darf keine neue Adresse einführen).
- Korridor-Regel aus 2.3; keine persönlichen Angaben (`PERSOENLICH`).
Ein Fehler → Lauf rot, nichts veröffentlicht, alter Online-Stand bleibt (wie `finder-daten.yml`). Tests in `tests/test_datenbank.py` mit je einem Gegenbeispiel pro Regel; Mutanten der Schranke müssen rot werden.

### 2.6 Laufort (O12/D28)

Der Laufort entscheidet, welche Quellen überhaupt liefern:

| Option | Liefert | Aufwand / Risiko |
|---|---|---|
| **A: GitHub Actions** (täglicher Zeitplan, kostenlos, öffentliches Repo) | Alternate (82 Preise) sicher; MediaMarkt, Galaxus **nicht gemessen**; Saturn (165) und Proshop (27) **nein** (403 auf Actions-IPs, Läufe 44871394260/45004369763) | Läuft ohne Rechner; nach D28 regelkonform; erneuert nur ≈ 30 % der Shop-Preise. |
| **B: Heimrechner** (Windows-Aufgabenplanung, `python` direkt, keine KI) | alle fünf Shops, solange keine Sperre | Nur bei laufendem Rechner; eigener Push-Weg auf gh-pages nötig (Git-Zugang am Rechner); **offene Rechtsfrage aus D28**: Ist der Abruf vom Heimrechner eine Umgehung, *weil* Actions-IPs gesperrt sind? Saturn sperrte am 26.11. auch lokal. |
| **C: A + B** | A als Grundlage, B ergänzt Saturn/Proshop | Zwei Schreiber auf `finder-preise.json`: Zusammenführung nach `stand` je Variante, Push mit Wiederholung bei Konflikt (heute fehlt der Wiederholversuch auch in `preise_aktualisieren.py`). |

Hinweis zur Einheitlichkeit: Die Datenpflege (D11) ruft Saturn und Proshop schon heute vom Heimrechner ab, gerade weil Actions gesperrt ist (`docs/uebergabe-finder.md`). D28 hat dieselbe Frage für den Pilot offen gelassen. Für beide Wege sollte dieselbe Antwort gelten (E2).

**Empfehlung:** Erst A bauen (Stufe 1), dabei einmalig per `workflow_dispatch` messen, ob MediaMarkt und Galaxus aus Actions liefern. B/C erst nach der Rechtsentscheidung E2. Der Erneuerer ist so gebaut, dass derselbe Befehl in Actions und am Heimrechner läuft (nur der Push-Schritt unterscheidet sich).

### 2.7 Bauumfang und Prüfung (nach Freigabe)

1. `werkzeuge/preis_erneuern.py` mit `--aus <datei>` (nur schreiben) und `--zeige <varianten-id>` (eine Variante mit allen Gründen).
2. `datenbank.py pruefen-preise` + Tests; `tests/test_preis_erneuern.py` mit gespeicherten Seiten (vorhandene Vorlagen aus `tests/vorlagen/` wiederverwenden), Sperr-, Korridor-, EAN- und Takt-Fälle.
3. Workflow `.github/workflows/finder-preise.yml`: zuerst nur `workflow_dispatch`, Ergebnis als Artefakt (Messung 3–5 Tage), erst danach Zeitplan und Push von `finder-preise.json` auf gh-pages (Herkunft wie `finder-daten.yml`, Concurrency-Gruppe gemeinsam mit den anderen gh-pages-Schreibern).
4. Prüfpunkte: Selbstprüfung, Codex medium (Schranke, Abrufregeln); vor dem ersten automatischen Push Codex high (Risikoklasse „Veröffentlichung“ kritisch).
5. Doku: neue Entscheidung D35, `ANLEITUNG.md` (Datenpflege setzt Basispreis und EAN, der Erneuerer hält ihn aktuell), STATUS.

## 3. Weitere Quellen für Haushaltsgeräte und Smeg

Ausgangslage (Recherche §9, 03.12.): MediaMarkt und Galaxus frei; MEDIMAX, EP:, billiger.de offen (O14); idealo und Coolblue nur Link; Otto, Euronics, Cyberport, Kaufland, Conrad u. a. nicht nutzbar (400/405/403). Bei Küchenmaschinen haben die zwei Smeg-Modelle (SMF02, SMF03) **keinen zulässigen Preis**; Smeg steht nicht in `HERSTELLERSHOPS`.

| Kandidat | Nutzen für Haushalt/Smeg | Stand der Prüfung | Vorschlag |
|---|---|---|---|
| MediaMarkt, Galaxus | breites Haushaltssortiment, beide führen Küchenmaschinen | frei (D34) | in der nächsten Datenpflege gezielt für Haushalt und Smeg nutzen (Preise dort noch 0); keine neue Prüfung nötig |
| MEDIMAX, EP: | Haushaltsgeräte, Preis + EAN im JSON-LD | O14a: Verkäufer ist laut AGB der selbständige Markt/Händler, JSON-LD ohne Verkäufer | Besitzer entscheidet, ob „Verbund-Shop mit Händlern“ als „Verkäufer = Shop“ gilt (E6a). Bei Ja: Nachweis-Regel festlegen und Quellenprüfung je Domain eintragen |
| billiger.de | zeigt Angebote vieler Händler mit EAN | O14b: Vervielfältigung von Suchergebnissen nur mit Genehmigung; ohne Lieferbarkeit/Versand | Nur Link lassen (E6b). Grund: Genehmigungsvorbehalt, fehlende Lieferbarkeit verletzt die InStock-Regel |
| Smeg-Herstellershop | einzige direkte Smeg-Quelle | **nicht geprüft** (robots.txt, AGB, Verkäufer, EAN im JSON-LD unbekannt) | Quellenprüfung nach D7-Leitregel; bei Erfolg Eintrag in `HERSTELLERSHOPS` (nur für Hersteller Smeg) |
| Herstellershops allgemein (Bosch, KitchenAid, Kenwood, …) | 113 Finder-Preise | für die Datenpflege zugelassen (D33), aber kein Eintrag in `daten/quellen.json` | Stufe 2 des Erneuerers erst nach Quellenprüfung je Domain in `quellen.json` (`automatisch: true`, Verkäufer, EAN-Lage); ohne EAN im JSON-LD bleibt die Domain nur Datenpflege |
| Fachhändler für Küchengeräte (z. B. Küchen-Onlineshops) | Smeg, KitchenAid, Kenwood | **nicht recherchiert** | nur auf Auftrag: gleiche Prüfung wie §9 (robots, AGB, Sperre, JSON-LD mit EAN und Verkäufer); keine Namen ohne Beleg |

Belegt ist in diesem Abschnitt nur, was in Recherche §9 und D33/D34 steht; Smeg-Shop und Fachhändler sind ausdrücklich ungeprüft.

## 4. Entscheidungen des Besitzers

- **E1 – Bau freigeben:** Preis-Erneuerer Stufe 1 (fünf freigegebene Shops, nur bestehende Preis-URLs, Ausgabe `finder-preise.json`, Schranke `pruefen-preise`) wie in 2 bauen? Empfehlung: ja.
- **E2 – Laufort / Rechtsfrage:** A (nur Actions), B (Heimrechner) oder C (beides)? Und gilt die Antwort auch für die Datenpflege (Saturn/Proshop vom Heimrechner)? Empfehlung: zuerst A, Rechtsfrage getrennt klären.
- **E3 – Takt:** 10 s je Domain, höchstens 250 Abrufe je Domain und Lauf, ein Lauf täglich? Empfehlung: ja.
- **E4 – Herstellershops:** in den Erneuerer aufnehmen (nach Quellenprüfung je Domain) oder nur Datenpflege? Empfehlung: später, Stufe 2.
- **E5 – Ausverkauft:** alten Preis stehen lassen (a) oder ausblenden mit Hüllenänderung (b)? Empfehlung: (b), weil ein veralteter Preis die Note-pro-Euro-Reihung verfälscht.
- **E6 – Quellen (O14):** (a) MEDIMAX/EP: als Shop zulassen? (b) billiger.de weiter nur Link? (c) Smeg-Shop prüfen lassen? Empfehlung: (a) offen lassen bis Nachweis-Regel steht, (b) ja, (c) ja.
- **Nebenpunkt:** `preise.yml` (heise, Fernseher-Preiswecker) ist seit 01.12. aus. Workflow deaktivieren oder verlängern? Nicht Teil dieses Plans.
