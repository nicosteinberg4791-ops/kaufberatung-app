# Bewertung Codex P2b r4 (medium, nach, Basis a1771d9, Prüfstand 8424e0b)

Umfang eng nach Besitzerfreigabe vom 05.12.2026: nur `dezimal()` (P2b-03) und der Hinweistext zu den Grundgewichten (P2b-03a) aus 403ec51. Der Prüfstand 8424e0b ändert gegenüber 403ec51 nur STATUS.md und auftrag-r4.md, die geprüften Dateien sind dieselben.

**Urteil Codex:** bestanden. Im Umfang offen: kritisch 0, schwer 0, mittel 0, gering 0. Geschlossen: P2b-03, P2b-03a.

| ID | Schwere | Einordnung | Klasse | Suche | Probe |
|---|---|---|---|---|---|
| – | – | keine Befunde | – | – | – |

Belege laut Codex-Bericht (`codex-nach-20261205-114833.json`): Der DOM-Testlauf hatte 79/79 Tests grün. Eine eigene Probe über 1.281 Werte von 0 bis 1 (einschließlich der kleinsten positiven JavaScript-Zahl) zeigte eine exakte Dezimal- und Prozentdarstellung. Der Grundgewichtshinweis nennt in allen Kategorien nur die Einzelrundung. Die Mutantenläufe hat Codex nicht wiederholt.

Selbst geprüft (05.12.2026, vor dem Lauf): `node --test tests/test_finder_dom.mjs` mit 79/79 Tests grün.

Offen bleiben bewusst P2b-03b (`EPS = 1e-9`, bewertung-r3.md) und P2b-02 (Skala 0–100, bewertung-r2.md); beide waren nicht Gegenstand von r4. Runde 4 liegt über dem Rundenlimit 3 (KERN §3) und war vom Besitzer ausdrücklich freigegeben. Tokens r4: gesamt 106.295 Eingabe (16.567 ungecacht), 1.113 Ausgabe.
