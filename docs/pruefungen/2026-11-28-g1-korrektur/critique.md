# Impeccable critique G1-Korrektur (28.11.2026)

Methode: dual-agent (A: Design-Review, Opus medium · B: Detektor + Browser, Sonnet low), Ziel `app/finder/index.html`, 375 px hell/dunkel, Auswahl `lg-oled-b6-55~lg-oled-c6-48~lg-oled-c6-42` und `lg-oled-b6-55~hisense-e8s-65~philips-oled761-55`.
Nielsen (A): 25/36 (H9 n/a, kein Fehlerzustand ausgelöst) · Akzeptabel bis gut.

| Befund | Stufe | Einordnung |
|---|---|---|
| Rangliste nennt bei 80/80/78 nur zwei Modelle „gleichauf“, Vergleich alle drei | P1 | bestätigt, korrigiert: `vornZeile` nennt die ganze Spitzengruppe (Besitzer 28.11.), Test „D29: Rangliste nennt die ganze Spitzengruppe“ rot ohne, grün mit Korrektur |
| „+n“ ohne Einheit neben Werten mit Einheit (+15 neben 144 Hz) | P2 | offen, nächster Gestaltungsschritt |
| „Vorn +4“ bei der Note trotz Spanne ±8 | P2 | offen, fachliche Entscheidung Besitzer (Schwelle nicht erfinden) |
| Rangliste 22 Zeilen, deaktivierter Knopf „Vergleich voll (3)“ je Zeile | P2 | offen |
| Vergleich sehr weit unten (≈ 5.800 px) | P3 | offen |
| Detektor: overused-font (Geist), marquee (`.glas-hin::after`), repeated-container-text („Punkte“), straggler | Hinweis | Fehlalarm bzw. bewusst: Geist ist Ratgeber-Schrift (G1), Glanz steht bei reduzierter Bewegung (`finder.css` reduced-motion), „Punkte“ je Modellspalte |

Schwerpunkt D29: Winkel an allen vier Aufklappbereichen, offen 180° (A gemessen `matrix(-1,0,0,-1)`; B las vor Ende des Übergangs), Marken nach Regel gesehen. Kontrast `.vgl-marke` hell 5,30:1, dunkel 8,33:1. Konsole ohne Fehler.
Ergebnis: kein offener P0/P1.
