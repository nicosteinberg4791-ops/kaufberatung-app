"""Seitenzustand wie im Browser (Folgeaufgabe aus Codex n3, Klasse N1-02): Shopabfrage (auswerten_seite) und
Datenpflege (eigenes_angebot) lesen den Seitenzustand von Galaxus (__NEXT_DATA__) und Saturn/MediaMarkt
(__PRELOADED_STATE__) nur, wenn die HTML-Zerlegung nach WHATWG-Tokenizer das Zustandsskript als echtes Skript
liefert. Seiten aus tests/vorlagen/ (gekürzte echte Seiten); die Einschübe bilden Formen der echten Seiten vom
10.12.2026 nach (React-Streaming-Vorlage, SVG mit title, in ein SVG-Attribut geschnittener Stilblock)."""
import os
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeuge"))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeuge", "datenpflege"))
import shopabfrage as sa  # noqa: E402
import abruf  # noqa: E402

QUELLEN = {q["id"]: q for q in sa.lade(sa.QUELLEN)["quellen"]}
MODELLE = {m["id"]: m for m in sa.lade(sa.MODELLE)["modelle"]}
GX_URL = "https://www.galaxus.de/de/s2/product/testprodukt-37855289"
SA_URL = "https://www.saturn.de/de/product/_testprodukt-2925590.html"


def vorlage(name):
    with open(os.path.join(HIER, "vorlagen", name), encoding="utf-8") as f:
        return f.read()


class Seiten:
    """Galaxus- und Saturn-Vorlage mit Einschub direkt vor bzw. nach dem Zustandsskript."""
    GX_ANKER = '<script id="__NEXT_DATA__"'
    SA_ANKER = "<script>window.__PRELOADED_STATE__"

    @staticmethod
    def einschub(name, anker, davor="", danach=""):
        t = vorlage(name)
        i = t.index(anker)
        k = t.index("</script>", i) + len("</script>")
        return t[:i] + davor + t[i:k] + danach + t[k:]

    def gx(self, davor="", danach=""):
        return self.einschub("galaxus_ninja.html", self.GX_ANKER, davor, danach)

    def sat(self, davor="", danach=""):
        return self.einschub("saturn_ninja.html", self.SA_ANKER, davor, danach)

    # Ergebnis je Verbraucher: Shopabfrage (gültige Angebote) und Datenpflege (Hinweis zum eigenen Angebot)
    def shop_gx(self, text):
        m = dict(MODELLE["af_ninja_af500"], eans=["0622356270366"])
        return [(a["haendler"], a["preis"]) for a in sa.auswerten_seite(text, m, QUELLEN["galaxus"], "L", "Z")[0]]

    def shop_sat(self, text):
        return [(a["haendler"], a["preis"])
                for a in sa.auswerten_seite(text, MODELLE["af_ninja_af500"], QUELLEN["saturn"], "L", "Z")[0]]

    def pflege_gx(self, text):
        return abruf.eigenes_angebot(text, GX_URL)["galaxus_eigenes_angebot"]

    def pflege_sat(self, text):
        return abruf.eigenes_angebot(text, SA_URL)["saturn_eigenes_angebot"]

    def nachweis_gx(self, text):
        self.assertEqual(self.shop_gx(text), [("Galaxus", 202.54)])
        self.assertTrue(self.pflege_gx(text)["als_preis_nutzbar"])

    def nachweis_sat(self, text):
        self.assertEqual(self.shop_sat(text), [("Saturn", 219.99)])
        self.assertTrue(self.pflege_sat(text)["als_preis_nutzbar"])

    def kein_nachweis_gx(self, text):
        self.assertEqual(self.shop_gx(text), [])
        self.assertIsNone(self.pflege_gx(text))

    def kein_nachweis_sat(self, text):
        self.assertEqual(self.shop_sat(text), [])
        self.assertIsNone(self.pflege_sat(text))


