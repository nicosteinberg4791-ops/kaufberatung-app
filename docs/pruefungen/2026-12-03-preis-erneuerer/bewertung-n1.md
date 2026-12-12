# Bewertung Codex-Nachprüfung n1 (Neuansatz, Commit 1ae76c7, Basis 2f86d18)

Bericht: `codex-nach-20261205-082520.json` · Codex gpt-6.2-sol medium · Urteil nicht bestanden (schwer 5) · geschlossen: R3-04 · Runde 4 über dem Rundenlimit 3 (KERN §3): Der Besitzer entscheidet über das weitere Vorgehen.

| Befund | Einordnung | Klasse | Suche | Vorschlag Korrektur |
|---|---|---|---|---|
| N1-01 abgeschnittener 502-Kopf → Wiederholung, danach Seitenfehler | bestätigt (teilweise); der Teil „vollständiger 502 wird einmal wiederholt“ ist bewusste Entscheidung (bestehende Regel: 5xx einmal wiederholen, Sperrstatus nie) | Rahmenfehler, die `http.client` nicht meldet (EOF vor Kopfende) | `grep -n "e.code >= 500 and versuch == 1" werkzeuge/shopabfrage.py` → 1 Stelle (`abrufen`) | Fehlendes Kopfende in `_StrengeAntwort.begin` selbst erkennen (Leerzeile gelesen?) und dann `UnklarerRahmen(status)` melden; Probe 502 mit EOF vor der Leerzeile |
| N1-02 Kommentar mit `</template>` schließt scheinbar eine offene Vorlage | bestätigt | Vorlauf-Zerlegung im Rohtext | `grep -n "template" werkzeuge/shopabfrage.py` → nur `_vorlauf_frei` | `template` vor dem Zustandsskript immer verwerfen. Die echten Vorlagen (Galaxus, Saturn ×3) haben davor kein `template`, nur einen Kommentar |
| N1-03 gemischte Liste `[Offer, AggregateOffer]` und `offers: null` in zweitem Produkt gleicher EAN | bestätigt | Positivliste war lockerer umgesetzt als beschlossen | `grep -n "def angebote_von" -A 25 werkzeuge/shopabfrage.py` → 1 Stelle; Aufrufer Erneuerer, Shopabfrage, Datenpflege | `offers` als Ganzes einordnen: Offer, Liste nur aus Offer oder ein einzelnes AggregateOffer. Alles andere, auch ausdrücklich `null`, gilt als ungeklärt (`[{}]`) |
| N1-04 Verkäuferreferenz `{"@id": …}` ohne Namen übergangen | bestätigt | Verkäuferangaben ohne lesbaren Namen | `grep -n "def verkaeufer_alle\|def verkaeufer_von" werkzeuge/shopabfrage.py` → 2 Stellen | Jede Verkäuferangabe ohne Namen (Referenz, leer, andere Form) als ungeklärt behandeln, also verwerfen und kein Entfall |
| N1-05 `REFURBISHED` ohne Verkäufer → entfällt | bestätigt für REFURBISHED; MARKETPLACE → entfällt ist bewusste Entscheidung (D36 E5b „nur Marktplatz → entfällt“) | Entfall ohne belegten Shop-Verkäufer | `grep -n "ENTFALL_GALAXUS" werkzeuge/shopabfrage.py` → Tabelle und 1 Verwendung | `gebraucht` aus dem Galaxus-Zustand nur mit erlaubtem Verkäufernamen im JSON-LD |

Muster: Jede Runde findet neue Randformen, weil beliebiges HTML und JSON-LD erlaubend gelesen wird. Die Vorschläge oben schließen diese Klassen streng (unbekannt heißt verworfen). Eine weitere Runde kann dennoch neue Randformen finden.

## Entscheidung Besitzer (05.12.2026): „Streng korrigieren, Runde 5“

| Befund | Korrektur (`werkzeuge/shopabfrage.py`) | Probe (Mutante rot, Original grün) |
|---|---|---|
| N1-01 | `_ZeilenMerker` merkt die letzte Kopfzeile; fehlt die Leerzeile am Kopfende, folgt `IncompleteRead`. Nach Sperr- oder 5xx-Status wird daraus `UnklarerRahmen(status)`, also Sperre ohne Wiederholung. | `test_shopabfrage.D36Abruf.test_n1_01_kopf_ohne_abschluss` (502, 500, 429, 503 sperren; 404, 200 Seitenfehler; je 1 Abruf; Datenpflege 502) |
| N1-02 | `template` vor dem Zustandsskript ergibt immer „kein Nachweis“. | `NachpruefungR3.test_n1_02_template_vor_zustand` (Galaxus und Saturn: Kommentar-Abschluss, geschlossene Vorlage, Großschreibung; Gegenprobe echte Seite) |
| N1-03 | `angebote_von` ordnet `offers` als Ganzes ein. Zulässig sind Offer, eine Liste nur aus Offer oder ein Aggregat nur aus Offer, alles andere ergibt `[{}]`. Nur ein fehlender Schlüssel bedeutet „keine Angebote“. | `test_n1_03_angebotsform_als_ganzes` (gemischte Liste, Text, null, [], {}, zweites Produkt mit null; Gegenproben ohne Schlüssel, Liste aus zwei Offer) |
| N1-04 | `verkaeufer_alle`: Jede Angabe ohne lesbaren Namen wird zu `VERKAEUFER_UNKLAR`, gilt also als fremd und wird verworfen. Fehlt `seller` oder ist er null, gibt es keinen Namen. | `test_n1_04_verkaeufer_ohne_namen` (Referenz, nur Referenz, leerer Name, Zahl, [], ""; ausverkauft und lieferbar) |
| N1-05 | Galaxus `gebraucht` nur mit belegtem Verkäufernamen (alle erlaubt); MARKETPLACE bleibt bei „entfällt“ (D36 E5b). | `test_n1_05_galaxus_gebraucht_nur_mit_verkaeufer` (ohne Verkäufer verworfen, mit „Galaxus“ entfällt, Marktplatz entfällt) |

Angepasste Erwartungen (gewollt strenger): `test_d36_03` REFURBISHED → verworfen; `test_d36_04` Grund „kein Preis“ statt „mehrdeutig“; die Gegenprobe in `test_r3_02` steht jetzt ohne `template`. R3-Mutanten nachgezogen (15/15 rot; „template tief“ entfällt, weil N1-02 die Stelle ersetzt).
