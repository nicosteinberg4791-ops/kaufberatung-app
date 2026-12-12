# Stand – Kaufberatung-App

Stand: 11.12.2026 · **Live:** gh-pages 1dc12dd, App 68882a89a2e6 aus 94dd014 (kein Seitenüberlauf bei großer Schrift) · origin/main = 94dd014 (+ dieser STATUS-Commit) · Prüfstufe: selbst geprüft, unabhängig geprüft (Codex medium r1 nicht bestanden, r2 bestanden mit Hinweisen), Push und Live-Stellen vom Besitzer freigegeben (11.12.2026, „Ja, live stellen“).

## Erledigt (11.12.2026, Seitenüberlauf bei großer Schrift)

- **Live geprüft** (Service Worker abgemeldet, Caches geleert): `sw.js` VERSION und `?v=` = 68882a89a2e6, Herkunft in `finder-daten.json` 94dd014, 16 Kategorien, `.leiste-text` und `@container rangliste` ausgeliefert; Stichprobe Start, Methodik, Fernseher und Air Fryer (Budget/Fragen/Ergebnis) bei 16/32 px × 320/375 px: 32 Ansichten ohne Seitenüberlauf, Linktext „Ausführlicher Ratgeber“ mit Wortabstand, Konsole ohne Fehler. Nicht geprüft: Android-Gerät.

- **df04599:** Kopf kürzt per `@container leiste` in rem („Ausführlicher“, dann Markenname weg; Text bleibt für Vorleseprogramme), einspaltige Raster `minmax(0, 1fr)`, Budgetfeld schrumpft, lange Merkmalsnamen/Fragen trennen, Sortierwahl bricht um. Test „Große Schrift: kein waagrechter Seitenüberlauf“ in `tests/test_finder_dom.mjs`.
- **d7a2f30 (Codex r1):** F1 Wortabstand im Link (`.leiste-text`), F2 Kacheln `min(100%, 9.25rem)`; Nachmessung mit Bildlaufleiste und „Kind ragt über Elternrand“ fand zusätzlich Rangliste (jetzt einspaltig per `@container rangliste`), Ablage-Knöpfe (umbrechend), Notenzahl, Reglerwert. F3 bewusst (kein Browser im Hook), Schwellen im Test nachgerechnet, Messskript [messung.js](docs/pruefungen/2026-12-09-ueberlauf/messung.js). Bewertung: [bewertung-r1.md](docs/pruefungen/2026-12-09-ueberlauf/bewertung-r1.md).
- **Gemessen:** 250 Ansichten (16 Kategorien × Budget/Fragen/Ergebnis+Vergleich, Start, Methodik; 16/32 px × 320/375 px mit Bildlaufleiste, 32 px/320 px ohne) ohne Seitenüberlauf und ohne überstehende Elemente; bei 16 px Kopf, Rangliste, Ablage wie vorher. Hook 0 Fehler. Mutanten (Schwellen 100rem, Kachel ohne min, Regler nowrap, …) rot.
- **Grenzen:** 250 % (40 px) auf 320 px Kopf läuft noch über; klebender Modellkopf im Vergleich bei 200 % sehr hoch; Kopf wird bei zweizeiligem Link 62 statt 52 px (`--leiste-h` fest); Windows-Chrome setzt keinen Trennstrich (Android trennt). Nicht auf Android-Gerät geprüft.

- **Codex r2 (10.12.2026, medium, Basis df04599):** bestanden mit Hinweisen, 0 kritisch, 0 schwer, 2 mittel. N1 (Ranglistenschwelle) Fehlalarm in der Wirkung: Liste bei 320/16 mit Bildlaufleiste 273 statt angenommener 249 px, Knopf „Vergleichen“ füllt die Mittelspalte (123 px) ohne Umbruch und ohne Inhaltsüberlauf. N2 (Messabdeckung) nachgemessen: Ergebnis ohne Vergleichsauswahl 96 Ansichten (16/20/32 px) und alle Ansichten bei 20 px (132) ohne Überlauf. Bewertung: [bewertung-r2.md](docs/pruefungen/2026-12-09-ueberlauf/bewertung-r2.md).
- **Folgepunkte:** `messung.js` um Ergebnis ohne Auswahl und 20 px erweitern; offene `details` und Methodik mit Kategorie messen.

## Nächster Schritt

Kein offener Schritt aus diesem Paket. Folgepunkte siehe oben (`messung.js` erweitern, `details` und Methodik mit Kategorie messen); bekannte Grenzen (250 % auf 320 px, Kopfhöhe, klebender Modellkopf) bei Bedarf als eigenes Paket.
Stand: 09.12.2026 · **Live:** gh-pages, App 95e8426687bd aus 00dbd4d (Vergleichsachse bei großer Schrift) · origin/main = 00dbd4d (+ dieser STATUS-Commit) · Prüfstufe: selbst geprüft, unabhängig geprüft (Codex medium r1–r4; r4 formal nicht bestanden, offen nur VGL-01 bei 200 px Grundschrift, als außerhalb des Umfangs eingeordnet), Push und Live-Stellen vom Besitzer freigegeben (09.12.2026, „Ja, live stellen“).

