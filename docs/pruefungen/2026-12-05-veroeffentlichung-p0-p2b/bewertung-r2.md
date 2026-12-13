# Bewertung Codex Veröffentlichung P0 + P2b r2 (nach, medium, Basis b956db8, Prüfstand f9ebb27)

**Urteil Codex:** bestanden mit Hinweisen. Im Umfang offen: kritisch 0, schwer 0, mittel 2, gering 0. V-01 geschlossen.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| V-02 (Rest) | mittel | bestätigt: Der Klickabfang des Sprunglinks stand in `laden()` nach den Datenabrufen; während des Ladens sprang der Link nativ nach `#inhalt`, danach zeigte der Finder die Startseite statt des Schirms der Adresse. Korrektur: Abfang vor `laden()` (`app/finder/finder.js`, Block vor `laden();`). | Sprunglink ändert den Routing-Hash | `grep -n 'href="#' app/finder/index.html app/finder/ansichten/*.js` → nur der Sprunglink (Leistenlink `#s=methodik` ist Router-Adresse) | Test „Codex V-02 r2“ (Preisabruf offen gehalten, drei Startadressen: Methodik mit Budget und Antwort, Budget, Methodik ohne Kategorie); Mutante Stand f9ebb27 rot, mit Korrektur grün. Browser (Port 8798, dist aus diesem Stand): Tastatur Enter auf dem Sprunglink → Fokus `#inhalt`, Adresse und Schirm „So bewerten wir“ unverändert, `history.length` unverändert, Konsole ohne Fehler. |
| V-03 | mittel | bestätigt (durch die V-02-Korrektur entstanden): Nach Direkteinstieg über `#inhalt` blieb dieser Eintrag im Verlauf; Browser-Zurück darauf hielt über den popstate-Abfang den Budgetschirm fest und überschrieb den Eintrag. Korrektur: Beim Start wird `#inhalt` per `replaceState` zur Startseitenadresse. | Nicht-Router-Hash als Verlaufseintrag | Wege zu einem `#inhalt`-Eintrag: Direkteinstieg (jetzt normalisiert), Klick (jetzt immer abgefangen), Handeingabe (hashchange-Abfang ersetzt ihn durch den aktuellen Zustand, richtig, weil der Schirm bleibt) | Test „Codex V-03“ (Fernseher und Air Fryer: Einstieg → Kachel → Zurück zeigt Startseite; Nachbarn: leere und Router-Startadresse bleiben unangetastet); Mutante ohne Normalisierung rot, mit Korrektur grün. Browser: `/#inhalt` → Adresse `/`, Fernseher → `#k=fernseher&s=budget`, `history.back()` → „Was suchst du?“. |

Selbst geprüft: `node --test tests/test_finder_dom.mjs` 85/85; Gesamtsuite im Commit-Hook dieses Stands. Nicht geprüft: Android, Bildschirmleser.

Nach KERN §3 keine weitere Nachprüfung nötig (kein Blocker offen). Tokens r2: 322.259 Eingabe (90.579 ungecacht), 4.019 Ausgabe.

Nächster Schritt: Freigabe des Besitzers für Übernahme nach main, Push und Live-Stellen (Prüfpunkt Veröffentlichung, kritisch).
