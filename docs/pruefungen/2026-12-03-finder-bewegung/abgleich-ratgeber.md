# Abgleich Finder ↔ Ratgeber (dunkel, 375 px), 03.12.2026

Gemessen im eingebauten Browser an `dist/ratgeber.html` (Artifact-Version 30, `#tv-vergleich`, `prefers-color-scheme: dark`), berechnete Stile. Finderwerte aus `app/finder/finder.css` (Stand Worktree `bewegung-commit`). Anlass: Besitzer-Fotos vom 03.12.2026 (Punkte 4 und 5 in STATUS.md).

## Ratgeber, gemessen

| Element | Ratgeber (dunkel) |
|---|---|
| `.panel` (z. B. `.panel.board`, Vergleich) | **matt**: `background: #0f1115` (`--surface`), `box-shadow: inset 0 1px 0 rgba(255,255,255,.08)` (`--edge`), `0 0 0 1px #252a32` (`--line`), Radius 20 px, kein Glas, keine Unschärfe |
| Karte „Alle Geräte durchsuchen“ (`.sd-ein-v.glas-hin`, Button) | Glas: Grund und Ton wie `.glas-hin` dunkel, Ring `--gh-ring` (Türkis .7 → Weiß .22 → Weiß .06 → Lila .65), `--gh-tiefe` (inset .16 + Lila-Schein .55), Radius 14 px, Padding 12/14 px, Untertitel `--muted` .8rem, Pfeil `›` `--muted` 1.25rem |
| Einstiegsfrage (`.ein-blatt.glas-hin`) | Glas wie oben, Radius 18 px |
| `.seg` (Bericht/Gegenprobe) | Kapsel `#1a1d23` (`--seg-bg`), ohne Ring; Daumen `#3a3f49` (`--seg-thumb`), `inset 0 1px 0 rgba(255,255,255,.14), 0 2px 8px rgba(0,0,0,.5)`; Schrift gewählt `--ink`, sonst `--muted` |
| `.chip` (nicht gewählt) | `#1a1d23`, Ring `inset 0 0 0 1px #252a32`, Schrift `--muted` #9ba4b0, 13,4 px / 560 — **kein Glasrand** |
| `.ein-wahl-k` (Wahlkachel, nicht gewählt) | `#1a1d23`, Ring transparent, Radius 14 px, 14,7 px / 540 — **kein Glasrand** |
| `.es-btn.sec` (Nebenknopf) | `#1a1d23`, ohne Ring, 600 |
| Vergleich `.row` | Raster `1fr auto`, Trenner `inset 0 1px 0 --line`, Padding 16/0/12 |
| `.row .nm` | 600, Farbmarke `.sw` 10×10 px, Radius 3, `--c`; Preis daneben 450 / .84rem `--muted` |
| `.row .big` (Note) | `clamp(2rem, 3.4vw, 2.75rem)`, **620**, `letter-spacing: -.045em`, rechts, `--ink` |
| `.scale` | Grundlinie 2 px `--track` #2a2f38; Spanne 8 px `--c` Deckkraft .32; Punkt 14 px `--c` mit Ring 2 px `--surface` |
| `.rng` „Spanne a–b“ | .8rem `--muted`, rechtsbündig, ganze Breite |
| `.tie` „gleichauf“ | .84rem / 520, **`--warn` #f0b04a (Gelb)** |
| Modellfarben dunkel | LG `#db6686`, Samsung `#299fcd`, TCL `#a76c12`, Sony `#6965a6` (fest je Marke, nur 4 TV-Modelle) |

## Abweichungen im Finder

| Nr. | Finder heute | Ratgeber/Foto | Vorschlag | Entscheidet |
|---|---|---|---|---|
| A1 | Rangliste, Vergleich, Prioritäten, Angaben sind **Glasfenster** (Stufe 1b, Besitzer 01.12.: „alle Fenster im Glas-Style“) | Board/Vergleich im Ratgeber ist **mattes `.panel`** (Foto 2) | Dunkel: Rangliste, Vergleich, Prioritäten als mattes Panel wie Foto; Glas bleibt für Fragen, Budget, Kacheln, Hinweise und Karten im Stil „Alle Geräte durchsuchen“ | **Besitzer** (widerspricht der Entscheidung vom 01.12.) |
| A2 | Nicht gewählte Chips/Wahlkacheln `rgba(255,255,255,.07)` + Rand `.12`; „＋ Vergleichen“ Ring `.24`; Nebenknopf `.09` | Ratgeber: `--seg-bg` flach ohne Glasrand | Auftrag (4): Glasrand `--gh-ring` 1 px per Maske + `--gh-tiefe` zurückhaltend auf allen nicht gewählten Auswahlflächen, hell und dunkel; bleibt beim Gleiten stehen | Besitzer hat es gewünscht (Fotos: Glasrand der Karte) |
| A3 | Rangliste: Note `.rang-note .zahl` 1,5rem / **700** | `.big` 2–2,75rem / **620**, -.045em | Note größer und leichter wie `.big` | Lead |
| A4 | Gleichstand `.rang-vorn.gleichauf` in **`--muted`** (Besitzer 01.12.: „Information, keine Warnung“) | `.tie` in **`--warn` Gelb** (Foto 2) | Zurück auf Gelb wie Foto | **Besitzer** (widerspricht 01.12.) |
| A5 | Vergleichsfarben `--c1` #3987e5, `--c2` #d95926, `--c3` #199e70 (dataviz-geprüft) | Markenfarben #db6686, #299fcd, #a76c12, #6965a6 | Finder hat beliebige Modelle, keine feste Marke: Ratgeber-Palette als `--c1..--c3` übernehmen (Pink, Cyan, Bernstein), vorher dataviz-Validator hell und dunkel | **Besitzer** (Farbtausch sichtbar) |
| A6 | Spannen-Text fehlt in Rangliste/Vergleich als eigene Zeile? (prüfen) | „Spanne 79,3–86,6“ rechts, .8rem `--muted` | angleichen, falls abweichend | Lead |
| A7 | Segment, Leiste, Nebel, `--nav-bg` | gleich (schon in G1/1b angeglichen) | — | — |