## Erledigt (09.12.2026, Vergleichsachse)

- **Korrektur:** Achse „0 50 100“ ist eine eigene Zeile im Raster der Bahnen. Unter 19,5rem Blockbreite stehen Name und Wert in einer Zeile, Bahn und Achse darunter über die ganze Breite. Die Breitregel greift nur ab 34rem Blockbreite. Spaltenabstand höchstens .75rem, unter 6rem nur die Endmarken. Commits a86685f bis 00dbd4d (umgesetzt auf d1603f6).
- **Gemessen** (alle 16 Kategorien): Bahn bei 375 px/16 px 91 px wie vorher, bei 375/20 px 319 px (vorher 39 px), bei 320/40 px 410 px; Achse bündig, Marken getrennt. Desktop unverändert. Live nachgemessen (375/16, 375/20, 1024/16). Nicht geprüft: Android-Gerät.
- **Codex:** VGL-02, -03, -05, -06 geschlossen bzw. behoben; VGL-04 bewusst (keine Layout-Tests im Projekt). Bewertungen: [r1](docs/pruefungen/2026-12-06-vergleichsachse/bewertung-r1.md) bis [r4](docs/pruefungen/2026-12-06-vergleichsachse/bewertung-r4.md).
- **Offen (Folgepunkt):** Ab 200 % Schrift läuft die Seite waagrecht über (Kopf „Ausführlicher Ratgeber“, lange Merkmalsnamen ohne Trennstelle wie „Kondensationseffizienzklasse“).

Stand: 07.12.2026 · **Live:** gh-pages, App 8a8d759f8ce2 aus 8b07f2a (Korrektur Zurück-Knopf im Finder-Kopf) · origin/main = 8b07f2a (+ dieser STATUS-Commit) · Prüfstufe: selbst geprüft, unabhängig geprüft (Codex high r1 bestanden mit Hinweisen, F-01/F-02 behoben), Push und Live-Stellen vom Besitzer freigegeben (07.12.2026, „Ja, so machen“).

## Erledigt (07.12.2026, Zurück-Knopf)

- **Fehler:** Seit P0 rief `kopf()` in `app/finder/grundlage.js` `setze` auf, ohne es zu binden. „Kategorien“ (Schritt 1) und „Zurück“ (Schritt 2) warfen beim Klick ReferenceError und taten nichts (live nachgestellt). Korrektur d4e8653: Bindung über `F.ruf`.
- **Tests 8b07f2a:** DOM-Test klickt Kopfknöpfe und Rücksprünge im Ergebnis; `tests/test_finder_module.py` prüft jeden aufgerufenen Namen der 12 Finder-Module auf Bindung und jeden `F.ruf`-Namen auf einen Anbieter. Mutanten (Bindung fehlt, Tippfehler, Destrukturierung, karten.js ohne notenblatt) rot, mit Korrektur grün. Hook: 0 Fehler, 0 Warnungen. Bewertung: [bewertung-r1.md](docs/pruefungen/2026-12-07-zurueck-knopf/bewertung-r1.md).
- **Live geprüft** (Service Worker abgemeldet, Caches geleert, 375 px): Kategorien, Zurück, Antworten ändern, Andere Kategorie führen richtig, auch per echtem Mausklick; Konsole ohne Fehler. Nicht geprüft: Android-Gerät. Veröffentlicht aus sauberem Worktree, weil der Hauptordner fremde, unkommittete Arbeit (Preis-Erneuerer) enthält.
- **Hinweis:** Installierte App lädt die neue Fassung über „Neue Fassung bereit → Neu laden“.

Stand: 05.12.2026 · **Live:** gh-pages c643d49, App 3e0b887e246a aus f749e0a (Finder P0 Teilung + D38-08) · origin/main = f749e0a (+ dieser STATUS-Commit) · Prüfstufe: selbst geprüft, unabhängig geprüft (Codex high D38-08 r1 bestanden ohne Befunde; P0 r1 eingeordnet), Push und Live-Stellen vom Besitzer freigegeben (05.12.2026, „Nach Codex pushen und live stellen“).

## Erledigt (05.12.2026, P0 und D38-08)

- **Commits:** 6a802f4 (P0, Teilung von finder.js), 1d45461 (Codex P0 r1 eingeordnet, Test P0-03), f749e0a (D38-08, O15). P2b bleibt auf Branch `claude/suspicious-franklin-ffae78`.
- **P0:** Gepusht nach Freigabe „nach Hook grün“, obwohl Codex P0 r1 formal „nicht bestanden“ war. Kein Fehler im Code: P0-01 betraf nur den Auftrag, P0-02 ist eine bewusste Entscheidung, P0-03 war eine Testlücke. Test und Bewertung kamen mit 1d45461 nach ([bewertung-r1.md](docs/pruefungen/2026-12-05-p0/bewertung-r1.md)).
- **D38-08:** `pillenStoppen` vermisst laufende Pillen nach dem Abbruch neu. Codex high r1 bestanden ohne Befunde ([bewertung-r1.md](docs/pruefungen/2026-12-05-d38-08/bewertung-r1.md)). Hook: 0 Fehler, 0 Warnungen.
- **Live geprüft** (Service Worker abgemeldet, Caches geleert): `sw.js` VERSION und `?v=` = 3e0b887e246a, Herkunft f749e0a, 16 Kategorien, 375 px ohne waagrechten Überlauf, Budget-Pille deckt die Wahl, Konsole ohne Fehler der App. Nicht geprüft: Android.
- **Offen:** Vergleichsachse „0 50 100“ bei 20 px Grundschrift und 375 px (schon vor D38). P2b-Veröffentlichung nach dessen Codex-Prüfung.

