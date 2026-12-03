# Prüfauftrag: Veröffentlichung Finder-Look + Küchenmaschinen (Erstprüfung, kritisch)

**Ziel:** Der Stand 618f15b..60f3ed5 (Finder-Look 6fd7260, Küchenmaschinen c82e105, D35 60f3ed5) kann auf main gepusht und per `werkzeuge/veroeffentlichen.py` live gehen, ohne Fehler, ohne persönliche Daten, ohne unbelegte Angaben.

**Fertigkriterien**
- `python -I werkzeuge/datenbank.py pruefen` → `Fehler 0` (16 Dateien, 369 Modelle)
- `powershell -File tests/alle-tests.ps1` → `Fehler: 0`
- `python -I werkzeuge/app_bauen.py` → Exit 0; `dist/finder-daten.json` enthält 16 Kategorien
- Keine persönlichen Daten, lokalen Pfade, Konto-URLs oder Geheimnisse in allen Dateien des Diffs (Repo und Seite sind öffentlich, AGENTS.md „Harte Regeln“)
- Preise nur aus `PREIS_SHOPS` bzw. `HERSTELLERSHOPS` (Marke ↔ Domain); jeder Wert in `daten/produkte/kuechenmaschine*.json` mit Beleg

**Betroffene Dateien:** Diff 618f15b..60f3ed5. Finder-Look: `app/finder/*` (bereits Codex medium r1–r4 geprüft, siehe `docs/pruefungen/2026-12-01-finder-look/bewertung-r4.md`). Küchenmaschinen: `daten/schema/kategorien.json`, `daten/produkte/kuechenmaschine*.json`, `werkzeuge/datenbank.py` (HERSTELLERSHOPS), `werkzeuge/entdeckung.py`, `app/finder/finder.js` (GRUPPEN, Symbole, Stufennamen), `tests/test_app.py`, `tests/test_bewertung.mjs`, `tests/test_datenbank.py`, `docs/punkteschema.md` §5.14, `docs/entscheidungen.md` D33/D35, `docs/recherche-kuechenmaschinen/`.

**Selbstprüfung:** Commit-Hooks beider Küchenmaschinen-Commits im sauberen Worktree: alle-tests Fehler 0 · Warnungen 0; pruefen Fehler 0; Stichproben TM7, Monsieur Cuisine smart, Kenwood kMix gegen Herstellerseiten stimmen; Browser 375 px: Gruppe „Küche“ mit beiden Kategorien, Fragen, Stufennamen, Rangliste, Konsole ohne Fehler; Geheimnis-Scan der Recherche-Dateien 0 Funde.

**Bekannte Grenzen:** Fragen-Schwellen sind markierte Annahmen (D35); Smeg ohne Preis und ohne Note; Bosch MUMS6EW13D 349 € Aktionspreis; Finder-Look-Befunde F04–F06 bewusst offen (bewertung-r4.md). Nicht im Umfang: unkommittete Arbeit anderer Sitzungen (D34, Finder-Bewegung).

**Prüffragen**
1. Hält die Schranke Marke ↔ Herstellershop eng (z. B. Lidl nur SilverCrest, kein fremder Markenpreis auf kenwoodworld.com)?
2. Passen Feldtypen, Stufen, Gewichte in `kategorien.json` zu §5.14 und zu den Datenwerten; bleiben die 14 alten Kategorien durch die Testanpassungen (`NEU_NACH_FASSUNG1`, `NEU_D33`) geschützt?
3. Gibt es Werte ohne passenden Beleg oder `false`-Lieferumfangswerte ohne vollständig gelisteten Lieferumfang?
4. Gibt es im gesamten Diff persönliche Daten, lokale Pfade oder Konto-URLs (auch in Recherche-Notizen und Prüfberichten)?
5. Ist etwas im Diff, das einen Push/eine Veröffentlichung blockieren sollte (Bau, Service Worker, Versionsverlauf `kaufberatung/quelle/versionen.json` – App-Änderung ohne neuen Inhalt bekommt keine neue Nummer)?
