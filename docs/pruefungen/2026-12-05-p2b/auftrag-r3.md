# Nachprüfung P2b r3: Korrekturen zu Codex P2b r2

**Ziel:** Prüfen, ob P2b-03 und P2b-03a geschlossen sind und die Einordnung von P2b-02 (Skala 0–100) als bewusste Entscheidung trägt.

**Fertigkriterien**
- `node --test tests/test_finder_dom.mjs` → 79/79 grün (neu: „Codex P2b-03 r2“, „Codex P2b-03a“).
- Methodikseite: Werte aus `regeln.datenblatt_abschlag` und `methodik().abschlag` in kürzester exakter Dezimalform, Prozente ohne Rundung; angezeigte Mindestabdeckung = Grenze in `datenblattNote`.
- Grundgewichte nennen die Einzelrundung, keine Summenangabe, die der Anzeige widerspricht.

**Betroffene Dateien** (Diff ab Basis c409bd8)
- `app/finder/ansichten/methodik.js` (`dezimal`, `zahl`, `prozent`, Text Grundgewichte)
- `tests/test_finder_dom.mjs`, `docs/pruefungen/2026-12-05-p2b/bewertung-r2.md`, `STATUS.md`

**Selbstprüfung**
- Mutanten rot: 6 statt 20 Stellen; Prozent per `zahl(x * 100)`; alter Text „Summe 100 %“. Commit-Hook im Commit.

**Bekannte Grenzen**
- Skala 0–100 (Teilpunkte, Note) bleibt als Text: Punkteskala der App (Schema, Balken, Achse), siehe bewertung-r2.md.
- P2a-2 (37) braucht Schreibzugriff auf Temp und Python; lokal im Hook grün.

**Prüffragen**
1. Gibt `prozent()` für alle von `datenPruefen` akzeptierten Anteile (auch sehr kleine, 1, 0) den exakten Wert aus?
2. Bleibt eine Regel- oder Rechenzahl der Methodikseite, die nicht aus `methodik()`/Regeln kommt (außer der Skala 0–100)?
3. Trägt die Einordnung von P2b-02 als bewusste Entscheidung?