Stand: 04.12.2026 · **Live:** gh-pages 4fcc12e, App 45d57fab49f2 aus 2bb6f47 (Finder D38 Bewegung + Farbbild über 48712bd) · origin/main = 2bb6f47 (+ dieser STATUS-Commit) · Prüfstufe D38: selbst geprüft, unabhängig geprüft (Codex medium r1/r2, Codex high Veröffentlichung r1 bestanden mit Hinweisen), Live-Stellen vom Besitzer freigegeben (04.12.2026, „Ja, nach Codex live“).

## Erledigt (04.12.2026, Veröffentlichung Finder D38)

- **Commits:** 9cd1f89, 4010839, 6bbee19 (D38 und Preiswecker-Test, auf 48712bd rebased), 2bb6f47 (D38-09). Prüfunterlagen: `docs/pruefungen/2026-12-03-finder-bewegung/` und [2026-12-04-finder-release/bewertung-r1.md](docs/pruefungen/2026-12-04-finder-release/bewertung-r1.md).
- **Codex high (c555065..770e31a):** bestanden mit Hinweisen, 0 kritisch, 0 schwer, 2 mittel. D38-09 behoben: Die Spanne steht im Vergleich als eigene Zeile über der ganzen Bahn. Probe: Test D38/A6, ohne die Korrektur rot. D38-08 ist bewusst zurückgestellt (siehe Offen).
- **Selbst geprüft:** Commit-Hook `alle-tests` auf 2bb6f47: Fehler 0 · Warnungen 0. Finder-Tests 72/72. Browser lokal bei 375 px und 20 px Grundschrift: Spannenzeile ohne Überlauf. Live geprüft nach Abmelden des Service Workers und Leeren der Caches: `sw.js` VERSION und `?v=` = 45d57fab49f2, Herkunft in `finder-daten.json` 2bb6f47, 16 Kategorien, 375 px ohne waagrechten Überlauf, Konsole ohne Fehler. Nicht geprüft: Android.
- **Nachtrag 05.12.2026:** D38-08 behoben (`ansichten/bewegung.js`: Abbruch durch Bewegungsreduktion vermisst laufende Pillen sofort neu; Test „Codex D38-08“, ohne Korrektur rot). O15 („gleichauf“) entschieden: bleibt Gelb (Besitzer 05.12.2026). Offen am Rand (schon vor D38): Bei 20 px Grundschrift und 375 px läuft die Vergleichsachse „0 50 100“ zusammen.

Stand: 04.12.2026 · **Live:** gh-pages App 5d3455dd2ab7 aus c555065 (Finder-Look 6fd7260, Küchenmaschinen D33/D35 + Korrekturen, Preiswecker 2a7bc04, Test 709d8a5) · origin/main = c555065 (+ dieser STATUS-Commit) · Prüfstufe Küchenmaschinen: selbst geprüft, unabhängig geprüft (Codex high r1 nicht bestanden; medium r2 nicht bestanden, KM-R2-01 behoben; medium r3 bestanden mit Hinweisen, im Umfang 0 offen), Push/Veröffentlichung vom Besitzer freigegeben (03.12.2026, „erst Küchenmaschinen“).

## Erledigt (04.12.2026, Veröffentlichung Küchenmaschinen)

- **Commits:** 2e2b308 (KM-01..05, `kuechenmaschine_kochen` `gewichte_version` 2 / 2026-12-04 wegen geänderter Abo-Gewichte, Besitzer 03.12.; Tests `FASSUNG_SPAETER`/`als_erstfassung`, Mutante rot), c555065 (KM-R2-01 Feldbelege der Kenwood-Pakete auf die Produktseiten). Prüfunterlagen `docs/pruefungen/2026-12-03-veroeffentlichung-km/` (bewertung-r1/r2, auftrag-r2/r2b/r3, Berichte).
- **Selbst geprüft:** Commit-Hooks `alle-tests` Fehler 0 · Warnungen 0 (2e2b308 vor dem Rebase, c555065); `pruefen --gegen 60f3ed5` Fehler 0 · Warnungen 83. Live (App 5d3455dd2ab7): `sw.js` VERSION und `index.html` `?v=` = 5d3455dd2ab7; nach Abmelden des Service Workers und Leeren der Caches 375 px: 16 Kategorien in `finder-daten.json`, Gruppe „Küche“ mit „Küchenmaschine“ und „Küchenmaschine mit Kochfunktion“ (Fassung 2), Seitenbreite 375, Konsole ohne Fehler. Nicht geprüft: Fragenablauf live, Android.
- **Offen (mittel, außerhalb):** PW-R2-01 Ratgeber-Rückfalltext 01.12.2026 (Quell-Artifact, nächste Ratgeber-Fassung); PW-R2-02 in 07becfc behoben (noch nicht live). Finder-Bewegung (e22c19e, 8570176) und 07becfc liegen auf lokalem main über 709d8a5 → auf c555065 rebasen, eigene Prüfung und Freigabe.

