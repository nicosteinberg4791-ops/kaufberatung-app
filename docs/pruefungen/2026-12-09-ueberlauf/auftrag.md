# Prüfauftrag: kein waagrechter Seitenüberlauf bei großer Schrift (Finder)

**Ziel:** Bei 200 % Grundschrift (32 px) läuft keine Finder-Seite auf 320 und 375 px Breite waagrecht über; bei 16 px sieht alles aus wie vorher.

**Fertigkriterien**
- `powershell -File tests/alle-tests.ps1` → 0 Fehler; `node --test --test-name-pattern="Schrift: kein" tests/test_finder_dom.mjs` → 1 bestanden.
- 16 Kategorien × Budget/Fragen/Ergebnis (mit Vergleich von 3 Modellen), Start und Methodik: `scrollWidth == clientWidth` bei 16/20/32 px Schrift und 320/375 px.
- Kopf: bei 16 px voller Text „Kaufberatung · Ausführlicher Ratgeber“ (bei 320 px zweizeilig wie vorher), bei großer Schrift zuerst ohne „Ausführlicher“, noch enger nur Logo; Text bleibt im Barrierebaum.

**Dateien (Diff ab Basis):** `app/finder/finder.css` (Kopf 106–116, `.schirm` 122, Budget 174–176, `.frage legend` 252, Segment 454–455, Vergleich 499–518, Sammelregel 567–571), `app/finder/index.html` Z. 21–22, `tests/test_finder_dom.mjs` letzter Test.

**Selbstprüfung:** Hook-Sammellauf 0 Fehler; Messlauf im iframe (Wurzelschrift gesetzt, Bildlaufleiste aus) 300 Ansichten ohne Überlauf; Mutanten (Sammelregel ohne `.hz`, Link ohne `flex-wrap`, Budgetfeld ohne `min-width: 0`, neues Raster ohne Spalten) machen den Test rot.

**Bekannte Grenzen (außerhalb des Umfangs):** 250 % (40 px) auf 320 px läuft noch über (Kopf/Fenster 380 px gemessen); der Kopf wird bei zweizeiligem Link 62 statt 52 px hoch (Link brach schon vorher an dieser Stelle zweizeilig um, Höhe vorher nicht gemessen; `--leiste-h` fest); klebender Modellkopf im Vergleich ist bei 200 % sehr hoch; Desktop-Chrome unter Windows setzt keinen Trennstrich (Android trennt mit `lang="de"`).

**Prüffragen**
1. Ändert die Sammelregel `grid-template-columns: minmax(0, 1fr)` das Aussehen eines Rasters bei normaler Schrift (z. B. `.rang-kopf`, `.karte`, `.fuss`, `.note-herkunft[open]`) oder überschreibt sie eine spätere Breitregel?
2. Sind die Kopfschwellen `calc(47px + 12.4rem)` und `calc(47px + 10.8rem)` schlüssig (Marke 6,6 rem, „Ausführlicher“ 5,5 rem, „Ratgeber“ ≈ 3,6 rem bei .9rem) und in Chrome/Android-WebView gültig?
3. Bleibt die Pille der Sortierwahl (`.segment` mit `flex-wrap`) bei normaler Schrift unverändert, und funktioniert sie, wenn die Wahl zweizeilig wird?
4. Ist das Ausblenden per `clip-path` mit `position: absolute` im `inline-flex`-Link barrierefrei (Linkname bleibt „Ausführlicher Ratgeber“ bzw. „Kaufberatung“)?
5. Gibt es weitere Stellen derselben Klasse (Flex-/Rasterkind mit `min-width: auto`, feste rem-Breite), die der Messlauf nicht trifft (Ablage, Methodik-Unterseiten, Prioritäten-Regler)?
