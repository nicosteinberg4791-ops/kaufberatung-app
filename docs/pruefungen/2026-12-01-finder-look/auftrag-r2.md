# Nachprüfung r2 Finder-Look (Korrekturen zu Codex r1)

**Ziel:** Prüfen, ob die Korrekturen zu F01–F04 aus r1 wirken und ihre Klasse abdecken; keine Vollprüfung.

**Prüfgegenstand:** Diff ab Basis a579786 bis HEAD (ein Korrektur-Commit). Vorbericht und Einordnung: `codex-erst-20261202-233635.json`, `bewertung-r1.md` in diesem Ordner.

## Korrekturstellen
- F01: `STATUS.md` (Name durch „Besitzer“ ersetzt).
- F02: `app/finder/finder.css` forced-colors-Block am Dateiende: Rand `CanvasText` für `.leiste-band`, `.vgl-modelle`.
- F03: `app/finder/finder-app.js` `leisteMessen()` (ResizeObserver, border-box) → `--leiste-h`.
- F04: `app/finder/finder-app.js` `veraltet`: Größe erst beim ersten Zeichnen.
- Tests: `tests/test_finder_app.mjs` (zwei neue Fälle, rot auf a579786).

## Fertigkriterien
- `git grep -n -F "<Vorname>" HEAD` → 0 Treffer
- `node --test tests/test_finder_app.mjs` → 5 bestanden, 0 fehlgeschlagen
- Im Kontrastmodus hat jede klebende oder überlagernde Fläche eine sichtbare Abgrenzung, die nicht auf `box-shadow` beruht

## Selbstprüfung
- Headless-Chrome 375 px, emulierte Merkmale: Kontrastmodus Leiste und Vergleichskopf `border-bottom 1px solid`, `--leiste-h` 53 px = Leistenhöhe; Grundschrift 32 px: Leiste 94,4 px, Kopf `top` 95 px. Mutante (finder-app.js aus a579786): 2 Tests rot.

## Bekannte Grenzen
- Glasleiste bei weniger Transparenz/mehr Kontrast bewusst `--bg` (Seitenrahmen, kein Fenster), siehe bewertung-r1.md F02.
- Nicht mit echtem Windows-Kontrastdesign und nicht auf Android geprüft.

## Prüffragen (Klasse)
1. Gibt es weitere Flächen, deren einzige Abgrenzung im Kontrastmodus ein `box-shadow` ist (z. B. Ablage, Hinweis „Neue Fassung“, Regler, Segment)?
2. Kann `leisteMessen()` zu Endlosschleifen (ResizeObserver) oder falschen Werten bei fehlender Safe-Area führen?
3. Bleibt der Canvas nach Wechsel hell → dunkel bzw. nach resize im hellen Thema korrekt dimensioniert?