Stand: 03.12.2026 · Branch `main`, ein Paket-Commit vor origin/main 618f15b (Finder-Look, Zwischenstände wegen F08 zusammengefasst), **nicht gepusht** · Prüfstufe Finder-Look: selbst geprüft, unabhängig geprüft (Codex medium r1–r4; F07 in r4 geschlossen; F08 durch Zusammenfassen behoben, nur selbst geprüft), Look vom Besitzer freigegeben

Stand: 01.12.2026 · Branch `main` = origin/main 3d7083e (+ dieser STATUS-Commit) · **Live:** gh-pages App 2bbd4fd3adf5 aus 3d7083e (D32) · Prüfstufe D32: selbst geprüft, unabhängig geprüft (Codex r1 high nicht bestanden, behoben; r2 medium bestanden mit Hinweisen), Push vom Besitzer freigegeben, Hilfetext D32 noch nicht freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

Stand: 30.11.2026 · Branch `main`, origin/main ed2a99c, lokal D32-Doku, Bau f365d26, Korrekturen r1/r2 (vor Push) · **Live:** gh-pages App 5744e775c1db aus 082c6a9 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft (Codex high Veröffentlichung bestanden mit Hinweisen, behoben), vom Besitzer freigegeben.

## In Arbeit (03.12.2026, Preisquellen D34 und Preis-Erneuerer Stufe 1 D36, Branch `preis-erneuerer`, nicht gepusht)

