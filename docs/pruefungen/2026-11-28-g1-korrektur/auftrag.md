# Prüfauftrag G1-Korrektur nach D29 (Erstprüfung)

**Ziel:** Prüfen, ob die Vergleichsmarken nach der bestätigten Ratgeber-Regel richtig arbeiten und die Auf/Zu-Marke der Aufklappbereiche vollständig und barrierefrei ist.

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → „Fehler: 0 · Warnungen: 0“
- `node --test --test-name-pattern=D29 tests/test_finder_dom.mjs` → 4 Tests grün, ohne die Änderung in `app/finder/` rot
- Rangliste (`vornZeile`) nennt dieselbe Spitzengruppe (Besitzer 28.11. nach Kritik-P1), Rangnummern unverändert.
- Regel (docs/DESIGN.md, Zeile „D29 … Marke je Vergleichszeile“): Spitzengruppe = Modelle mit Wert, weniger als 3 angezeigte (gerundete) Punkte hinter dem Besten. Allein vorn → „Vorn: X +n“ (n = Abstand zum Zweiten); alle gewählten Modelle in der Gruppe → „gleichauf“; sonst „Gleichauf vorn: A und B“ (ein Modell mit Wert liegt zurück) bzw. „Gleichauf: A und B“ (den anderen fehlt der Wert). Gilt für jede zählende Merkmalszeile und für die Note-Zeile.
- Alle `<details>` der Oberfläche (`.note-herkunft`, `.hz-mehr`, `.regler-mehr`, `.methode`) zeigen einen Winkel, offen gedreht; bei `prefers-reduced-motion: reduce` ohne Übergang; kein zweites Browser-Dreieck.

**Betroffene Dateien (Diff ab Basis)**
- `app/finder/finder.js` Z. 838–855 (`vornZeile`), Z. 905–990 (`spitzenMarke`, `vergleich`: Note-Zeile, Merkmalszeilen, Hilfetext)
- `app/finder/finder.css` Z. 239–251 (Winkel), Z. 370 (`.vgl-marke` text-wrap), Z. 451 (reduzierte Bewegung)
- `tests/test_finder_dom.mjs` Z. 562–575 und 640–706 (neue Tests D29)
- `docs/DESIGN.md` Z. 16–17

**Selbstprüfung:** Sammellauf Fehler 0 · Warnungen 0; DOM-Tests 40/40; neue Tests vor der Änderung rot (Marke fehlt, „gleichauf“ statt Gruppe, Note-Zeile ohne Marke); Browser 375 px: Note 80/80/78 → „gleichauf“, Energieklasse F/F/G → „Gleichauf vorn: …“, Winkel offen `rotate(180deg)`.

**Bekannte Grenzen:** Namen in der Marke enthalten die Variante („OLED B6, 55 Zoll“), lange Marken brechen um. Nicht auf echtem Android-Gerät geprüft. Ratgeber-Inhalt nicht berührt.

**Prüffragen**
1. Stimmt `spitzenMarke` für alle Fälle: 2 oder 3 Modelle, gleiche Werte, fehlende Werte (0, 1, 2 Modelle mit Wert), Grenze 2/3 Punkte nach Rundung, Feld mit Gewicht 0?
2. Ist „Vorn: X +n“ immer ≥ 3, und wird `vorneId` (Hervorhebung, „(vorn)“ für Screenreader) nur bei Alleinführung gesetzt, auch in der Note-Zeile?
3. Sagen Marke und Hilfetext dasselbe wie die Regel, ohne Widerspruch zur Rangliste darüber?
4. Wirkt der Winkel in Chrome, Firefox und Safari ohne doppelte Marke; ist er für Screenreader stumm; bleiben Fokus und 44-px-Ziel der `summary` erhalten?
5. Prüfen die Tests die Regel wirklich (würden sie eine falsche Schwelle oder einen falschen Namen in der Gruppe fangen)?
