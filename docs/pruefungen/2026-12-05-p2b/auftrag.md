# Prüfauftrag P2b: Notenblatt in drei Ebenen und Methodikseite (D30)

**Ziel:** Prüfen, ob Notenblatt und Methodikseite nur geprüfte Daten zeigen, richtig rechnen, sicher ausgeben und auf 375 px bedienbar sind.

**Fertigkriterien**
- `node --test tests/test_finder_dom.mjs` → 74/74 grün (darunter 6 Tests „P2b: …“, „P2b: Leistenlink …“, „Codex P0-03 …“).
- `python -I -B -m unittest discover -s tests -t tests -p "test_*.py"` (Repo-Stamm) → OK.
- Anteile im Notenblatt = `KBBewertung.notenblatt(...).merkmale[].anteil` (Summe 100), Zahlen der Methodikseite = `KBBewertung.methodik(daten)` und `regeln.datenblatt_abschlag`; keine Zahl fest im Text.
- Fehlende Testquelle steht als „keine Primärquelle hinterlegt“ da; Quellen nur als https-Link über `link()`, Titel nur als Text.

**Betroffene Dateien** (Diff ab Basis 6a802f4)
- `app/finder/ansichten/notenblatt.js`, `app/finder/ansichten/methodik.js` (Inhalt neu)
- `app/finder/finder.js` (Leistenlink-`href` in `zeichne()`), `app/finder/index.html` (Leiste mit zwei Links, Fuß-Hinweis „Wie wir bewerten“ entfernt), `app/finder/finder.css` (`.methode` → `.gewichte-mehr`, neue Regeln)
- `tests/test_finder_dom.mjs` (P2b-Tests, `hashWechsel` im Testgerüst), `docs/pruefungen/2026-12-05-p0/` (Bewertung P0 r1), `STATUS.md`

**Selbstprüfung**
- Mutanten rot: Lesedatum weg, Anteil fest, „Bei anderer Antwort“ weg, Methodiklink ohne Zustand, Abschlagsfaktor fest, Testquelle erfunden, Leistenlink fehlt, Leistenlink ohne Zustand, `alsAdresse` ohne Kategorie leer (P0-03).
- Browser (Chromium, 375 px, echte Daten): kein waagrechter Überlauf in Ergebnis und Methodik; Ergebnis → „So bewerten wir“ → „Zurück zum Ergebnis“ behält Budget; Konsole ohne Fehler. Commit-Hook im Commit-Protokoll.

**Bekannte Grenzen**
- Auf 375 px stehen die beiden Leistenlinks untereinander (je 44 px), die Leiste wird höher. Nicht auf echtem Android geprüft.
- Ohne `finder-daten.json` zeigt auch `#s=methodik` die Fehlermeldung (P0-02, bewusst: keine Zahlen ohne Daten).

**Prüffragen**
1. Kann eine Angabe im Notenblatt oder auf der Methodikseite von der Rechnung in `bewertung.js` abweichen (Rundung, `anteilText`, Abdeckung, Spanne, `mischung`)?
2. Gelangen fremde Daten (Quellentitel, Testquelle, Fassungsdatum) anders als über `textContent`/`setAttribute` oder ungeprüft in einen Link?
3. Sind „Bei anderer Antwort“-Zeilen sprachlich und inhaltlich richtig für `anzeige === null`, `passt` „nein“/„unbelegt“?
4. Bleibt der Leistenlink in allen Router-Pfaden aktuell (auch Nachfüllen des Ergebnisses), und funktioniert Zurück aus der Methodik ohne Kategorie?
5. Deckt der neue Test zu P0-03 den Hashwechsel ausreichend ab?