- **Freigaben Besitzer (03.12.):** D34 „mehr Quellen in die Preise“ (Commit übernommen vom Preis-Erneuerer-Lead, „Ja, übernehmen“); Plan [preise-automatisch-plan.md](docs/preise-automatisch-plan.md) E1–E6 „Ja, so freigeben“ → D36; Smeg nicht als Preisquelle → D37 (Disclaimer untersagt Verwendung durch Dritte). Nummern mit „Design-Status“ abgestimmt: Finder-Farbkonzept = D38.
- **D34 gebaut:** MediaMarkt und Galaxus als Preisquellen (`PREIS_SHOPS`, `daten/quellen.json`), Verkäufernachweis `galaxus_angebotstyp` (`werkzeuge/shopabfrage.py`, `werkzeuge/datenpflege/abruf.py`), Pilot-URLs MediaMarkt feste Produktseiten, O14 (MEDIMAX/EP:/billiger.de), Recherche §9. Die Produktdaten haben noch keine MediaMarkt-/Galaxus-Preise (erst mit dem nächsten Datenpflege-Lauf).
- **D36 gebaut:** `werkzeuge/preis_erneuern.py` (`--aus`, `--bericht`, `--liste`, `--zeige`; 10 s je Domain reihum, ≤ 250 Abrufe, robots.txt zuerst, Sperre je Domain, EAN Pflicht, Korridor 0,5–1,5, „entfällt“ nur bei eindeutig ausverkauft/Marktplatz/gebraucht), Schranke `datenbank.py pruefen-preise`, App blendet entfallene Preise aus (`app/finder/bewertung.js`), Workflow `.github/workflows/finder-preise.yml` nur `workflow_dispatch` mit Artefakt.
- **Selbst geprüft:** `alle-tests.ps1` im Hauptordner Fehler 0 (1 Warnung „Stand verändert“ durch Parallelsitzungen); Commit-Hooks im sauberen Worktree je Commit (Ergebnis siehe Commit). Einzeln: `test_preis_erneuern.py` 20/20, `PreisDatei` 4/4, `test_bewertung.mjs` 69/69, `test_shopabfrage.py` 94/94; Mutanten Erneuerer 33/37 rot (3 gleichwertig/überdeckt, 1 Endlosschleife), Hülle 5/5, Galaxus-Nachweis 6/6. Live `--zeige` Alternate/Proshop, MediaMarkt, Galaxus. Nicht gelaufen: Gesamtlauf, Workflow in Actions, Browser.
- **Besitzer entschieden (03.12.2026, D36-Nachtrag):** 404/410 → „verworfen“; PreOrder/PreSale/BackOrder → „entfällt“; Adresse/Korridor prüft nur die Schranke, nicht die App.
- **Bewusst offen (Besitzer):** Übernahme alter Einträge bei Domainsperre (`--bisher`) erst vor der Push-Phase; Zeitplan und Push nach 3–5 Tagen Messung, Codex high, neuer Freigabe.
- **Commits (Branch `preis-erneuerer`, Worktree `.claude/worktrees/preis-erneuerer`, Basis 60f3ed5):** bbe71b0 D34, 07bcbfa D36/D37; Hooks im sauberen Worktree je Fehler 0 · Warnungen 0. main unberührt (Küchenmaschinen-Release pusht main). **Codex medium r1: nicht bestanden** (schwer 6, mittel 3), eingeordnet in [bewertung-r1.md](docs/pruefungen/2026-12-03-preis-erneuerer/bewertung-r1.md) (im Worktree, unkommittet): alle bestätigt; bewusst: PreOrder/BackOrder als entfällt, Korridorbindung nur in der Schranke statt in der App.
- **Korrekturen r1 (gebündelt, Commit nach 07bcbfa):** D36-01 Budget je Request (`abrufen(vor_versuch=…)`), D36-02 Sperrstatus bei unklarem Rahmen, D36-03 Entfall nur über Merkmal `entfall` aus `pruefe_angebot`, D36-04 gültig neben ungeklärt → verworfen, D34-01 Seitenzustand-Nachweis Pflicht, D36-05 Kalenderdatum und exklusive Eintragsform in der App, D36-06 leeres Query, D36-07 leere Produktgrundlage = Fehler, D34-02 Datenpflege-Hinweis aus geprüftem Angebot (Saturn/MediaMarkt mit). Proben: 13 Mutanten rot, Original grün; Ergebnisse in bewertung-r1.md.
- **Codex r2 (f1ced37):** nicht bestanden (schwer 5, mittel 3; D36-01/07 geschlossen), alle bestätigt; Korrekturen r2: Status aus Headerfehler, nur schema.org-Werte für Entfall, unauflösbare Angebote = ungeklärt, Galaxus-Zustand nur echtes Skript, alle Verkäufer, App: Dateistand und genaue Schlüssel, `#` in `url_erlaubt`. 12 Mutanten rot, Original grün; bewertung-r2.md.
- **Codex r3 (13d07f4, letzte Runde):** nicht bestanden (schwer 4, mittel 1; D36-03/05/06 geschlossen), alle bestätigt. Besitzer (04.12.): „Neuansatz als Paket“ → Positivliste der Angebotsformen, Verkäufer vor Entfall, Seitenzustand per Rohtext, Sperre bei jedem Lesefehler nach Sperrstatus (D36-Nachtrag). 16 Mutanten rot, Original grün; Python 397 OK; Node 70/71 (P2a-2 (37) vergleicht mit `origin/gh-pages`, das schon die Küchenmaschinen enthält: erledigt sich mit dem Rebase). bewertung-r3.md.
- **Rebase (Besitzer 05.12.2026):** Branch vor der Prüfung auf `main` 770e31a rebased (r3-Stand 13d07f4 → 2f86d18; D36/D37 vor D38), weil der Commit-Hook sonst am Node-Test P2a-2 (37) gegen das neue `origin/gh-pages` scheiterte.
- **Codex n1 (1ae76c7, Runde 4):** nicht bestanden (schwer 5; R3-04 geschlossen), eingeordnet in `bewertung-n1.md`. Besitzer (05.12.2026): „Streng korrigieren, Runde 5“ → offers als Ganzes, Verkäufer ohne Namen = fremd, `template` vor dem Seitenzustand = kein Nachweis, Galaxus REFURBISHED ohne Verkäufer kein Entfall, Kopf ohne Abschluss = unklarer Rahmen; 6 neue Mutanten rot.
- **Codex n2 (ba51e5d, Runde 5):** nicht bestanden (schwer 4; N1-04/05 geschlossen), eingeordnet in `bewertung-n2.md`. Besitzer (05.12.2026): „Korrigieren, Runde 6“ → Content-Length bei jedem Status, Kommentar im Vorlauf nur eindeutig, Shopabfrage verwirft bei ungeklärtem Angebot wie der Erneuerer, Typ- und Schema-Werte exakt; 6 neue Mutanten rot.
- **Codex n3 (a97dff6, Runde 6):** nicht bestanden (schwer 4, gleiche Klassen), eingeordnet in `bewertung-n3.md`. Besitzer (06.12.2026): „Paket neu schneiden“ → 5xx nie wiederholen, Galaxus/Saturn/MediaMarkt im Erneuerer ausgesetzt (Seitenzustand-Nachweis per Rohtext nicht sicher), Datenpflege ordnet nach EAN zu, vorhandene Zustands-/Lieferbarkeitswerte exakt; 4 neue Mutanten rot. Folgeaufgabe: Seitenzustand in Shopabfrage/Datenpflege (D34) gleich behandeln.
- **Codex n4 (c4ca1c2, Runde 7):** nicht bestanden (schwer 2); geschlossen: 5xx nie wiederholt, Seitenzustand-Shops ausgesetzt. Offen und korrigiert (Besitzer 09.12.2026 „Korrigieren, Runde 8“): Datenpflege prüft jedes Angebot mit der SKU seines eigenen Produkts; Zustand und Lieferbarkeit nur mit Positivliste je Feld (`bewertung-n4.md`); Mutanten n4 2/2 rot.
- **Codex n5 (de4c2a1, Runde 8):** nicht bestanden (schwer 1); geschlossen: Positivliste je Feld. Offen und korrigiert (Besitzer 09.12.2026 „Korrigieren, Runde 9“): Galaxus-Nachweis nur mit kanonischer SKU und ganzzahliger `databaseId` (`bewertung-n5.md`); Mutanten n5 2/2 rot.
- **Codex n6 (df2bf1e, Runde 9):** bestanden, keine Befunde (`bewertung-n6.md`).
- **Nächster Schritt:** Besitzer entscheidet über Merge nach main und Push. Folgeaufgabe: Seitenzustand in Shopabfrage/Datenpflege (D34).

