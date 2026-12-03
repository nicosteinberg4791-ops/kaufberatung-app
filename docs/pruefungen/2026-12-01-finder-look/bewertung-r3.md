# Bewertung r3 – Codex medium (nach), Basis a853667 bis 8c039ee

Urteil Codex: nicht bestanden (schwer 1). Geschlossen: F01. Bericht: [codex-nach-20261203-002256.json](codex-nach-20261203-002256.json). Dritte gültige Runde = Rundenlimit (KERN §3): weitere Entscheidung beim Besitzer.

| ID | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| F07 | schwer | bestätigt: STATUS.md nannte hinter dem Platzhalter `<Claude-Daten>` noch Unterordner und Anfang der Sitzungskennung der archivierten Notizen | lokale Pfade in versionierten Dateien (wie F01: persönliche/lokale Angaben) | Feststringsuchen nach Unterordner und Kennungspräfix über HEAD → nur STATUS.md Z. 13; `git grep -E "local_[0-9a-f]{6}" HEAD` → sonst nur Ratgeber-Inhalt (fremde Quelle, kein Pfad) | Satz ohne Pfad: „in den archivierten Sitzungsnotizen (lokal, nicht im Repo)“ | dieselben Suchen nach dem Commit → 0 Treffer; **nur selbst geprüft**, keine Fremdprüfung mehr (Rundenlimit) |

Offen und bewusst: F04, F05 (mittel, Folgepunkt Stufe 2), F06 (Altmangel). Lehre: Suchbefehle in Bewertungen nie mit dem gesuchten Wort selbst dokumentieren (F01-Rest, beinahe auch hier).
