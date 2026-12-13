# -*- coding: utf-8 -*-
"""Tests Preis-Erneuerer Stufe 1 (D36, werkzeuge/preis_erneuern.py). Ohne Netz: Abrufe über eine Attrappe, Uhr und
Schlaf simuliert. Seiten aus tests/vorlagen/ (gekürzte echte Seiten, siehe test_shopabfrage.py)."""
import json
import os
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "werkzeuge"))
import preis_erneuern as pe  # noqa: E402
import shopabfrage as sa  # noqa: E402
import datenbank as db  # noqa: E402

QUELLEN = pe.quellen_je_domain(sa.lade(sa.QUELLEN)["quellen"])
ROBOTS = "User-agent: *\nDisallow: /de/search\nDisallow: /*-geheim\n"
NINJA = "0622356270373"


def vorlage(name):
    with open(os.path.join(HIER, "vorlagen", name), encoding="utf-8") as f:
        return f.read()


def job(vid, domain, url, basis, eans, haendler=None):
    return {"id": vid, "domain": domain, "url": url, "basis": basis, "eans": eans,
            "haendler": haendler or QUELLEN[domain]["name"]}


class Uhr:
    """Simulierte Zeit: schlafen() rückt die Uhr vor; jeder Abruf dauert 1 s."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def schlafen(self, s):
        assert s > 0
        self.t += s


class Netz:
    """Abruf-Attrappe: {url: text | Exception}; robots.txt je Domain wie ROBOTS, falls nicht angegeben."""

    def __init__(self, uhr, seiten):
        self.uhr, self.seiten, self.aufrufe = uhr, seiten, []

    def __call__(self, url, vor_versuch=None):
        x = self.seiten.get(url, ROBOTS if url.endswith("/robots.txt") else sa.NichtAbrufbar("HTTP 404"))
        # Wiederholt(x): erster Request 5xx, Wiederholung wie shopabfrage.abrufen (zwei Requests, je vor_versuch)
        versuche = 2 if isinstance(x, Wiederholt) else 1
        for _ in range(versuche):
            if vor_versuch is not None:
                vor_versuch()
            self.aufrufe.append((url, self.uhr()))
            self.uhr.t += 1
        x = x.ergebnis if isinstance(x, Wiederholt) else x
        if isinstance(x, Exception):
            raise x
        return x


class Wiederholt:
    def __init__(self, ergebnis):
        self.ergebnis = ergebnis


def laufen(jobs, seiten, **kw):
    uhr = Uhr()
    netz = Netz(uhr, seiten)
    erg, abrufe, gesperrt = pe.lauf(jobs, QUELLEN, holen=netz, uhr=uhr, schlafen=uhr.schlafen, **kw)
    return erg, abrufe, gesperrt, netz


def domain_von(url):
    return url.split("/")[2]


AL = "https://www.alternate.de/p/"
SA = "https://www.saturn.de/de/product/_x-"


class Bewerten(unittest.TestCase):
    def test_erneuert_bestaetigt_korridor(self):
        j = job("v", "www.saturn.de", SA + "1.html", 200.0, [NINJA])
        st, preis, grund, _ = pe.bewerten(vorlage("saturn_ninja.html"), j, QUELLEN["www.saturn.de"])
        self.assertEqual((st, preis), ("erneuert", 219.99))
        st, preis, _, _ = pe.bewerten(vorlage("saturn_ninja.html"), dict(j, basis=219.99), QUELLEN["www.saturn.de"])
        self.assertEqual((st, preis), ("bestaetigt", 219.99))
        # Korridor 0,5–1,5 × Datenpflege-Preis: 219,99 > 1,5 × 140 = 210 → verworfen, kein Preis
        st, preis, grund, _ = pe.bewerten(vorlage("saturn_ninja.html"), dict(j, basis=140.0), QUELLEN["www.saturn.de"])
        self.assertEqual((st, preis), ("verworfen", None))
        self.assertIn("Korridor", grund)
        # Grenzen gehören dazu: 219,99 = 1,5 × 146,66 (gerundet knapp darunter) und 0,5 × 439,98
        self.assertEqual(pe.bewerten(vorlage("saturn_ninja.html"), dict(j, basis=439.98), QUELLEN["www.saturn.de"])[0], "erneuert")
        self.assertEqual(pe.bewerten(vorlage("saturn_ninja.html"), dict(j, basis=440.0), QUELLEN["www.saturn.de"])[0], "verworfen")

    def test_ean_pflicht(self):
        j = job("v", "www.proshop.de", "https://www.proshop.de/x/1", 170.0, ["3838782424984"])
        st, preis, grund, _ = pe.bewerten(vorlage("proshop_ninja.html"), j, QUELLEN["www.proshop.de"])
        self.assertEqual((st, preis), ("verworfen", None))
        self.assertIn("EAN passt nicht", grund)
        st, preis, _, _ = pe.bewerten(vorlage("proshop_ninja.html"), dict(j, eans=[NINJA]), QUELLEN["www.proshop.de"])
        self.assertEqual((st, preis), ("erneuert", 174.05))

    def test_galaxus_eigenangebot(self):
        j = job("v", "www.galaxus.de", "https://www.galaxus.de/de/s2/product/x-37855289", 200.0, ["0622356270366"])
        self.assertEqual(pe.bewerten(vorlage("galaxus_ninja.html"), j, QUELLEN["www.galaxus.de"])[:2], ("erneuert", 202.54))
        t = vorlage("galaxus_ninja.html").replace('"shopOfferType":"RETAIL"', '"shopOfferType":"MARKETPLACE"')
        self.assertEqual(pe.bewerten(t, j, QUELLEN["www.galaxus.de"])[0], "entfaellt")

    def test_marktplatz_entfaellt(self):
        """Saturn S26 Ultra: einziges Angebot zur EAN ist laut Seitenzustand Marktplatz → entfällt (E5 b)."""
        j = job("v", "www.saturn.de", SA + "2.html", 1100.0, ["5715328322677"])
        st, preis, grund, _ = pe.bewerten(vorlage("saturn_s26.html"), j, QUELLEN["www.saturn.de"])
        self.assertEqual((st, preis), ("entfaellt", None))

    def test_ausverkauft_entfaellt_unklar_bleibt(self):
        j = job("v", "www.alternate.de", AL + "1", 1500.0, ["8806096835395"])
        t = vorlage("alternate_lg65.html")
        self.assertEqual(t.count('"availability": "InStock"'), 1)
        self.assertEqual(pe.bewerten(t, j, QUELLEN["www.alternate.de"])[0], "erneuert")
        for wert, soll in (("OutOfStock", "entfaellt"), ("SoldOut", "entfaellt"), ("Discontinued", "entfaellt"),
                           ("https://schema.org/OutOfStock", "entfaellt"),
                           ("LimitedAvailability", "verworfen"), ("OnlineOnly", "verworfen"), ("", "verworfen")):
            with self.subTest(wert=wert):
                self.assertEqual(pe.bewerten(t.replace('"availability": "InStock"', f'"availability": "{wert}"'), j,
                                             QUELLEN["www.alternate.de"])[0], soll)
        # Gebraucht ist eindeutig keine Neuware beim Shop → entfällt
        self.assertEqual(pe.bewerten(t.replace('"itemCondition": "NewCondition"', '"itemCondition": "UsedCondition"'),
                                     j, QUELLEN["www.alternate.de"])[0], "entfaellt")
        # Fremder Verkäufername ist unklar (könnte Schreibweise sein) → verworfen, nicht ausblenden
        self.assertIn('"name": "ALTERNATE GmbH"', t)
        self.assertEqual(pe.bewerten(t.replace('"name": "ALTERNATE GmbH"', '"name": "Irgendwer"'), j,
                                     QUELLEN["www.alternate.de"])[0], "verworfen")

    def test_ausverkauft_neben_unklarem_bleibt(self):
        """Ein Angebot ausverkauft, ein anderes unklar (Preis außerhalb Korridor) → verworfen, nicht entfällt."""
        seite = ('<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":['
                 '{"@type":"Offer","price":"100","priceCurrency":"EUR","availability":"https://schema.org/OutOfStock",'
                 '"seller":{"name":"ALTERNATE"}},'
                 '{"@type":"Offer","price":"999","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
                 '"seller":{"name":"ALTERNATE"}}]}</script>') % NINJA
        j = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA])
        self.assertEqual(pe.bewerten(seite, j, QUELLEN["www.alternate.de"])[0], "verworfen")
        nur_weg = seite.replace('"999"', '"100"').replace("schema.org/InStock", "schema.org/OutOfStock")
        self.assertEqual(pe.bewerten(nur_weg, j, QUELLEN["www.alternate.de"])[0], "entfaellt")

    def test_mehrdeutig(self):
        seite = ('<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":['
                 '{"@type":"Offer","price":"100","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
                 '"seller":{"name":"ALTERNATE"}},'
                 '{"@type":"Offer","price":"%s","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
                 '"seller":{"name":"ALTERNATE"}}]}</script>')
        j = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA])
        st, preis, grund, _ = pe.bewerten(seite % (NINJA, "110"), j, QUELLEN["www.alternate.de"])
        self.assertEqual((st, preis), ("verworfen", None))
        self.assertIn("mehrdeutig", grund)
        self.assertEqual(pe.bewerten(seite % (NINJA, "100"), j, QUELLEN["www.alternate.de"])[:2], ("bestaetigt", 100.0))

    def test_ohne_jsonld(self):
        j = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA])
        self.assertEqual(pe.bewerten("<html><body>leer</body></html>", j, QUELLEN["www.alternate.de"])[0], "verworfen")

    def test_d36_03_entfall_nur_mit_merkmal(self):
        """Entfällt nur bei belegtem Merkmal; unbekannter Zustand oder Angebotstyp bleibt unklar (verworfen)."""
        j = job("v", "www.alternate.de", AL + "1", 1500.0, ["8806096835395"])
        t = vorlage("alternate_lg65.html")
        neu = '"itemCondition": "NewCondition"'
        self.assertIn(neu, t)
        for wert, soll in (("UnknownCondition", "verworfen"), ("Zustand", "verworfen"), ("NewConditionX", "verworfen"),
                           ("UsedCondition", "entfaellt"), ("https://schema.org/RefurbishedCondition", "entfaellt"),
                           ("DamagedCondition", "entfaellt")):
            with self.subTest(zustand=wert):
                self.assertEqual(pe.bewerten(t.replace(neu, f'"itemCondition": "{wert}"'), j,
                                             QUELLEN["www.alternate.de"])[0], soll)
        for wert in ("PreOrder", "PreSale", "BackOrder", "InStoreOnly"):   # Besitzerentscheidung 03.12.2026
            with self.subTest(lieferbar=wert):
                self.assertEqual(pe.bewerten(t.replace('"availability": "InStock"', f'"availability": "{wert}"'), j,
                                             QUELLEN["www.alternate.de"])[0], "entfaellt")
        g = job("v", "www.galaxus.de", "https://www.galaxus.de/de/s2/product/x-37855289", 200.0, ["0622356270366"])
        gt = vorlage("galaxus_ninja.html")
        # N1-05: REFURBISHED ohne belegten Shop-Verkäufer (Galaxus-JSON-LD nennt keinen) ist unklar, nicht „entfällt“
        for typ, soll in (("MARKETPLACE", "entfaellt"), ("REFURBISHED", "verworfen"), ("SONDERFALL", "verworfen")):
            with self.subTest(typ=typ):
                self.assertEqual(pe.bewerten(gt.replace('"shopOfferType":"RETAIL"', f'"shopOfferType":"{typ}"'), g,
                                             QUELLEN["www.galaxus.de"])[0], soll)

    def test_d36_04_gueltig_neben_ungeklaert(self):
        seite = ('<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":['
                 '{"@type":"Offer","price":"110","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
                 '"seller":{"name":"ALTERNATE"}},'
                 '{"@type":"Offer","price":"%s","priceCurrency":"%s","availability":"https://schema.org/%s",'
                 '"seller":{"name":"ALTERNATE"}}]}</script>')
        j = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA])
        q = QUELLEN["www.alternate.de"]
        for preis, cur, verf in (("999", "EUR", "InStock"), ("110", "USD", "InStock"), ("110", "EUR", "LimitedAvailability")):
            with self.subTest(preis=preis, cur=cur, verf=verf):
                st, p, grund, _ = pe.bewerten(seite % (NINJA, preis, cur, verf), j, q)
                self.assertEqual((st, p), ("verworfen", None))
                self.assertIn("mehrdeutig", grund)
        # Daneben ein eindeutig weggefallenes Angebot (ausverkauft) stört nicht
        self.assertEqual(pe.bewerten(seite % (NINJA, "120", "EUR", "OutOfStock"), j, q)[:2], ("erneuert", 110.0))
        # Angebot einer anderen EAN (Zubehör) zählt nicht als ungeklärt
        anderes = seite.replace('{"@type":"Product","gtin13":"%s","offers":[', '[{"@type":"Product","gtin13":"%s","offers":[', 1)
        anderes = anderes.replace("]}</script>", ']},{"@type":"Product","gtin13":"4006381333931","offers":'
                                  '{"@type":"Offer","price":"5","priceCurrency":"EUR"}}]</script>')
        self.assertEqual(pe.bewerten(anderes % (NINJA, "120", "EUR", "OutOfStock"), j, q)[:2], ("erneuert", 110.0))

    def test_d34_01_galaxus_nachweis_pflicht(self):
        """Ein Verkäufername im JSON-LD ersetzt den RETAIL-Nachweis im Seitenzustand nie."""
        g = job("v", "www.galaxus.de", "https://www.galaxus.de/de/s2/product/x-37855289", 200.0, ["0622356270366"])
        q = QUELLEN["www.galaxus.de"]
        t = vorlage("galaxus_ninja.html")
        ohne = t[:t.index('<script id="__NEXT_DATA__"')] + "</body></html>"
        mit_name = '"availability": "InStock", "seller": {"@type": "Organization", "name": "%s"},'
        self.assertIn('"availability": "InStock",', t)
        for name in ("Galaxus", "Galaxus Deutschland GmbH"):
            with self.subTest(name=name):
                self.assertEqual(pe.bewerten(ohne.replace('"availability": "InStock",', mit_name % name), g, q)[0],
                                 "verworfen")
                self.assertEqual(pe.bewerten(t.replace('"availability": "InStock",', mit_name % name), g, q)[:2],
                                 ("erneuert", 202.54))
        # fremder Name trotz RETAIL im Seitenzustand → verworfen (Widerspruch)
        self.assertEqual(pe.bewerten(t.replace('"availability": "InStock",', mit_name % "Fremdhandel"), g, q)[0],
                         "verworfen")
        self.assertEqual(pe.bewerten(ohne, g, q)[0], "verworfen")


class NachpruefungR2(unittest.TestCase):
    """Codex r2 (03.12.2026): Restfälle der Klassen D36-03, D36-04, D34-01, R2-01, D34-02."""
    G = job("v", "www.galaxus.de", "https://www.galaxus.de/de/s2/product/x-37855289", 200.0, ["0622356270366"])
    GX = "https://www.galaxus.de/de/s2/product/testprodukt-37855289"

    def test_d36_03_fremder_namensraum(self):
        j = job("v", "www.alternate.de", AL + "1", 1500.0, ["8806096835395"])
        t, q = vorlage("alternate_lg65.html"), QUELLEN["www.alternate.de"]
        neu, da = '"itemCondition": "NewCondition"', '"availability": "InStock"'
        for feld, alt, wert, soll in (
                ("z", neu, "https://example.org/UsedCondition", "verworfen"),
                ("z", neu, "https://example.org/NewCondition", "verworfen"),
                ("z", neu, "urn:x/RefurbishedCondition", "verworfen"),
                ("z", neu, "http://schema.org/UsedCondition", "entfaellt"),
                ("l", da, "https://example.org/OutOfStock", "verworfen"),
                ("l", da, "https://example.org/InStock", "verworfen"),
                ("l", da, "https://schema.org/OutOfStock", "entfaellt"),
                ("l", da, "http://schema.org/InStock", "erneuert")):
            with self.subTest(wert=wert):
                name = "itemCondition" if feld == "z" else "availability"
                self.assertEqual(pe.bewerten(t.replace(alt, f'"{name}": "{wert}"'), j, q)[0], soll)

    def test_d36_04_unaufgeloester_verweis(self):
        seite = ('<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":%s}</script>')
        gut = ('{"@type":"Offer","price":"110","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
               '"seller":{"name":"ALTERNATE"}}')
        j, q = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA]), QUELLEN["www.alternate.de"]
        for offers in ('{"@type":"AggregateOffer","offers":[%s,"https://www.alternate.de/#offer2"]}' % gut,
                       '{"@type":"AggregateOffer","offers":[%s,7]}' % gut,
                       '[%s,"#offer2"]' % gut,
                       '[%s,[%s]]' % (gut, gut)):
            with self.subTest(offers=offers[-40:]):
                st, p, grund, _ = pe.bewerten(seite % (NINJA, offers), j, q)
                self.assertEqual((st, p), ("verworfen", None))
                self.assertIn("kein Preis", grund)   # N1-03: die ganze Angebotsform ist ungeklärt
        # Gegenprobe: nur auflösbare Angebote
        self.assertEqual(pe.bewerten(seite % (NINJA, '{"@type":"AggregateOffer","offers":[%s]}' % gut), j, q)[:2],
                         ("erneuert", 110.0))
        self.assertEqual(pe.bewerten(seite % (NINJA, "null"), j, q)[0], "verworfen")

    def test_d34_01_seitenzustand_nur_echtes_skript(self):
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        tag = '<script id="__NEXT_DATA__" type="application/json" nonce="t" crossorigin="anonymous">'
        self.assertEqual(t.count(tag), 1)
        i = t.index(tag)
        j = t.index("</script>", i) + len("</script>")
        skript = t[i:j]
        for name, neu in (("Kommentar", "<!--" + skript + "-->"),
                          ("template", "<template>" + skript + "</template>"),
                          ("noscript", "<noscript>" + skript + "</noscript>"),
                          ("data-id", skript.replace('id="__NEXT_DATA__"', 'data-id="__NEXT_DATA__"', 1)),
                          ("id gross", skript.replace('id="__NEXT_DATA__"', 'ID="__next_data__"', 1)),
                          ("type", skript.replace('type="application/json"', 'type="text/json"', 1)),
                          ("ungeschlossen", skript[:-len("</script>")])):
            with self.subTest(name=name):
                seite = t[:i] + neu + (t[j:] if name != "ungeschlossen" else "")
                self.assertEqual(pe.bewerten(seite, self.G, q)[0], "verworfen")
        # zusätzliches fremd deklariertes Skript neben dem echten → kein Nachweis
        self.assertEqual(pe.bewerten(t[:i] + '<script data-x="__NEXT_DATA__">1</script>' + t[i:], self.G, q)[0],
                         "verworfen")
        # R3-02 (Neuansatz): jede weitere Fundstelle im Rohtext, auch auskommentiert, verwirft den Nachweis
        self.assertEqual(pe.bewerten(t[:i] + "<!--" + skript + "-->" + t[i:], self.G, q)[0], "verworfen")
        self.assertEqual(pe.bewerten(t, self.G, q)[:2], ("erneuert", 202.54))   # Gegenprobe: echte Seite

    def test_r2_01_alle_verkaeufer(self):
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        alt = '"availability": "InStock",'
        mehrere = '"availability": "InStock", "seller": [{"name": "Galaxus"}, {"name": "%s"}],'
        self.assertEqual(pe.bewerten(t.replace(alt, mehrere % "Fremd"), self.G, q)[0], "verworfen")
        self.assertEqual(pe.bewerten(t.replace(alt, mehrere % "Galaxus"), self.G, q)[:2], ("erneuert", 202.54))
        seite = ('<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":{"@type":"Offer",'
                 '"price":"110","priceCurrency":"EUR","availability":"https://schema.org/InStock","seller":%s}}</script>')
        j, qa = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA]), QUELLEN["www.alternate.de"]
        for seller, soll in (('[{"name":"ALTERNATE"},{"name":"Fremd"}]', "verworfen"),
                             ('[{"name":"ALTERNATE"},"Fremd"]', "verworfen"),
                             ('[{"name":"ALTERNATE"}]', "erneuert"),
                             ('[{"name":"ALTERNATE"},{"name":"alternate"}]', "erneuert")):
            with self.subTest(seller=seller):
                self.assertEqual(pe.bewerten(seite % (NINJA, seller), j, qa)[0], soll)

    def test_d34_02_datenpflege_unaufgeloest(self):
        import abruf
        t = vorlage("galaxus_ninja.html")
        alt = '"offers": {"@type": "Offer"'
        self.assertEqual(t.count(alt), 1)
        k = t.index(alt) + len('"offers": ')
        e = t.index("}}}</script>", k) + 2   # Ende des Offer-Objekts
        offer = t[k:e]
        neu = t[:k] + '{"@type": "AggregateOffer", "offers": [%s, "#offer2"]}' % offer + t[e:]
        h = abruf.eigenes_angebot(neu, self.GX)["galaxus_eigenes_angebot"]
        self.assertFalse(h["als_preis_nutzbar"], h)
        self.assertTrue(h["gruende"])
        gut = t[:k] + '{"@type": "AggregateOffer", "offers": [%s]}' % offer + t[e:]
        self.assertTrue(abruf.eigenes_angebot(gut, self.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"])


class NachpruefungR3(unittest.TestCase):
    """Codex r3 (03.12.2026), Neuansatz: Positivliste der Angebotsformen (R3-03/04), Verkäufer vor Entfall (R3-05),
    Seitenzustand per Rohtext (R3-02). R3-01 (Abruf) in test_shopabfrage.D36Abruf."""
    G = NachpruefungR2.G
    SEITE = '<script type="application/ld+json">{"@type":"Product","gtin13":"%s","offers":%s}</script>'
    GUT = ('{"@type":"Offer","price":"110","priceCurrency":"EUR","availability":"https://schema.org/InStock",'
           '"seller":{"name":"ALTERNATE"}}')

    def alt(self, offers):
        j, q = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA]), QUELLEN["www.alternate.de"]
        return pe.bewerten(self.SEITE % (NINJA, offers), j, q)

    def test_r3_03_positivliste_angebotsformen(self):
        preisfuehrend = self.GUT.replace('"@type":"Offer"', '"@type":"AggregateOffer"')[:-1]
        for name, offers in (
                ("verschachtelt", '{"@type":"AggregateOffer","offers":[%s,"#offer2"]}]}'
                 % (preisfuehrend + ',"offers":[' + self.GUT)),
                ("inneres Aggregat", '{"@type":"AggregateOffer","offers":[%s,"offers":["#offer2"]}]}' % preisfuehrend),
                ("offers false", preisfuehrend + ',"offers":false}'),
                ("offers 0", preisfuehrend + ',"offers":0}'),
                ("offers leer", preisfuehrend + ',"offers":[]}'),
                ("Aggregat mit Preis", '{"@type":"AggregateOffer","price":"110","offers":[%s]}' % self.GUT),
                ("Offer mit offers", self.GUT[:-1] + ',"offers":"#x"}'),
                ("fremder Namensraum", self.GUT.replace('"Offer"', '"https://example.org/Offer"')),
                ("Typliste", self.GUT.replace('"Offer"', '["Offer","Product"]')),
                ("ohne Typ", self.GUT.replace('"@type":"Offer",', ''))):
            with self.subTest(name=name):
                self.assertEqual(self.alt(offers)[:2], ("verworfen", None))
        # Gegenproben: zugelassene Formen
        for offers in (self.GUT, "[%s]" % self.GUT, self.GUT.replace('"Offer"', '"http://schema.org/Offer"'),
                       '{"@type":"AggregateOffer","lowPrice":"110","highPrice":"110","offerCount":1,'
                       '"priceCurrency":"EUR","offers":[%s]}' % self.GUT,
                       '{"@type":"https://schema.org/AggregateOffer","offers":%s}' % self.GUT):
            with self.subTest(gegenprobe=offers[:60]):
                self.assertEqual(self.alt(offers)[:2], ("erneuert", 110.0))

    def test_r3_03_datenpflege_verschachtelt(self):
        import abruf
        t = vorlage("galaxus_ninja.html")
        k = t.index('"offers": {"@type": "Offer"') + len('"offers": ')
        e = t.index("}}}</script>", k) + 2
        offer = t[k:e]
        innen = offer.replace('"@type": "Offer"', '"@type": "AggregateOffer"', 1)[:-1] + ', "offers": ["#o2"]}'
        neu = t[:k] + '{"@type": "AggregateOffer", "offers": [%s]}' % innen + t[e:]
        self.assertFalse(abruf.eigenes_angebot(neu, NachpruefungR2.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"])

    def test_r3_04_verkaeufer_am_aggregat(self):
        for verk in ("Fremd", "ALTERNATE"):   # jeder Verkäufer am Aggregat macht es ungeklärt
            with self.subTest(verk=verk):
                offers = '{"@type":"AggregateOffer","seller":{"name":"%s"},"offers":[%s]}' % (verk, self.GUT)
                self.assertEqual(self.alt(offers)[:2], ("verworfen", None))

    def test_r3_05_verkaeufer_vor_entfall(self):
        aus = self.GUT.replace("InStock", "OutOfStock")
        gebraucht = self.GUT[:-1] + ',"itemCondition":"https://schema.org/UsedCondition"}'
        for name, offers in (
                ("zwei Verkäufer", aus.replace('{"name":"ALTERNATE"}', '[{"name":"ALTERNATE"},{"name":"Fremd"}]')),
                ("fremd zuerst", aus.replace('{"name":"ALTERNATE"}', '[{"name":"Fremd"},{"name":"ALTERNATE"}]')),
                ("ohne Verkäufer", aus.replace(',"seller":{"name":"ALTERNATE"}', '')),
                ("gebraucht fremd", gebraucht.replace('"ALTERNATE"', '"Fremd"')),
                ("gebraucht ohne", gebraucht.replace(',"seller":{"name":"ALTERNATE"}', ''))):
            with self.subTest(name=name):
                self.assertEqual(self.alt(offers)[0], "verworfen")
        self.assertEqual(self.alt(aus)[0], "entfaellt")          # Gegenprobe: eigener Verkäufer, ausverkauft
        self.assertEqual(self.alt(gebraucht)[0], "entfaellt")    # Gegenprobe: eigener Verkäufer, gebraucht
        # Nachweis-Shop: ohne Seitenzustand kein Entfall aus JSON-LD
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        aus_g = t.replace('"availability": "InStock"', '"availability": "OutOfStock"')
        self.assertEqual(pe.bewerten(aus_g, self.G, q)[0], "entfaellt")
        ohne = aus_g.replace('id="__NEXT_DATA__"', 'id="__X__"')
        self.assertEqual(pe.bewerten(ohne, self.G, q)[0], "verworfen")

    def test_r3_02_seitenzustand_rohtext(self):
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        tag = '<script id="__NEXT_DATA__" type="application/json" nonce="t" crossorigin="anonymous">'
        i = t.index(tag)
        j = t.index("</script>", i) + len("</script>")
        skript = t[i:j]
        self.assertEqual(pe.bewerten(t, self.G, q)[:2], ("erneuert", 202.54))
        for name, seite in (
                ("textarea/", t[:i] + "<textarea/>" + skript + "</textarea>" + t[j:]),
                ("noscript/", t[:i] + "<noscript/>" + skript + "</noscript>" + t[j:]),
                ("iframe/", t[:i] + "<iframe/>" + skript + "</iframe>" + t[j:]),
                ("title offen", t[:i] + "<TITLE>" + skript + "</title>" + t[j:]),
                ("xmp", t[:i] + "<xmp>" + skript + "</xmp>" + t[j:]),
                ("plaintext", t[:i] + "<plaintext>" + t[i:]),
                ("Kommentar offen", t[:i] + "<!-- " + t[i:]),
                ("template verschachtelt", t[:i] + "<template><template></template>" + skript + "</template>" + t[j:]),
                ("Skript-Escape", t[:i] + "<script><!--<script></script>" + t[i:]),
                ("fremdes Skript selbstschließend", t[:i] + '<script data-x="__NEXT_DATA__" />' + t[i:]),
                ("zweite Fundstelle im Text", t[:i] + "<p>__NEXT_DATA__</p>" + t[i:]),
                ("Fundstelle danach", t[:j] + "<p>__NEXT_DATA__</p>" + t[j:]),
                ("template/ verschachtelt",
                 t[:i] + "<template/><template></template>" + skript + "</template>" + t[j:])):
            with self.subTest(name=name):
                self.assertEqual(pe.bewerten(seite, self.G, q)[0], "verworfen")
        # Gegenprobe: geschlossene Elemente davor stören nicht
        davor = "<textarea>a</textarea><!-- k --><noscript>n</noscript><script>1</script>"   # N1-02: ohne template
        self.assertEqual(pe.bewerten(t[:i] + davor + t[i:], self.G, q)[:2], ("erneuert", 202.54))

    def test_r3_02_mms_rohtext(self):
        j, q = job("v", "www.saturn.de", SA + "1.html", 200.0, [NINJA]), QUELLEN["www.saturn.de"]
        t = vorlage("saturn_ninja.html")
        i = t.index("<script>window.__PRELOADED_STATE__")
        k = t.index("</script>", i) + len("</script>")
        skript = t[i:k]
        self.assertEqual(pe.bewerten(t, j, q)[:2], ("erneuert", 219.99))
        for name, seite in (("textarea/", t[:i] + "<textarea/>" + skript + "</textarea>" + t[k:]),
                            ("noscript/", t[:i] + "<noscript/>" + skript + "</noscript>" + t[k:]),
                            ("Kommentar mit Merkmal", t[:i] + "<!-- __PRELOADED_STATE__ -->" + t[i:]),
                            ("Fundstelle danach", t[:k] + "<p>__PRELOADED_STATE__</p>" + t[k:])):
            with self.subTest(name=name):
                self.assertEqual(pe.bewerten(seite, j, q)[0], "verworfen")


    # ---- Codex n1 (05.12.2026): strenge Korrekturen N1-02 bis N1-05; N1-01 in test_shopabfrage.D36Abruf ----
    def test_n1_02_template_vor_zustand(self):
        for name_v, j, q, anker, soll in (
                ("galaxus_ninja.html", self.G, QUELLEN["www.galaxus.de"], '<script id="__NEXT_DATA__"', 202.54),
                ("saturn_ninja.html", job("v", "www.saturn.de", SA + "1.html", 200.0, [NINJA]), QUELLEN["www.saturn.de"],
                 "<script>window.__PRELOADED_STATE__", 219.99)):
            t = vorlage(name_v)
            i = t.index(anker)
            self.assertEqual(pe.bewerten(t, j, q)[:2], ("erneuert", soll))   # Gegenprobe: echte Seite
            for name, davor in (("Kommentar schließt scheinbar", "<template/><!-- </template> -->"),
                                ("geschlossene Vorlage", "<template><p>x</p></template>"),
                                ("TEMPLATE groß, offen", "<TEMPLATE>")):
                with self.subTest(seite=name_v, name=name):
                    self.assertEqual(pe.bewerten(t[:i] + davor + t[i:], j, q)[:2], ("verworfen", None))
            # Seitenzustand wie im Browser (10.12.2026): eine leere, geschlossene Vorlage (React-Streaming der echten
            # Saturn-Seite) macht nichts inert; der Browser liest das Zustandsskript danach als echtes Skript
            for davor in ('<!--$?--><template id="B:0"></template><!--/$-->', "<TEMPLATE></TEMPLATE>"):
                with self.subTest(seite=name_v, gegenprobe=davor):
                    self.assertEqual(pe.bewerten(t[:i] + davor + t[i:], j, q)[:2], ("erneuert", soll))

    def test_n1_03_angebotsform_als_ganzes(self):
        agg = self.GUT.replace('"@type":"Offer"', '"@type":"AggregateOffer"')[:-1] + ',"offers":[%s]}' % self.GUT
        for name, offers in (("Offer und Aggregat", "[%s,%s]" % (self.GUT, agg)),
                             ("Offer und Text", '[%s,"#o2"]' % self.GUT),
                             ("null", "null"), ("leere Liste", "[]"), ("leeres Objekt", "{}")):
            with self.subTest(name=name):
                self.assertEqual(self.alt(offers)[:2], ("verworfen", None))
        # zweites Produkt gleicher EAN mit offers null neben einem gültigen Angebot
        zwei = ('<script type="application/ld+json">[{"@type":"Product","gtin13":"%s","offers":%s},'
                '{"@type":"Product","gtin13":"%s","offers":null}]</script>') % (NINJA, self.GUT, NINJA)
        j, q = job("v", "www.alternate.de", AL + "1", 100.0, [NINJA]), QUELLEN["www.alternate.de"]
        self.assertEqual(pe.bewerten(zwei, j, q)[:2], ("verworfen", None))
        self.assertEqual(pe.bewerten(zwei.replace(',"offers":null', ''), j, q)[:2], ("erneuert", 110.0))  # ohne Schlüssel
        self.assertEqual(self.alt("[%s,%s]" % (self.GUT, self.GUT))[:2], ("erneuert", 110.0))   # Liste nur aus Offer

    def test_n1_04_verkaeufer_ohne_namen(self):
        aus = self.GUT.replace("InStock", "OutOfStock")
        for name, seller in (("Referenz", '[{"name":"ALTERNATE"},{"@id":"#haendler"}]'),
                             ("nur Referenz", '{"@id":"#haendler"}'), ("leerer Name", '{"name":" "}'),
                             ("Zahl", "7"), ("leere Liste", "[]"), ("leerer Text", '""')):
            for art, o in (("ausverkauft", aus), ("lieferbar", self.GUT)):
                with self.subTest(name=name, art=art):
                    self.assertEqual(self.alt(o.replace('{"name":"ALTERNATE"}', seller))[:2], ("verworfen", None))
        self.assertEqual(self.alt(aus.replace('{"name":"ALTERNATE"}', '[{"name":"ALTERNATE"},"Alternate"]'))[0],
                         "entfaellt")   # Gegenprobe: nur erlaubte Namen
        self.assertEqual(self.alt(aus.replace('{"name":"ALTERNATE"}', "null"))[0], "verworfen")   # null = kein Verkäufer

    def test_n1_05_galaxus_gebraucht_nur_mit_verkaeufer(self):
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        ref = t.replace('"shopOfferType":"RETAIL"', '"shopOfferType":"REFURBISHED"')
        self.assertEqual(pe.bewerten(ref, self.G, q)[0], "verworfen")
        k = ref.index('"offers": {"@type": "Offer"') + len('"offers": {')
        mit = ref[:k] + '"seller": {"name": "Galaxus"}, ' + ref[k:]
        self.assertEqual(pe.bewerten(mit, self.G, q)[0], "entfaellt")   # Gegenprobe: Shop als Verkäufer belegt
        markt = t.replace('"shopOfferType":"RETAIL"', '"shopOfferType":"MARKETPLACE"')
        self.assertEqual(pe.bewerten(markt, self.G, q)[0], "entfaellt")   # D36 E5b unverändert

    # ---- Codex n2 (05.12.2026, Runde 5): N1-02, N1-03a, N1-03b; N1-01 in test_shopabfrage.D36Abruf ----
    def test_n2_02_kommentargrenzen_eindeutig(self):
        for name_v, j, q, anker, soll in (
                ("galaxus_ninja.html", self.G, QUELLEN["www.galaxus.de"], '<script id="__NEXT_DATA__"', 202.54),
                ("saturn_ninja.html", job("v", "www.saturn.de", SA + "1.html", 200.0, [NINJA]), QUELLEN["www.saturn.de"],
                 "<script>window.__PRELOADED_STATE__", 219.99)):
            t = vorlage(name_v)
            i = t.index(anker)
            for name, davor in (("Ende --!>", "<!-- a --!><template/> b -->"),
                                ("Ende --!> ohne Leerraum", "<!----!><template/>-->"),
                                ("<!-->", "<!--><template/>-->"),
                                ("<!--->", "<!---><template/>-->"),
                                ("Kommentar im Attribut", '<p title="<!--"><template/>-->'),
                                ("unechter Kommentar", "<!x <!-- ><template/>-->")):
                with self.subTest(seite=name_v, name=name):
                    self.assertEqual(pe.bewerten(t[:i] + davor + t[i:], j, q)[:2], ("verworfen", None))
            # Gegenprobe: eindeutiger Kommentar ohne Element darin stört nicht
            self.assertEqual(pe.bewerten(t[:i] + "<!-- Hinweis - Text --->" + t[i:], j, q)[:2], ("erneuert", soll))

    def test_n2_03a_shopabfrage_ungeklaertes_angebot(self):
        import abruf
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        modell = {"eans": ["0622356270366"], "korridor": [100.0, 300.0]}
        zweit = '<script type="application/ld+json">{"@type":"Product","sku":"37855289","gtin":"622356270366",' \
                '"offers":%s}</script>'
        k = t.index("</script>") + len("</script>")
        self.assertEqual([g["preis"] for g in sa.auswerten_seite(t, modell, q, self.G["url"], "z")[0]], [202.54])
        for name, offers in (("null", "null"), ("Text", '"#o2"'), ("Typ mit Leerraum", '{"@type":" Offer "}')):
            neu = t[:k] + zweit % offers + t[k:]
            with self.subTest(name=name):
                gueltig, prot = sa.auswerten_seite(neu, modell, q, self.G["url"], "z")
                self.assertEqual(gueltig, [])
                self.assertIn("mehrdeutig", prot[-1]["grund"])
                self.assertEqual(pe.bewerten(neu, self.G, q)[:2], ("verworfen", None))      # alle drei Aufrufer gleich
                self.assertFalse(abruf.eigenes_angebot(neu, NachpruefungR2.GX)["galaxus_eigenes_angebot"]
                                 ["als_preis_nutzbar"])
        # Gegenprobe: zweites Produkt ohne offers-Schlüssel bzw. nur ausverkauft beim Shop ändert nichts
        for offers_teil in ('', ',"offers":{"@type":"Offer","price":"202.54","priceCurrency":"EUR",'
                                '"availability":"OutOfStock","seller":{"name":"Galaxus"}}'):
            neu = t[:k] + (zweit % "X").replace(',"offers":X', offers_teil) + t[k:]
            with self.subTest(gegenprobe=offers_teil[:20]):
                self.assertEqual([g["preis"] for g in sa.auswerten_seite(neu, modell, q, self.G["url"], "z")[0]],
                                 [202.54])

    def test_n2_03b_typ_exakt(self):
        for typ in (" Offer ", "Offer ", "\tOffer", "offer", "https://schema.org/Offer ", "schema.org/Offer"):
            with self.subTest(typ=typ):
                self.assertEqual(self.alt(self.GUT.replace('"Offer"', json.dumps(typ)))[:2], ("verworfen", None))
        agg = '{"@type":" AggregateOffer","offers":[%s]}' % self.GUT
        self.assertEqual(self.alt(agg)[:2], ("verworfen", None))
        self.assertEqual(self.alt(self.GUT.replace("https://schema.org/InStock", " InStock "))[:2], ("verworfen", None))
        for typ in ("Offer", "http://schema.org/Offer", "https://schema.org/Offer"):   # Gegenproben
            with self.subTest(gegenprobe=typ):
                self.assertEqual(self.alt(self.GUT.replace('"Offer"', json.dumps(typ)))[:2], ("erneuert", 110.0))
        # alle drei Aufrufer mit echter Vorlage
        import abruf
        t, q = vorlage("galaxus_ninja.html"), QUELLEN["www.galaxus.de"]
        neu = t.replace('"offers": {"@type": "Offer"', '"offers": {"@type": " Offer "', 1)
        self.assertEqual(pe.bewerten(neu, self.G, q)[:2], ("verworfen", None))
        self.assertEqual(sa.auswerten_seite(neu, {"eans": ["0622356270366"], "korridor": [100.0, 300.0]}, q,
                                            self.G["url"], "z")[0], [])
        self.assertFalse(abruf.eigenes_angebot(neu, NachpruefungR2.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"])


    # ---- Codex n3 (06.12.2026, Runde 6, Besitzer „Paket neu schneiden“); 5xx in test_shopabfrage.D36Abruf ----
    def test_seitenzustand_shops_wieder_abgefragt(self):
        # Codex n3 setzte Galaxus/Saturn/MediaMarkt aus; seit zustand_browser (D34-Nachtrag) wieder Kandidaten
        # (Besitzer 12.12.2026, „Alle drei wieder an“).
        shops = {"www.alternate.de": "Alternate", "www.saturn.de": "Saturn", "www.mediamarkt.de": "MediaMarkt",
                 "www.galaxus.de": "Galaxus"}
        def v(vid, url, h):
            return {"id": vid, "name": vid, "ean": [NINJA], "preis": {"eur": 200, "haendler": h, "url": url,
                                                                      "stand": "2026-11-21"}}
        daten = [{"kategorie": "x", "modelle": [{"id": "m", "hersteller": "Ninja", "name": "m", "varianten": [
            v("al", AL + "9", "Alternate"), v("sa", SA + "9.html", "Saturn"),
            v("mm", "https://www.mediamarkt.de/de/product/_x-9.html", "MediaMarkt"),
            v("gx", "https://www.galaxus.de/de/s2/product/x-9", "Galaxus")]}]}]
        jobs, uebrige = pe.kandidaten(daten, shops, QUELLEN)
        self.assertEqual([j["id"] for j in jobs], ["al", "sa", "mm", "gx"])
        self.assertEqual(uebrige, {})
        self.assertEqual({j["id"]: j["haendler"] for j in jobs},
                         {"al": "Alternate", "sa": "Saturn", "mm": "MediaMarkt", "gx": "Galaxus"})

    def test_seitenzustand_shop_im_lauf(self):
        # Codex EA-01: je Shop kandidaten → lauf → ausgabe → Schranke; Nachweis nur aus dem Zustand, den der Browser
        # ausführt (Saturn/MediaMarkt) bzw. per getElementById liest (Galaxus)
        sat = vorlage("saturn_ninja.html")
        gx = vorlage("galaxus_ninja.html")
        mms_skript = ("<script>window.__PRELOADED_STATE__", None)
        faelle = {
            "Saturn": ("www.saturn.de", SA + "9.html", NINJA, 200, sat, 219.99, mms_skript),
            "MediaMarkt": ("www.mediamarkt.de", "https://www.mediamarkt.de/de/product/_x-9.html", NINJA, 200,
                           sat.replace("Saturn:de:", "Media:de:"), 219.99, mms_skript),
            "Galaxus": ("www.galaxus.de", "https://www.galaxus.de/de/s2/product/x-37855289", "0622356270366", 200,
                        gx, 202.54, ('<script id="__NEXT_DATA__"', None)),
        }
        for shop, (host, url, ean, basis, echt, preis, (marke, _)) in faelle.items():
            shops = {host: shop}
            daten = [{"kategorie": "x", "modelle": [{"id": "m", "hersteller": "Ninja", "name": "m", "varianten": [
                {"id": "v", "name": "v", "ean": [ean], "preis": {"eur": basis, "haendler": shop, "url": url,
                                                                "stand": "2026-11-21"}}]}]}]
            jobs, uebrige = pe.kandidaten(daten, shops, QUELLEN)
            with self.subTest(shop=shop, fall="gültig"):
                self.assertEqual(([j["id"] for j in jobs], uebrige), (["v"], {}))
                if shop == "MediaMarkt":
                    self.assertNotEqual(echt, sat)
                erg, *_ = laufen(jobs, {url: echt})
                self.assertEqual((erg["v"]["status"], erg["v"].get("eur")), ("erneuert", preis))
                aus = pe.ausgabe(erg, jobs, "2026-12-12")
                self.assertEqual(aus["preise"], {"v": {"eur": preis, "haendler": shop, "url": url, "stand": "2026-12-12"}})
                self.assertEqual(db.preise_datei_fehler(json.dumps(aus, ensure_ascii=False), daten, shops), [])
            # Gegenproben: Zustand im Kommentar, im Datenblock (Typ nur Leerraum, SZ-01) bzw. unter anderer id
            if shop == "Galaxus":
                ohne = {"Kommentar": echt.replace(marke, "<!--" + marke, 1),
                        "andere id": echt.replace(marke, '<script id="__NEXT_DATA_X"', 1)}
            else:
                ohne = {"Kommentar": echt.replace(marke, "<!--" + marke, 1),
                        "Typ nur Leerraum": echt.replace(marke, '<script type=" ">window.__PRELOADED_STATE__', 1),
                        "text/plain": echt.replace(marke, '<script type="text/plain">window.__PRELOADED_STATE__', 1)}
            for name, t in ohne.items():
                for lieferbar in (True, False):
                    seite = t if lieferbar else t.replace("InStock", "OutOfStock")
                    with self.subTest(shop=shop, fall=name, lieferbar=lieferbar):
                        self.assertNotEqual(t, echt)
                        if not lieferbar:
                            self.assertNotEqual(seite, t)
                        erg, *_ = laufen(jobs, {url: seite})
                        self.assertNotIn(erg["v"]["status"], ("erneuert", "bestaetigt", "entfaellt"))
                        aus = pe.ausgabe(erg, jobs, "2026-12-12")
                        self.assertEqual(aus["preise"], {})
                        self.assertEqual(db.preise_datei_fehler(json.dumps(aus, ensure_ascii=False), daten, shops), [])

    def test_n3_03a_datenpflege_ean_ohne_sku(self):
        import abruf
        t = vorlage("galaxus_ninja.html")
        k = t.index("</script>") + len("</script>")
        zweit = '<script type="application/ld+json">{"@type":"Product","gtin":"%s","offers":null}</script>'
        nutz = lambda seite: abruf.eigenes_angebot(seite, NachpruefungR2.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"]
        self.assertTrue(nutz(t))
        for name, ean in (("gleiche EAN ohne SKU", "622356270366"), ("gleiche EAN mit Nullen", "0622356270366")):
            with self.subTest(name=name):
                self.assertFalse(nutz(t[:k] + zweit % ean + t[k:]))
        self.assertTrue(nutz(t[:k] + zweit % "4006381333931" + t[k:]))   # Gegenprobe: fremde EAN bleibt außen vor

    def test_n3_03b_schema_werte_vorhanden_exakt(self):
        for name, ersatz in (("false", "false"), ("null", "null"), ("0", "0"), ("[]", "[]"), ('""', '""'),
                             ("Leerraum", '" NewCondition"'), ("Liste", '["NewCondition"]')):
            with self.subTest(zustand=name):
                o = self.GUT[:-1] + ',"itemCondition":%s}' % ersatz
                self.assertEqual(self.alt(o)[:2], ("verworfen", None))
        for name, ersatz in (("null", "null"), ("false", "false"), ('""', '""'), ("Objekt", '{"@id":"InStock"}')):
            with self.subTest(lieferbar=name):
                o = self.GUT.replace('"https://schema.org/InStock"', ersatz)
                self.assertEqual(self.alt(o)[:2], ("verworfen", None))
        # gültiger Entfallzustand neben ungeklärter Lieferbarkeit: verworfen, nicht „entfällt“
        gebraucht = self.GUT[:-1] + ',"itemCondition":"https://schema.org/UsedCondition"}'
        self.assertEqual(self.alt(gebraucht)[0], "entfaellt")                                    # Gegenprobe
        self.assertEqual(self.alt(gebraucht.replace('"https://schema.org/InStock"', '" InStock "'))[0], "verworfen")
        self.assertEqual(self.alt(gebraucht.replace('"https://schema.org/InStock"', "null"))[0], "verworfen")
        # Gegenproben: fehlender Zustand = Neuware; Kurz- und Langform
        self.assertEqual(self.alt(self.GUT)[:2], ("erneuert", 110.0))
        for z in ("NewCondition", "http://schema.org/NewCondition"):
            with self.subTest(gegenprobe=z):
                self.assertEqual(self.alt(self.GUT[:-1] + ',"itemCondition":"%s"}' % z)[:2], ("erneuert", 110.0))

    # ---- Codex n4 (07.12.2026, Runde 7) ----
    def test_n4_03a_datenpflege_sku_je_produkt(self):
        """Ein gültig aussehendes Angebot gleicher EAN ohne bzw. mit anderer SKU erbt nie den Verkäufernachweis der
        URL-SKU."""
        import abruf
        t = vorlage("galaxus_ninja.html")
        a = t.index('{"@context": "https://schema.org", "@type": "Product"')
        e = t.index("</script>", a)
        block = t[a:e]
        k = e + len("</script>")
        nutz = lambda seite: abruf.eigenes_angebot(seite, NachpruefungR2.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"]
        self.assertTrue(nutz(t))
        for name, neu in (("ohne SKU", block.replace('"sku": "37855289", ', "")),
                          ("andere SKU", block.replace('"sku": "37855289"', '"sku": "123456"')),
                          ("SKU leer", block.replace('"sku": "37855289"', '"sku": ""')),
                          ("SKU null", block.replace('"sku": "37855289"', '"sku": null'))):
            with self.subTest(name=name):
                self.assertNotEqual(neu, block)
                zweit = '<script type="application/ld+json">%s</script>' % neu
                self.assertFalse(nutz(t[:k] + zweit + t[k:]))
        # Gegenprobe: dasselbe Produkt mit derselben SKU doppelt bleibt nutzbar (gleicher Nachweis, gleicher Preis)
        self.assertTrue(nutz(t[:k] + '<script type="application/ld+json">%s</script>' % block + t[k:]))

    def test_n4_03b_feldwerte_positivliste(self):
        gebraucht = self.GUT[:-1] + ',"itemCondition":"https://schema.org/UsedCondition"}'
        for name, wert in (("Tippfehler", "InStok"), ("Zustandswert", "https://schema.org/NewCondition"),
                           ("Kurzform Zustand", "UsedCondition"), ("unbekannt", "Available")):
            with self.subTest(lieferbar=name):
                o = gebraucht.replace('"https://schema.org/InStock"', json.dumps(wert))
                self.assertEqual(self.alt(o)[:2], ("verworfen", None))
                o = self.GUT.replace('"https://schema.org/InStock"', json.dumps(wert))
                self.assertEqual(self.alt(o)[:2], ("verworfen", None))
        ausverkauft = self.GUT.replace('"https://schema.org/InStock"', '"https://schema.org/OutOfStock"')
        for name, wert in (("Tippfehler", "UsedCondtion"), ("Lieferwert", "InStock"),
                           ("Lieferwert lang", "https://schema.org/OutOfStock"), ("unbekannt", "Mint")):
            with self.subTest(zustand=name):
                self.assertEqual(self.alt(self.GUT[:-1] + ',"itemCondition":%s}' % json.dumps(wert))[:2],
                                 ("verworfen", None))
                self.assertEqual(self.alt(ausverkauft[:-1] + ',"itemCondition":%s}' % json.dumps(wert))[:2],
                                 ("verworfen", None))
        # Gegenproben: bekannte Werte im richtigen Feld
        self.assertEqual(self.alt(gebraucht)[0], "entfaellt")
        self.assertEqual(self.alt(ausverkauft)[0], "entfaellt")
        self.assertEqual(self.alt(self.GUT.replace('"https://schema.org/InStock"', '"LimitedAvailability"'))[:2],
                         ("verworfen", None))
        self.assertEqual(self.alt(self.GUT[:-1] + ',"itemCondition":"NewCondition"}')[:2], ("erneuert", 110.0))

    # ---- Codex n5 (09.12.2026, Runde 8) ----
    def test_n5_03a_galaxus_sku_kanonisch(self):
        """Nur die kanonische SKU trifft die databaseId: führende Null, Leerraum, Vorzeichen oder eine Kommazahl im
        Seitenzustand ergeben keinen Verkäufernachweis; eine Kopie mit solcher SKU erbt ihn nicht."""
        import abruf
        t = vorlage("galaxus_ninja.html")
        self.assertIsNotNone(sa.galaxus_angebot(t, "37855289"))                       # Gegenprobe direkt
        for sku in ("037855289", "0037855289", " 37855289", "37855289 ", "37855289\n", "+37855289", "-37855289",
                    "37855289.0", "0"):
            with self.subTest(direkt=sku):
                self.assertIsNone(sa.galaxus_angebot(t, sku))
        # Seitenzustand mit gleichem Zahlenwert als Kommazahl: mehrdeutig, kein Nachweis
        alt = '{"databaseId":37855289,"price":{"amountInclusive"'
        self.assertEqual(t.count(alt), 1)
        self.assertIsNone(sa.galaxus_angebot(t.replace(alt, alt.replace("37855289", "37855289.0")), "37855289"))
        # Datenpflege: Kopie des Produkts mit nicht kanonischer SKU macht das Angebot unbrauchbar
        a = t.index('{"@context": "https://schema.org", "@type": "Product"')
        e = t.index("</script>", a)
        block, k = t[a:e], e + len("</script>")
        nutz = lambda seite: abruf.eigenes_angebot(seite, NachpruefungR2.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"]
        self.assertTrue(nutz(t))
        for sku in ("037855289", " 37855289", "+37855289"):
            with self.subTest(kopie=sku):
                neu = block.replace('"sku": "37855289"', '"sku": %s' % json.dumps(sku))
                self.assertNotEqual(neu, block)
                self.assertFalse(nutz(t[:k] + '<script type="application/ld+json">%s</script>' % neu + t[k:]))


class Lauf(unittest.TestCase):
    def test_takt_reihum_robots_zuerst(self):
        jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(3)]
        jobs += [job(f"s{i}", "www.saturn.de", SA + f"{i}.html", 200.0, [NINJA]) for i in range(3)]
        seiten = {AL + str(i): vorlage("alternate_lg65.html") for i in range(3)}
        seiten.update({SA + f"{i}.html": vorlage("saturn_ninja.html") for i in range(3)})
        erg, abrufe, gesperrt, netz = laufen(jobs, seiten)
        self.assertEqual(gesperrt, {})
        self.assertEqual({k: v["status"] for k, v in erg.items()},
                         {"a0": "erneuert", "a1": "erneuert", "a2": "erneuert",
                          "s0": "erneuert", "s1": "erneuert", "s2": "erneuert"})
        self.assertEqual(dict(abrufe), {"www.alternate.de": 4, "www.saturn.de": 4})
        je = {}
        for url, t in netz.aufrufe:
            je.setdefault(domain_von(url), []).append((url, t))
        for d, liste in je.items():
            self.assertTrue(liste[0][0].endswith("/robots.txt"), d)          # robots.txt immer zuerst
            for (_, t0), (_, t1) in zip(liste, liste[1:]):
                self.assertGreaterEqual(t1 - t0, pe.TAKT, d)                # 10 s je Domain (Beginn zu Beginn)
        domains = [domain_von(u) for u, _ in netz.aufrufe]
        self.assertTrue(all(a != b for a, b in zip(domains, domains[1:])), domains)   # reihum verschachtelt
        # Verschachtelung spart Zeit: 8 Abrufe in deutlich weniger als 8 × 10 s
        self.assertLess(netz.aufrufe[-1][1], 4 * pe.TAKT)

    def test_sperre_403_challenge_netz(self):
        for fehler in ("HTTP 403", "HTTP 429", "HTTP 503", "HTTP 401", "Bot-Prüfung/Challenge-Seite",
                       "Netzfehler: timed out", "HTTP 500", "irgendetwas Neues"):
            with self.subTest(fehler=fehler):
                jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(4)]
                jobs.append(job("s0", "www.saturn.de", SA + "0.html", 200.0, [NINJA]))
                seiten = {AL + "0": vorlage("alternate_lg65.html"), AL + "1": sa.NichtAbrufbar(fehler),
                          AL + "2": vorlage("alternate_lg65.html"), AL + "3": vorlage("alternate_lg65.html"),
                          SA + "0.html": vorlage("saturn_ninja.html")}
                erg, abrufe, gesperrt, netz = laufen(jobs, seiten)
                self.assertIn("www.alternate.de", gesperrt)
                self.assertEqual(erg["a0"]["status"], "erneuert")
                for vid in ("a1", "a2", "a3"):
                    self.assertEqual(erg[vid]["status"], "nicht_abrufbar")
                self.assertNotIn(AL + "2", [u for u, _ in netz.aufrufe])     # nach der Sperre kein Abruf mehr
                self.assertEqual(abrufe["www.alternate.de"], 3)
                self.assertEqual(erg["s0"]["status"], "erneuert")            # andere Domain läuft weiter

    def test_seitenfehler_sperrt_nicht(self):
        jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(4)]
        seiten = {AL + "0": sa.NichtAbrufbar("HTTP 404"), AL + "1": sa.Weitergeleitet("Weiterleitung (HTTP 301) auf /"),
                  AL + "2": sa.NichtAbrufbar("Antwort unvollständig (Länge passt nicht zu Content-Length)"),
                  AL + "3": vorlage("alternate_lg65.html")}
        erg, abrufe, gesperrt, _ = laufen(jobs, seiten)
        self.assertEqual(gesperrt, {})
        self.assertEqual([erg[f"a{i}"]["status"] for i in range(4)], ["verworfen"] * 3 + ["erneuert"])

    def test_robots_nicht_lesbar(self):
        jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(3)]
        for robots in (sa.NichtAbrufbar("HTTP 403"), "<html>Wartung</html>"):
            with self.subTest(robots=str(robots)):
                erg, abrufe, gesperrt, netz = laufen(jobs, {"https://www.alternate.de/robots.txt": robots})
                self.assertEqual(len(netz.aufrufe), 1)
                self.assertEqual({v["status"] for v in erg.values()}, {"nicht_abrufbar"})
                self.assertIn("robots.txt", gesperrt["www.alternate.de"])

    def test_url_regeln_ohne_abruf(self):
        faelle = {
            "q": "https://www.saturn.de/de/product/_x-1.html?a=1",          # Query
            "f": "https://www.saturn.de/de/product/_x-1.html#oben",         # Fragment
            "r": "https://www.saturn.de/de/product/_x-geheim",              # robots.txt mit Platzhalter (RFC 9309)
            "l": "https://www.saturn.de/de/list/x.html",                    # Pfadsperre quellen.json/abruf.py
            "j": "https://www.saturn.de/de/product/x.json",                 # Pfadsperre abruf.py (.json)
            "h": "https://saturn.de/de/product/_x-1.html",                  # anderer Host
            "s": "https://www.saturn.de/de/product/_x 1.html",              # Leerzeichen
            "e": "https://www.saturn.de/de/product/_x-1.html?",             # D36-06: leeres Query
            "e2": "https://www.saturn.de/de/product/_x-1.html?#",           # leeres Query und Fragment
        }
        jobs = [job(k, "www.saturn.de", u, 200.0, [NINJA]) for k, u in faelle.items()]
        erg, abrufe, _, netz = laufen(jobs, {})
        self.assertEqual([u for u, _ in netz.aufrufe], ["https://www.saturn.de/robots.txt"])
        for k in faelle:
            self.assertEqual(erg[k]["status"], "nicht_abgefragt", k)

    def test_obergrenze(self):
        jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(5)]
        seiten = {AL + str(i): vorlage("alternate_lg65.html") for i in range(5)}
        erg, abrufe, _, netz = laufen(jobs, seiten, grenze=3)
        self.assertEqual(abrufe["www.alternate.de"], 3)                     # robots.txt + 2 Seiten
        self.assertEqual(len(netz.aufrufe), 3)
        self.assertEqual([erg[f"a{i}"]["status"] for i in range(5)], ["erneuert"] * 2 + ["nicht_abgefragt"] * 3)
        self.assertEqual(pe.GRENZE, 250)
        self.assertEqual(pe.TAKT, 10.0)

    def test_nur_seite(self):
        for m in ("HTTP 404", "HTTP 410", "HTTP 400", "Antwort unvollständig oder Rahmen unklar (X)",
                  "Antwort über der Lesegrenze (abgeschnitten)", "HTTP 404 (Rahmen unklar)"):
            self.assertTrue(pe.nur_seite(m), m)
        for m in ("HTTP 401", "HTTP 403", "HTTP 429", "HTTP 503", "HTTP 500", "HTTP 206 (keine vollständige Antwort)",
                  "Bot-Prüfung/Challenge-Seite", "Netzfehler: x", "kein Ergebnis", "HTTP 4040",
                  "HTTP 429 (Rahmen unklar)", "HTTP 403 (Rahmen unklar)", "HTTP 502 (Rahmen unklar)"):
            self.assertFalse(pe.nur_seite(m), m)

    def test_d36_01_budget_je_request(self):
        """Wiederholung in abrufen() zählt als eigener Request; die Grenze gilt vor jedem Request."""
        jobs = [job(f"a{i}", "www.alternate.de", AL + str(i), 1500.0, ["8806096835395"]) for i in range(3)]
        seiten = {AL + "0": Wiederholt(vorlage("alternate_lg65.html")), AL + "1": vorlage("alternate_lg65.html"),
                  AL + "2": vorlage("alternate_lg65.html")}
        # Grenze 3: robots + 2 Requests für a0 (mit Wiederholung) → a1/a2 nicht mehr
        erg, abrufe, gesperrt, netz = laufen(jobs, seiten, grenze=3)
        self.assertEqual((abrufe["www.alternate.de"], len(netz.aufrufe)), (3, 3))
        self.assertEqual([erg[f"a{i}"]["status"] for i in range(3)], ["erneuert", "nicht_abgefragt", "nicht_abgefragt"])
        # Grenze 2: die Wiederholung selbst würde die Grenze reißen → abgebrochen vor dem Request, keine Sperre
        erg, abrufe, gesperrt, netz = laufen(jobs, seiten, grenze=2)
        self.assertEqual((abrufe["www.alternate.de"], len(netz.aufrufe)), (2, 2))
        self.assertEqual(gesperrt, {})
        self.assertEqual({erg[f"a{i}"]["status"] for i in range(3)}, {"nicht_abgefragt"})
        self.assertIn("Obergrenze", erg["a0"]["grund"])
        # Hochgerechnet auf die echte Grenze: 249 Requests verbraucht, nächster mit Wiederholung → höchstens 250
        jobs = [job(f"b{i}", "www.alternate.de", AL + f"b{i}", 1500.0, ["8806096835395"]) for i in range(249)]
        seiten = {AL + f"b{i}": vorlage("alternate_lg65.html") for i in range(248)}
        seiten[AL + "b248"] = Wiederholt(vorlage("alternate_lg65.html"))
        erg, abrufe, _, netz = laufen(jobs, seiten)
        self.assertEqual((abrufe["www.alternate.de"], len(netz.aufrufe)), (250, 250))
        self.assertEqual(erg["b248"]["status"], "nicht_abgefragt")


def daten_beispiel():
    """Wie tests/test_datenbank.beispiel, mit mehreren Varianten (erfundene Werte, nur für den Test)."""
    def v(vid, url, haendler, eur=500, ean=("8806096835395",)):
        return {"id": vid, "name": vid, "ean": list(ean),
                "preis": {"eur": eur, "haendler": haendler, "url": url, "stand": "2026-11-21"}}
    return [{"kategorie": "fernseher", "modelle": [{
        "id": "test-tv", "hersteller": "Samsung", "name": "TV", "varianten": [
            v("v-al", AL + "1", "Alternate"), v("v-sa", SA + "1.html", "Saturn", 200, (NINJA,)),
            v("v-ohne-ean", AL + "2", "Alternate", ean=()), v("v-hersteller", "https://www.samsung.com/de/x/", "Samsung"),
            v("v-falsch", AL + "3", "Saturn"), {"id": "v-ohne-preis", "name": "x"}]}]}]


class KandidatenUndAusgabe(unittest.TestCase):
    SHOPS = {"www.alternate.de": "Alternate", "www.saturn.de": "Saturn"}

    def test_kandidaten(self):
        jobs, uebrige = pe.kandidaten(daten_beispiel(), self.SHOPS, QUELLEN)
        self.assertEqual([j["id"] for j in jobs], ["v-al", "v-sa"])   # Saturn seit 12.12.2026 wieder abgefragt
        self.assertEqual([j["haendler"] for j in jobs], ["Alternate", "Saturn"])
        self.assertNotIn("v-sa", uebrige)
        self.assertEqual(uebrige["v-ohne-ean"][0], "ean_fehlt")
        self.assertEqual(uebrige["v-hersteller"][0], "nicht_stufe1")
        self.assertEqual(uebrige["v-falsch"][0], "verworfen")
        self.assertNotIn("v-ohne-preis", uebrige)

    def test_ausgabe_besteht_schranke(self):
        daten = daten_beispiel()
        jobs, _ = pe.kandidaten(daten, self.SHOPS, QUELLEN)
        jobs = [j for j in jobs if j["id"] == "v-al"]   # Saturn deckt test_seitenzustand_shop_im_lauf ab
        seiten = {AL + "1": vorlage("alternate_lg65.html")}
        jobs[0]["basis"] = 1500.0
        daten[0]["modelle"][0]["varianten"][0]["preis"]["eur"] = 1500
        erg, *_ = laufen(jobs, seiten)
        aus = pe.ausgabe(erg, jobs, "2026-12-03")
        self.assertEqual(aus, {"stand": "2026-12-03", "preise": {
            "v-al": {"eur": 1599.0, "haendler": "Alternate", "url": AL + "1", "stand": "2026-12-03"}}})
        text = json.dumps(aus, ensure_ascii=False)
        self.assertEqual(db.preise_datei_fehler(text, daten, self.SHOPS), [])
        # „entfällt“ besteht die Schranke ebenso (über Alternate)
        aus_weg = vorlage("alternate_lg65.html").replace('"availability": "InStock"', '"availability": "OutOfStock"')
        self.assertNotEqual(aus_weg, vorlage("alternate_lg65.html"))
        erg2, *_ = laufen(jobs, {AL + "1": aus_weg})
        aus2 = pe.ausgabe(erg2, jobs, "2026-12-03")
        self.assertEqual(aus2["preise"], {"v-al": {"entfaellt": True, "stand": "2026-12-03"}})
        self.assertEqual(db.preise_datei_fehler(json.dumps(aus2, ensure_ascii=False), daten, self.SHOPS), [])
        # Gegenprobe: dieselbe Datei gegen einen tieferen Datenpflege-Preis → Korridor-Fehler
        daten[0]["modelle"][0]["varianten"][0]["preis"]["eur"] = 1000
        self.assertTrue(any("Korridor" in f for f in db.preise_datei_fehler(text, daten, self.SHOPS)))

    def test_bericht_ohne_pfade(self):
        erg = {"v-al": {"status": "erneuert", "domain": "www.alternate.de", "grund": "ok", "eur": 1.0}}
        b = pe.bericht(erg, {"v-x": ("ean_fehlt", "www.saturn.de", "Variante ohne EAN")}, {"www.alternate.de": 2}, {},
                       "2026-12-03")
        self.assertEqual(b["zaehler"], {"www.alternate.de": {"erneuert": 1}, "www.saturn.de": {"ean_fehlt": 1}})
        text = json.dumps(b, ensure_ascii=False)
        self.assertFalse(any(m.search(text) for m in db.PERSOENLICH))

    def test_echte_daten_kandidaten(self):
        """Echte Produktdaten: nur Stufe-1-Shops, nie Herstellershops, alle mit EAN."""
        daten, shops, quellen = pe.grundlagen()
        jobs, uebrige = pe.kandidaten(daten, shops, quellen)
        self.assertTrue(jobs)
        self.assertTrue({j["domain"] for j in jobs} <= set(db.PREIS_SHOPS))
        self.assertTrue(all(j["eans"] for j in jobs))
        self.assertTrue(all(j["haendler"] == shops[j["domain"]] for j in jobs))


class LeereGrundlage(unittest.TestCase):
    """D36-07: ohne Produktdateien gibt es keinen gültigen Stand (weder pruefen noch pruefen-preise noch Lauf)."""

    def test_leerer_produktordner(self):
        import tempfile
        from pathlib import Path
        alt = db.PRODUKTE
        with tempfile.TemporaryDirectory() as leer:
            db.PRODUKTE = Path(leer)
            try:
                daten, fehler, _ = db.alle_pruefen()
                self.assertEqual(daten, [])
                self.assertTrue(any("keine Produktdateien" in f for f in fehler), fehler)
                with self.assertRaises(SystemExit):
                    pe.grundlagen()
            finally:
                db.PRODUKTE = alt
        self.assertTrue(db.alle_pruefen()[0])   # Gegenprobe: echte Daten

    def test_schranke_ohne_daten(self):
        for text in ('{"stand": "2026-12-03", "preise": {}}', '{"stand": null, "preise": {}}'):
            with self.subTest(text=text):
                self.assertTrue(any("keine geprüften Produktdaten" in f
                                    for f in db.preise_datei_fehler(text, [], {"www.alternate.de": "Alternate"})))
        self.assertEqual(db.preise_datei_fehler('{"stand": "2026-12-03", "preise": {}}', daten_beispiel(),
                                                {"www.alternate.de": "Alternate"}), [])


class DatenpflegeHinweis(unittest.TestCase):
    """D34-02: abruf.py meldet ein eigenes Angebot nur als nutzbar, wenn es geprüft lieferbare Neuware in EUR ist."""
    GX = "https://www.galaxus.de/de/s2/product/testprodukt-37855289"
    SA = "https://www.saturn.de/de/product/_testprodukt-2925590.html"   # Artikel mit Preisfeld Saturn:de:2925590

    def test_galaxus(self):
        import abruf
        t = vorlage("galaxus_ninja.html")
        self.assertTrue(abruf.eigenes_angebot(t, self.GX)["galaxus_eigenes_angebot"]["als_preis_nutzbar"])
        for alt, neu in (('"availability": "InStock"', '"availability": "OutOfStock"'),
                         ('"priceCurrency": "EUR", "availability"', '"priceCurrency": "USD", "availability"'),
                         ('"itemCondition": "NewCondition"', '"itemCondition": "UsedCondition"'),
                         ('"availability": "InStock",', '"availability": "InStock", "seller": {"name": "Fremd"},')):
            with self.subTest(neu=neu):
                self.assertIn(alt, t)
                h = abruf.eigenes_angebot(t.replace(alt, neu, 1), self.GX)["galaxus_eigenes_angebot"]
                self.assertFalse(h["als_preis_nutzbar"], h)
                self.assertTrue(h["gruende"])
        self.assertEqual(abruf.eigenes_angebot(t, "https://www.galaxus.ch/de/s2/product/testprodukt-37855289"), {})

    def test_saturn(self):
        import abruf
        t = vorlage("saturn_ninja.html")
        h = abruf.eigenes_angebot(t, self.SA)["saturn_eigenes_angebot"]
        self.assertTrue(h["als_preis_nutzbar"], h)
        self.assertIn("schema.org/InStock", t)
        h = abruf.eigenes_angebot(t.replace("schema.org/InStock", "schema.org/OutOfStock"), self.SA)["saturn_eigenes_angebot"]
        self.assertFalse(h["als_preis_nutzbar"], h)


class WorkflowMessphase(unittest.TestCase):
    """D36: finder-preise.yml bleibt bis zur Freigabe ohne Zeitplan, ohne Push und nur mit Leserecht."""

    def test_nur_manuell_ohne_push(self):
        with open(os.path.join(os.path.dirname(HIER), ".github", "workflows", "finder-preise.yml"), encoding="utf-8") as f:
            wf = f.read()
        zeilen = [z for z in wf.splitlines() if not z.lstrip().startswith("#")]
        code = "\n".join(zeilen)
        self.assertIn("on:\n  workflow_dispatch:\n\npermissions:\n  contents: read\n", code)
        for verboten in ("schedule", "cron", "push", "contents: write", "gh-pages", "secrets.", "pull_request"):
            self.assertNotIn(verboten, code, verboten)
        self.assertIn("persist-credentials: false", code)
        self.assertIn("datenbank.py pruefen-preise", code)
        self.assertIn("upload-artifact", code)


if __name__ == "__main__":
    unittest.main()