## In Arbeit (03.12.2026, Küchenmaschinen ins Schema, committet, Codex offen)

- **Freigabe Besitzer (03.12.):** zwei Kategorien und Herstellershops Vorwerk, Lidl (SilverCrest), Kenwood, KitchenAid, Ankarsrum → D33 in [docs/entscheidungen.md](docs/entscheidungen.md).
- **Gebaut:** Kategorien `kuechenmaschine`/`kuechenmaschine_kochen` in `daten/schema/kategorien.json` (Doku [docs/punkteschema.md](docs/punkteschema.md) §5.14); `HERSTELLERSHOPS` erweitert (Test `test_kuechenmaschinen_shops_d33`); Saturn-Kategorieseiten in `werkzeuge/entdeckung.py`; Finder-Gruppe „Küche“ mit zwei Symbolen und Stufennamen in `app/finder/finder.js` (nur diese drei Stellen, Datei teilt sich mit der Sitzung „Finder Stufe 2 Bewegung“); Regressionstests P2a-2 vergleichen neue Kategorien nicht gegen alte Stände (`NEU_NACH_FASSUNG1` in `tests/test_bewertung.mjs`, `NEU_D33` in `tests/test_datenbank.py`).
- **Daten (03.12., gefüllt):** `kuechenmaschine.json` 25 Modelle (Bosch 10, KitchenAid 7, Kenwood 5, Ankarsrum 1, Smeg 2 ohne zulässigen Preis), 19 mit Note; `kuechenmaschine_kochen.json` 5 Modelle (Thermomix TM7, Monsieur Cuisine smart/compact, Kenwood Cooking Chef XL KCL95 und KCL96), alle mit Note und Preis. Zusammen 24 Modelle mit Note. Ohne Note (Abdeckung < 70 %): Ankarsrum, Bosch MUM9BX5S61, KitchenAid 5KSM55SXX/5KSM70JPX, Smeg SMF02/SMF03. Unsicherheiten je Modell in den Gruppen-Notizen (außerhalb des Repos); bewusst offen: KitchenAid-Schüssel 4,7 l (Seite nennt auch 4,8 l), Kenwood KVL4110S Leistung weggelassen (Seite 1000/1200 W), Monsieur Cuisine compact 1100 W aus der Anleitung (Lidl-Seite „500 Watt“ = Mixen).
- **Selbst geprüft (03.12.):** `datenbank.py pruefen` 16 Dateien · 369 Modelle · Fehler 0; `tests/test_app.py` auf 16 Kategorien; Bau App 8f6ecaae739e; `alle-tests.ps1` Fehler 0 (Warnung: Parallelsitzungen änderten Dateien während des Laufs). Nach der Belegkorrektur F1 neu gebaut (App ba397505eb81), `pruefen` Fehler 0; der `alle-tests.ps1`-Lauf danach (ca. 11 min) endete mit 1 Python-Fehlschlag (339 Tests) und der Warnung „Stand während des Laufs verändert“ (Parallelsitzungen); alle sechs `test_*.py` danach einzeln grün (349 Tests, 0 Fehler), Fehlschlag nicht reproduziert, Testname nicht erfasst → vor dem Commit `alle-tests.ps1` ohne parallele Änderungen wiederholen. Stichproben gegen Herstellerseiten: Kenwood KVC85/KVL4110S, Thermomix TM7 (Shop, FAQ), Monsieur Cuisine smart/compact, KitchenAid 5KSM175PS, Bosch MUMS6EW13D: Preise und Werte stimmen. Browser 375 px: Startseite „Küche“ mit beiden Kacheln, beide Kategorien Budget → Fragen (3 bzw. 4) → Ergebnis mit Note, Stufennamen sichtbar, Seitenbreite 375, Konsole ohne Fehler. Unabhängig: noch nicht (Codex wartet auf Einfrieren, s. Nächster Schritt).
- **Nachprüfung (03.12., Folgesitzung):** Bau App 6ff94c3cba89 (Exit 0); `alle-tests.ps1` wiederholt: Fehler 0 · Warnungen 0 (kein Hinweis auf parallele Änderungen); `pruefen` 16 Dateien · 369 Modelle · Fehler 0. Stichprobe neu gegen Herstellerseiten: TM7 1.549 €, 2,2 l, 10 Zoll, kein Reib-/Schneidzubehör; Monsieur Cuisine smart 499 €, 130 °C, 3 l, 8 Zoll, Waage; Kenwood kMix KMX750AWH 259,99 €, 5 l, 1000 W, 1,35/0,68/2,72 kg: stimmen. Cooking Chef `schneidzubehoer` false bleibt: Kenwood-Seite nennt nur „Multi-Zerkleinerer“ (Zubehör 61004) ohne Reib-/Schneidscheiben, gleiche Auslegung wie TM7/Monsieur Cuisine (Messer zum Zerkleinern zählt nicht). Browser 375 px (App 6ff94c3cba89): „Küche“ mit beiden Kacheln, Fragen 3 bzw. 4, Stufenname „Schüssel und alle Werkzeuge“ statt Kennung, Rangliste mit Note, Seitenbreite 375, Konsole ohne Fehler.

