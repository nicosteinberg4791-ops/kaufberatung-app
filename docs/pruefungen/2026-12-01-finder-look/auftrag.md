# Prüfauftrag Finder-Look (Hüllenänderung, normal)

**Ziel:** Prüfen, ob die Startseite (Finder, `app/finder/`) den Glas-Look des Ratgebers korrekt, zugänglich und ohne Funktionsverlust übernimmt.

**Prüfgegenstand:** Diff ab Basis 618f15b bis a579786 (zwei Commits; a579786 behebt Befunde einer lesenden Vorprüfung, s. DESIGN.md Z. 20). Nicht prüfen: `ratgeber.html`, `STATUS.md`-Änderungen und `docs/recherche-kuechenmaschinen/` im Arbeitsbaum (andere Sitzung, nicht committet).

## Fertigkriterien
- `powershell -File tests/alle-tests.ps1` → Fehler 0 · Warnungen 0
- `python -I werkzeuge/app_bauen.py` → läuft ohne Fehler, `dist/` enthält den Finder
- Nur Darstellung geändert: Bewertung, Rangfolge, Adresse (`#k=…&s=…&v=…&p=…`), Vergleichslogik unverändert
- Glas nur über das `.glas-hin`-Rezept; Ausweichen bei `prefers-reduced-transparency`, `prefers-contrast: more` (festes `--surface`) und `forced-colors: active` (Rahmen, `Highlight` für gewählte Wahlkachel)
- Wahlkacheln: Radio unsichtbar, aber per Tastatur und Screenreader bedienbar, Fokus sichtbar
- Nebelhimmel (Canvas): nur dunkel, reduzierte Bewegung → sofort Ruhelage, keine Dauer-Animation
- Keine persönlichen Daten, lokalen Pfade oder Zugangsdaten in versionierten Dateien

## Betroffene Dateien
- `app/finder/finder.css` (Glasleiste ab Z. 86, Glasblätter ab Z. 177, dunkle Chips Z. 204–212, Glasfenster ab Z. 310, Kritik-Korrekturen Z. 258, 365, 411, 451)
- `app/finder/finder-app.js` (Nebelhimmel), `app/finder/finder.js` (Klassen, `is-sicht`), `app/finder/index.html`
- `.impeccable/config.json` (Detektor-Ausnahme Schrift), `docs/DESIGN.md` Z. 20, `STATUS.md`

## Selbstprüfung
- Tests und Bau wie oben; Browser dunkel 375/1280 px nach Abmelden des Service Workers: berechnete Stile der Glasfenster = Ratgeber `.glas-hin`, Seitenbreite 375, Konsole ohne Fehler; hell als Gegenprobe.

## Bekannte Grenzen
- Reduzierte Transparenz, mehr Kontrast und Kontrastmodus nicht im echten Browser eingeschaltet, nur im Code.
- Nicht auf echtem Android-Gerät geprüft.

## Prüffragen
1. Kann eine dunkle Medienregel durch Quellreihenfolge oder Spezifität wirkungslos sein (Beispiel Fallstrick in DESIGN.md Z. 20)? Weitere Fälle?
2. Bleiben gewählte Chips/Kacheln/„✓ Im Vergleich“ in hell, dunkel und Kontrastmodus eindeutig von nicht gewählten unterscheidbar?
3. Verursacht `backdrop-filter` mit `sticky` (Glasleiste, Vergleichskopf, Ablage) Überdeckungs- oder Durchscheinfehler?
4. Belastet der Canvas-Himmel die Leistung (Größenänderung, Hintergrund-Tab, Speicher)?
