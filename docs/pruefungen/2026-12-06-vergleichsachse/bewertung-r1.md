# Bewertung r1: Vergleichsachse (Codex medium, Basis 620f953, Stand 3e4e2a3)

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| VGL-01 | schwer | bestätigt: Bei 320 px und 32 px Grundschrift nahm die Wertspalte 6,5rem = 208 px, der Achse blieben 46 px. Korrektur: Im gestapelten Raster ist die Wertspalte höchstens 40 % breit (`minmax(0, min(6.5rem, 40%))`). | feste rem-Spalte neben schrumpfender Bahn | `rg -n "6\.5rem" app/finder/finder.css` → nur die Vergleichsbahn (Z. 510 dreispaltig, Z. 534 gestapelt); dreispaltig gilt erst ab 19,5rem Blockbreite, die Bahn bleibt dort mindestens 6,5rem minus zwei Lücken (84 px bei 16 px Schrift). | Test „Vergleichsachse“: rot mit `minmax(0, 6.5rem)`, grün mit Korrektur. Browser (iframe 320/375 px): Bahn 189 px bei 320/32 px, 148 px bei 320/20 px, 182 px bei 375/20 px, 91 px bei 375/16 px wie vorher. Abstand der Marken mindestens 19 px, Achse bündig. |
| VGL-02 | mittel | bestätigt: Der Test nahm jede Schwelle ab 18,5rem an. Korrektur: Schwelle genau 19,5rem festgelegt, dazu Prüfung 19,5 × 16 < 319 (375 px bleibt dreispaltig). | zu weite Testbedingung | Test „Vergleichsachse“ übrige Bedingungen: sie prüfen exakte Muster. | Mutante `max-width: 20rem` → rot. |

**Außerhalb des Umfangs:** Bei 320 und 375 px mit 32 px Grundschrift läuft die ganze Seite waagrecht über (Kopf „Ausführlicher Ratgeber“, Inhaltsspalte 356 px). Das gilt unabhängig vom Vergleich und wird als eigener Punkt geführt.