## Erledigt (02.12.2026, Recherche Küchenmaschinen)

- **Auftrag Besitzer (02.12.):** Küchenmaschinen aufnehmen; erst ausführliche Recherche (Kriterien, Kategorien, ≥ 20–30 Geräte mit Preis, Tests, interaktive Entscheidungshilfen).
- **Ergebnis:** [Bericht](docs/recherche-kuechenmaschinen/reports/Küchenmaschinen%20Kaufberatung%202026.md), Notizen `docs/recherche-kuechenmaschinen/research_notes/` (8 Dateien, 2 Runden). Vorschlag: zwei Kategorien (Kneten/Rühren · mit Kochfunktion), Feldsätze je 100, sechs Fragen, sieben Module. 38 Modelle gefunden, aber ohne neue Shop-Freigaben nur 5 Bosch-Modelle mit zulässigem Preis; Kochkategorie hat heute keinen zulässigen Preis (Vertrieb nur vorwerk.com, lidl.de, kenwoodworld.com).
- **Prüfstufe:** selbst geprüft nur stichprobenartig (Gliederung, Gewichtssummen 100/100, keine persönlichen Daten); Inhalte von Subagenten (Sonnet medium), unabhängig nein, Besitzer nein.

## Erledigt (03.12.2026, Finder-Look wie der Ratgeber, nicht gepusht)

- **Auftrag Besitzer:** Startseite im Ratgeber-Look (Glas, Lila/Türkis), dann alle Finder-Fenster im Glas-Style. Danach Stufe 2 Bewegung (Pauli-Muster); Antigravity-Feinschliff startet der Besitzer selbst.
- **Gebaut (nur `app/finder/`, Doku [docs/DESIGN.md](docs/DESIGN.md) „Look-Angleichung“):** Nebelhimmel, Glasleiste, Glasblätter und alle Fenster im `.glas-hin`-Rezept; Impeccable-Kritik (27/40) behoben; Zwischenstände (Vorprüfung, Korrekturen Codex r1–r3) vor dem Push zu einem Commit zusammengefasst (F08).
- **Unabhängig geprüft (Codex medium, 4 Runden, Basis 618f15b):** r1 nicht bestanden (F01–F04 behoben), r2 F02/F03 geschlossen, F01-Rest behoben, r3 F01 geschlossen, neu F07 (schwer: Rest eines lokalen Sitzungspfads in STATUS) behoben; r4 (vom Besitzer nach dem Rundenlimit beauftragt) F07 geschlossen, neu F08 (schwer: entfernte Angaben standen noch in den ungepushten Zwischencommits) durch Zusammenfassen zu einem Commit behoben, nur selbst geprüft (Feststringsuchen über alle Commits seit 618f15b → 0 Treffer). Offen, bewusst: F04/F05 (mittel, Canvas-Kontexte und Auflösung nach Wechsel, Folgepunkt Stufe 2); F06 (Altmangel, Kontrastmodus-Konturen von „＋ Vergleichen“ und Abschnittstrennern). [bewertung-r3.md](docs/pruefungen/2026-12-01-finder-look/bewertung-r3.md), [bewertung-r4.md](docs/pruefungen/2026-12-01-finder-look/bewertung-r4.md).
- **Selbst geprüft:** Tests über Commit-Hooks Fehler 0 · Warnungen 0; `tests/test_finder_app.mjs` 5/5, Mutante 2 rot; Headless-Chrome 375 px mit emulierten Merkmalen (weniger Transparenz, mehr Kontrast, Kontrastmodus, Grundschrift 32 px). Nicht auf Android und nicht mit echtem Windows-Kontrastdesign geprüft.
- **Freigabe Besitzer:** Look und Nachher-Fotos (02.12.2026). Codex-Runde 4 und Zusammenfassen vom Besitzer beauftragt (03.12.2026). Notizen zu Pauli-Bewegungsmustern und Antigravity-Auftrag liegen in den archivierten Sitzungsnotizen (lokal, nicht im Repo).

## Erledigt (01.12.2026, Veröffentlichung D32)

- **Veröffentlicht:** `git push origin main` (ed2a99c..3d7083e), `veroeffentlichen.py --stand 3d7083e` → gh-pages b9d1759, App 2bbd4fd3adf5, Inhalt Artifact-Version 30.
- **Selbst geprüft (live):** `sw.js` VERSION und `index.html` `?v=` = 2bbd4fd3adf5; `finder.js` live enthält Hilfetext D32, „Spannen überlappen“, „Vergleich voll“. Browser nach Abmelden des Service Workers und Leeren der Caches, 375 px, Fernseher mit drei Modellen im Vergleich: Hilfetext „Reicht die Spanne (oder der Punkt) eines Modells …“ sichtbar, Note-Marke „gleichauf (Spannen überlappen)“, genau ein Hinweis „Vergleich voll – erst eins entfernen“, in der Rangliste nur die drei gewählten Knöpfe (0 × „＋Vergleichen“), Seitenbreite 375 px, Konsole ohne Fehler.

