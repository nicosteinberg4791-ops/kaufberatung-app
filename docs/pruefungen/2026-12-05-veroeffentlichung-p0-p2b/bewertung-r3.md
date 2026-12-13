# Bewertung Codex Veröffentlichung P0 + P2b r3 (nach, medium, Basis origin/main 9c11252, Prüfstand 4b24f5d)

**Urteil Codex:** bestanden mit Hinweisen. Im Umfang offen: kritisch 0, schwer 0, mittel 2, gering 1. V-02 (Rest) und V-03 geschlossen; kein Konflikt zwischen P2b und Preisentfall, Preisdatum und Lesedatum; Konfliktlösung ohne verlorenen Test oder Kopflink; Überlaufkorrektur deckt die vier Raster.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| R3-01 | mittel | bewusste Entscheidung (Folgepunkt, kein Blocker): Ein einzelnes Wort aus 80 Buchstaben ohne Trennstelle in Feld-, Kategorie- oder Testquellennamen würde die Methodik bei 375 px/32 px überlaufen lassen (Namen-Span mit automatischer Mindestbreite). Die heutigen Daten haben keinen solchen Namen: Die Messung über 42 Ansichten (Methodik ohne und mit Kategorie, 16/20/32 px) zeigt keinen Überlauf. Behebung mit `min-width: 0; overflow-wrap: anywhere` für die Namen in Gewichteliste, Kategorieüberschrift und Testquellenlink im nächsten Finder-Paket. | lange Wörter ohne Trennstelle in Flex-Kindern | – | – |
| R3-02 | mittel | bewusste Entscheidung (Folgepunkt, kein Blocker): Wird Enter auf dem Sprunglink gedrückt, solange die Finder-Skripte noch laden (vor `finder.js`), springt der Link nativ zu `#inhalt`. Danach normalisiert der Start auf die Startseite. Das Zeitfenster gibt es schon vor P2b, es ist nur bei verzögertem Skriptabruf erreichbar und verliert keine Daten, nur die Adresse. Behebung: Klickabfang als kleines Inline-Skript direkt hinter dem Link, mit Browserprobe bei verzögertem Skriptabruf. | Sprunglink vor Router-Start | – | – |
| R3-03 | gering | bestätigt: In STATUS stehen zwei Standzeilen zu 403ec51 (r3 und r4) direkt hintereinander. Wird beim STATUS-Nachzug nach der Veröffentlichung zusammengeführt. | doppelte Standzeilen | `grep -n '^Stand: 05.12.2026 · Branch' STATUS.md` → Zeilen 47/48 | – |

Codex-Grenzen: kein eigener Browserlauf; fünf Tests in `test_bewertung.mjs` scheiterten in der Codex-Sandbox an EPERM beim Anlegen temporärer Verzeichnisse. Im Commit-Hook (4b24f5d) waren sie grün: Fehler 0 · Warnungen 0.

Nach KERN §3 keine weitere Nachprüfung nötig (kein Blocker offen). Tokens r3: 695.838 Eingabe (100.126 ungecacht), 3.872 Ausgabe.
