# Bewertung Codex nach (Runde 1) – Seitenzustand wie im Browser

Bericht: `codex-nach-20261210-201706.json` · Prüfstand `95f7118` (Vorrunde `fbe3988`) · Codex gpt-6.2-sol medium · Urteil: bestanden mit Hinweisen. Geschlossen: SZ-01, SZ-02, SZ-03.

| ID | Schwere | Einordnung |
|---|---|---|
| SZ-N01 | mittel (außerhalb) | bewusste Entscheidung (außerhalb des Umfangs): Betrifft die vorbestehende Sperrseitenerkennung `ist_challenge` über `seitenzerlegung`, nicht den Verkäufernachweis. Ein Datenblock mit Sperrmerkmal macht die Seite zur Sperrseite. Das ist die sichere Richtung: kein Angebot statt eines falschen Nachweises. Als Folgeaufgabe gemeinsam mit SZ-N02 vorgeschlagen. |
| SZ-N02 | mittel (außerhalb) | bewusste Entscheidung (außerhalb des Umfangs): ebenfalls vorbestehend in `seitenzerlegung`/`ist_challenge`. Eine übersehene Sperrseite muss danach trotzdem alle Nachweisprüfungen bestehen (EAN, Preis gleich JSON-LD, Zustandsskript, Korridor). Folgeaufgabe: Dekodierabbruch an die Sperrseitenerkennung melden und die Antwort als unsicher behandeln. Der Besitzer entscheidet über den Auftrag. |

Ende der Prüfschleife nach KERN §3: kein Blocker offen.
