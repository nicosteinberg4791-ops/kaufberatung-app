# Stand – Kaufberatung-App

Stand: 29.11.2026 · Branch `main`, lokal 6 Commits vor origin/main ba51146 (bis Merge 2506489 + D29-Hinweise-Commit), **nicht gepusht** · **Live:** gh-pages App cd6f226225dc aus 8a41085 · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft bis 2293245 (Codex medium bestanden mit Hinweisen, Hinweise 29.11. behoben, selbst geprüft), Fotos vom Besitzer freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

## Erledigt (29.11.2026, Codex-Hinweise D29-01 bis -04)

- **Gebaut:** Hilfetext im Vergleich erklärt alle vier Marken (01, auch DESIGN.md Z. 15); Ranglistentest an der Grenze genau 3 Punkte (02); Winkeltest verlangt offen `rotate(180deg)`, zu ohne Drehung (03); Winkel im Kontrastmodus in `CanvasText` (04). Einordnung: [bewertung-r1.md](docs/pruefungen/2026-11-28-g1-korrektur/bewertung-r1.md).
- Vorher: G1-Korrektur D29 (28.11.) im [Verlauf](docs/status-verlauf.md).
- **Selbst geprüft:** sieben Mutanten rot, mit Korrektur grün; Sammellauf Fehler 0 · Warnungen 0 (unittest, node --test); Browser Bau e65b8f2b1f87: zu `none`, offen 180°, Kontrastregel geladen, Hilfetext bei 375 px ohne Überlauf. Kontrastmodus nicht im echten Browser eingeschaltet.
- **Unabhängig geprüft:** nein (kein Blocker, keine Nachprüfung nach KERN §3). **Freigabe Besitzer:** Hilfetext-Wortlaut steht aus.

## Entscheidungen

- D28–D31 (O12, G1, P2, VER-02): [docs/entscheidungen.md](docs/entscheidungen.md). Seit der letzten Übergabe keine neue.

## Offen

- **Push G1-Korrektur** (Besitzer beauftragt): vorher Prüfpunkt Veröffentlichung (kritisch, AGENTS.md).
- **Kritik-P2** (Besitzer entscheidet die Schwelle): „Vorn +4“ in der Note-Zeile trotz Spanne ±8; „+n“ ohne Einheit; Rangliste lang mit „Vergleich voll (3)“ ([critique.md](docs/pruefungen/2026-11-28-g1-korrektur/critique.md)). Danach P0 und P2b (D30).
- P2a-2: einmaliger, nicht reproduzierter Fehlschlag `test_datei_an_kandidat_gebunden` im Mutantenlauf ([bewertung-r3.md](docs/pruefungen/2026-11-26-p2a2-bau/bewertung-r3.md)).
- O13, O10, O5, O6, O7: Wortlaut im Verlauf; O12 entschieden (D28), Rechtsfrage Heimrechner offen.
- Nicht auf echtem Android-Handy geprüft: Icons, Push-Zustellung, Besitzer-Merker.

## Nächster Schritt

Besitzer: Wortlaut des neuen Hilfetexts im Vergleich bestätigen (`app/finder/finder.js` Funktion `vergleich`, letzter Absatz). Danach Prüfpunkt Veröffentlichung (kritisch) und Push G1-Korrektur.

## Wegweiser

Tests `powershell -File tests/alle-tests.ps1` · Bau `python -I werkzeuge/app_bauen.py` · Schranke `python -I werkzeuge/datenbank.py pruefen --gegen` · Entscheidungen [docs/entscheidungen.md](docs/entscheidungen.md) · Finder [docs/uebergabe-finder.md](docs/uebergabe-finder.md).
