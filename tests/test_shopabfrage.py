# -*- coding: utf-8 -*-
"""Tests für werkzeuge/shopabfrage.py (Pilot Bestpreis-Mix, D7).

Vorlagen in tests/vorlagen/: gekürzte echte Seiten vom 21.11.2026 (nur JSON-LD ohne Texte/Bilder, bei Saturn dazu das
eingebettete Preisfeld). Kein Netzzugriff: lauf() bekommt eine Ersatzfunktion für den Abruf.
"""
import copy
import json
import os
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(WURZEL, "werkzeuge"))
import shopabfrage as s  # noqa: E402

VORLAGEN = os.path.join(HIER, "vorlagen")


def vorlage(name):
    with open(os.path.join(VORLAGEN, name), encoding="utf-8") as f:
        return f.read()


QUELLEN = {q["id"]: q for q in s.lade(s.QUELLEN)["quellen"]}
MODELLE = {m["id"]: m for m in s.lade(s.MODELLE)["modelle"]}


def seite(*objekte):
    return "".join('<script type="application/ld+json">%s</script>' % json.dumps(o) for o in objekte)


def produkt(ean="8806096835395", **offer):
    o = {"@type": "Offer", "price": "1599.00", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
         "itemCondition": "https://schema.org/NewCondition", "seller": {"@type": "Organization", "name": "ALTERNATE GmbH"}}
    o.update(offer)
    return {"@context": "https://schema.org", "@type": "Product", "gtin13": ean, "offers": o}


class Daten(unittest.TestCase):
    def test_daten_vollstaendig(self):
        self.assertEqual(s.pruefe_daten(list(QUELLEN.values()), list(MODELLE.values())), [])

    def test_fuenf_modelle_jedes_mit_freigegebener_quelle(self):
        self.assertEqual(len(MODELLE), 5)
        for m in MODELLE.values():
            self.assertTrue(any(QUELLEN[q]["automatisch"] for q in m["urls"]), m["id"])

    def test_freigabe_nur_mit_pruefung(self):
        for q in QUELLEN.values():
            p = q["pruefung"]
            for k in ("datum", "robots", "agb", "technik", "ergebnis"):
                self.assertTrue(p.get(k), f"{q['id']}: {k}")
            self.assertEqual(q["automatisch"], p["ergebnis"] == "freigegeben", q["id"])

    def test_gesperrte_quellen_nur_link(self):
        for qid in ("idealo", "medimax", "ep", "billiger", "coolblue"):   # MediaMarkt seit D34 freigegeben
            self.assertFalse(QUELLEN[qid]["automatisch"], qid)

    def test_heise_freigabe_mit_besitzerentscheid(self):
        self.assertTrue(QUELLEN["heise"]["automatisch"])
        self.assertIn("Besitzer 21.11.2026", QUELLEN["heise"]["pruefung"]["entscheidung"])

    def test_feste_urls_ohne_query_bei_freigegebenen_quellen(self):
        for m in MODELLE.values():
            for qid, url in m["urls"].items():
                if QUELLEN[qid]["automatisch"]:
                    self.assertNotIn("?", url, f"{m['id']} {qid}")
                    self.assertIn(QUELLEN[qid]["domain"], url)