Stand: 29.11.2026 · Branch `main`, lokal 6 Commits vor origin/main ba51146 (bis Merge 2506489 + D29-Hinweise-Commit), **nicht gepusht** · **Live:** gh-pages App cd6f226225dc aus 8a41085 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft bis 2293245 (Codex medium bestanden mit Hinweisen, Hinweise 29.11. behoben, selbst geprüft), Fotos vom Besitzer freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

## Erledigt (30.11.2026, Veröffentlichung G1-Korrektur)

- **Prüfpunkt Veröffentlichung (kritisch):** Codex high bis 8b94416, Basis 8a41085, Urteil bestanden mit Hinweisen (mittel 2, gering 1); alle drei behoben in 082c6a9, ohne Nachprüfung (kein Blocker, KERN §3). Einordnung: [bewertung-r1.md](docs/pruefungen/2026-11-29-veroeffentlichung-g1/bewertung-r1.md).
- **Gebaut (082c6a9):** lange Modellnamen brechen in Vergleichsmarke, Rangliste und Karten um (`overflow-wrap: anywhere`, auch Empfehlungskarte, schon vor G1 betroffen); Hilfetext „Vorn … vor allen anderen Modellen mit Wert“; Vorlage VER-02 angeglichen.
- **Selbst geprüft:** Geheimnis-Scan Historie 2146 Dateistände 0 Funde, Diff 8a41085..HEAD ohne persönliche Daten; Commit-Hooks Fehler 0 · Warnungen 0; DOM-Tests 44/44, fünf Mutanten rot; Browser 375 px mit 200 Zeichen langen Namen: 375 statt 2818/4916 px. Live (App 5744e775c1db): Hilfetext neu, langer Name 375 px, Konsole ohne Fehler. Kontrastmodus nicht im echten Browser eingeschaltet.
- **Unabhängig geprüft:** Codex high (s. o.). **Freigabe Besitzer:** Hilfetext D29-01 (30.11.), geänderter Hilfetext und Push (30.11.2026).

## Entscheidungen

- D28–D32 (O12, G1, P2, VER-02, Kritik-P2): [docs/entscheidungen.md](docs/entscheidungen.md). Neu: D32 (30.11.).

## Offen

- **Hilfetext D32** („Reicht die Spanne (oder der Punkt) eines Modells …“) live, vom Besitzer noch nicht freigegeben. Danach P0 und P2b (D30).
- P2a-2: einmaliger, nicht reproduzierter Fehlschlag `test_datei_an_kandidat_gebunden` im Mutantenlauf ([bewertung-r3.md](docs/pruefungen/2026-11-26-p2a2-bau/bewertung-r3.md)).
- O13, O10, O5, O6, O7: Wortlaut im Verlauf; O12 entschieden (D28), Rechtsfrage Heimrechner offen.
- Nicht auf echtem Android-Handy geprüft: Icons, Push-Zustellung, Besitzer-Merker.
- **KM1/KM2:** entschieden (D33).
- **KM3/KM4:** entschieden (D35, Besitzer 03.12.2026): Annahmen bleiben als markierter Vorschlag; Ankarsrum ohne Garantiewert, keine www2-Freigabe; Smeg ohne Preis aufgenommen.

## Frühere nächste Schritte (überholt)

**Küchenmaschinen: erledigt und live (04.12.2026, siehe oben).** Alter Text: **Küchenmaschinen Codex:** Besitzer hat den Commit freigegeben (03.12.2026); nur Küchenmaschinen-Teile committet (finder.js nur Gruppe „Küche“, Symbole, Stufennamen; datenbank.py nur HERSTELLERSHOPS; D34- und Bewegungs-Teile bleiben unkommittet). Danach Codex medium mit [Auftrag](docs/pruefungen/2026-12-03-kuechenmaschinen/auftrag.md), Basis 6fd7260 (Finder-Look-Paketcommit). Fertig: Codex ohne Blocker, Urteil bewertet, nicht gepusht.

**Finder-Look abschließen:** Paket geprüft (Codex r1–r4, F08 durch Zusammenfassen behoben); Push nur auf Auftrag des Besitzers. Nächste Stufe: Bewegung (Pauli-Muster) mit F04/F05/F06 aus bewertung-r2/r3. Parallel offen: Freigabe Hilfetext D32, danach P0 und P2b (D30).

## Wegweiser

Tests `powershell -File tests/alle-tests.ps1` · Bau `python -I werkzeuge/app_bauen.py` · Schranke `python -I werkzeuge/datenbank.py pruefen --gegen` · Entscheidungen [docs/entscheidungen.md](docs/entscheidungen.md) · Finder [docs/uebergabe-finder.md](docs/uebergabe-finder.md).
