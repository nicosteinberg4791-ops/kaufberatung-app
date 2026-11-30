# Stand – Kaufberatung-App

Stand: 30.11.2026 · Branch `main`, origin/main ed2a99c, lokal D32-Commits (nicht gepusht, nur Doku) · **Live:** gh-pages App 5744e775c1db aus 082c6a9 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft (Codex high Veröffentlichung bestanden mit Hinweisen, behoben), vom Besitzer freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

Stand: 29.11.2026 · Branch `main`, lokal 6 Commits vor origin/main ba51146 (bis Merge 2506489 + D29-Hinweise-Commit), **nicht gepusht** · **Live:** gh-pages App cd6f226225dc aus 8a41085 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft bis 2293245 (Codex medium bestanden mit Hinweisen, Hinweise 29.11. behoben, selbst geprüft), Fotos vom Besitzer freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

## Erledigt (30.11.2026, Veröffentlichung G1-Korrektur)

- **Prüfpunkt Veröffentlichung (kritisch):** Codex high bis 8b94416, Basis 8a41085, Urteil bestanden mit Hinweisen (mittel 2, gering 1); alle drei behoben in 082c6a9, ohne Nachprüfung (kein Blocker, KERN §3). Einordnung: [bewertung-r1.md](docs/pruefungen/2026-11-29-veroeffentlichung-g1/bewertung-r1.md).
- **Gebaut (082c6a9):** lange Modellnamen brechen in Vergleichsmarke, Rangliste und Karten um (`overflow-wrap: anywhere`, auch Empfehlungskarte, schon vor G1 betroffen); Hilfetext „Vorn … vor allen anderen Modellen mit Wert“; Vorlage VER-02 angeglichen.
- **Selbst geprüft:** Geheimnis-Scan Historie 2146 Dateistände 0 Funde, Diff 8a41085..HEAD ohne persönliche Daten; Commit-Hooks Fehler 0 · Warnungen 0; DOM-Tests 44/44, fünf Mutanten rot; Browser 375 px mit 200 Zeichen langen Namen: 375 statt 2818/4916 px. Live (App 5744e775c1db): Hilfetext neu, langer Name 375 px, Konsole ohne Fehler. Kontrastmodus nicht im echten Browser eingeschaltet.
- **Unabhängig geprüft:** Codex high (s. o.). **Freigabe Besitzer:** Hilfetext D29-01 (30.11.), geänderter Hilfetext und Push (30.11.2026).

## Entscheidungen

- D28–D32 (O12, G1, P2, VER-02, Kritik-P2): [docs/entscheidungen.md](docs/entscheidungen.md). Neu: D32 (30.11.).

## Offen

- **Kritik-P2 umsetzen** (D32, Besitzer 30.11.): Note-Zeile „Vorn“ nur ohne Spannen-Überlappung, „+n Punkte“, Rangliste bei vollem Vergleich Knöpfe aus + ein Hinweis ([critique.md](docs/pruefungen/2026-11-28-g1-korrektur/critique.md)). Danach P0 und P2b (D30).
- P2a-2: einmaliger, nicht reproduzierter Fehlschlag `test_datei_an_kandidat_gebunden` im Mutantenlauf ([bewertung-r3.md](docs/pruefungen/2026-11-26-p2a2-bau/bewertung-r3.md)).
- O13, O10, O5, O6, O7: Wortlaut im Verlauf; O12 entschieden (D28), Rechtsfrage Heimrechner offen.
- Nicht auf echtem Android-Handy geprüft: Icons, Push-Zustellung, Besitzer-Merker.

## Nächster Schritt

Kritik-P2 nach D32 bauen (a: Note-Zeile im Vergleich und Rangliste-Zeile „Vorn“ nur ohne Überlappung der angezeigten Spannen, sonst Gruppe; b: „+n Punkte“; c: Rangliste bei vollem Vergleich Knöpfe nicht gewählter Zeilen aus, ein Hinweis oben), Tests zuerst rot (bestehende D29-Tests für Note/Rangliste mit `spanne_plus_minus` 0 weiterführen, neue Fälle mit 8), Hilfetext und `docs/DESIGN.md` Z. 14–16 nachziehen, Browser 375 px, dann Prüfpunkt Veröffentlichung (Codex high, Basis 082c6a9) und Push nach `veroeffentlichen.py` (Besitzer hat „live gehen“ am 30.11. beauftragt, nach bestandener Prüfung). Fertig, wenn live geprüft. Lesen: `docs/entscheidungen.md` D32, `app/finder/finder.js` Z. 780–1000 (`vergleichSchalter`, `vornZeile`, `spitzenMarke`, `vergleich`), `tests/test_finder_dom.mjs` (Tests „D29“).

## Wegweiser

Tests `powershell -File tests/alle-tests.ps1` · Bau `python -I werkzeuge/app_bauen.py` · Schranke `python -I werkzeuge/datenbank.py pruefen --gegen` · Entscheidungen [docs/entscheidungen.md](docs/entscheidungen.md) · Finder [docs/uebergabe-finder.md](docs/uebergabe-finder.md).