class Vorlagen(unittest.TestCase):
    def test_alternate_lg_mit_versand(self):
        g, _ = s.auswerten_seite(vorlage("alternate_lg65.html"), MODELLE["lg_c6elb_65"], QUELLEN["alternate"], "L", "Z")
        self.assertEqual(len(g), 1)
        a = g[0]
        self.assertEqual((a["preis"], a["versand"], a["gesamt"], a["versand_herkunft"]), (1599.0, 69.99, 1668.99, "json-ld"))
        self.assertEqual((a["haendler"], a["quelle"], a["link"], a["zeit"]), ("Alternate", "eigen", "L", "Z"))

    def test_proshop_ninja_ean_mit_fuehrender_null(self):
        g, _ = s.auswerten_seite(vorlage("proshop_ninja.html"), MODELLE["af_ninja_af500"], QUELLEN["proshop"], "L", "Z")
        self.assertEqual([(a["preis"], a["versand"]) for a in g], [(174.05, 4.99)])

    def test_proshop_versand_punkt_null(self):
        # D7-08: Vorlage nennt Versand nach DE als ".00" EUR
        g, _ = s.auswerten_seite(vorlage("proshop_s26.html"), MODELLE["phone_s26_ultra_256"], QUELLEN["proshop"], "L", "Z")
        self.assertEqual(len(g), 1)
        self.assertEqual((g[0]["versand"], g[0]["versand_herkunft"], g[0]["gesamt"]), (0.0, "json-ld", 969.0))

    def test_vorlagen_ohne_konto_pfade_und_zusatzangebote(self):
        # D7-09: nur Felder, die die Tests brauchen; keine Konto-URLs, keine Service-/Garantietexte
        for name in os.listdir(VORLAGEN):
            t = vorlage(name)
            for verboten in ("myaccount", "loyalty", '"addOn"', "Garantie", "MerchantReturnPolicy", "BreadcrumbList", "Media Markt"):
                self.assertNotIn(verboten, t, f"{name}: {verboten}")

    def test_saturn_produktgruppe_nur_passende_ean_und_eigenes_angebot(self):
        g, prot = s.auswerten_seite(vorlage("saturn_s90h.html"), MODELLE["sam_s90h_65"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual([(a["preis"], a["versand"], a["versand_herkunft"]) for a in g], [(1399.0, 0.0, "seitenzustand")])
        self.assertTrue(any(p["grund"].startswith("EAN passt nicht") for p in prot))

    def test_saturn_marktplatz_wird_verworfen(self):
        g, prot = s.auswerten_seite(vorlage("saturn_s26.html"), MODELLE["phone_s26_ultra_256"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [])
        self.assertIn("Marktplatzangebot (Seitenzustand)", [p["grund"] for p in prot])

    def test_saturn_ninja(self):
        g, _ = s.auswerten_seite(vorlage("saturn_ninja.html"), MODELLE["af_ninja_af500"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual([a["gesamt"] for a in g], [219.99])

    def test_saturn_ohne_preisfeld_kein_verkaeufernachweis(self):
        text = vorlage("saturn_ninja.html").split("<script>window.__PRELOADED_STATE__")[0]
        g, prot = s.auswerten_seite(text, MODELLE["af_ninja_af500"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [])
        self.assertIn("Verkäufer fehlt oder nicht belegt", [p["grund"] for p in prot])

    def test_saturn_preisfeld_mit_anderem_preis(self):
        text = vorlage("saturn_ninja.html").replace('"amount": 219.99', '"amount": 199.99').replace(
            '\\"amount\\":219.99', '\\"amount\\":199.99')
        g, prot = s.auswerten_seite(text, MODELLE["af_ninja_af500"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [])
        self.assertTrue(any("passt nicht zum JSON-LD" in p["grund"] for p in prot), prot)

    def test_saturn_preisfeld_nicht_aus_folgeobjekt(self):
        # D7-04: SKU-Objekt ohne Preis darf den Preis des folgenden Objekts (andere SKU, Marktplatz) nicht übernehmen
        p = produkt(ean="0622356270373", price="219.99")
        del p["offers"]["seller"]
        p["sku"] = "111"
        zustand = ('{"id":"Saturn:de:111","currency":"EUR","isProductOfTypeMarketplace":false,"price":null,'
                   '"productGroupId":1}, {"id":"Saturn:de:222","currency":"EUR","isProductOfTypeMarketplace":true,'
                   '"price":{"__typename":"CofrPriceFeaturePrice","amount":219.99,"shippingCost":0}}')
        text = seite(p) + zustand_skript('{"artikel":[%s]}' % zustand)
        g, prot = s.auswerten_seite(text, MODELLE["af_ninja_af500"], QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [], prot)


class Regeln(unittest.TestCase):
    m = MODELLE["lg_c6elb_65"]
    q = QUELLEN["alternate"]

    def gruende(self, *objekte):
        g, prot = s.auswerten_seite(seite(*objekte), self.m, self.q, "L", "Z")
        return g, [p["grund"] for p in prot]

    def test_gueltig(self):
        g, _ = self.gruende(produkt())
        self.assertEqual(len(g), 1)
        self.assertIsNone(g[0]["versand"])

    def test_gebraucht_verworfen(self):
        g, gr = self.gruende(produkt(itemCondition="https://schema.org/RefurbishedCondition"))
        self.assertEqual((g, gr), ([], ["Zustand RefurbishedCondition"]))

    def test_zustand_fehlt_gilt_neu(self):
        p = produkt()
        del p["offers"]["itemCondition"]
        self.assertEqual(len(self.gruende(p)[0]), 1)

    def test_nicht_lieferbar(self):
        g, gr = self.gruende(produkt(availability="https://schema.org/OutOfStock"))
        self.assertEqual(g, [])
        self.assertTrue(gr[0].startswith("nicht lieferbar"))

    def test_marktplatzhaendler(self):
        g, gr = self.gruende(produkt(seller={"name": "JB-Vertrieb-GmbH"}))
        self.assertEqual(g, [])
        self.assertIn("Marktplatz", gr[0])

    def test_verkaeufer_fehlt(self):
        p = produkt()
        del p["offers"]["seller"]
        self.assertEqual(self.gruende(p)[1], ["Verkäufer fehlt oder nicht belegt"])

    def test_falsche_ean(self):
        g, gr = self.gruende(produkt(ean="4006381333931"))
        self.assertEqual(g, [])
        self.assertTrue(gr[0].startswith("EAN passt nicht"))

    def test_waehrung_und_korridor(self):
        self.assertEqual(self.gruende(produkt(priceCurrency="CHF"))[1], ["Währung CHF"])
        self.assertIn("Korridor", self.gruende(produkt(price="29.99"))[1][0])

    def test_kein_product(self):
        self.assertEqual(self.gruende({"@type": "BreadcrumbList"})[1], ["kein Product im JSON-LD"])

    def test_graph_aggregateoffer_und_typliste(self):
        p = produkt()
        inner = p.pop("offers")
        p["@type"] = ["Product", "Thing"]
        p["offers"] = {"@type": "AggregateOffer", "offers": [inner, dict(inner, price="1499,00")]}
        g, _ = self.gruende({"@graph": [{"@type": "WebPage"}, p]})
        self.assertEqual(sorted(a["preis"] for a in g), [1499.0, 1599.0])

    def test_versand_nur_fuer_deutschland(self):
        sd = [{"@type": "OfferShippingDetails", "shippingRate": {"value": 9.9, "currency": "EUR"},
               "shippingDestination": {"addressCountry": "AT"}},
              {"@type": "OfferShippingDetails", "shippingRate": {"value": "19.90", "currency": "EUR"},
               "shippingDestination": [{"addressCountry": "DE"}]}]
        g, _ = self.gruende(produkt(shippingDetails=sd))
        self.assertEqual(g[0]["versand"], 19.9)

    def test_versand_mehrdeutig_bleibt_unbekannt(self):
        sd = [{"shippingRate": {"value": 0, "currency": "EUR"}}, {"shippingRate": {"value": 69.99, "currency": "EUR"}}]
        g, _ = self.gruende(produkt(shippingDetails=sd))
        self.assertIsNone(g[0]["versand"])

    def test_streichpreis_in_pricespecification(self):
        p = produkt()
        del p["offers"]["price"]
        p["offers"]["priceSpecification"] = [{"priceType": "https://schema.org/ListPrice", "price": 3199},
                                             {"price": 1599, "priceCurrency": "EUR"}]
        self.assertEqual(self.gruende(p)[0][0]["preis"], 1599.0)

    def test_versandregel_mit_beleg(self):
        q = dict(self.q, versandregel={"frei_ab": 1000, "sonst": 5.99, "beleg": "Beispiel"})
        g, _ = s.auswerten_seite(seite(produkt()), self.m, q, "L", "Z")
        self.assertEqual((g[0]["versand"], g[0]["versand_herkunft"]), (0.0, "shopregel"))
        q["versandregel"] = {"frei_ab": 1000, "sonst": 5.99}  # ohne Beleg: nicht verwenden
        g, _ = s.auswerten_seite(seite(produkt()), self.m, q, "L", "Z")
        self.assertEqual(g[0]["versand_herkunft"], "unbekannt")

    def test_unlesbarer_block_und_kommentar(self):
        text = '<script type="application/ld+json">{kaputt</script>' \
               '<script type="application/ld+json"><!-- %s --></script>' % json.dumps(produkt())
        self.assertEqual(len(s.jsonld_bloecke(text)), 1)

    def test_zahlen(self):
        self.assertEqual([s.zahl(x) for x in (1599, "1599.00", "1.599,00", "219,99", "€ 9", True, "abc", ".00", ".5")],
                         [1599.0, 1599.0, 1599.0, 219.99, 9.0, None, None, 0.0, 0.5])

    def test_ean_normalisierung(self):
        self.assertEqual(s.norm_ean("0622356270373"), s.norm_ean("622356270373"))
        self.assertEqual(s.norm_ean("12345"), "")


class Bestpreis(unittest.TestCase):
    def a(self, quelle, haendler, preis, versand):
        return {"quelle": quelle, "haendler": haendler, "preis": preis, "versand": versand,
                "gesamt": None if versand is None else round(preis + versand, 2)}

    def test_gesamtpreis_entscheidet(self):
        best, hinweis, _ = s.bestpreis([self.a("eigen", "Alternate", 1599, 69.99), self.a("eigen", "Saturn", 1649, 0)])
        self.assertEqual(best["haendler"], "Saturn")
        self.assertIsNone(hinweis)

    def test_ohne_versand_nur_hinweis(self):
        best, hinweis, _ = s.bestpreis([self.a("eigen", "Saturn", 1000, 0), self.a("eigen", "Proshop", 969, None)])
        self.assertEqual((best["haendler"], hinweis["haendler"]), ("Saturn", "Proshop"))

    def test_nur_ohne_versand(self):
        best, _, _ = s.bestpreis([self.a("eigen", "Proshop", 969, None)])
        self.assertEqual(best["preis"], 969)

    def test_dublette_eigen_vor_heise(self):
        best, _, alle = s.bestpreis([self.a("heise", "ALTERNATE", 1599, 69.99), self.a("eigen", "Alternate", 1599, 69.99)])
        self.assertEqual(len(alle), 1)
        self.assertEqual(best["quelle"], "eigen")

    def test_leer(self):
        self.assertEqual(s.bestpreis([])[:2], (None, None))

    def test_dublette_nur_bei_gleichem_haendler(self):
        # D7-07: gleicher Wortanfang ist kein gleicher Händler
        _, _, alle = s.bestpreis([self.a("heise", "Elektronik Nord", 500, 0), self.a("heise", "Elektronik Sued", 500, 0)])
        self.assertEqual(len(alle), 2)

    def test_dublette_behaelt_belegten_guenstigeren_gesamtpreis(self):
        # D7-07: zwei direkte Alternate-Treffer zu 1.599 €: der mit kostenlosem Versand bleibt, nicht der zuerst gelieferte
        best, _, alle = s.bestpreis([self.a("eigen", "Alternate", 1599, 69.99), self.a("eigen", "Alternate", 1599, 0)])
        self.assertEqual((len(alle), best["gesamt"]), (1, 1599))

    def test_alias_aus_quellen(self):
        aliase = s.haendler_aliase(list(QUELLEN.values()))
        _, _, alle = s.bestpreis([self.a("heise", "proshop.de", 969, 0), self.a("eigen", "Proshop", 969, 0)], aliase)
        self.assertEqual([a["quelle"] for a in alle], ["eigen"])


class Lauf(unittest.TestCase):
    ROBOTS = {"preisvergleich.heise.de": "User-agent: *\nDisallow: /redir/\n",
              "www.saturn.de": "User-Agent: *\nDisallow: /de/search\n",
              "www.alternate.de": "User-agent: *\nDisallow: /rest/\n",
              "www.proshop.de": "User-agent: *\nDisallow: /Basket/\n",
              "www.mediamarkt.de": "User-Agent: *\nDisallow: /de/search\n"}
    SEITEN = {"alternate": "alternate_lg65.html", "saturn": "saturn_s90h.html", "proshop": "proshop_ninja.html",
              "mediamarkt": "saturn_s90h.html"}   # D34: gleiche Plattform, Präfix im Seitenzustand angepasst

    def holen_fabrik(self, gesperrt=()):
        aufrufe = []

        def holen(url):
            aufrufe.append(url)
            host = url.split("/")[2]
            if host in gesperrt:
                raise s.NichtAbrufbar("HTTP 403")
            if url.endswith("/robots.txt"):
                return self.ROBOTS[host]
            if host == "preisvergleich.heise.de":
                return '<script>var x = {"offers": [{"raw_price": 9999.0, "merchant_name": "Teuer"}]};</script>'
            qid = {"www.saturn.de": "saturn", "www.alternate.de": "alternate", "www.proshop.de": "proshop",
                   "www.mediamarkt.de": "mediamarkt"}[host]
            text = vorlage(self.SEITEN[qid])
            return text.replace("Saturn:de:", "Media:de:") if qid == "mediamarkt" else text
        return holen, aufrufe

    def modelle(self):
        return [MODELLE["lg_c6elb_65"], MODELLE["sam_s90h_65"], MODELLE["af_ninja_af500"]]

    def test_lauf_ohne_netz(self):
        holen, aufrufe = self.holen_fabrik()
        erg = s.lauf(list(QUELLEN.values()), self.modelle(), holen=holen, pause=0, jetzt="2026-11-21T06:00:00+00:00")
        m = erg["modelle"]
        self.assertEqual(m["lg_c6elb_65"]["bestpreis"]["gesamt"], 1668.99)
        self.assertEqual(m["sam_s90h_65"]["bestpreis"]["gesamt"], 1399.0)
        self.assertEqual(m["af_ninja_af500"]["bestpreis"]["haendler"], "Proshop")
        self.assertEqual(m["lg_c6elb_65"]["quellen"]["idealo"]["status"], "nur Link")
        self.assertEqual(m["lg_c6elb_65"]["quellen"]["heise"]["status"], "kein gültiges Angebot")  # 9999 € > Korridor
        # keine nicht freigegebene Quelle abgerufen, robots.txt je Quelle einmal
        self.assertFalse([u for u in aufrufe if "idealo" in u])
        self.assertEqual(sum(u.endswith("robots.txt") for u in aufrufe), 5)   # D34: MediaMarkt dazu
        self.assertEqual(m["sam_s90h_65"]["quellen"]["mediamarkt"]["angebote"][0]["haendler"], "MediaMarkt")
        self.assertEqual(erg["stand"], "2026-11-21T06:00:00+00:00")

    def test_sperre_gilt_fuer_ganzen_lauf(self):
        holen, aufrufe = self.holen_fabrik(gesperrt=("www.saturn.de",))
        erg = s.lauf(list(QUELLEN.values()), self.modelle(), holen=holen, pause=0)
        st = erg["modelle"]["af_ninja_af500"]["quellen"]["saturn"]["status"]
        self.assertTrue(st.startswith("nicht abrufbar"), st)
        self.assertEqual(sum("saturn" in u for u in aufrufe), 1)  # nur der robots-Versuch, kein weiterer Abruf

    def test_robots_verbietet(self):
        holen, aufrufe = self.holen_fabrik()
        self.ROBOTS = dict(self.ROBOTS, **{"www.alternate.de": "User-agent: *\nDisallow: /LG/\n"})
        erg = s.lauf(list(QUELLEN.values()), [MODELLE["lg_c6elb_65"]], holen=holen, pause=0)
        self.assertEqual(erg["modelle"]["lg_c6elb_65"]["quellen"]["alternate"]["status"],
                         "nicht abgefragt: robots.txt verbietet die URL")
        self.assertFalse([u for u in aufrufe if "/html/product/" in u])

    def test_weiterleitung_nicht_auswerten_quelle_bleibt_offen(self):
        holen, aufrufe = self.holen_fabrik()

        def mit_umleitung(url):
            if "/html/product/100198061" in url:
                raise s.Weitergeleitet("Weiterleitung auf https://andere.example/")
            return holen(url)
        erg = s.lauf(list(QUELLEN.values()), [MODELLE["lg_c6elb_65"], MODELLE["phone_s26_ultra_256"]],
                     holen=mit_umleitung, pause=0)
        self.assertTrue(erg["modelle"]["lg_c6elb_65"]["quellen"]["alternate"]["status"].startswith("nicht ausgewertet"))
        self.assertNotIn("alternate", erg["quellen_status"])  # nächste Alternate-URL wird weiter abgefragt
        self.assertIn("100191446", " ".join(aufrufe))

    def test_robots_regel_fuer_eigenen_namen(self):
        rp = s.urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: Kaufberatung-Preispilot", "Disallow: /", "", "User-agent: *", "Disallow:"])
        self.assertFalse(s.url_erlaubt("https://www.proshop.de/a/1", QUELLEN["proshop"], rp)[0])

    def test_challenge_erkennung(self):
        robots_saturn = "User-Agent: *\nDisallow: /cdn-cgi/bm/cv/\nDisallow: /cdn-cgi/challenge-platform/\n"
        self.assertFalse(s.ist_challenge(robots_saturn, "text/plain"))  # Livelauf 21.11.2026: Fehlalarm
        sperre = "<html><script src='/cdn-cgi/challenge-platform/h/b/orchestrate/chl_page/v1'></script></html>"
        self.assertTrue(s.ist_challenge(sperre, "text/html; charset=UTF-8"))
        # D7-03: aktive Challenge und eindeutige Sperrtexte sperren auch mit JSON-LD
        self.assertTrue(s.ist_challenge(sperre + seite(produkt()), "text/html"))
        self.assertTrue(s.ist_challenge("<h1>Access Denied</h1>" + seite(produkt()), "text/html"))
        # passiver Cloudflare-Skriptverweis auf normaler Produktseite mit JSON-LD: keine Sperre
        passiv = "<script src='/cdn-cgi/challenge-platform/scripts/jsd/main.js'></script>"
        self.assertFalse(s.ist_challenge(passiv + seite(produkt()), "text/html"))
        self.assertTrue(s.ist_challenge(passiv, "text/html"))

    def test_robots_html_oder_fliesstext_nicht_lesbar(self):
        # D7-02: HTML-Wartungsseite mit HTTP 200 ist keine robots.txt
        for text in ("<!doctype html><html><body>Wartung, bitte spaeter</body></html>",
                     "Wir sind gleich wieder da.\nDanke fuer Ihre Geduld.", "", "Disallow: /x\n"):
            rp = s.robots_fuer(QUELLEN["proshop"], holen=lambda url, t=text: t)
            self.assertIsInstance(rp, str, repr(text))
            self.assertIn("nicht lesbar", rp)
        rp = s.robots_fuer(QUELLEN["proshop"], holen=lambda url: "# Kommentar\nUser-agent: *\nDisallow: /Basket/\n"
                                                                  "Sitemap: https://www.proshop.de/sitemap.xml\n")
        self.assertNotIsInstance(rp, str)

    def test_keine_weiterleitung_kein_zweiter_abruf(self):
        # D7-01: 3xx wird nicht verfolgt; das Ziel wird nie angefragt
        import http.server
        import threading
        pfade = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                pfade.append(self.path)
                if self.path == "/start":
                    self.send_response(302)
                    self.send_header("Location", "/ziel")
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(b"<html>Ziel</html>")

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            alt = os.environ.pop("NO_PROXY", None), os.environ.get("no_proxy")
            os.environ["no_proxy"] = "127.0.0.1"
            with self.assertRaises(s.Weitergeleitet):
                s.abrufen("http://127.0.0.1:%d/start" % srv.server_address[1])
        finally:
            srv.shutdown()
            srv.server_close()
            if alt[0] is not None:
                os.environ["NO_PROXY"] = alt[0]
            if alt[1] is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = alt[1]
        self.assertEqual(pfade, ["/start"])

    def test_heise_alle_kandidaten_auswahl_nach_dubletten(self):
        # D7-06: heise Alternate 1.500 € frei, Shop B 1.550 € frei; direkt Alternate 1.500 € + 50 € Versand.
        # Nach Dublettenbereinigung (eigen vor heise) muss Shop B mit 1.550 € gewinnen, nicht Alternate mit 1.550 €+.
        heise_seite = '<script>var x = {"offers": [' \
                      '{"raw_price": 1500.0, "merchant_name": "ALTERNATE", "merchant_free_shipping": true}, ' \
                      '{"raw_price": 1540.0, "merchant_name": "Shop B", "merchant_free_shipping": true}]};</script>'
        sd = {"shippingRate": {"value": 50, "currency": "EUR"}, "shippingDestination": {"addressCountry": "DE"}}
        alternate_seite = seite(produkt(price="1500.00", shippingDetails=sd))

        def holen(url):
            if url.endswith("robots.txt"):
                return "User-agent: *\nDisallow: /redir/\n"
            return heise_seite if "heise" in url else alternate_seite
        quellen = [q for q in QUELLEN.values() if q["id"] in ("alternate", "heise", "idealo", "mediamarkt")]
        erg = s.lauf(quellen, [MODELLE["lg_c6elb_65"]], holen=holen, pause=0)
        m = erg["modelle"]["lg_c6elb_65"]
        self.assertEqual(len(m["quellen"]["heise"]["angebote"]), 2)
        self.assertEqual((m["bestpreis"]["haendler"], m["bestpreis"]["gesamt"]), ("Shop B", 1540.0))

    def test_url_pruefung(self):
        q = QUELLEN["proshop"]
        rp = s.urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Disallow:"])
        self.assertFalse(s.url_erlaubt("https://www.proshop.de/x?s=1", q, rp)[0])
        self.assertFalse(s.url_erlaubt("https://www.proshop.de/Basket/x", q, rp)[0])
        self.assertFalse(s.url_erlaubt("https://evil.example/x", q, rp)[0])
        self.assertFalse(s.url_erlaubt("http://www.proshop.de/x", q, rp)[0])
        self.assertTrue(s.url_erlaubt("https://www.proshop.de/Heissluftfritteusen/x/1", q, rp)[0])

    def test_heise_bei_freigabe_ueber_preiswecker(self):
        heise_seite = '<script>var x = {"offers": [{"raw_price": 179.0, "merchant_name": "Shop A", ' \
                      '"merchant_free_shipping": true}, {"raw_price": 20.0, "merchant_name": "Zubehoer"}]};</script>'
        quellen = copy.deepcopy(list(QUELLEN.values()))
        for q in quellen:
            q["automatisch"] = q["id"] == "heise"
            q["pruefung"]["ergebnis"] = "freigegeben" if q["automatisch"] else q["pruefung"]["ergebnis"]

        def holen(url):
            return "User-agent: *\nDisallow: /redir/\n" if url.endswith("robots.txt") else heise_seite
        erg = s.lauf(quellen, [MODELLE["af_ninja_af500"]], holen=holen, pause=0)
        b = erg["modelle"]["af_ninja_af500"]["bestpreis"]
        self.assertEqual((b["quelle"], b["haendler"], b["gesamt"]), ("heise", "Shop A", 179.0))
        self.assertTrue(b["link"].startswith("https://preisvergleich.heise.de/"))
        self.assertNotIn("/redir/", b["link"])


def saturn_text(zustand_objekte, preis="219.99", sku="111"):
    p = produkt(ean="0622356270373", price=preis)
    del p["offers"]["seller"]
    p["sku"] = sku
    z = json.dumps({"artikel": zustand_objekte}, separators=(",", ":"))
    return seite(p) + zustand_skript(z)


def zustand_skript(roh):
    """Seitenzustand wie auf der echten Saturn-Seite: JavaScript-Objektliteral in window.__PRELOADED_STATE__."""
    return "<script>window.__PRELOADED_STATE__ = %s;</script>" % roh


class Runde2(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r2 (21.11.2026)."""
    m = MODELLE["af_ninja_af500"]

    def saturn(self, objekte, **kw):
        return s.auswerten_seite(saturn_text(objekte, **kw), self.m, QUELLEN["saturn"], "L", "Z")

    def obj(self, sku="111", mp=False, amount=219.99, versand=0, erst_typename=False):
        o = {"id": "Saturn:de:" + sku, "currency": "EUR", "isProductOfTypeMarketplace": mp,
             "price": {"__typename": "CofrPriceFeaturePrice", "amount": amount, "shippingCost": versand}}
        return dict({"__typename": "CofrPriceFeature"}, **o) if erst_typename else o

    def test_saturn_gueltig_mit_vollstaendigem_objekt(self):
        g, prot = self.saturn([self.obj()])
        self.assertEqual([(a["preis"], a["versand"], a["versand_herkunft"]) for a in g], [(219.99, 0.0, "seitenzustand")], prot)
        # echte Saturn-Seite 21.11.2026: das Preisobjekt beginnt mit __typename, id folgt danach
        g, prot = self.saturn([{"id": "Saturn:de:111", "price": {"installment": None}}, self.obj(erst_typename=True)])
        self.assertEqual([a["gesamt"] for a in g], [219.99], prot)

    def test_d7_10_negativer_versand_und_nan(self):
        g, _ = self.saturn([self.obj(versand=-500)])
        self.assertTrue(all(a["gesamt"] is None or a["gesamt"] >= a["preis"] for a in g), g)
        z = saturn_text([self.obj()]).replace("219.99,", "NaN,", 1)  # amount im Seitenzustand
        self.assertIn("NaN", z)
        g, _ = s.auswerten_seite(z, self.m, QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [])
        self.assertFalse(s.betrag_ok(float("nan")))
        self.assertFalse(s.betrag_ok(-1.0))

    def test_d7_04_folgeobjekt_mit_anderer_feldreihenfolge(self):
        ohne_preis = {"id": "Saturn:de:111", "currency": "EUR", "isProductOfTypeMarketplace": False, "price": None}
        g, _ = self.saturn([ohne_preis, self.obj(sku="222", mp=True, erst_typename=True)])
        self.assertEqual(g, [])

    def test_d7_11_sperrtext_spaet_oder_als_text_plain(self):
        self.assertTrue(s.ist_challenge("<h1>Access Denied</h1>", "text/plain"))
        self.assertTrue(s.ist_challenge("x" * 30000 + "<h1>Access Denied</h1>" + seite(produkt()), "text/html"))
        robots_saturn = "User-Agent: *\nDisallow: /cdn-cgi/challenge-platform/\n"
        self.assertFalse(s.ist_challenge(robots_saturn, "text/plain"))

    def test_d7_12_automatisch_nur_echtes_true(self):
        quellen = copy.deepcopy(list(QUELLEN.values()))
        for q in quellen:
            if q["id"] == "mediamarkt":
                q["automatisch"] = "false"
        self.assertTrue(any("true oder false" in f for f in s.pruefe_daten(quellen, list(MODELLE.values()))))
        aufrufe = []
        # D34: Modell mit fester MediaMarkt-URL (LG hat keine mehr)
        erg = s.lauf(quellen, [MODELLE["sam_s90h_65"]], holen=lambda u: aufrufe.append(u) or "User-agent: *\n", pause=0)
        self.assertFalse([u for u in aufrufe if "mediamarkt" in u])
        self.assertEqual(erg["modelle"]["sam_s90h_65"]["quellen"]["mediamarkt"]["status"], "nur Link")

    def test_d7_07_aehnliche_namen_ohne_alias_getrennt(self):
        a = lambda h, v: {"quelle": "heise", "haendler": h, "preis": 969, "versand": v, "gesamt": 969 + v}
        best, _, alle = s.bestpreis([a("Proshop", 50), a("Pro-Shop", 0)])
        self.assertEqual((len(alle), best["gesamt"]), (2, 969))

    def test_d7_02_teilantwort_und_lesegrenze(self):
        import http.server
        import threading

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = b"User-agent: *\nDisallow: " if self.path == "/teil" else b"User-agent: *\n" + b"#" * 200
                self.send_response(206 if self.path == "/teil" else 200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        basis = "http://127.0.0.1:%d" % srv.server_address[1]
        alt_grenze, alt_proxy = s.MAX_BYTES, os.environ.get("no_proxy")
        os.environ["no_proxy"] = "127.0.0.1"
        try:
            with self.assertRaises(s.NichtAbrufbar):
                s.abrufen(basis + "/teil")
            s.MAX_BYTES = 100
            with self.assertRaises(s.NichtAbrufbar):
                s.abrufen(basis + "/gross")
            s.MAX_BYTES = alt_grenze
            self.assertTrue(s.abrufen(basis + "/gross").startswith("User-agent"))
        finally:
            s.MAX_BYTES = alt_grenze
            srv.shutdown()
            srv.server_close()
            if alt_proxy is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = alt_proxy


class Runde3(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r3 (21.11.2026)."""
    m = MODELLE["af_ninja_af500"]

    def test_d7_14_doppelter_marktplatzschluessel_kein_nachweis(self):
        roh = ('{"id":"Saturn:de:111","currency":"EUR","isProductOfTypeMarketplace":true,'
               '"isProductOfTypeMarketplace":false,'
               '"price":{"__typename":"CofrPriceFeaturePrice","amount":219.99,"shippingCost":0}}')
        p = produkt(ean="0622356270373", price="219.99")
        del p["offers"]["seller"]
        p["sku"] = "111"
        text = seite(p) + zustand_skript('{"artikel":[%s]}' % roh)
        self.assertIsNone(s.mms_preisfeld(text, "Saturn:de:", "111"))
        g, prot = s.auswerten_seite(text, self.m, QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [], prot)
        # Gegenprobe: ohne Dublette bleibt das Eigenangebot gültig
        ok = roh.replace('"isProductOfTypeMarketplace":true,', "", 1)
        text = seite(p) + zustand_skript('{"artikel":[%s]}' % ok)
        self.assertEqual(s.mms_preisfeld(text, "Saturn:de:", "111"), (False, 219.99, 0.0))

    def test_d7_11_captcha_aufforderung_und_robots_pfad(self):
        for sperr in ("Please complete the CAPTCHA to continue.", "Bitte bestätigen Sie, dass Sie kein Roboter sind.",
                      "I'm not a robot", "Verify you are human"):
            self.assertTrue(s.ist_challenge(sperr, "text/plain"), sperr)
            self.assertTrue(s.ist_challenge("x" * 30000 + "<h1>%s</h1>" % sperr + seite(produkt()), "text/html"), sperr)
        robots = ("User-agent: *\nDisallow: /cdn-cgi/challenge-platform/h/b/orchestrate/\n"
                  "Disallow: /cdn-cgi/chl_page\nAllow: /\n")
        self.assertFalse(s.ist_challenge(robots, "text/plain"))
        self.assertFalse(s.ist_challenge(seite(produkt()) + '<form><div class="g-recaptcha"></div></form>', "text/html"))

    def test_d7_02_gekuerzte_200_antwort(self):
        import http.server
        import socket
        import threading

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                voll = b"User-agent: *\nDisallow: /de/product/\n"
                body = voll[:24] if self.path == "/kurz" else voll
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                if self.path.startswith("/chunk"):
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    kopf = b"%x\r\n" % len(voll)
                    self.wfile.write({"/chunk": kopf + voll[:10],  # Chunk endet vorzeitig
                                      "/chunk0": kopf + voll + b"\r\n0",  # D7-02 r4: Ende nach "0"
                                      "/chunk0crlf": kopf + voll + b"\r\n0\r\n",  # ohne Leerzeile
                                      "/chunkok": kopf + voll + b"\r\n0\r\n\r\n"}[self.path])
                else:
                    self.send_header("Content-Length", str(len(voll)))
                    self.end_headers()
                    self.wfile.write(body)
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_WR)
                self.close_connection = True

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        basis = "http://127.0.0.1:%d" % srv.server_address[1]
        alt_proxy = os.environ.get("no_proxy")
        os.environ["no_proxy"] = "127.0.0.1"
        try:
            for pfad in ("/kurz", "/chunk", "/chunk0", "/chunk0crlf"):
                with self.assertRaises(s.NichtAbrufbar, msg=pfad):
                    s.abrufen(basis + pfad)
            self.assertIn("Disallow: /de/product/", s.abrufen(basis + "/voll"))
            self.assertIn("Disallow: /de/product/", s.abrufen(basis + "/chunkok"))
            r = s.robots_fuer({"domain": "x"}, holen=lambda u: s.abrufen(basis + "/kurz"))
            self.assertIsInstance(r, str)  # nicht lesbar -> Quelle nicht abfragen
        finally:
            srv.shutdown()
            srv.server_close()
            if alt_proxy is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = alt_proxy


class Runde4(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r4 (22.11.2026)."""
    m = MODELLE["af_ninja_af500"]

    def test_d7_15_zweites_preisobjekt_andere_feldfolge(self):
        eigen = {"id": "Saturn:de:111", "currency": "EUR", "isProductOfTypeMarketplace": False,
                 "price": {"__typename": "CofrPriceFeaturePrice", "amount": 219.99, "shippingCost": 0}}
        markt = {"__typename": "CofrPriceFeature", "isProductOfTypeMarketplace": True, "currency": "EUR",
                 "id": "Saturn:de:111",
                 "price": {"__typename": "CofrPriceFeaturePrice", "amount": 219.99, "shippingCost": 0}}
        text = saturn_text([eigen, markt])
        self.assertIsNone(s.mms_preisfeld(text, "Saturn:de:", "111"))
        g, prot = s.auswerten_seite(text, self.m, QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [], prot)
        # Gegenprobe: zwei gleichlautende Preisobjekte in beliebiger Feldfolge bleiben gültig
        gleich = dict(markt, isProductOfTypeMarketplace=False)
        self.assertEqual(s.mms_preisfeld(saturn_text([eigen, gleich]), "Saturn:de:", "111"), (False, 219.99, 0.0))
        self.assertEqual(s.mms_preisfeld(saturn_text([gleich]), "Saturn:de:", "111"), (False, 219.99, 0.0))
        # echte Saturn-Seite 22.11.2026: Abhol-/Liefermerkmale tragen dieselbe id und ein eigenes Marktplatzfeld
        abholung = {"__typename": "CofrPickupFeature", "id": "Saturn:de:111", "isProductOfTypeMarketplace": False}
        lieferung = {"__typename": "CofrDeliveryFeature", "id": "Saturn:de:111", "shippingCost": 0,
                     "isProductOfTypeMarketplace": False}
        verweis = {"id": "Saturn:de:111", "price": {"installment": None}}
        self.assertEqual(s.mms_preisfeld(saturn_text([verweis, abholung, gleich, lieferung]), "Saturn:de:", "111"),
                         (False, 219.99, 0.0))
        # unlesbarer Zustand (unausgeglichene Klammern) ist nie ein Nachweis
        z = json.dumps({"artikel": [gleich]}, separators=(",", ":"))
        p = produkt(ean="0622356270373", price="219.99")
        del p["offers"]["seller"]
        p["sku"] = "111"
        self.assertIsNone(s.mms_preisfeld(seite(p) + zustand_skript(z[:-1] + ',"x":[{{{{]}'), "Saturn:de:", "111"))

    def test_d7_11_r4_sichtbarer_text_und_passive_inhalte(self):
        sperr = "Please complete the <strong>CAPTCHA</strong> to continue."
        self.assertTrue(s.ist_challenge(sperr, "text/plain"))
        self.assertTrue(s.ist_challenge(seite(produkt()) + "<p>%s</p>" % sperr, "text/html"))
        self.assertTrue(s.ist_challenge("<p>Ich&nbsp;bin kein Roboter</p>", "text/html"))
        robots = "User-agent: *\nDisallow: /cdn-cgi/challenge-platform/h/b/orchestrate/\n"
        self.assertFalse(s.ist_challenge(robots, "text/plain"))
        self.assertFalse(s.ist_challenge(robots, "text/html"))
        vorlage_inaktiv = seite(produkt()) + "<template><label>Ich bin kein Roboter</label></template>"
        self.assertFalse(s.ist_challenge(vorlage_inaktiv, "text/html"))
        self.assertFalse(s.ist_challenge(seite(produkt()) + "<script>var t='Access Denied';</script>", "text/html"))


class Runde5(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r5 (22.11.2026), Umbau der drei Prüfstellen."""
    m = MODELLE["af_ninja_af500"]

    @staticmethod
    def preis(sku="111", mp=False, amount=219.99, **extra):
        o = {"__typename": "CofrPriceFeature", "id": "Saturn:de:" + sku, "currency": "EUR",
             "isProductOfTypeMarketplace": mp,
             "price": {"__typename": "CofrPriceFeaturePrice", "amount": amount, "shippingCost": 0}}
        o.update(extra)
        return o

    def test_d7_15_unvollstaendiges_oder_doppelt_typisiertes_preisobjekt(self):
        ohne_waehrung = {"__typename": "CofrMediaAssetsFeature", "id": "Saturn:de:111",
                         "price": {"__typename": "CofrPriceFeaturePrice", "amount": 229.99}}
        self.assertIsNone(s.mms_preisfeld(saturn_text([self.preis(), ohne_waehrung]), "Saturn:de:", "111"))
        z = json.dumps({"artikel": [self.preis()]}, separators=(",", ":"))
        doppelt = z[:-2] + ',{"__typename":"CofrPriceFeature","__typename":"CofrMediaAssetsFeature",' \
                           '"id":"Saturn:de:111","isProductOfTypeMarketplace":true}]}'
        p = produkt(ean="0622356270373", price="219.99")
        del p["offers"]["seller"]
        p["sku"] = "111"
        text = seite(p) + zustand_skript(doppelt)
        self.assertIsNone(s.mms_preisfeld(text, "Saturn:de:", "111"))
        g, prot = s.auswerten_seite(text, self.m, QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [], prot)

    def test_d7_18_grosses_medienobjekt_stoert_nicht(self):
        medien = {"__typename": "CofrMediaAssetsFeature", "media": [{"a": {"b": i}} for i in range(200)],
                  "id": "Saturn:de:111"}
        self.assertEqual(s.mms_preisfeld(saturn_text([medien, self.preis()]), "Saturn:de:", "111"), (False, 219.99, 0.0))

    def test_zustand_wie_echte_seite(self):
        # echte Saturn-Seite 22.11.2026: Objektliteral mit undefined, Verweisschlüssel mit eingebetteten Anführungen
        roh = ('{"a":{"error":undefined,"CofrPriceFeature:{\\"id\\":\\"Saturn:de:111\\"}":%s},"b":[undefined]}'
               % json.dumps(self.preis()))
        p = produkt(ean="0622356270373", price="219.99")
        del p["offers"]["seller"]
        p["sku"] = "111"
        self.assertEqual(s.mms_preisfeld(seite(p) + zustand_skript(roh), "Saturn:de:", "111"), (False, 219.99, 0.0))
        zwei = seite(p) + zustand_skript(roh) + zustand_skript(roh)  # zwei Zuweisungen: mehrdeutig
        self.assertIsNone(s.mms_preisfeld(zwei, "Saturn:de:", "111"))

    def test_d7_11_auszeichnung_im_wort(self):
        self.assertTrue(s.ist_challenge(seite(produkt()) + "<p>Please complete the CAP<strong>T</strong>CHA "
                                        "to continue.</p>", "text/html"))
        self.assertTrue(s.ist_challenge("<p>Ich bin kein Ro<span>bo</span>ter</p>", "text/html"))

    def test_d7_17_passive_merkmale_sperren_nicht_aktive_schon(self):
        p = seite(produkt())
        self.assertFalse(s.ist_challenge(p + "<template><div id='px-captcha'></div></template>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<script>const label='px-captcha';</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<!-- Access Denied -->", "text/html"))
        robots = "User-agent: *\n# /cdn-cgi/challenge-platform/h/b/orchestrate/\nDisallow: /cdn-cgi/\n"
        self.assertFalse(s.ist_challenge(robots, "text/plain"))
        self.assertFalse(s.ist_challenge(robots, "text/html"))
        self.assertTrue(s.ist_challenge(p + "<div id='px-captcha'></div>", "text/html"))
        self.assertTrue(s.ist_challenge("<script>window._cf_chl_opt={cvId:'3'};</script>", "text/html"))
        self.assertTrue(s.ist_challenge('<script src="/cdn-cgi/challenge-platform/h/b/orchestrate/chl_page/v1">'
                                        "</script>", "text/html"))
        self.assertTrue(s.ist_challenge("<title>Just a moment...</title>", "text/html"))

    def test_d7_02_d7_16_rahmen_streng(self):
        import http.server
        import socket
        import threading
        voll = b"User-agent: *\r\nDisallow: /de/product/\r\n"
        kopf = b"%x\r\n" % len(voll) + voll + b"\r\n"
        antworten = {
            "/lf": ("chunked", kopf + b"0\r\n\n"),  # D7-02 r5: Abschluss nur LF
            "/trailer": ("chunked", kopf + b"0\r\nX-Pruef: 1\r\n\r\n"),  # gültig mit Trailer
            "/leer_te": ("chunked ", kopf),  # D7-16: Leerzeichen, Endchunk fehlt
            "/leer_te_ok": ("chunked ", kopf + b"0\r\n\r\n"),  # D7-16: Leerzeichen, vollständig
            "/gzip": ("gzip, chunked", kopf + b"0\r\n\r\n"),  # anderer Rahmen
            "/offen": (None, voll),  # weder Länge noch chunked: Ende nur durch Verbindungsabbau
            "/beides": ("chunked", kopf + b"0\r\n\r\n"),  # chunked und Content-Length zugleich
            "/ende_ohne_crlf": ("chunked", b"%x\r\n" % len(voll) + voll + b"XX0\r\n\r\n"),
        }

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                te, body = antworten[self.path]
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                if te:
                    self.send_header("Transfer-Encoding", te)
                if self.path == "/beides":
                    self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_WR)
                self.close_connection = True

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        basis = "http://127.0.0.1:%d" % srv.server_address[1]
        alt_proxy = os.environ.get("no_proxy")
        os.environ["no_proxy"] = "127.0.0.1"
        try:
            for pfad in ("/lf", "/leer_te", "/gzip", "/offen", "/beides", "/ende_ohne_crlf"):
                with self.assertRaises(s.NichtAbrufbar, msg=pfad):
                    s.abrufen(basis + pfad)
            for pfad in ("/trailer", "/leer_te_ok"):
                self.assertIn("Disallow: /de/product/", s.abrufen(basis + pfad), pfad)
            r = s.robots_fuer({"domain": "x"}, holen=lambda u: s.abrufen(basis + "/lf"))
            self.assertIsInstance(r, str)
        finally:
            srv.shutdown()
            srv.server_close()
            if alt_proxy is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = alt_proxy


class Runde6(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r6 (22.11.2026)."""
    m = MODELLE["af_ninja_af500"]

    def eigen(self, text):
        g, prot = s.auswerten_seite(text, self.m, QUELLEN["saturn"], "L", "Z")
        return g, prot

    def test_d7_r6_01_zustand_nur_aus_ausfuehrbarem_skript(self):
        gut = saturn_text([Runde5.preis()])
        self.assertEqual(s.mms_preisfeld(gut, "Saturn:de:", "111"), (False, 219.99, 0.0))
        self.assertEqual(len(self.eigen(gut)[0]), 1)
        teil = gut.index("<script>window.__PRELOADED_STATE__")
        jsonld, zustand = gut[:teil], gut[teil:]
        varianten = {
            "html_kommentar": jsonld + "<!--" + zustand + "-->",
            "template": jsonld + "<template>" + zustand + "</template>",
            "datentyp": jsonld + zustand.replace("<script>", '<script type="text/x-template">'),
            "mit_src": jsonld + zustand.replace("<script>", '<script src="/a.js">'),
            "skriptkommentar": jsonld + zustand.replace("<script>", "<script>/*").replace(";</script>", "*/</script>"),
            "angehaengt": jsonld + zustand.replace(";</script>", ".artikel;</script>"),
            "oder": jsonld + zustand.replace(";</script>", " || {};</script>"),
            "zeilenumbruch": jsonld + zustand.replace(";</script>", "\n.artikel</script>"),
        }
        for name, text in varianten.items():
            self.assertIsNone(s.mms_preisfeld(text, "Saturn:de:", "111"), name)
            self.assertEqual(self.eigen(text)[0], [], name)
        # Seit D7-R8-03 (Rohtext statt Maske): auch der Name in einer Zeichenkette eines anderen Skripts verwirft
        # den Nachweis (sichere Richtung; die echte Seite nennt den Namen nur im Zustandsskript, Livelauf 22.11.)
        mit_string = gut + "<script>var t = 'window.__PRELOADED_STATE__ = {}';</script>"
        self.assertIsNone(s.mms_preisfeld(mit_string, "Saturn:de:", "111"))
        ohne_semikolon = jsonld + zustand.replace(";</script>", "</script>")
        self.assertEqual(s.mms_preisfeld(ohne_semikolon, "Saturn:de:", "111"), (False, 219.99, 0.0))

    def test_d7_17_skriptstring_und_template_ohne_jsonld(self):
        p = seite(produkt())
        self.assertFalse(s.ist_challenge(p + "<script>const label = '_cf_chl_opt = {}';</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<script>// _cf_chl_opt = {\n</script>", "text/html"))
        self.assertFalse(s.ist_challenge("<html><body><p>Hallo</p><template><div id='px-captcha'></div></template>"
                                         "</body></html>", "text/html"))
        self.assertFalse(s.ist_challenge("<p>Hallo</p><script>var s = 'captcha';</script><!-- captcha -->",
                                         "text/html"))
        self.assertTrue(s.ist_challenge(p + "<script>var a = 1; window._cf_chl_opt = {cvId: '3'};</script>",
                                        "text/html"))
        self.assertTrue(s.ist_challenge("<p>Hallo</p><div class='g-recaptcha'></div>", "text/html"))

    def test_d7_r6_02_sperrtitel_nach_vorangestelltem_text(self):
        p = seite(produkt())
        self.assertTrue(s.ist_challenge("<p>Saturn</p><title>Just a moment...</title>" + p, "text/html"))
        self.assertTrue(s.ist_challenge(p + "<p>Saturn</p><title> Just a moment...</title>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<p>Just a moment, Bilder laden</p>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<template><title>Just a moment...</title></template>", "text/html"))

    def test_d7_r6_03_robots_mit_erweiterungsfeld(self):
        robots = "User-agent: *\nX-Extension: yes\n# Please complete the CAPTCHA to continue\nDisallow: /x\n"
        for typ in ("text/plain", "text/html"):
            self.assertFalse(s.ist_challenge(robots, typ), typ)
        rp = s.robots_fuer({"domain": "x"}, holen=lambda u: robots)
        self.assertNotIsInstance(rp, str)
        self.assertTrue(rp.can_fetch(s.UA_TOKEN, "https://x/de/product/1"))
        self.assertFalse(rp.can_fetch(s.UA_TOKEN, "https://x/x"))
        # Fließtext mit Sperraufforderung bleibt Sperrseite
        self.assertTrue(s.ist_challenge("Please complete the CAPTCHA to continue\n", "text/plain"))

    def test_d7_r6_04_content_length_nur_ascii_ziffern(self):
        import http.server
        import socket
        import threading
        voll = b"User-agent: *\r\nDisallow: /de/product/\r\n"
        laengen = {"/hoch2": "²", "/unterstrich": "4_0", "/ok": str(len(voll)), "/ok_leer": " %d " % len(voll)}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", laengen[self.path])
                self.end_headers()
                self.wfile.write(voll)
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_WR)
                self.close_connection = True

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        basis = "http://127.0.0.1:%d" % srv.server_address[1]
        alt_proxy = os.environ.get("no_proxy")
        os.environ["no_proxy"] = "127.0.0.1"
        try:
            for pfad in ("/hoch2", "/unterstrich"):
                with self.assertRaises(s.NichtAbrufbar, msg=pfad):
                    s.abrufen(basis + pfad)
                r = s.robots_fuer({"domain": "x"}, holen=lambda u, pfad=pfad: s.abrufen(basis + pfad))
                self.assertIsInstance(r, str, pfad)
            for pfad in ("/ok", "/ok_leer"):
                self.assertIn("Disallow: /de/product/", s.abrufen(basis + pfad), pfad)
        finally:
            srv.shutdown()
            srv.server_close()
            if alt_proxy is None:
                os.environ.pop("no_proxy", None)
            else:
                os.environ["no_proxy"] = alt_proxy


class Runde7(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r7 (22.11.2026)."""
    m = MODELLE["af_ninja_af500"]

    def teile(self):
        gut = saturn_text([Runde5.preis()])
        i = gut.index("<script>window.__PRELOADED_STATE__")
        return gut, gut[:i], gut[i:]

    def kein_nachweis(self, text, name):
        self.assertIsNone(s.mms_preisfeld(text, "Saturn:de:", "111"), name)
        g, _ = s.auswerten_seite(text, self.m, QUELLEN["saturn"], "L", "Z")
        self.assertEqual(g, [], name)

    def test_d7_r7_01_src_ohne_wert(self):
        gut, jsonld, zustand = self.teile()
        self.kein_nachweis(jsonld + zustand.replace("<script>", "<script src>"), "src_ohne_wert")
        self.kein_nachweis(jsonld + zustand.replace("<script>", '<script src="">'), "src_leer")

    def test_d7_r7_02_positivliste_zuweisung(self):
        gut, jsonld, zustand = self.teile()
        self.assertEqual(s.mms_preisfeld(gut, "Saturn:de:", "111"), (False, 219.99, 0.0))
        varianten = {
            "template_literal": zustand.replace(";</script>", "`x`;</script>"),
            "fremdes_ziel": zustand.replace("<script>window.", "<script>const other = {window: {}}; other.window."),
            "fremdes_ziel_ohne_vorspann": zustand.replace("<script>window.", "<script>other.window."),
            "weiterer_code": zustand.replace(";</script>", "; window.__PRELOADED_STATE__ = {};</script>"),
            "zweites_skript": zustand + "<script>window.__PRELOADED_STATE__.artikel = [];</script>",
        }
        for name, z in varianten.items():
            self.kein_nachweis(jsonld + z, name)
        # Leerraum vor der Zuweisung (echte Seiten formatieren unterschiedlich) bleibt gültig
        self.assertEqual(s.mms_preisfeld(jsonld + zustand.replace("<script>", "<script>\n  "), "Saturn:de:", "111"),
                         (False, 219.99, 0.0))

    def test_d7_r7_03_html_kommentar_im_skript(self):
        p = seite(produkt())
        self.assertFalse(s.ist_challenge(p + "<script><!-- _cf_chl_opt = {}\n</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<script>var a = 1;\n--> _cf_chl_opt = {}\n</script>", "text/html"))
        self.assertTrue(s.ist_challenge(p + "<script>var a = 1 --> 0;\n_cf_chl_opt = {}\n</script>", "text/html"))

    def test_d7_r7_04_titel_mit_zeilenumbruch(self):
        p = seite(produkt())
        self.assertTrue(s.ist_challenge("<p>Saturn</p><title>Just\n a moment...</title>" + p, "text/html"))
        self.assertTrue(s.ist_challenge(p + "<title>\n\tJust\ta   moment</title>", "text/html"))

    def test_d7_r7_05_jsonld_nur_als_echter_block(self):
        self.assertTrue(s.ist_challenge("<!-- application/ld+json --><div class='g-recaptcha'></div>", "text/html"))
        self.assertTrue(s.ist_challenge("<template><script type='application/ld+json'>{}</script></template>"
                                        "<div class='g-recaptcha'></div>", "text/html"))
        self.assertFalse(s.ist_challenge(seite(produkt()) + "<div class='g-recaptcha'></div>", "text/html"))


class Runde8(unittest.TestCase):
    """Regressionstests zur Codex-Nachprüfung r8 (22.11.2026, Abschluss nach Besitzerentscheid)."""
    m = MODELLE["af_ninja_af500"]
    teile = Runde7.teile
    kein_nachweis = Runde7.kein_nachweis

    def nachweis(self, text, name):
        self.assertEqual(s.mms_preisfeld(text, "Saturn:de:", "111"), (False, 219.99, 0.0), name)

    def test_d7_r8_01_doppeltes_typattribut(self):
        gut, jsonld, zustand = self.teile()
        self.nachweis(gut, "ausgang")
        # Browser nimmt den ersten Wert: Datenblock, nie ausgeführt
        self.kein_nachweis(jsonld + zustand.replace("<script>", '<script type="application/json" type="text/javascript">'),
                           "daten_zuerst")
        # Umgekehrte Reihenfolge wäre im Browser ausführbar, bleibt aber mehrdeutig: kein Nachweis
        self.kein_nachweis(jsonld + zustand.replace("<script>", '<script type="text/javascript" type="application/json">'),
                           "js_zuerst")
        # Challenge-Erkennung folgt dem Browser (erster Wert): ausführbar -> Merkmal zählt, Datenblock -> nicht
        p = seite(produkt())
        self.assertTrue(s.ist_challenge(p + '<script type="text/javascript" type="application/json">_cf_chl_opt = {}'
                                            "</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + '<script type="application/json" type="text/javascript">_cf_chl_opt = {}'
                                             "</script>", "text/html"))

    def test_d7_r8_02_nur_ascii_leerraum(self):
        gut, jsonld, zustand = self.teile()
        for zeichen in ("\u0085", "\u001c", " "):
            self.kein_nachweis(jsonld + zustand.replace("<script>", "<script>" + zeichen), f"vorne {zeichen!r}")
            self.kein_nachweis(jsonld + zustand.replace("__ =", "__" + zeichen + "="), f"zuweisung {zeichen!r}")
            self.kein_nachweis(jsonld + zustand.replace(";</script>", ";" + zeichen + "</script>"), f"ende {zeichen!r}")
        self.nachweis(jsonld + zustand.replace("<script>", "<script>\t\f\v \n"), "ascii")

    def test_d7_r8_03_zustand_in_anderem_skript(self):
        gut, jsonld, zustand = self.teile()
        varianten = {
            "template_interpolation": "<script>const n = `${(window.__PRELOADED_STATE__ = {})}`;</script>",
            "eckige_klammern": '<script>window["__PRELOADED_STATE__"] = {};</script>',
            "nur_zeichenkette": '<script>var k = "__PRELOADED_STATE__";</script>',
        }
        for name, z in varianten.items():
            self.kein_nachweis(jsonld + zustand + z, name)
        # R3-02 (Neuansatz): auch Daten-Skripte und Kommentare mit dem Merkmal verwerfen (Rohtext genau eine Fundstelle)
        self.kein_nachweis(jsonld + zustand + '<script type="application/json">"__PRELOADED_STATE__"</script>', "daten")
        self.kein_nachweis(jsonld + zustand + "<!-- <script>window.__PRELOADED_STATE__ = {}</script> -->", "kommentar")
        self.nachweis(jsonld + zustand + '<script type="application/json">"anderes"</script><!-- x -->', "passiv")

    def test_d7_r8_04_einzelnes_cr_und_zeilentrenner(self):
        p = seite(produkt())
        for nl in ("\r", " ", " "):
            self.assertTrue(s.ist_challenge(p + f"<script><!-- Kommentar{nl}_cf_chl_opt = {{}}{nl}</script>", "text/html"),
                            f"kommentar endet {nl!r}")
            self.assertFalse(s.ist_challenge(p + f"<script>var a = 1;{nl}--> _cf_chl_opt = {{}}{nl}</script>",
                                             "text/html"), f"zeilenanfang {nl!r}")
        # CRLF wie LF
        self.assertFalse(s.ist_challenge(p + "<script>var a = 1;\r\n--> _cf_chl_opt = {}\r\n</script>", "text/html"))
        gut, jsonld, zustand = self.teile()
        self.nachweis(jsonld + zustand.replace("<script>", "<script>\r\n"), "crlf_saturn")

    def test_d7_r8_05_voller_jsonld_typ(self):
        captcha = "<div class='g-recaptcha'></div>"
        self.assertTrue(s.ist_challenge(captcha, "text/html"))
        for typ in ("text/not-ld+json", "application/ld+jsonx", "x-application/ld+json"):
            self.assertTrue(s.ist_challenge(f"<script type='{typ}'>{{}}</script>" + captcha, "text/html"), typ)
        self.assertFalse(s.ist_challenge("<script type=' Application/LD+JSON '>{}</script>" + captcha, "text/html"))


class NeueQuellenD34(unittest.TestCase):
    """D34 (03.12.2026): MediaMarkt über das MMS-Preisfeld (Präfix Media:de:), Galaxus über den Angebotstyp im
    Seitenzustand (__NEXT_DATA__). Vorlage galaxus_ninja.html: gekürzte echte Seite vom 03.12.2026."""
    # Galaxus führt die AF500 unter einer anderen EAN als das Pilotmodell; für die Auswertung ein Modell mit dieser EAN
    m_gx = dict(MODELLE["af_ninja_af500"], eans=["0622356270366"])

    def gx(self, text=None):
        return s.auswerten_seite(text if text is not None else vorlage("galaxus_ninja.html"), self.m_gx,
                                 QUELLEN["galaxus"], "L", "Z")

    def test_freigaben(self):
        for qid in ("mediamarkt", "galaxus"):
            self.assertTrue(QUELLEN[qid]["automatisch"], qid)
            self.assertEqual(QUELLEN[qid]["pruefung"]["datum"], "2026-12-03")
        self.assertEqual(QUELLEN["mediamarkt"]["mms_praefix"], "Media:de:")
        self.assertEqual(QUELLEN["galaxus"]["verkaeufer_nachweis"], "galaxus_angebotstyp")
        for qid in ("medimax", "ep", "billiger", "coolblue"):
            self.assertFalse(QUELLEN[qid]["automatisch"], qid)
        self.assertIn("Scraping", QUELLEN["idealo"]["pruefung"]["agb"])

    def test_mediamarkt_preisfeld_mit_eigenem_praefix(self):
        text = vorlage("saturn_ninja.html").replace("Saturn:de:", "Media:de:")
        g, _ = s.auswerten_seite(text, MODELLE["af_ninja_af500"], QUELLEN["mediamarkt"], "L", "Z")
        self.assertEqual([(a["haendler"], a["gesamt"]) for a in g], [("MediaMarkt", 219.99)])
        # Saturn-Präfix auf einer MediaMarkt-Quelle ist kein Nachweis
        g, prot = s.auswerten_seite(vorlage("saturn_ninja.html"), MODELLE["af_ninja_af500"], QUELLEN["mediamarkt"], "L", "Z")
        self.assertEqual(g, [])
        self.assertIn("Verkäufer fehlt oder nicht belegt", [p["grund"] for p in prot])

    def test_galaxus_eigenangebot(self):
        g, _ = self.gx()
        self.assertEqual([(a["haendler"], a["preis"], a["versand"], a["gesamt"]) for a in g], [("Galaxus", 202.54, None, None)])

    def test_galaxus_ean_des_pilotmodells_passt_nicht(self):
        g, prot = s.auswerten_seite(vorlage("galaxus_ninja.html"), MODELLE["af_ninja_af500"], QUELLEN["galaxus"], "L", "Z")
        self.assertEqual(g, [])
        self.assertTrue(prot[0]["grund"].startswith("EAN passt nicht"))

    def test_galaxus_marktplatz_und_refurbished_verworfen(self):
        for typ in ("MARKETPLACE", "REFURBISHED"):
            g, prot = self.gx(vorlage("galaxus_ninja.html").replace('"shopOfferType":"RETAIL","id":"T2705624"',
                                                                     f'"shopOfferType":"{typ}","id":"T2705624"'))
            self.assertEqual(g, [], typ)
            self.assertIn(f"Angebot nicht vom Shop ({typ}, Seitenzustand)", [p["grund"] for p in prot])

    def test_galaxus_preis_abweichend(self):
        g, prot = self.gx(vorlage("galaxus_ninja.html").replace('"amountInclusive":202.54', '"amountInclusive":182.28'))
        self.assertEqual(g, [])
        self.assertTrue(any("passt nicht zum JSON-LD" in p["grund"] for p in prot), prot)

    def test_galaxus_kein_eindeutiger_nachweis(self):
        t = vorlage("galaxus_ninja.html")
        zustand = t[t.index('<script id="__NEXT_DATA__"'):t.index("</body>")]
        varianten = {
            "ohne_zustand": t.replace(zustand, ""),
            "zwei_zustaende": t.replace(zustand, zustand + zustand),
            # nur ein Objekt des Artikels widerspricht (Variante mit anderem Typ bzw. Preis)
            "widerspruch_typ": t.replace('"shopOfferType":"RETAIL","id":"T2705624"}}}', '"shopOfferType":"MARKETPLACE","id":"T2705624"}}}', 1),
            "widerspruch_preis": t.replace('"amountInclusive":202.54,"currency":"EUR","amountExclusive":170.2}', '"amountInclusive":199,"currency":"EUR","amountExclusive":170.2}', 1),
            "doppelter_schluessel": t.replace('"databaseId":37855289,"gtin"', '"databaseId":37855289,"databaseId":37855289,"gtin"'),
            "ohne_waehrung": t.replace('"currency":"EUR","amountExclusive":170.2,"__typename"', '"currency":"CHF","amountExclusive":170.2,"__typename"'),
            "nur_angebot_ohne_preis": t.replace('"price":{"amountInclusive":202.54,"currency":"EUR","amountExclusive":170.2,"__typename":"VatMoney"},', ""),
            "anderer_typ_attribut": t.replace('type="application/json"', 'type="text/javascript"'),
            "attribut_doppelt": t.replace('<script id="__NEXT_DATA__"', '<script id="__NEXT_DATA__" id="x"'),
            "unvollstaendig": t.replace("}}}}}}}}</script>", "}}}}}}}</script>"),
        }
        for name, text in varianten.items():
            self.assertNotEqual(text, t, name)
            self.assertIsNone(s.galaxus_angebot(text, "37855289"), name)
            g, prot = self.gx(text)
            self.assertEqual(g, [], name)

    def test_galaxus_sku_und_databaseid_streng(self):
        t = vorlage("galaxus_ninja.html")
        for sku in (None, "", "37855289 ", "0x1", "１２", 37855289):
            self.assertIsNone(s.galaxus_angebot(t, sku), repr(sku))
        self.assertIsNone(s.galaxus_angebot(t.replace('"databaseId":37855289', '"databaseId":"37855289"'), "37855289"))
        self.assertIsNone(s.galaxus_angebot(t.replace('"databaseId":37855289', '"databaseId":true'), "1"))
        self.assertEqual(s.galaxus_angebot(t, "46702185"), ("RETAIL", 219.0))

    def test_galaxus_vorlage_unverdaechtig(self):
        self.assertFalse(s.ist_challenge(vorlage("galaxus_ninja.html"), "text/html"))


class D36Abruf(unittest.TestCase):
    """Codex r1 Preis-Erneuerer (03.12.2026): Budget je Request (D36-01), Sperrstatus bei unklarem Rahmen (D36-02),
    leeres Query (D36-06). Lokaler Server, kein Netz."""

    def setUp(self):
        import http.server
        import threading
        self.treffer = []
        treffer = self.treffer
        self.stopp = stopp = threading.Event()

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                treffer.append(self.path)
                if self.path == "/fuenfhundert":
                    self.send_response(500)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if self.path.startswith("/eof_"):   # N1-01: Status und eine Kopfzeile, dann Verbindungsende ohne Leerzeile
                    if len(treffer) > 1:   # eine Wiederholung bekäme eine harmlose 404
                        self.send_response(404)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    self.wfile.write(b"HTTP/1.1 %s X\r\nX-A: 1\r\n" % self.path[-3:].encode())
                    self.wfile.flush()
                    self.close_connection = True
                    return
                if self.path in ("/kurz_502", "/chunk_502", "/kopfzeile_502"):   # Codex n3: Rahmenfehler nach 502
                    if len(treffer) > 1:   # eine Wiederholung bekäme eine harmlose 404
                        self.send_response(404)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    roh = {"/kurz_502": b"HTTP/1.1 502 X\r\nContent-Length: 9\r\n\r\nA",
                           "/chunk_502": b"HTTP/1.1 502 X\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nAB",
                           "/kopfzeile_502": b"HTTP/1.1 502 X\r\nContent-Length : nope\r\n\r\n"}[self.path]
                    self.wfile.write(roh)
                    self.wfile.flush()
                    self.close_connection = True
                    return
                if self.path.startswith("/laenge_"):   # N1-01 (n2): ungültige oder widersprüchliche Längenangabe
                    if len(treffer) > 1:   # eine Wiederholung bekäme eine harmlose 404
                        self.send_response(404)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    art, status = self.path.split("_")[1:3]
                    self.send_response(int(status))
                    for wert in {"nope": ["nope"], "zwei": ["0", "7"], "gleich": ["0", "0"], "leer": [""]}[art]:
                        self.send_header("Content-Length", wert)
                    self.end_headers()
                    self.close_connection = True
                    return
                if self.path.startswith("/stillstand_"):   # R3-01: Status gelesen, dann bleibt der Kopf stehen
                    if len(treffer) > 1:   # eine Wiederholung bekäme eine harmlose 404
                        self.send_response(404)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    self.wfile.write(b"HTTP/1.1 %s X\r\nX-A: 1\r\n" % self.path[-3:].encode())
                    self.wfile.flush()
                    stopp.wait(2)
                    self.close_connection = True
                    return
                if self.path in ("/429_kopf", "/404_kopf"):   # R2: Headerparser scheitert nach gelesenem Status
                    self.send_response(int(self.path[1:4]))
                    for i in range(101):
                        self.send_header(f"X-K{i}", "1")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                status = {"/429_gzip": 429, "/403_gzip": 403, "/404_gzip": 404, "/502_gzip": 502}[self.path]
                self.send_response(status)
                self.send_header("Transfer-Encoding", "gzip, chunked")   # unklarer Rahmen
                self.end_headers()
                self.wfile.write(b"0\r\n\r\n")
                self.close_connection = True

            def log_message(self, *a):
                pass
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)   # R3-01: Wiederholung parallel bedienen
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.basis = "http://127.0.0.1:%d" % self.srv.server_address[1]
        self.alt = (os.environ.get("no_proxy"), s.PAUSE, s.TIMEOUT)
        os.environ["no_proxy"] = "127.0.0.1"
        s.PAUSE = 0.01
        s.TIMEOUT = 0.5

    def tearDown(self):
        self.stopp.set()
        s.TIMEOUT = self.alt[2]
        self.srv.shutdown()
        self.srv.server_close()
        if self.alt[0] is None:
            os.environ.pop("no_proxy", None)
        else:
            os.environ["no_proxy"] = self.alt[0]
        s.PAUSE = self.alt[1]

    def test_d36_01_vor_versuch_je_request(self):
        import preis_erneuern as pe
        zaehler = []
        with self.assertRaises(s.NichtAbrufbar) as k:
            s.abrufen(self.basis + "/fuenfhundert", vor_versuch=lambda: zaehler.append(1))
        self.assertEqual((len(zaehler), len(self.treffer)), (1, 1))       # Codex n3: 5xx nie wiederholt …
        self.assertFalse(pe.nur_seite(str(k.exception)), str(k.exception))  # … und sperrt die Domain
        # Wiederholung gibt es nur noch bei Netzfehlern ohne gelesenen Status (geschlossener Port): beide gezählt
        import socket
        with socket.socket() as frei:
            frei.bind(("127.0.0.1", 0))
            zu = "http://127.0.0.1:%d/" % frei.getsockname()[1]
        zaehler.clear()
        with self.assertRaises(s.NichtAbrufbar):
            s.abrufen(zu, vor_versuch=lambda: zaehler.append(1))
        self.assertEqual(len(zaehler), 2)

        class Halt(s.NichtAbrufbar):
            pass
        rest = [1]

        def nur_einer():
            if not rest:
                raise Halt("Budget")
            rest.pop()
        with self.assertRaises(Halt):
            s.abrufen(zu, vor_versuch=nur_einer)                           # Wiederholung ohne Budget: kein Request

    def test_d36_02_sperrstatus_mit_unklarem_rahmen(self):
        import preis_erneuern as pe
        for pfad, sperrt in (("/429_gzip", True), ("/403_gzip", True), ("/502_gzip", True), ("/404_gzip", False),
                             ("/429_kopf", True), ("/404_kopf", False)):
            with self.subTest(pfad=pfad):
                with self.assertRaises(s.NichtAbrufbar) as k:
                    s.abrufen(self.basis + pfad)
                self.assertEqual(pe.nur_seite(str(k.exception)), not sperrt, str(k.exception))

    def test_r3_01_stillstand_nach_sperrstatus(self):
        import preis_erneuern as pe
        for status, sperrt, anzahl in (("429", True, 1), ("503", True, 1), ("403", True, 1), ("404", False, 2)):
            with self.subTest(status=status):
                self.treffer.clear()
                with self.assertRaises(s.NichtAbrufbar) as k:
                    s.abrufen(self.basis + "/stillstand_" + status)
                self.assertEqual(pe.nur_seite(str(k.exception)), not sperrt, str(k.exception))
                self.assertEqual(len(self.treffer), anzahl, self.treffer)   # Sperre: keine Wiederholung

    def test_n1_01_kopf_ohne_abschluss(self):
        import preis_erneuern as pe
        for status, sperrt in (("502", True), ("500", True), ("429", True), ("503", True), ("404", False), ("200", False)):
            with self.subTest(status=status):
                self.treffer.clear()
                with self.assertRaises(s.NichtAbrufbar) as k:
                    s.abrufen(self.basis + "/eof_" + status)
                self.assertEqual(pe.nur_seite(str(k.exception)), not sperrt, str(k.exception))
                self.assertEqual(len(self.treffer), 1, self.treffer)   # Rahmen unklar: keine Wiederholung
        sys.path.insert(0, os.path.join(WURZEL, "werkzeuge", "datenpflege"))
        import abruf
        self.treffer.clear()
        with self.assertRaises(s.NichtAbrufbar) as k:
            abruf.einmal_abrufen(self.basis + "/eof_502")
        self.assertIn("HTTP 502", str(k.exception))

    def test_n2_01_laenge_bei_jedem_status(self):
        import preis_erneuern as pe
        for art in ("nope", "zwei", "gleich", "leer"):
            for status, sperrt in (("502", True), ("500", True), ("429", True), ("404", False), ("200", False)):
                with self.subTest(art=art, status=status):
                    self.treffer.clear()
                    with self.assertRaises(s.NichtAbrufbar) as k:
                        s.abrufen(self.basis + f"/laenge_{art}_{status}")
                    self.assertEqual(pe.nur_seite(str(k.exception)), not sperrt, str(k.exception))
                    if sperrt:
                        self.assertIn("HTTP " + status, str(k.exception))
                    self.assertEqual(len(self.treffer), 1, self.treffer)   # keine Wiederholung
        sys.path.insert(0, os.path.join(WURZEL, "werkzeuge", "datenpflege"))
        import abruf
        self.treffer.clear()
        with self.assertRaises(s.NichtAbrufbar) as k:
            abruf.einmal_abrufen(self.basis + "/laenge_nope_502")
        self.assertIn("HTTP 502", str(k.exception))
        # Codex n3: auch 500 mit gültiger Länge wird nicht mehr wiederholt und sperrt
        self.treffer.clear()
        with self.assertRaises(s.NichtAbrufbar) as k:
            s.abrufen(self.basis + "/fuenfhundert")
        self.assertEqual(len(self.treffer), 1)
        self.assertFalse(pe.nur_seite(str(k.exception)))

    def test_n3_01_fuenfhundert_nie_wiederholt(self):
        import preis_erneuern as pe
        for pfad in ("/kurz_502", "/chunk_502", "/kopfzeile_502", "/fuenfhundert", "/laenge_nope_502"):
            with self.subTest(pfad=pfad):
                self.treffer.clear()
                with self.assertRaises(s.NichtAbrufbar) as k:
                    s.abrufen(self.basis + pfad)
                self.assertFalse(pe.nur_seite(str(k.exception)), str(k.exception))   # Domain gesperrt
                self.assertRegex(str(k.exception), r"^HTTP 50[02]")
                self.assertEqual(len(self.treffer), 1, self.treffer)                 # keine Wiederholung

    def test_r3_01_datenpflege_stillstand(self):
        sys.path.insert(0, os.path.join(WURZEL, "werkzeuge", "datenpflege"))
        import abruf
        self.treffer.clear()
        with self.assertRaises(s.NichtAbrufbar) as k:
            abruf.einmal_abrufen(self.basis + "/stillstand_429")
        self.assertIn("HTTP 429", str(k.exception))

    def test_d36_06_leeres_query(self):
        rp = s.urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Allow: /"])
        q = {"domain": "www.alternate.de"}
        self.assertEqual(s.url_erlaubt("https://www.alternate.de/p/1", q, rp), (True, ""))
        for url in ("https://www.alternate.de/p/1?", "https://www.alternate.de/p/1?a=1", "https://www.alternate.de/p?/1",
                    "https://www.alternate.de/p/1#", "https://www.alternate.de/p/1#x", "https://www.alternate.de/p/1?#"):
            self.assertFalse(s.url_erlaubt(url, q, rp)[0], url)


class SperrseiteSZN(unittest.TestCase):
    """Folgeaufgabe SZ-N01/SZ-N02 (12.12.2026): Sperrseitenerkennung so streng wie die Seitenzustand-Zerlegung."""

    MERKMAL = "_cf_chl_opt = {}"

    def skript(self, typ):
        return seite(produkt()) + f'<script type="{typ}">{self.MERKMAL}</script>'

    def test_sz_n01_inerte_skripttypen_kein_sperrmerkmal(self):
        # Gegenbeispiel: „ module “ mit Rand ist im Browser ein Datenblock, kein Modulskript
        self.assertFalse(s.ist_challenge(self.skript(" module "), "text/html"))
        # Nachbarn: nur Leerraum, Tab vor module, geschütztes Leerzeichen (kein ASCII-Leerraum der Norm)
        for typ in (" ", "\tmodule", "module ", "\xa0text/javascript", "text/javascript\xa0", "Kodule"):
            self.assertFalse(s.ist_challenge(self.skript(typ), "text/html"), repr(typ))
        # greift weiterhin: ausführbare Typen bleiben Sperrmerkmale
        for typ in ("", "text/javascript", " text/javascript ", "TEXT/JavaScript", "\tapplication/ecmascript\n",
                    "module", "MODULE"):
            self.assertTrue(s.ist_challenge(self.skript(typ), "text/html"), repr(typ))
        self.assertTrue(s.ist_challenge(seite(produkt()) + f"<script>{self.MERKMAL}</script>", "text/html"))

    def test_sz_n01_alle_javascript_typen_der_norm(self):
        # Vorprüfung: diese Typen führt der Browser aus (Chromium 156, 12.12.2026); Sperrmerkmal darin zählt
        for typ in ("text/x-javascript", "application/x-javascript", "text/javascript1.0", "text/javascript1.5",
                    "text/jscript", "text/livescript", "text/x-ecmascript", "application/x-ecmascript",
                    " TEXT/X-JAVASCRIPT "):
            self.assertTrue(s.ist_challenge(self.skript(typ), "text/html"), repr(typ))
        # greift nicht: nicht in der Liste der Norm bzw. mit Parameter (im Browser nicht ausgeführt)
        for typ in ("text/javascript1.6", "text/javascript; charset=utf-8", "text/vbscript"):
            self.assertFalse(s.ist_challenge(self.skript(typ), "text/html"), repr(typ))

    def test_sz_n01_jsonld_typ_nur_ascii_rand(self):
        # Vorprüfung: Python-strip() entfernte auch NBSP/Geviertleerzeichen; dann galt die Seite als Produktseite
        # mit JSON-LD und schwache Sperrmerkmale fielen weg
        captcha = "<div class='g-recaptcha'></div>"
        for typ in ("\xa0application/ld+json", "application/ld+json\xa0", " application/ld+json"):
            self.assertTrue(s.ist_challenge(f"<script type='{typ}'>{{}}</script>" + captcha, "text/html"), repr(typ))
        # greift nicht: ASCII-Rand und Großschreibung bleiben JSON-LD
        for typ in (" application/ld+json\t", "Application/LD+JSON"):
            self.assertFalse(s.ist_challenge(f"<script type='{typ}'>{{}}</script>" + captcha, "text/html"), repr(typ))

    def test_sz_n01_gemeinsame_typauswertung(self):
        # Shopabfrage-Zerlegung und MMS-Nachweisregel werten den Typ gleich aus
        for typ in (None, "", " ", " module ", "module", "Module", " text/javascript ", "\xa0text/javascript",
                    "application/json", "text/javascript\xa0"):
            attrs = {} if typ is None else {"type": typ}
            self.assertEqual(s._js_typ(typ), s._ausfuehrbar(attrs), repr(typ))

    def test_sz_n02_riesige_zeichenreferenz_vor_sperrtext(self):
        riesig = "&#" + "1" * 5000 + ";"
        # Gegenbeispiel: im Attribut vor sichtbarem „Access Denied“
        self.assertTrue(s.ist_challenge(f'<p title="{riesig}">x</p><h1>Access Denied</h1>', "text/html"))
        # Nachbarn: im Text, ohne Semikolon, nach echter Produktseite, im Titel, als text/plain
        self.assertTrue(s.ist_challenge(f"<p>{riesig}</p><h1>Access Denied</h1>", "text/html"))
        self.assertTrue(s.ist_challenge(f'<a href="/{riesig[:-1]}">x</a><h1>Access Denied</h1>', "text/html"))
        self.assertTrue(s.ist_challenge(seite(produkt()) + f'<img alt="{riesig}"><p>Access Denied</p>', "text/html"))
        self.assertTrue(s.ist_challenge(f"<title>{riesig}</title><h1>Access Denied</h1>", "text/html"))
        self.assertTrue(s.ist_challenge(f"{riesig} Access Denied", "text/plain"))
        # Abbruch selbst gilt als unsicher, auch ohne erkennbares Merkmal dahinter
        self.assertTrue(s.ist_challenge(seite(produkt()) + f'<p title="{riesig}">x</p>', "text/html"))
        self.assertTrue(s.seitenzerlegung(f"<p>{riesig}</p>").abgebrochen)

    def test_sz_n02_greift_nicht(self):
        p = seite(produkt())
        # 4300 Ziffern liest int() noch (Ersatzzeichen), hexadezimal kennt keine Ziffernsgrenze
        for ref in ("&#" + "1" * 4300 + ";", "&#x" + "f" * 5000 + ";", "&#1114112;", "&#65;"):
            self.assertFalse(s.ist_challenge(p + f'<p title="{ref}">{ref}</p>', "text/html"), ref[:12])
            self.assertFalse(s.seitenzerlegung(p + f"<p>{ref}</p>").abgebrochen, ref[:12])
        self.assertFalse(s.ist_challenge(vorlage("galaxus_ninja.html"), "text/html"))
        robots = "User-agent: *\nDisallow: /checkout\n"
        self.assertFalse(s.ist_challenge(robots, "text/plain"))

    def test_sz_n02_nachweise_bei_abbruch_gesperrt(self):
        # Codex SZ-N02-01: Nachweis vollständig gelesen, Abbruch erst danach; die Nachweisfunktionen müssen vor
        # zustand_browser zurückkehren (dessen eigene Sperre darf eine fehlende Abbruchprüfung nicht verdecken)
        from unittest import mock
        riesig = "&#" + "1" * 5000 + ";"
        mms = "<script>window.__PRELOADED_STATE__ = {};</script>"
        nxt = '<script id="__NEXT_DATA__" type="application/json">{}</script>'
        zb_mms = ({}, "window.__PRELOADED_STATE__ = {};")
        zb_next = ({"id": "__NEXT_DATA__", "type": "application/json"}, "{}")
        danach = (f'<p title="{riesig}">x</p>', f"<p>{riesig}</p>", f'<img alt="{riesig[:-1]}">')
        for rest in danach:
            with mock.patch.object(s, "zustand_browser", return_value=zb_mms):
                self.assertIsNone(s.mms_zustand(mms + rest), rest[:12])
            with mock.patch.object(s, "zustand_browser", return_value=zb_next):
                self.assertIsNone(s.next_zustand(nxt + rest), rest[:12])
        # greift nicht: ohne Abbruch liefern dieselben Seiten den Nachweis
        with mock.patch.object(s, "zustand_browser", return_value=zb_mms):
            self.assertEqual(s.mms_zustand(mms + "<p>x</p>"), {})
        with mock.patch.object(s, "zustand_browser", return_value=zb_next):
            self.assertEqual(s.next_zustand(nxt + "<p>x</p>"), {})

    def test_sz_n01_01_codierter_wagenruecklauf_am_typrand(self):
        # Codex SZ-N01-01: „&#13;“ wird im Attribut zu CR; der Browser entfernt ihn als ASCII-Leerraum am Rand
        for typ in ("text/javascript&#13;", "&#13;text/javascript", "&#x0d; application/x-javascript &#13;"):
            self.assertTrue(s.ist_challenge(self.skript(typ), "text/html"), typ)
        captcha = "<div class='g-recaptcha'></div>"
        # SZ-NACH-R3-02: CR am Rand zählt nicht als JSON-LD, schwache Sperrmerkmale bleiben wirksam
        for typ in ("application/ld+json&#13;", "&#13;application/ld+json", "&#x0d; application/ld+json",
                    "&#13;&#13;application/ld+json&#13;"):
            self.assertTrue(s.ist_challenge(f"<script type='{typ}'>{{}}</script>" + captcha, "text/html"), repr(typ))
        # greift nicht: übriger ASCII-Leerraum am Rand bleibt JSON-LD; ein wörtliches CR wird wie im Browser
        # schon beim Einlesen zu LF
        for typ in ("\napplication/ld+json", "application/ld+json\r", "application/ld+json&#9;", "&#12;application/ld+json "):
            self.assertFalse(s.ist_challenge(f"<script type='{typ}'>{{}}</script>" + captcha, "text/html"), repr(typ))
        # greift nicht: „module“ bleibt ohne Rand, CR mitten im Typ bleibt ein Datenblock
        for typ in ("module&#13;", "text/java&#13;script"):
            self.assertFalse(s.ist_challenge(self.skript(typ), "text/html"), typ)

    def test_sz_nach_r4_01_verschluckte_zeichenreferenz_im_jsonld_typ(self):
        # Codex SZ-NACH-R4-01: html.unescape entfernt „&#1;“, der Browser behält es → kein JSON-LD
        captcha = "<h1>CAPTCHA</h1>"
        for typ in ("application/ld+json&#1;", "&#x7f;application/ld+json", "application/&#xFDD0;ld+json",
                    "application/ld+json&#8"):
            self.assertTrue(s.ist_challenge(f'<script type="{typ}">{{}}</script>' + captcha, "text/html"), typ)
        # greift nicht: kodierter ASCII-Leerraum, kodierte Buchstaben und Referenzen ohne Verlust bleiben JSON-LD
        for typ in ("application/ld+json&#32;", "&#97;pplication/ld+json", "application&#47;ld+json"):
            self.assertFalse(s.ist_challenge(f'<script type="{typ}">{{}}</script>' + captcha, "text/html"), typ)
        self.assertTrue(s._ref_verschluckt('<script type="a&#1;">'))
        self.assertFalse(s._ref_verschluckt('<script type="a&#x41;&#13;">'))

    def test_sz_alt_01_skript_mit_schraegstrich(self):
        # Codex SZ-ALT-01: Der Browser ignoriert „/>“ an <script>; das Skript läuft
        p = seite(produkt())
        for tag in ("<script />", "<script/>", '<script type="text/javascript" />', "<SCRIPT/>"):
            self.assertTrue(s.ist_challenge(p + f"{tag}window._cf_chl_opt = {{}};</script>", "text/html"), tag)
        # Codex SZ-NACH-03: doppelt maskierter Skriptzustand nach <script />, auch ohne Schrägstrich
        for tag in ("<script />", "<script>"):
            self.assertTrue(s.ist_challenge(p + f"{tag}<!--<script></script>\nwindow._cf_chl_opt = {{}};</script>",
                                            "text/html"), tag)
        # greift nicht: Datenblock oder src mit Schrägstrich, Skript in Vorlage, Text nach leerem Element bleibt Text
        self.assertFalse(s.ist_challenge(p + "<script type='application/json'/>_cf_chl_opt = {}</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<script src='/a.js'/>var x = '_cf_chl_opt = {}';</script>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<template><script/>_cf_chl_opt = {}</script></template>", "text/html"))
        self.assertFalse(s.ist_challenge(p + "<br/><p>Hallo</p><img src='a.png'/>", "text/html"))

    def test_sz_nach_r2(self):
        p = seite(produkt())
        nl = "\n"
        # R2-01: Titel nach <title/>
        for titel in ("<title/>Just a moment...</title>", "<title />Just a moment</title>", "<TITLE/> Just a moment</title>"):
            self.assertTrue(s.ist_challenge(titel + p, "text/html"), titel)
        # R2-02: kodierter Typ an <script />
        for typ in ("text&#47;javascript", "text/javascript&#13;", "&#116;ext/javascript", "text&sol;javascript"):
            self.assertTrue(s.ist_challenge(p + f'<script type="{typ}" />window._cf_chl_opt = {{}};</script>', "text/html"), typ)
        # R2-03: Abbruch der Browserzerlegung erst nach dem Sperrskript
        for rest in ("<template><span>Menü</span></template>", "<select><option>a</option></select>", "<math></math>"):
            self.assertTrue(s.ist_challenge(p + f"<script /><!--<script></script>{nl}window._cf_chl_opt = {{}};</script>"
                                            + rest, "text/html"), rest)
        # greift nicht: kodierter Datentyp, Titel ohne Merkmal
        self.assertFalse(s.ist_challenge(p + '<script type="application&#47;json" />_cf_chl_opt = {}</script>', "text/html"))
        self.assertFalse(s.ist_challenge("<title/>Fernseher</title>" + p, "text/html"))

    def test_sz_nach_sichtbarer_text_nach_schraegstrich_bleibt(self):
        # Codex SZ-NACH-01/02: „/>“ an Stil, Titel, noscript darf folgenden sichtbaren Sperrtext nicht ausblenden
        for vorn in ("<svg><style/></svg>", "<title/><template/></title>", "<body><noscript/><template></noscript>"):
            self.assertTrue(s.ist_challenge(vorn + "<p>Access Denied</p>", "text/html"), vorn)
            self.assertTrue(s.ist_challenge(seite(produkt()) + vorn + "<p>Access Denied</p>", "text/html"), vorn)


if __name__ == "__main__":
    unittest.main()
