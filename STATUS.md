# Stand – Kaufberatung-App

Stand: 28.11.2026 · Branch `main`, lokal 3 Commits vor origin/main f3ca8bc (2293245, eca2c3f, c0a5e99 + dieser STATUS-Commit), **nicht gepusht** · **Live:** gh-pages App cd6f226225dc aus 8a41085 (= origin/main) · Prüfstufe G1-Korrektur: selbst geprüft, unabhängig geprüft bis 2293245 (Codex medium bestanden mit Hinweisen), Fotos vom Besitzer freigegeben · Verlauf: [docs/status-verlauf.md](docs/status-verlauf.md).

## Erledigt (28.11.2026, G1-Korrektur D29)

- **Gebaut (2293245):** Winkel an allen vier Aufklappbereichen (offen 180°, reduziert ohne Übergang); Vergleichsmarke je Zeile inkl. Note-Zeile nach Ratgeber-Regel: „gleichauf“ nur, wenn alle höchstens 2 Punkte auseinander, sonst Spitzengruppe mit Namen; Rangliste nennt dieselbe Gruppe. Regel: [docs/DESIGN.md](docs/DESIGN.md) Z. 16–17.
- **Selbst geprüft:** Commit-Hook Sammellauf Fehler 0 · Warnungen 0, DOM-Tests 40/40, vier neue Tests vorher rot, Browser 375 px.
- **Unabhängig geprüft:** Impeccable critique ohne offenen P0/P1 ([critique.md](docs/pruefungen/2026-11-28-g1-korrektur/critique.md)); Codex medium bestanden mit Hinweisen, 4 mittel offen ([bewertung-r1.md](docs/pruefungen/2026-11-28-g1-korrektur/bewertung-r1.md)).
- **Vom Besitzer freigegeben:** Ratgeber-Regel („Wie Ratgeber“), Rangliste mitbauen, Fotos `docs/pruefungen/2026-11-28-g1-korrektur/fotos/` (28.11.).

## Entscheidungen

- D28–D31 (O12, G1, P2, VER-02): [docs/entscheidungen.md](docs/entscheidungen.md). Seit der letzten Übergabe keine neue.

## Offen

- **Push G1-Korrektur** (Besitzer beauftragt): vorher Prüfpunkt Veröffentlichung (kritisch, AGENTS.md).
- **Kritik-P2** (Besitzer entscheidet die Schwelle): „Vorn +4“ in der Note-Zeile trotz Spanne ±8; „+n“ ohne Einheit; Rangliste lang mit „Vergleich voll (3)“ ([critique.md](docs/pruefungen/2026-11-28-g1-korrektur/critique.md)). Danach P0 und P2b (D30).
- P2a-2: einmaliger, nicht reproduzierter Fehlschlag `test_datei_an_kandidat_gebunden` im Mutantenlauf ([bewertung-r3.md](docs/pruefungen/2026-11-26-p2a2-bau/bewertung-r3.md)).
- O13, O10, O5, O6, O7: Wortlaut im Verlauf; O12 entschieden (D28), Rechtsfrage Heimrechner offen.
- Nicht auf echtem Android-Handy geprüft: Icons, Push-Zustellung, Besitzer-Merker.

## Nächster Schritt

Codex-Hinweise D29-01 bis -04 beheben: Hilfetext erklärt die benannte Spitzengruppe (01), Ranglistentest mit Grenze genau 3 Punkte (02), Winkeltest verlangt offen ≠ zu (03), Winkel im Kontrastmodus sichtbar (`@media (forced-colors: active)`, 04). **Fertig, wenn:** je Korrektur ein Test rot ohne / grün mit Korrektur, Sammellauf Fehler 0, Einordnung in `bewertung-r1.md` nachgetragen; Nachprüfung nur bei Blocker. **Lesen:** [bewertung-r1.md](docs/pruefungen/2026-11-28-g1-korrektur/bewertung-r1.md), `app/finder/finder.js` (`vornZeile`, `spitzenMarke`, Hilfetext im `vergleich`), `tests/test_finder_dom.mjs` (Tests „D29“).

## Wegweiser

Tests `powershell -File tests/alle-tests.ps1` · Bau `python -I werkzeuge/app_bauen.py` · Schranke `python -I werkzeuge/datenbank.py pruefen --gegen` · Entscheidungen [docs/entscheidungen.md](docs/entscheidungen.md) · Finder [docs/uebergabe-finder.md](docs/uebergabe-finder.md).
