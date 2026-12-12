# Prüfauftrag Seitenzustand wie im Browser (Shopabfrage, Datenpflege) – erst

**Ziel:** Prüfen, ob Shopabfrage und Datenpflege den Seitenzustand von Galaxus, Saturn und MediaMarkt jetzt so lesen, wie der Browser die Seite zerlegt, sodass keine Seitenform einen Verkäufernachweis ergibt, den der Browser nicht hätte.

**Umfang:** Diff ab `2eab55d` (Branch `preis-erneuerer`, Codex n6 bestanden). Befunde außerhalb nach KERN §3 (Altcode).

**Fertigkriterien:**
1. `powershell -File tests/alle-tests.ps1` → Fehler 0
2. `python -X utf8 -I -m unittest discover -s tests -t tests -p test_seitenzustand.py` → OK
3. Zerlegung entspricht dem HTML-Tokenizer der Norm (WHATWG, Abschnitt 13.2.5) für alles, was nicht als unsicher abgelehnt wird; Baumaufbau nur für die Positivliste im Kommentar über `_Unsicher`.

**Betroffene Dateien:** `werkzeuge/shopabfrage.py` (`_tag`, `_kommentar`, `_skriptdaten`, `_bis_ende`, `browser_skripte`, `zustand_browser`, `_ausfuehrbar`, Aufrufe in `mms_zustand` und `next_zustand`), `tests/test_seitenzustand.py`, `tests/test_preis_erneuern.py` (`test_n1_02_template_vor_zustand`), `docs/entscheidungen.md` (D34-Nachtrag), `STATUS.md`.

**Selbstprüfung:** alle-tests siehe Commit-Hook · 15 Mutanten, 14 rot, M8b (Integrationspunkt) gleichwertig, weil ein Skript-Starttag im SVG ohnehin unsicher ist · Vergleich mit Chromium: 956 erzeugte Dokumente, davon 794 sicher zerlegt, alle mit denselben Skripten wie im Browser · Live 10.12.2026: echte Galaxus- und Saturn-Seite zerlegt.

**Bekannte Grenzen / Entscheidungen (keine Befunde):** Skripte der Seite selbst (document.write) sind nicht nachgebaut. Im Erneuerer bleiben die drei Shops ausgesetzt. Eine leere, geschlossene Vorlage vor dem Zustand ergibt jetzt einen Nachweis (echte Saturn-Seite). Sichere Richtung ist gewollt: unklare Form = kein Nachweis. Abweichung nur in diese Richtung (Ablehnung einer harmlosen Seite) ist höchstens gering.

**Prüffragen:**
1. Gibt es ein Dokument, für das `zustand_browser` ein Skript liefert, das der Browser nicht als ausgeführtes bzw. per `getElementById` gelesenes Zustandsskript mit genau diesem Inhalt hätte (Kommentar-, Skript-Escape-, Attribut-, RCDATA/RAWTEXT-, CDATA-, Fremdinhalt-, Vorlagenzustände, Zeichenreferenzen)?
2. Ist die Positivliste vollständig: Gibt es außerhalb von select, frameset, math, plaintext, Vorlageninhalt und SVG-Elementen außerhalb `_SVG_ERLAUBT` einen Baumaufbau-Fall, in dem der Browser ein Rohtext-/RCDATA-/Skript-Starttag ignoriert oder anders umschaltet als hier?
3. Ist die Regel für End-Tags im SVG (`_NIE_OFFEN` → ignorieren) nach der Norm richtig?
4. Bleiben `pruefe_angebot`, `galaxus_angebot`, `mms_preisfeld` und die Datenpflege sonst unverändert streng?
