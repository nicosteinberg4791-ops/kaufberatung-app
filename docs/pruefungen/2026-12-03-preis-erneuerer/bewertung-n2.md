# Bewertung Codex-Nachprüfung n2 (Runde 5, Commit ba51e5d, Basis 1ae76c7)

Bericht: `codex-nach-20261205-124041.json` · Codex gpt-6.2-sol medium · Urteil nicht bestanden (schwer 4) · geschlossen: N1-04, N1-05 · Runde 5 über dem Rundenlimit 3 (KERN §3): Der Besitzer entscheidet. Echte Vorlagen: Alle sieben liefern dieselben Ergebnisse wie auf 1ae76c7 (laut Prüfer).

| Befund | Einordnung | Klasse | Suche | Vorschlag Korrektur |
|---|---|---|---|---|
| N1-01 502 mit ungültiger oder widersprüchlicher Content-Length → Wiederholung | bestätigt | Rahmenprüfung nur für HTTP 200 | `grep -n "self.status == 200" werkzeuge/shopabfrage.py` → 1 Stelle (`begin`) | Längenangaben bei jedem Status prüfen; nach Sperr- oder 5xx-Status `UnklarerRahmen(status)` |
| N1-02 Kommentarende `--!>` übersehen | bestätigt | Kommentargrenzen im Rohtext (`-->`, `--!>`, `<!-->`, `<!--->`) | `grep -n '"-->"' werkzeuge/shopabfrage.py` → 1 Stelle (`_vorlauf_frei`) | Kommentar im Vorlauf nur, wenn er eindeutig ist (kein `--!>`, nicht `<!-->`/`<!--->`), sonst kein Nachweis |
| N1-03a Shopabfrage übergeht `[{}]` eines zweiten Produkts gleicher EAN | bestätigt | Aufrufer werten ungeklärte Angebote verschieden | `grep -n "angebote_von(p)" werkzeuge/*.py werkzeuge/datenpflege/*.py` → 4 Stellen | Wie Erneuerer und Datenpflege: Ein ungeklärtes Angebot passender EAN verhindert den Preis |
| N1-03b `"@type": " Offer "` gilt als Offer | bestätigt | Typvergleich mit `.strip()` | `grep -n "_schema_wert(t) == typ" werkzeuge/shopabfrage.py` → 1 Stelle | Exakter Vergleich mit `Offer`, `http://schema.org/Offer`, `https://schema.org/Offer` (ebenso AggregateOffer) |

Muster wie in n1: Jede Runde findet weitere Randformen derselben Klassen. Die Korrekturen sind klein, eine Garantie für eine Runde ohne neue Randform gibt es nicht.

## Entscheidung Besitzer (05.12.2026): „Korrigieren, Runde 6“

| Befund | Korrektur (`werkzeuge/shopabfrage.py`) | Probe (Mutante rot, Original grün) |
|---|---|---|
| N1-01 | `_StrengeAntwort.begin`: vorhandene Content-Length bei jedem Status prüfen (genau eine, nur Ziffern), sonst `UnklarerRahmen(status)`, nach Sperr- oder 5xx-Status also Sperre ohne Wiederholung | `D36Abruf.test_n2_01_laenge_bei_jedem_status` („nope“, zwei verschiedene, zwei gleiche, leer × 502/500/429/404/200; je 1 Abruf; Datenpflege 502; Gegenprobe 500 mit gültiger Länge wird einmal wiederholt) |
| N1-02 | `_vorlauf_frei`: Kommentar nur überspringen, wenn eindeutig: nicht `<!-->`/`<!--->`, kein `--!` und kein Element-Öffner im Inhalt (deckt auch `<!--` im Attributwert oder in einem unechten Kommentar `<!x …>`) | `NachpruefungR3.test_n2_02_kommentargrenzen_eindeutig` (Galaxus und Saturn: `--!>`, `<!-->`, `<!--->`, Kommentar im Attribut, unechter Kommentar; Gegenprobe eindeutiger Kommentar) |
| N1-03a | `auswerten_seite`: wie Erneuerer (D36-04): ein ungeklärtes Angebot passender EAN neben einem gültigen ergibt keinen Preis; Entfall-Angebote zählen nicht als ungeklärt | `test_n2_03a_shopabfrage_ungeklaertes_angebot` (zweites Produkt mit null, Text, Typ mit Leerraum; alle drei Aufrufer; Gegenproben ohne offers und ausverkauft beim Shop) |
| N1-03b | `_genau_typ`: exakter Vergleich mit `Typ`, `http://schema.org/Typ`, `https://schema.org/Typ`. Klasse: `_schema_wert` (Zustand, Lieferbarkeit) ohne `.strip()`, „ InStock “ ist unbekannt | `test_n2_03b_typ_exakt` (Leerraum, Kleinschreibung, ohne Schema; Aggregat; „ InStock “; Gegenproben drei Schreibweisen; Galaxus-Vorlage in allen drei Aufrufern) |

Mutantenprobe n2 6/6 rot (je Korrektur, N1-02 zusätzlich ohne Öffnerprüfung), n1 6/6 und r3 15/15 weiter rot (R3-03 auf die neue Zeile nachgezogen). Die Prüfung auf `--!` und `<!-->` ist neben der Öffnerprüfung Absicherung: Allein entfernt bleibt die Probe grün, weil die Öffnerprüfung dieselben Fälle fängt.
