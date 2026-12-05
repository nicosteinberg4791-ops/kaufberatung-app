# Nachprüfung P2b r2: Korrekturen zu Codex P2b r1

**Ziel:** Prüfen, ob die Korrekturen zu P2b-01 bis P2b-04 die Befunde und ihre Klassen schließen und ob die Einordnung von P2b-05 als Fehlalarm trägt.

**Fertigkriterien**
- `node --test tests/test_finder_dom.mjs` → 77/77 grün (neu: „Codex P2b-01“, „Codex P2b-03“, „Codex P2b-04“).
- `node --test tests/test_bewertung.mjs` → 68/68 grün, P2a-2 (37) unverändert.
- Keine Stelle außer `adresseSchreiben()` schreibt die Adresse; der Leistenlink stimmt nach jeder Zustandsänderung.
- Methodikseite: keine Zahl fest im Text, Regelwerte ohne Rundung; Noten aller Modelle unverändert.

**Betroffene Dateien** (Diff ab Basis ef3ed1f)
- `app/finder/finder.js` (`adresseSchreiben`, `leisteNachziehen`), `app/finder/ansichten/budget.js`, `app/finder/ansichten/ergebnis.js` (Aufrufe)
- `app/finder/bewertung.js` (`ABDECKUNG_PUNKTE`, `methodik().abschlag.abdeckung_punkte`), `app/finder/ansichten/methodik.js` (`zahl`, `prozent`), `app/finder/ansichten/notenblatt.js` (Zusatztext)
- `tests/test_finder_dom.mjs`, `tests/test_bewertung.mjs` (Test 31 erweitert), `docs/pruefungen/2026-12-05-p2b/bewertung-r1.md`, `STATUS.md`

**Selbstprüfung**
- 7 Mutanten rot (Leiste nicht nachgezogen; Konstante ≠ Rechnung; methodik ohne Faktor; zwei Stellen; Prozent ganzzahlig; alter Text unbelegt/nein).
- Browser Chromium 375 px, gebaute App: Budget tippen, Regler, Leistenlink → Methodik → Zurück behält `b` und `p`; Vergleichskopf klebt unter der 110-px-Leiste; Konsole ohne Fehler. Commit-Hook im Commit.

**Bekannte Grenzen**
- Nicht auf echtem Android geprüft. Die zwei Leistenlinks umbrechen auf 375 px untereinander (offene Gestaltungsfrage des Besitzers, kein Befund).

**Prüffragen**
1. Gibt es weitere Wege, auf denen sich Zustand oder Adresse ändern, ohne dass der Leistenlink folgt (Klasse von P2b-01)?
2. Kann eine Zahl der Methodikseite noch von der Rechnung in `bewertung.js` abweichen (Klasse von P2b-02/03, auch Gleitkommareste in `prozent()`)?
3. Ist der neue Zusatztext für `passt` „nein“ und „unbelegt“ inhaltlich richtig, auch wenn die geänderte Antwort selbst die Anforderung bringt?
4. Trägt der Gegenbeleg zu P2b-05 (`finder-app.js` misst die Leiste per `ResizeObserver`)?
