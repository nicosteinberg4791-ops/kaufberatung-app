"""Finder-Module (P0-Teilung): keine ungebundenen Funktionsaufrufe, keine F.ruf-Namen ohne Anbieter.

Anlass (06.12.2026): grundlage.js rief im Kopf der Schritte setze(...) auf, ohne es zu binden. Der Knopf
„Kategorien“ bzw. „Zurück“ warf beim Klick ReferenceError und tat nichts. Codex (07.12.2026, F-01/F-02):
die erste Fassung prüfte nur drei Router-Namen; jetzt gilt die Prüfung für jeden aufgerufenen Namen.
Ohne JS-Parser (nichts installieren) eine bewusst grobe Textprüfung; das Klickverhalten selbst prüft
tests/test_finder_dom.mjs („Kopfknöpfe …“).
"""
import re
import unittest
from pathlib import Path

FINDER = Path(__file__).resolve().parent.parent / "app" / "finder"
# bewertung.js und finder-app.js sind eigenständig und nicht Teil der P0-Teilung
MODULE = [p for p in sorted(FINDER.glob("*.js")) + sorted((FINDER / "ansichten").glob("*.js"))
          if p.name not in ("bewertung.js", "finder-app.js")]
ID = r"[A-Za-z_$][\w$]*"
# Sprachmittel und Browser-Globale, die die Module ohne eigene Bindung aufrufen dürfen
GLOBAL = set("""Object Array String Number Boolean Math JSON Date Set Map WeakMap Promise Error TypeError RangeError
Symbol isFinite isNaN parseFloat parseInt encodeURIComponent decodeURIComponent URL URLSearchParams fetch setTimeout
clearTimeout requestAnimationFrame cancelAnimationFrame matchMedia getComputedStyle addEventListener removeEventListener
ResizeObserver IntersectionObserver MutationObserver queueMicrotask structuredClone RegExp
if for while switch catch return typeof function super new await""".split())


def ohne_texte(code):
    """Kommentare, Zeichenketten und Regex-Literale entfernen (grob, reicht für den Finder-Code)."""
    aus, i, n = [], 0, len(code)
    while i < n:
        c = code[i]
        if code.startswith("/*", i):
            j = code.find("*/", i + 2)
            i = n if j < 0 else j + 2
            aus.append(" ")
            continue
        if code.startswith("//", i):
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in "\"'`":
            j = i + 1
            while j < n and code[j] != c:
                j += 2 if code[j] == "\\" else 1
            aus.append('""')
            i = j + 1
            continue
        if c == "/":
            vorher = "".join(aus[-40:]).rstrip()[-1:]
            if vorher == "" or vorher in "(,=:[!&|?{};>":
                j, klasse = i + 1, False
                while j < n and (code[j] != "/" or klasse):
                    if code[j] == "\\":
                        j += 1
                    elif code[j] == "[":
                        klasse = True
                    elif code[j] == "]":
                        klasse = False
                    j += 1
                aus.append('""')
                i = j + 1
                while i < n and code[i].isalpha():
                    i += 1
                continue
        aus.append(c)
        i += 1
    return "".join(aus)


def gebundene_namen(code):
    g = set()
    for m in re.finditer(r"\bfunction\s*\*?\s*(" + ID + r")?\s*\(([^)]*)\)", code):
        if m.group(1):
            g.add(m.group(1))
        g.update(re.findall(ID, m.group(2)))
    g.update(re.findall(r"\b(?:const|let|var)\s+(" + ID + r")", code))
    for m in re.finditer(r"\b(?:const|let|var)\s*([\[{][^=]*?[\]}])\s*=", code):
        for teil in re.split(r"[,\[\]{}]", m.group(1)):
            teil = teil.split("=")[0].strip()
            if ":" in teil:
                teil = teil.split(":")[1].strip()
            teil = teil.lstrip(".")
            if re.fullmatch(ID, teil):
                g.add(teil)
    for m in re.finditer(r"\(([^()]*)\)\s*=>", code):
        g.update(re.findall(ID, m.group(1)))
    g.update(re.findall(r"(" + ID + r")\s*=>", code))
    # weitere Namen einer Deklarationsliste: „const a = …, b = x => …“
    g.update(re.findall(r"(" + ID + r")\s*=\s*(?:async\s*)?(?:function\b|\([^()]*\)\s*=>|" + ID + r"\s*=>)", code))
    g.update(re.findall(r"\bcatch\s*\(\s*(" + ID + r")", code))
    for m in re.finditer(r"\bfor\s*\(\s*(?:const|let|var)\s*(?:(" + ID + r")|\[([^\]]*)\])", code):
        if m.group(1):
            g.add(m.group(1))
        if m.group(2):
            g.update(re.findall(ID, m.group(2)))
    g.update(re.findall(r"\bclass\s+(" + ID + r")", code))
    return g


def freie_aufrufe(text):
    code = ohne_texte(text)
    aufrufe = set(re.findall(r"(?<![\w$.])(" + ID + r")\s*\(", code))
    return sorted(a for a in aufrufe if a not in gebundene_namen(code) and a not in GLOBAL)


class FinderModuleBinden(unittest.TestCase):
    def test_module_vorhanden(self):
        self.assertGreaterEqual(len(MODULE), 10)

    def test_keine_freien_aufrufe(self):
        for datei in MODULE:
            with self.subTest(datei=datei.name):
                self.assertEqual(freie_aufrufe(datei.read_text(encoding="utf-8")), [],
                                 f"{datei.name} ruft Namen auf, die es nicht bindet")

    def test_ruf_namen_haben_anbieter(self):
        angeboten, gerufen = set(), {}
        for datei in MODULE:
            code = datei.read_text(encoding="utf-8")
            for m in re.finditer(r"Object\.assign\(F,\s*\{([^}]*)\}\)", code):
                angeboten.update(t.split(":")[0].strip() for t in m.group(1).split(",") if t.strip())
            angeboten.update(re.findall(r"\bF\.(" + ID + r")\s*=", code))
            for name in re.findall(r"F\.ruf\(\s*\"(" + ID + r")\"\s*\)", code):
                gerufen.setdefault(name, datei.name)
        self.assertTrue(gerufen)
        fehlend = {n: d for n, d in gerufen.items() if n not in angeboten}
        self.assertEqual(fehlend, {}, "F.ruf-Namen ohne Modul, das sie bereitstellt")

    def test_probe_erkennt_fehlende_bindung(self):
        # Gegenproben aus dem Befund (grundlage.js ohne setze, karten.js ohne notenblatt) und ein Fall darüber hinaus
        grundlage = (FINDER / "grundlage.js").read_text(encoding="utf-8")
        self.assertIn("setze", freie_aufrufe(re.sub(r"const setze = F\.ruf\(\"setze\"\);", "", grundlage)))
        karten = (FINDER / "ansichten" / "karten.js").read_text(encoding="utf-8")
        self.assertIn("notenblatt", freie_aufrufe(re.sub(r"const notenblatt = F\.ruf\(\"notenblatt\"\);", "", karten)))
        self.assertEqual(freie_aufrufe("const a = 1, b = x => x; b(a); /* c() */ const t = \"d()\";"), [])
        self.assertEqual(freie_aufrufe("function f(x) { return x(1) + g(2); }"), ["g"])


if __name__ == "__main__":
    unittest.main()
