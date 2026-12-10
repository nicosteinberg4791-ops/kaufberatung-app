# Prüfauftrag: Zurück-Knopf im Finder-Kopf (Veröffentlichung)

**Ziel:** Prüfen, ob die Korrektur den toten Knopf „Kategorien“/„Zurück“ im Kopf der Finder-Schritte behebt und gefahrlos live gehen kann.

## Prüfgegenstand

Diff ab Basis (ein Commit): `app/finder/grundlage.js` (Zeilen 10–14, neue Bindung `setze`; Aufruf in `kopf()` ca. Zeile 171), neu `tests/test_finder_module.py`.

## Fertigkriterien

- `python -I tests/test_finder_module.py` → OK; mit zurückgenommener Zeile 13 in grundlage.js → FAILED („grundlage.js ruft setze() auf, bindet es aber nicht“).
- `powershell -File tests/alle-tests.ps1` → Python 378 Tests OK (1 übersprungen), node-Tests OK.
- Kein anderes Modul in `app/finder/` und `app/finder/ansichten/` ruft eine Router-Funktion (setze, zeichne, alsAdresse) oder eine andere über `F.ruf` bereitgestellte Funktion auf, ohne sie zu binden.

## Selbstprüfung (Lead)

- Fehler auf der Live-Seite nachgestellt: Klick auf „Kategorien“ in `#k=fernseher&s=budget` → `ReferenceError: setze is not defined` (grundlage.js:169), Seite bleibt stehen.
- Nach `python -I werkzeuge/app_bauen.py` lokal (Service Worker geleert) alle sechs Rücksprünge geklickt: Budget→Kategorien, Fragen→Budget, Ergebnis „Antworten ändern“→Fragen, „Andere Kategorie“→Kategorien, Methodik mit Kategorie→Ergebnis, Methodik ohne Kategorie→Kategorien; Konsole ohne Fehler.
- Gegenprobe des neuen Tests wie oben.

## Bekannte Grenzen

- Nicht auf echtem Android-Gerät geprüft (nur Browser in Handygröße).
- Der Test ist eine Textprüfung (Regex), keine Ausführung; Kommentare werden entfernt, Zeichenketten nicht.
- Arbeitsbaum enthält fremde, nicht committete Änderungen (Preis-Erneuerer u. a.); sie gehören nicht zum Prüfgegenstand.

## Prüffragen

1. Behebt die Bindung den Fehler vollständig (beide Knöpfe aus `kopf()`), auch bei Aufruf vor dem Laden von finder.js (spät gebundenes `F.ruf`)?
2. Gibt es in den Finder-Modulen weitere freie Bezeichner aus der P0-Teilung, die zur Laufzeit ReferenceError werfen können (auch außerhalb der drei Router-Namen)?
3. Erkennt der neue Test die Fehlerklasse zuverlässig, oder gibt es naheliegende Lücken (z. B. Destrukturierung aus `F`, Aufruf als `F.setze`)?
