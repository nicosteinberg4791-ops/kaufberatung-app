# Bewertung r4: Vergleichsachse (Codex medium, Basis 409cfd6, Stand feaca7f)

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| VGL-01 | schwer | bewusste Entscheidung (außerhalb des Umfangs): Der Fall setzt 200 px Grundschrift voraus, also 1250 %. Android-Systemschrift und Browserzoom reichen bis etwa 200 %, WCAG 1.4.4 verlangt ebenfalls 200 %. Bei 200 % (32 px) hat die Bahn bei 320 px Fensterbreite 332 px, alle drei Marken stehen getrennt (Abstand mindestens 112 px, gemessen in r2). Bei 250 % (40 px) ist die Bahn 410 px breit und der Abstand mindestens 138 px. Bei 1250 % ist die ganze Seite unbedienbar, nicht nur die Achse. Das ist der bereits geführte Folgepunkt Seitenüberlauf. Die Achse ist dafür kein eigener Fall. | – | – | – |
| VGL-06 | mittel | bestätigt: Keine Gesamtbahn ohne Note war erfasst. Korrektur: Der Test vergleicht zusätzlich ein Modell mit Note und ein Modell ohne Note (`tv-c6-32` ohne Teilpunkte). Er verlangt genau diese Kinder: `[Name, skala, Wert, skala-rng]` und `[Name, vgl-spur, Wert]`. | zu enge Testabdeckung | – | Mutante (leere Gesamtbahn mit Wert statt Spur an 2. Stelle) → rot; DOM-Tests 69/69 grün. |
