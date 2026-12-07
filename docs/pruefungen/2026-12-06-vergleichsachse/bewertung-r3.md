# Bewertung r3: Vergleichsachse (Codex medium, Basis 67df7db, Stand 409cfd6)

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| VGL-01 | schwer | bestätigt, nur theoretisch erreichbar: Der Block ist mindestens 320 − 56 = 264 px breit. Bei 40 px Schrift beginnt die Überlappung erst unter etwa 124 px. Trotzdem behoben: Unter 6rem Blockbreite wird die Marke „50“ ausgeblendet (`@container (max-width: 6rem)`), es bleiben „0“ und „100“. | Marken ohne Platz | `rg -n "skala-marken\|rang-achse" app/finder/finder.css` → Rangliste und Notenkarte haben eine vollbreite Bahn (Codex r2/r3, Prüfgrenzen). | Test: rot ohne die Regel. Browser (40 px Schrift, Block künstlich verengt): Bei 100 px sind „0 100“ sichtbar mit 32 px Abstand, bei 230 px ebenso. Bei 260 px sind alle drei Marken sichtbar, Abstand 63 px. |
| VGL-05 | mittel | bestätigt: Der feste Abstand von 10 px unterschritt bei sehr kleiner Schrift den Anteil der Bahn. Korrektur: `gap: min(10px, .75rem)`. | feste px neben rem | `rg -n "gap: 10px" app/finder/finder.css` → nur `.vgl-bahn`. | Test: rot mit `gap: 10px`. Browser: Bei 16 px Schrift ist der Abstand weiter 10 px. Bei 320 px Fenster und 8 px Schrift ist die Bahn 148 px breit. |
| VGL-06 | mittel | bestätigt: Der Test prüfte nur eine Gesamtbahn. Korrektur: Jetzt prüft er jede Bahn im Vergleich, Gesamt- und Merkmalsbahnen, auch leere. Er verlangt die Kinder Name, Bahn bzw. Spur, Wert und höchstens `.vgl-rng` als viertes Kind. | zu enge Testabdeckung | – | Mutante (Name und Spur in der Merkmalsbahn vertauscht) → rot. |

**Selbstprüfung:** DOM-Tests 69/69 grün, alle drei Mutanten rot. Browser (Fernseher, gebaute App), Bahnbreite und kleinster Markenabstand:

- 375 px / 16 px: Bahn 91 px, Abstand 19 px
- 375 px / 20 px: Bahn 319 px
- 1024 px / 16 px: Bahn 436 px
- 320 px / 8 px: Bahn 148 px

In allen Fällen ist die Achse bündig und es gibt keine Kollision.
