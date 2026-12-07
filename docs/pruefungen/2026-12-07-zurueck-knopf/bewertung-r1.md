# Bewertung Codex r1 (Zurück-Knopf, erst, high)

Urteil Codex: bestanden mit Hinweisen (kritisch 0, schwer 0, mittel 2). Prüfstand d4e8653, Basis 620f953.
Korrektur selbst (grundlage.js:13) von Codex bestätigt: sechs Rücksprünge im DOM-Test, keine weiteren ungebundenen Bezeichner in den 14 Finder-Skripten.

| ID | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| F-01 | mittel | bestätigt: Textprüfung akzeptiert `const { setze } = F`, Tippfehler in `F.ruf("…")` | Regressionstest prüft Form statt Verhalten | `rg "F\.ruf\(" app/finder` → 57 Bindungen in 10 Dateien, alle mit Anbieter (neuer Test `test_ruf_namen_haben_anbieter`) | DOM-Test „Kopfknöpfe …“ in tests/test_finder_dom.mjs klickt Kategorien, Zurück, Antworten ändern, Andere Kategorie; Python-Test prüft jeden `F.ruf`-Namen gegen `Object.assign(F, …)` | Mutanten in grundlage.js: Bindung entfernt → DOM ReferenceError, rot; `F.ruf("setzze")` → DOM TypeError und Python rot; `const { setze } = F` → DOM TypeError, rot; mit Korrektur grün |
| F-02 | mittel | bestätigt: Test kannte nur drei Router-Namen | Regressionstest zu eng | generische Prüfung über alle 12 Module (ohne bewertung.js, finder-app.js): 0 freie Aufrufe am heutigen Stand | `test_keine_freien_aufrufe`: jeder aufgerufene Name muss in seiner Datei gebunden oder ein bekanntes Global sein (Textprüfung ohne Parser, nichts installiert) | Mutanten: grundlage.js ohne `setze`, karten.js ohne `notenblatt` (Codex-Gegenbeispiel) → erkannt; zusätzlich Fall `g()` in fremder Funktion → erkannt, Aufrufe in Kommentar/Zeichenkette → nicht gemeldet |

Prüfgrenzen Codex: Sammellauf nicht unabhängig bestätigt (Schreibrechte); Lead-Sammellauf siehe STATUS. Nachprüfung: nicht nötig (kein Blocker, KERN §3), Korrektur betrifft nur Tests.