## Werkzeug

- Vorschau des Worktrees: `.claude/launch.json` im Hauptordner, Eintrag `kb-app-wt` (Port 8805; 8792–8799 sind von anderen Sitzungen belegt). Am Ende zusammen mit `kb-app-vorher` entfernen.
- Aufnahme-Skripte einer früheren Sitzung (Gesten, Bild-für-Bild-Sheets) liegen außerhalb des Repos in deren Scratchpad (`…/scratchpad/motion/gesten.mjs`, `…/motion/vergleich/bauen.py`, Suche nach `frage-zeilenwechsel`); Headless-Läufe nur über `lastsperre.ps1 -Klasse browser`.

## Umsetzung (03.12.2026, 7. Sitzung)

Besitzer hat A1, A4, A5 im Chat bestätigt (D38). Umgesetzt im Worktree, je Punkt Test in `tests/test_finder_dom.mjs` („D38/A…“), 12 Mutanten rot:

- A1: `.panel, .rang, .vgl-tabelle` matt (`--surface`, `--schatten`), aus Glasrezept und Verlaufsring genommen; im Browser dunkel berechnet: `rgb(15,17,21)`, `inset 0 1px 0 rgba(255,255,255,.08)`, `0 0 0 1px rgb(37,42,50)`, `backdrop-filter: none` – gleich dem Ratgeber.
- A3: `.rang-note .zahl` clamp(2rem, 3.4vw, 2.75rem) / 620 / −.045em.
- A4: `.rang-vorn.gleichauf` `--warn` .84rem/520; Vergleichsmarke „gleichauf“ mit Klasse `gleichauf` in `--warn`.
- A5: `--c1..--c3` wie oben; dataviz-Validator `--pairs all` hell (#fff) und dunkel (#0f1115): alle Prüfungen bestanden.
- A6: `notenSkala(…, { rng: true })` zeigt „Spanne a–b“ (`.skala-rng`, aria-hidden, vorgelesen über das aria-label der Bahn) in Rangliste und Vergleich; Empfehlung ohne Zeile. 375 px: im Vergleich passt die Zeile genau in die Mittelspalte (91/91 px).

## Übergabe 03.12.2026 (7. Sitzung, Kontext-Haltepunkt)

- **Stand:** Branch `finder-bewegung`, Basis 6fd7260 + ungestagte Änderungen (nicht committet, nicht rebased). Prüfstufe: selbst geprüft. `main` steht auf 60f3ed5 (Küchenmaschinen D33, D35); der Finder-Look heißt deshalb **D38**.
- **Erledigt:** Befunde (1)–(4) im Browser hell/dunkel 375 px bestanden (angehaltene Animationen, Bild für Bild: Ziel behält Fläche und Ring, kein Farbblitz am Ende, Schriftebene 0 px Abweichung, Pille beim Abbruch 44 px = Chiphöhe); A1, A3–A6 umgesetzt (oben), Finder-Tests 64 + 5 neu grün, 12 Mutanten rot; Standbilder und GIFs an den Besitzer geschickt (Scratchpad der 7. Sitzung `…/scratchpad/motion/`: `standbilder-dunkel.png`, `standbilder-hell.png`, `vergleich/*.gif`; Skripte `stand.mjs`, `blatt.py`, `gesten.mjs`, `vergleich/bauen.py`, Lauf `alles.sh` über `lastsperre.ps1 -Klasse browser`).
- **Hinweise zu den Bildern:** matt gilt auch hell (Ratgeber-Board ist hell ebenfalls matt); Vergleichsmarke „gleichauf“ gelb mit Ring auch bei Merkmalen; Ranglisten-Bild des Ratgebers = Board unter `#tv-vergleich`; Vergleich-Standbild des Finders beginnt zu tief (Kopf abgeschnitten) – bei Bedarf `stand.mjs` Scrollversatz anpassen.
- **Offen:** Motion-Review (impeccable-motion-reviewer, opus, medium) über die neuen Aufnahmen `gesten/nachher`, `gesten/nachher-reduziert`; `alle-tests.ps1` im Worktree; Freigabe Besitzer.
- **Nächster Schritt:** Motion-Review laufen lassen, Freigabe des Besitzers einholen; danach `finder-bewegung` auf `main` (60f3ed5) rebasen (Konflikte: `finder.js` Küchen-Hunks, `entscheidungen.md` D33–D35 vor D38), `alle-tests.ps1`, Commit über `lastsperre.ps1 -Klasse sammellauf`, `main` gezielt nachziehen wie in STATUS, Codex medium (Prüfauftrag `auftrag.md`, Basis auf 60f3ed5 ändern), dann `kb-app-vorher`/`kb-app-wt` aus `.claude/launch.json` und Worktrees `bewegung-vorher`/`bewegung-commit` entfernen. Fertig: Freigabe, Tests grün, Codex bestanden, STATUS nachgezogen, nicht gepusht. Lesen: dieser Abschnitt, `auftrag.md`, STATUS.md Abschnitt „Parallel in Arbeit – Finder Stufe 2 Bewegung“.

## Übergabe 03.12.2026 (8. Sitzung, Kontext-Vorwarnung)

- **Stand:** Index im Worktree = Stand der 7. Sitzung auf Basis 60f3ed5 (Küchen-Hunks und D33/D35 vor D38 geprüft, keine Konfliktmarker). Wartender Commit einer früheren Sitzung in der Lastsperre („commit finder-bewegung“, PID 49864, Wartegrenze 7200 s ab ca. 10:43) committet nur den Index. Ungestagt dazu: Audit-Korrektur P1 (unten). Prüfstufe: selbst geprüft; Bilder, A1–A6, Gleiten, Glasrand vom Besitzer freigegeben (03.12.2026); Motion-Review r4 gilt (nicht wiederholen).
- **critique/audit (03.12.2026, Subagenten, Browser für Subagenten gesperrt → nur Quelltext und Detektor):** critique A 28/40, 0 P0/P1; critique B Detektor: `ai-color-palette` auf Kacheln (Glasrand, bewusst vom Ratgeber) und `marquee` (Glanzstreif `.glas-hin::after`, reduziert aus) → P2, keine P0/P1; audit 14/20, **1 P1 behoben:** im Kontrastmodus schlug `.pille-an .segment-wahl input:checked + span` (Z. 440) die Highlight-Regel → `finder.css` forced-colors-Block um gleich spezifischen Selektor ergänzt, Probe in `tests/test_finder_dom.mjs` (rot ohne, grün mit; Finder-Tests 69/69). Nicht gerendert geprüft (Kontrastmodus nur per Kaskade).
- **Offene P2/P3 (nicht blockierend, in offene-punkte übernehmen):** Vergleichsmarke „Gleichauf: A und B“ grau statt `--warn` (finder.js:1130, fachlich klären); Regeltext Vergleich ~110 Wörter am Ende (finder.js:1196–1202); Vergleichsbahn 375 px ≈ 91 px; `.vgl-punkt`-Halo `--bg` statt `--surface` (finder.css:520); Pille gleitet auch bei Pfeiltasten; Pille animiert width/height; ResizeObserver je Gruppe bündeln; Glasrand-RGB fest statt `--gh-t/--gh-l` (finder.css:203/209).
- **Nächster Schritt:** (1) Warten, bis der wartende Commit durch ist; läuft er in die Wartegrenze, selbst committen (`lastsperre.ps1 -Klasse sammellauf`). Prüfen, ob `main` inzwischen über 60f3ed5 hinaus ist (KM-Korrektur-Commit lief 10:57) → dann rebasen. (2) Audit-Korrektur stagen, `powershell -File tests/alle-tests.ps1`, Folgecommit über Lastsperre. (3) Codex medium nach `auftrag.md` (Basis 60f3ed5 bzw. neue main-Basis; Prüffrage 2 um die Korrektur ergänzen). (4) `main` gezielt nachziehen wie in STATUS (keine fremden Änderungen im Hauptordner), Preis-Sitzung local_ffb0f024 Bescheid geben, Design-Status (local_74d7eadf) melden. (5) `kb-app-vorher`/`kb-app-wt` aus `.claude/launch.json` (Hauptordner) entfernen, Worktrees `bewegung-vorher`/`bewegung-commit` entfernen, STATUS nachziehen, `wissen-sichern`. Nicht pushen, `ratgeber.html` nie ändern.
- **Hinweis Vorschau:** `kb-app-wt` lauscht real auf 8805 (Python-Argument), die Vorschau meldet fälschlich 8806.
