# Stand – Kaufberatung-App

Stand: 01.12.2026 · Branch `main` = origin/main 3d7083e (+ dieser STATUS-Commit) · **Live:** gh-pages App 2bbd4fd3adf5 aus 3d7083e (D32) · Prüfstufe D32: selbst geprüft, unabhängig geprüft (Codex r1 high nicht bestanden, behoben; r2 medium bestanden mit Hinweisen), Push vom Besitzer freigegeben, Hilfetext D32 noch nicht freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

Stand: 30.11.2026 · Branch `main`, origin/main ed2a99c, lokal D32-Doku, Bau f365d26, Korrekturen r1/r2 (vor Push) · **Live:** gh-pages App 5744e775c1db aus 082c6a9 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft (Codex high Veröffentlichung bestanden mit Hinweisen, behoben), vom Besitzer freigegeben.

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

## Nächster Schritt

Besitzer gibt Hilfetext D32 frei (live ansehen: Fernseher, drei Modelle vergleichen). Danach P0 und P2b (D30).

## Wegweiser

Tests `powershell -File tests/alle-tests.ps1` · Bau `python -I werkzeuge/app_bauen.py` · Schranke `python -I werkzeuge/datenbank.py pruefen --gegen` · Entscheidungen [docs/entscheidungen.md](docs/entscheidungen.md) · Finder [docs/uebergabe-finder.md](docs/uebergabe-finder.md).
