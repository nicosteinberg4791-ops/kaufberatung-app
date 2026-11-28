# Bewertung Codex-Erstprüfung G1-Korrektur (r1)

Prüfer: Codex gpt-6.2-sol medium, 100 s, Eingabe 193 Tsd. (ungecacht 46 Tsd.), Urteil **bestanden mit Hinweisen** (kritisch 0, schwer 0, mittel 4). Bericht: `codex-erst-20261128-163644.json`. Keine Nachprüfung nötig (kein Blocker, KERN §3).

| ID | Befund | Stufe | Einordnung |
|---|---|---|---|
| D29-01 | Hilfetext unter dem Vergleich erklärt die benannten Spitzengruppen nicht | mittel | ungeklärt → offen, nächste Sitzung (Textvorschlag mit Besitzer) |
| D29-02 | Ranglistentest fängt eine falsche Aufnahme bei genau 3 Punkten Abstand nicht | mittel | offen, Test um 70/70/67 ergänzen |
| D29-03 | Winkeltest akzeptiert einen offenen Zustand ohne andere Lage (z. B. rotate(0)) | mittel | offen, Test auf 180° festlegen |
| D29-04 | Winkel (Maske auf `currentColor`-Hintergrund) kann im Windows-Kontrastmodus unsichtbar sein | mittel | offen, `forced-colors`-Regel ergänzen |

Nicht selbst bewertet (Kontextgrenze der Sitzung): Details stehen im Bericht; die Einordnung „offen“ ist vorläufig.
