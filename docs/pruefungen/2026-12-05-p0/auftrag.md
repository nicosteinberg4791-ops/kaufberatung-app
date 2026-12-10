# Prüfauftrag P0: Aufteilung von finder.js (D30)

**Ziel:** Prüfen, ob die Aufteilung von `app/finder/finder.js` in Grundlage, Ansichtsmodule und Router das Verhalten unverändert lässt und das neue Router-Ziel `s=methodik` sauber angelegt ist.

**Fertigkriterien**
- `node --test tests/test_finder_dom.mjs` → 66/66 grün (darunter neuer Test „P0: Router-Ziel s=methodik …“).
- `python -I -m unittest tests.test_app` (aus `tests/`) → OK; Bau legt `ansichten/*.js` an, Seite verweist versioniert, Service-Worker-Liste enthält alle Skripte.
- Kein Verhalten geändert außer `s=methodik` (Platzhalter „So bewerten wir“ mit Zurück-Knopf).
- D38-09 (Commit 2bb6f47 auf main, Spanne im Vergleich als eigene Zeile) ist in `app/finder/ansichten/vergleich.js` vollständig übertragen.

**Betroffene Dateien** (Diff ab Basis origin/main)
- `app/finder/grundlage.js` (neu), `app/finder/ansichten/*.js` (neu, 10 Dateien), `app/finder/finder.js` (Router), `app/finder/index.html` (Skriptverweise)
- `werkzeuge/app_bauen.py` (`FINDER`, Kopieren mit Unterordner, Versionierung aller Skripte)
- `tests/test_finder_dom.mjs` (Skripte aus index.html laden, P0-Test), `tests/test_app.py` (alle Finder-Skripte, Reihenfolge)
- `docs/uebergabe-finder.md`, `docs/DESIGN.md` (je ein Satz)

**Selbstprüfung**
- Teilung per Skript zeilengenau (jede Zeile genau einmal), gemeinsame `let`-Werte nach `KBFinder.s`, Funktionen anderer Module spät gebunden (`KBFinder.ruf`).
- Browser (Chromium, 375 px, vor dem Rebase gegen 770e31a): `#inhalt` in 9 Zuständen (Start, Budget, Fragen, Ergebnisse mit Budget/Größe/Vergleich/Antwort/Regler/Sortierung, Küchenmaschine mit Kochen) nach Normalisierung von Bewegungsattributen DOM-gleich zur Basis; alle 12 Skripte 200.
- Mutante (Methodik-Erkennung in `ausAdresse` entfernt) → P0-Test rot.
- Commit-Hook `tests/alle-tests.ps1`: Ergebnis im Commit-Protokoll.
**Bekannte Grenzen**
- `s=methodik` zeigt in P0 nur einen Platzhalter; Inhalt, Menüeintrag und Entfernen des Fuß-Hinweises folgen in P2b.
- Nicht auf echtem Android geprüft.
**Prüffragen**
1. Gibt es einen Bezeichner, der nach der Teilung in einem Modul fehlt oder auf einen veralteten Wert zeigt (früher `let` im gemeinsamen Abschluss)? Besonders `teurereZeigen`, `budgetTeile`, `reglerStand`, `glasBeobachter`, `daten`, `zustand`.
2. Stimmt die Ladereihenfolge überall überein (index.html, `FINDER`, Service-Worker-Liste, Test)? Kann ein Modul beim Laden schon eine Funktion eines später geladenen Moduls brauchen?
3. Ist `s=methodik` in `ausAdresse`/`alsAdresse`/`zeichne` vollständig und ohne Seiteneffekt auf die bisherigen Ziele (ohne Kategorie, unbekanntes `s`, `finder-app.js`-Weiterleitung)?
4. Bleiben die Sicherheitsregeln (nur `textContent`/`setAttribute`, Links nur https mit `noopener noreferrer`) in allen neuen Dateien eingehalten und vom Test erfasst?
5. Ist der D38-09-Nachzug in `ansichten/vergleich.js` gleichwertig zu 2bb6f47 (`finder.js` auf main)?
