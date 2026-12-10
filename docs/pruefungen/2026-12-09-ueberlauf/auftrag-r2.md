# Prüfauftrag Seitenüberlauf bei großer Schrift (Finder) – nach R1

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `df04599`, geprüfter Stand `d7a2f30`, Bewertung `docs/pruefungen/2026-12-09-ueberlauf/bewertung-r1.md`. Prüfgegenstand ist nur der Diff `df04599..d7a2f30` in `app/finder/` und `tests/test_finder_dom.mjs`.

**Korrekturen** (Suche und Probe: Spalten in der Bewertung):
- **F1** – `app/finder/index.html:22`, `app/finder/finder.css:106–108` (`.leiste-text`) – Fehlerklasse: Text auf mehrere Flex-Items verteilt, Wortabstand am Item-Ende entfällt.
- **F2** – `app/finder/finder.css:149–159` (Kacheln `min(100%, 9.25rem)`, Kachelname), `:319–321` (Notenzahl), `:489–499` (`@container rangliste`, Rangliste einspaltig), `:589–590` (Reglerwert), `:620–625` (Ablage-Knöpfe umbrechend) – Fehlerklasse: Mindestbreite in rem bzw. `min-width: auto` ohne Deckel, Messlauf ohne Bildlaufleiste.
- **F3** – `tests/test_finder_dom.mjs:1741–1777` (Schwellen nachgerechnet) und `docs/pruefungen/2026-12-09-ueberlauf/messung.js` – bewusste Entscheidung: kein Browser im Hook-Sammellauf, Layout per Messskript.

**Selbstprüfung:** Hook-Sammellauf 0 Fehler; Messskript: 250 Ansichten (16 Kategorien × Budget/Fragen/Ergebnis+Vergleich, Start, Methodik; 16/32 px × 320/375 px mit Bildlaufleiste, 32 px/320 px ohne) ohne Seitenüberlauf und ohne Kind über Elternrand; Mutanten (Schwelle 100rem, Kachel ohne `min`, Regler `nowrap`) rot.

**Bekannte Grenzen:** wie Erstauftrag (`auftrag.md`): 250 % auf 320 px, Kopfhöhe 62 px bei zweizeiligem Link, hoher klebender Modellkopf im Vergleich, kein Trennstrich in Windows-Chrome.

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse? Insbesondere: Gibt es in `app/finder/finder.css` weitere Flex-/Rasterkinder mit `min-width: auto` oder fester rem-Breite (auch `white-space: nowrap`), die bei 32 px Grundschrift auf 320 px über ihren Elternrand ragen können und die der Messlauf nicht trifft (Methodik-Unterseiten, Hilfetexte, Dialoge, Fehlermeldungen)?

**Prüffragen:**
1. Ändern die neuen Regeln (`@container rangliste`, umbrechende Ablage, Notenzahl, Reglerwert) das Aussehen bei 16 px auf 375 und 1024 px?
2. Ist die Schwelle der Rangliste (`28px + 13.4rem`) schlüssig, und rechnet der Test sie richtig nach?
3. Bleibt der Linkname „Ausführlicher Ratgeber“ bzw. „Kaufberatung“ mit `.leiste-text` im Barrierebaum erhalten?
