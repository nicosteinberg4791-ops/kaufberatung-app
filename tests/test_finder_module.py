"""Finder-Module (P0-Teilung): jede Datei, die eine Router-Funktion aufruft, muss sie selbst binden.

Anlass (06.12.2026): grundlage.js rief im Kopf der Schritte setze(...) auf, ohne es zu binden. Der Knopf
„Kategorien“ bzw. „Zurück“ warf beim Klick ReferenceError und tat nichts.
"""
import re
import unittest
from pathlib import Path

FINDER = Path(__file__).resolve().parent.parent / "app" / "finder"
# Funktionen, die finder.js über window.KBFinder bereitstellt und die andere Module per F.ruf binden
ROUTER = ("setze", "zeichne", "alsAdresse")


class FinderModuleBinden(unittest.TestCase):
    def test_router_funktionen_gebunden(self):
        dateien = sorted(FINDER.glob("*.js")) + sorted((FINDER / "ansichten").glob("*.js"))
        self.assertTrue(dateien)
        for datei in dateien:
            text = datei.read_text(encoding="utf-8")
            # Kommentare entfernen, damit Erwähnungen dort nicht zählen
            code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
            code = re.sub(r"(?m)//.*$", "", code)
            for name in ROUTER:
                aufruf = re.search(r"(?<![.\w])" + name + r"\s*\(", code)
                if not aufruf:
                    continue
                gebunden = re.search(r"\b(const|let|function)\s+" + name + r"\b", code) or re.search(
                    r"const\s*\{[^}]*\b" + name + r"\b[^}]*\}\s*=", code)
                with self.subTest(datei=datei.name, name=name):
                    self.assertTrue(gebunden, f"{datei.name} ruft {name}() auf, bindet es aber nicht")


if __name__ == "__main__":
    unittest.main()
