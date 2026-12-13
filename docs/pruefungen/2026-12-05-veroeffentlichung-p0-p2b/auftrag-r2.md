# Prüfauftrag Veröffentlichung Finder P0 + P2b – nach R1

**Umfang:** nach KERN §3 (Nachprüfungen); Stand der Vorrunde `b956db8` (= Prüfstand 2007c04 aus r1, nach V-01-Verlaufsbereinigung und Rebase auf main d1603f6 neu geschrieben), Bewertung `docs/pruefungen/2026-12-05-veroeffentlichung-p0-p2b/bewertung-r1.md`. Prüfgegenstand: Diff `b956db8..HEAD` und für V-01 der Verlauf `main..HEAD`.

**Korrekturen:**
- V-01 – `docs/pruefungen/2026-12-05-p2b/codex-erst-20261205-084840.stderr.txt:3` (Pfad durch `<playbook>` ersetzt, Verlauf ab dem P2b-r1-Commit umgeschrieben; alter Stand nur im lokalen, ungepushten Branch `sicherung/p0-p2b-vor-v01-8c74156`) – Klasse: lokaler Pfad in mitversionierten Prüfprotokollen – Suche: `for c in $(git rev-list main..HEAD); do git grep -lE '[A-Za-z]:\\Users\\[A-Za-z]|C:/Users/[A-Za-z]' $c; done` → keine Treffer.
- V-02 – `app/finder/finder.js:209–220` (`istSprungmarke`, Klickabfang `#sprung`), `app/finder/index.html:18` (`id="sprung"`) – Klasse: Sprunglink ändert den Routing-Hash – Suche: `grep -n 'href="#' app/finder/index.html app/finder/ansichten/*.js` → nur der Sprunglink – Probe: `tests/test_finder_dom.mjs:1903–1940` (zwei Tests: hashchange/popstate mit vier Startzuständen, Klick ohne Adresswechsel und Verlaufseintrag, `<main id="inhalt">` mit `tabindex="-1"`); ohne Korrektur in `finder.js` 2 rot, ohne `tabindex` 1 rot, mit Korrektur 83/83.

**Selbstprüfung:** Rebase auf main: Inhalt = alter Stand plus genau die 9 Dateien von main (Zurück-Knopf, schon von Codex high geprüft); einzige Konflikte in `STATUS.md`. `powershell -File tests/alle-tests.ps1` und `python -I werkzeuge/app_bauen.py` → Ergebnis siehe Commit dieses Auftrags (Hook). Grep persönliche Daten in hinzugefügten Zeilen und Trailern `b956db8..HEAD` → nur das Suchmuster in bewertung-r1.md, keine Daten. Vorprüfung (Sonnet medium): 0 kritisch/schwer/mittel, 3 gering; davon Testlücke `tabindex` behoben, bewusst gelassen: Start direkt mit `#inhalt` zeigt Startseite und lässt `#inhalt` in der Adresse bis zum nächsten Schritt; `#INHALT`/`#inhalt&…` nur per Handeingabe.

**Bekannte Grenzen:** Kein Android-Gerät. Kein Browsertest des Sprunglinks mit Tastatur (nur DOM-Test).

**Klassenfrage:** Deckt jede Korrektur alle Instanzen ihrer Fehlerklasse? Insbesondere: Gibt es weitere Wege, auf denen `#inhalt` (oder ein anderer Nicht-Router-Hash) den Zustand verwirft, und bricht die Korrektur Router-Adressen, Browser-Zurück oder den Fokus für Bildschirmleser?
