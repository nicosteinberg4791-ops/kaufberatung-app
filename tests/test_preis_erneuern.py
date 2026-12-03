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

    def __call__(self, url):
        self.aufrufe.append((url, self.uhr()))
        self.uhr.t += 1
        x = self.seiten.get(url, ROBOTS if url.endswith("/robots.txt") else sa.NichtAbrufbar("HTTP 404"))
        if isinstance(x, Exception):
            raise x
        return x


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
                  "Antwort über der Lesegrenze (abgeschnitten)"):
            self.assertTrue(pe.nur_seite(m), m)
        for m in ("HTTP 401", "HTTP 403", "HTTP 429", "HTTP 503", "HTTP 500", "HTTP 206 (keine vollständige Antwort)",
                  "Bot-Prüfung/Challenge-Seite", "Netzfehler: x", "kein Ergebnis", "HTTP 4040"):
            self.assertFalse(pe.nur_seite(m), m)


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
        self.assertEqual([j["id"] for j in jobs], ["v-al", "v-sa"])
        self.assertEqual(jobs[0]["haendler"], "Alternate")
        self.assertEqual(uebrige["v-ohne-ean"][0], "ean_fehlt")
        self.assertEqual(uebrige["v-hersteller"][0], "nicht_stufe1")
        self.assertEqual(uebrige["v-falsch"][0], "verworfen")
        self.assertNotIn("v-ohne-preis", uebrige)

    def test_ausgabe_besteht_schranke(self):
        daten = daten_beispiel()
        jobs, _ = pe.kandidaten(daten, self.SHOPS, QUELLEN)
        seiten = {AL + "1": vorlage("alternate_lg65.html"),
                  SA + "1.html": vorlage("saturn_ninja.html").replace("schema.org/InStock", "schema.org/OutOfStock")}
        jobs[0]["basis"] = 1500.0
        daten[0]["modelle"][0]["varianten"][0]["preis"]["eur"] = 1500
        erg, *_ = laufen(jobs, seiten)
        aus = pe.ausgabe(erg, jobs, "2026-12-03")
        self.assertEqual(aus, {"stand": "2026-12-03", "preise": {
            "v-al": {"eur": 1599.0, "haendler": "Alternate", "url": AL + "1", "stand": "2026-12-03"},
            "v-sa": {"entfaellt": True, "stand": "2026-12-03"}}})
        text = json.dumps(aus, ensure_ascii=False)
        self.assertEqual(db.preise_datei_fehler(text, daten, self.SHOPS), [])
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