class EchteSeitenformen(Seiten, unittest.TestCase):
    """Formen der echten Seiten vor dem Zustandsskript: Der Browser liest das Skript, also gilt der Nachweis."""
    FORMEN = (
        ("leere Streaming-Vorlage (Saturn)", '<div><!--$?--><template id="B:0"></template><!--/$--></div>'),
        ("SVG mit title (Galaxus)", '<svg fill="none" viewBox="0 0 65 80"><title>Galaxus</title><path fill="#000" '
                                    'd="M1 1z"></path><defs><clipPath id="a"><path d="M0 0h1v1H0z"/></clipPath></defs>'
                                    '<g><line x1="0" y1="0" x2="1" y2="1"></line></g></svg>'),
        ("Stilblock im SVG-Attribut (Saturn)",
         '<span><svg width="24" viewBox="0 0 24 24"><g fill="#4A4A4A"><path d="M13.5 2.1a10 10 0 0 0 1.7<style '
         'data-styled="true" data-styled-version="5.3.6">.a{margin:0}/*!sc*/\ndata-styled.g1[id="sc-1"]{content:"a,"}'
         '/*!sc*/</style>86.9 10 10 0 0 0-7.3-14.3"></path><path d="M6 4z"></path></g></svg></span>'),
        ("noscript leer (Galaxus)", '<noscript data-n-css="x"></noscript>'),
    )

    def test_echte_formen_galaxus(self):
        self.nachweis_gx(self.gx())   # Gegenprobe: Vorlage selbst
        for name, davor in self.FORMEN:
            with self.subTest(name=name):
                self.nachweis_gx(self.gx(davor))

    def test_echte_formen_saturn(self):
        self.nachweis_sat(self.sat())
        for name, davor in self.FORMEN:
            with self.subTest(name=name):
                self.nachweis_sat(self.sat(davor))


class FalscherNachweis(Seiten, unittest.TestCase):
    """Der Browser liest das Zustandsskript NICHT als Skript (Text, Kommentar, inerte Vorlage): kein Nachweis."""
    # (Name, davor, danach): das Zustandsskript steht zwischen beiden
    FAELLE = (
        ("Codex n3: Stil im Attribut, Kommentar <!-->, Vorlage", '<p title="<style>"><!--><template/>--></style>', ""),
        ("SVG-Stil mit Kommentar", "<svg><style><!--</style></svg>", "-->"),
        ("SVG-title mit textarea", "<svg><title><textarea></title></svg>", "</textarea>"),
        ("SVG-CDATA", "<svg><![CDATA[</svg>", "]]></svg>"),
        ("Skript in Vorlage mit </template> im Text", '<template><script>"</template>"</script>', "</template>"),
        ("Skript doppelt maskiert", "<script><!--<script></script>", "--></script>"),
    )

    def test_galaxus(self):
        for name, davor, danach in self.FAELLE:
            with self.subTest(name=name):
                self.kein_nachweis_gx(self.gx(davor, danach))

    def test_saturn(self):
        for name, davor, danach in self.FAELLE:
            with self.subTest(name=name):
                self.kein_nachweis_sat(self.sat(davor, danach))

    def test_galaxus_id_als_zeichenreferenz(self):
        # Next.js liest document.getElementById("__NEXT_DATA__"): ein früheres Element mit dieser id (als
        # Zeichenreferenz geschrieben) wäre der gelesene Zustand
        self.kein_nachweis_gx(self.gx('<div id="&#95;_NEXT_DATA__">{}</div>'))
        self.kein_nachweis_gx(self.gx('<div id="__NEXT&lowbar;DATA__"></div>'))


