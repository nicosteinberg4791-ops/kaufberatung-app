"""Fragen im Schema: die Antwort mit der Kennung „egal“ ist die stille Vorgabe des Finders (Codex KM-05, 03.12.2026).

app/finder/finder.js wählt bei Fragen mit einer Antwort `egal` diese vor, blendet dann „Egal / weiß nicht“ aus und
zeigt sie im Ergebnis nicht unter „Deine Angaben“. Deshalb muss sie neutral beschriftet sein und darf kein Feld
abwerten oder ausschließen; sonst rechnet die App ungefragt mit einer Zustimmung.
"""
import json
import re
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SCHEMA = WURZEL / "daten" / "schema" / "kategorien.json"

# Neutrale Beschriftungen der Vorgabe (bestehende Fassungen: „egal“, „Ist mir egal“, „weiß ich noch nicht“,
# „verschiedene oder weiß nicht“)
NEUTRAL = re.compile(r"\begal\b|weiß (ich )?(noch )?nicht", re.IGNORECASE)
ZUSTIMMUNG = re.compile(r"^\s*(ja|nein)\b", re.IGNORECASE)


def egal_antworten():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    for kat in schema["kategorien"]:
        for frage in kat.get("fragen", []):
            for antwort in frage["antworten"]:
                if antwort["id"] == "egal":
                    yield kat["id"], frage["id"], antwort


class EgalVorgabeNeutral(unittest.TestCase):
    def test_egal_ist_neutral_beschriftet(self):
        gefunden = list(egal_antworten())
        self.assertGreater(len(gefunden), 10)          # Schema geladen, Vorgaben vorhanden
        for kat, frage, a in gefunden:
            with self.subTest(kategorie=kat, frage=frage):
                self.assertRegex(a["text"], NEUTRAL)
                self.assertNotRegex(a["text"], ZUSTIMMUNG)

    def test_egal_schliesst_nichts_aus(self):
        for kat, frage, a in egal_antworten():
            with self.subTest(kategorie=kat, frage=frage):
                self.assertEqual(a.get("mindest") or {}, {})

    def test_abo_frage_vorgabe_ohne_abwertung(self):
        # KM-05: unbeantwortet bleibt „Rezepte ohne Abo“ beim Grundgewicht; „ja, kein Problem“ ist eine eigene Antwort
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        kat = next(k for k in schema["kategorien"] if k["id"] == "kuechenmaschine_kochen")
        frage = next(f for f in kat["fragen"] if f["id"] == "abo")
        ant = {a["id"]: a for a in frage["antworten"]}
        self.assertEqual(ant["egal"]["gewichte"], {})
        self.assertIn("ja", ant)
        self.assertEqual(ant["ja"]["text"], "ja, kein Problem")
        self.assertEqual(ant["ja"]["gewichte"], {"rezepte": 0.5})


if __name__ == "__main__":
    unittest.main()
