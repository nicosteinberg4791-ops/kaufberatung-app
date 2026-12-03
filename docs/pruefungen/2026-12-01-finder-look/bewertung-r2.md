# Bewertung r2 – Codex medium (nach), Basis a579786 bis a853667

Urteil Codex: nicht bestanden (schwer 1, mittel 2, dazu 1 außerhalb des Umfangs). Geschlossen: F02, F03. Bericht: [codex-nach-20261203-000945.json](codex-nach-20261203-000945.json) (Vorname im Zitat durch `<Vorname>` ersetzt, öffentliches Repo).

| ID | Schwere | Einordnung | Klasse | Suche | Korrektur | Probe |
|---|---|---|---|---|---|---|
| F01 | schwer | bestätigt: der Vorname stand in bewertung-r1.md im dokumentierten Suchbefehl; das Suchmuster mit Wortgrenze fand ihn nicht (`\b` hinter einem Buchstaben) | persönliche Daten in versionierten Dateien, Suche ungeeignet | `git grep -n -F "<Vorname>" HEAD` (Feststring, groß/klein beachtet) → nur bewertung-r1.md Z. 7 | Platzhalter `<Vorname>` in bewertung-r1.md, auftrag-r2.md und im Codex-Bericht | Feststringsuche nach dem Commit → 0 Treffer |
| F04 | mittel | bestätigt, bewusst offen: Canvas-Elemente und 2D-Kontexte entstehen beim Start; die Vollbildpuffer (Kern von r1 F04) entstehen erst beim Zeichnen. Ein leerer Kontext mit 300 × 150 px ist vernachlässigbar | Ressourcen vor Sichtbarkeit | – | Folgepunkt Stufe 2 (Bewegung), dort wird `finder-app.js` ohnehin angefasst | – |
| F05 | mittel | bestätigt, bewusst offen: nach Größenänderung im hellen Thema kann der erste dunkle Frame bis 150 ms die alte Auflösung nutzen; reine DPR-Änderung ohne Größenänderung wird nicht erkannt | Puffer an Viewport/DPR | – | Folgepunkt Stufe 2 (Prüfung von Größe und DPR vor jedem Zeichnen) | – |
| F06 | mittel | außerhalb des Umfangs (Altmangel vor dieser Fassung): ungedrückter `.vgl-knopf` und Trenner `.vgl-block`, `.regler`, `.regler-mehr` nur als `box-shadow`, im Kontrastmodus ohne Kontur | wie r1 F02 | `rg "box-shadow" app/finder/finder.css` | Folgepunkt | – |

Ende nach KERN §3: nach der Korrektur ist kein schwerer Befund offen; Nachprüfung r3 nur für F01.