class Positivliste(Seiten, unittest.TestCase):
    """Formen außerhalb der Positivliste ergeben keinen Nachweis (Zerlegung dort nicht nachgebaut)."""
    FAELLE = (
        ("SVG foreignObject mit textarea", "<svg><foreignObject><textarea>", "</textarea></foreignObject></svg>"),
        ("SVG-title mit Element", "<svg><title><b>x</b></title></svg>", ""),
        ("SVG-title mit HTML-title (RCDATA)", "<svg><title><title>", "</title></title></svg>"),
        ("MathML", "<math><mi><textarea>", "</textarea></mi></math>"),
        ("select", "<select><style>", "</style></select>"),
        ("plaintext danach egal, davor nicht", "<plaintext>", ""),
        ("End-Tag im SVG ohne sicheres Ergebnis", "<div><svg><g></div>", ""),
        ("NUL", "<p>\x00</p>", ""),
    )

    def test_galaxus(self):
        for name, davor, danach in self.FAELLE:
            with self.subTest(name=name):
                self.kein_nachweis_gx(self.gx(davor, danach))

    def test_saturn(self):
        for name, davor, danach in self.FAELLE:
            with self.subTest(name=name):
                self.kein_nachweis_sat(self.sat(davor, danach))

    def test_saturn_skript_nicht_ausfuehrbar(self):
        for attr in (" nomodule", ' language="vbscript"', ' type="text/x-template"', ' data-x="1"'):
            with self.subTest(attr=attr):
                t = vorlage("saturn_ninja.html").replace("<script>window.__PRELOADED_STATE__",
                                                         "<script%s>window.__PRELOADED_STATE__" % attr)
                self.kein_nachweis_sat(t)
        self.nachweis_sat(vorlage("saturn_ninja.html").replace(   # Gegenprobe: nonce und JavaScript-Typ
            "<script>window.__PRELOADED_STATE__", '<script nonce="n" type="text/javascript">window.__PRELOADED_STATE__'))


class Zerlegung(unittest.TestCase):
    """browser_skripte direkt: Formen aus dem Vergleichslauf gegen Chromium (eingebauter Browser, 10.12.2026: 794 von
    794 sicher zerlegten Dokumenten mit denselben Skripten wie im Browser); Dateiende im End-Tag nach der Norm."""
    FAELLE = (
        ("<!-- x --!<script>A</script>-->", []),
        ("<!--><script>A</script>", ["A"]),
        ("<!-- --!><script>A</script>", ["A"]),
        ("<!--<!----><script>A</script>", ["A"]),
        ("<script><!--<script></script>--></script><script>B</script>", ["<!--<script></script>-->", "B"]),
        ("<script><!--<script>a</script>b</script>", ["<!--<script>a</script>b"]),
        ("<script>x</script a='</script>'>", ["x"]),
        ("<script/>S</script>", ["S"]),
        ("<p title='</script>'><script>A</script>", ["A"]),
        ("<textarea/><script>A</script></textarea>", []),
        ("<style>a</stylex><script>A</script></style>", []),
        ("<noscript><script>N</script></noscript>", []),
        ("<svg><title><!--</title>--></title></svg><script>A</script>", ["A"]),
        ("<span><svg><path></style></path></svg></span><script>A</script>", ["A"]),
        ('<svg><path d="1<style>x</style>2"></path></svg><script>A</script>', ["A"]),
        ("<svg><![CDATA[</svg><script>A</script>]]></svg><script>B</script>", ["B"]),
        ("<script>a</script", []),
        ("<script>a</script ", []),
    )

    def test_wie_im_browser(self):
        for doc, soll in self.FAELLE:
            with self.subTest(doc=doc):
                self.assertEqual([s["inhalt"] for s in sa.browser_skripte(doc)], soll)

    def test_unsicher(self):
        for doc in ("<template><!--</template>--><script>A</script>", "<svg><title><b>x</b></title></svg>",
                    "<math></math>", "<svg><foreignObject></foreignObject></svg>", "<template><p></p></template>"):
            with self.subTest(doc=doc):
                with self.assertRaises(sa._Unsicher):
                    sa.browser_skripte(doc)


if __name__ == "__main__":
    unittest.main()
