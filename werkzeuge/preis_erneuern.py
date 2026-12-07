# -*- coding: utf-8 -*-
"""Preis-Erneuerer Stufe 1 (D36, Plan docs/preise-automatisch-plan.md §2): hält die Finder-Preise aktuell, ohne KI.

Liest je Variante aus daten/produkte/*.json genau die bestehende preis.url neu, wenn deren Domain ein freigegebener Shop
ist (datenbank.preis_shops()), und übernimmt den Preis nur nach den Regeln von shopabfrage.py. Ausgesetzt (Codex n3,
Besitzer 06.12.2026): Shops mit Verkäufernachweis nur über den Seitenzustand (Galaxus, Saturn, MediaMarkt) → „ausgesetzt“,
kein Abruf, alter Preis bleibt. Sucht keine neuen Angebote, wechselt nie Händler oder Adresse (das bleibt Datenpflege, D11).
Herstellershops erst in Stufe 2 (E4).

Aufruf:  python -X utf8 -I werkzeuge/preis_erneuern.py --aus <finder-preise.json> [--bericht <bericht.json>]
         python -X utf8 -I werkzeuge/preis_erneuern.py --liste            (nur zählen, kein Abruf)
         python -X utf8 -I werkzeuge/preis_erneuern.py --zeige <varianten-id> [--seite <gespeicherte-seite.html>]
                                                          (eine Variante mit allen geprüften Angeboten und Gründen)
Danach Schranke:  python -I werkzeuge/datenbank.py pruefen-preise <finder-preise.json>

Regeln je Variante:
  - EAN Pflicht (Variante „ean“); ohne EAN kein Abruf („ean_fehlt“). Kein Abgleich über Namen oder MPN.
  - Angebot zählt nur mit passender EAN im JSON-LD und nach shopabfrage.pruefe_angebot (Neuware, InStock, EUR, Verkäufer
    = Shop) und im Korridor 0,5–1,5 × Datenpflege-Preis.
    Mehrere gültige Angebote mit verschiedenen Preisen auf einer Seite oder ein gültiges neben einem ungeklärten
    Angebot derselben EAN: mehrdeutig, verworfen.
  - Ausverkauft, Vorbestellung/Nachlieferung oder nur Marktplatz/gebraucht (eindeutig belegt über das Merkmal
    „entfall“ aus shopabfrage.pruefe_angebot) → {"entfaellt": true, "stand"} (E5 b, App blendet aus).
    Alles Unklare (EAN passt nicht, kein Verkäufernachweis, Korridor, Weiterleitung, 404) → verworfen, alter Preis bleibt.
Abruf (E3): je Domain zuerst robots.txt live (nicht lesbar → Domain nicht abrufbar), dann je Seite 10 s Abstand je
Domain, Domains reihum, nie zwei Abrufe gleichzeitig; höchstens 250 Requests (inkl. robots.txt und Wiederholungen,
gezählt vor jedem Request) je Domain und Lauf.
URL nur https, Host gleich Domain, ohne Query/Fragment/Steuerzeichen, erlaubt nach robots.txt (urllib.robotparser und
RFC 9309 mit Platzhaltern wie abruf.py) und nach den Pfadsperren aus quellen.json und abruf.py.
401/403/429/503 (auch mit unklarem Antwortrahmen), Captcha/Challenge, Netz- und Serverfehler: Domain für den Rest des Laufs gesperrt, keine Umgehung
(kein anderer User-Agent, keine andere IP); ihre Varianten behalten den bisherigen Preis. Eine Wiederholung nur bei
Netzfehler oder Zeitüberschreitung ohne gelesenen Status; 5xx wird nie wiederholt (Codex n3; shopabfrage.abrufen, Pause
dort hier auf 10 s gesetzt).
Ausgabe: {"stand", "preise": {varianten-id: {eur, haendler, url, stand} | {entfaellt, stand}}}; Bericht nur mit
Varianten-IDs, Domains, Zählern und Gründen. Nur Standardbibliothek.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
from collections import Counter, deque
from datetime import date

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)                                   # -I nimmt den Skriptordner nicht in sys.path
sys.path.insert(0, os.path.join(HIER, "datenpflege"))
import datenbank as db  # noqa: E402
import shopabfrage as sa  # noqa: E402
import abruf  # noqa: E402  (nur robots_erlaubt und GESPERRT_PFADE; legt beim Import Ordner im Temp-Verzeichnis an)

TAKT = 10.0      # E3: Sekunden zwischen zwei Abrufen derselben Domain
GRENZE = 250     # E3: höchstens so viele Requests je Domain und Lauf (robots.txt und Wiederholungen zählen mit)


class Obergrenze(sa.NichtAbrufbar):
    """D36-01: Abrufbudget der Domain erschöpft, vor dem Request abgebrochen."""


def nur_seite(meldung):
    """True, wenn ein Abruffehler nur diese eine Seite betrifft (HTTP 4xx außer 401/403/429, unvollständige oder zu
    große Antwort). Alles andere – 401/403/429/503 (auch mit unklarem Rahmen, D36-02), Challenge, Netz- und
    Serverfehler, unbekannte Meldungen – sperrt die Domain für den Rest des Laufs (im Zweifel weniger abrufen)."""
    m = re.match(r"HTTP (\d{3})(?:$| \()", meldung)
    if m:
        return 400 <= int(m[1]) < 500 and int(m[1]) not in sa.SPERR_STATUS
    return meldung.startswith(("Antwort unvollständig", "Antwort über der Lesegrenze"))


# ---------------------------------------------------------------- Kandidaten

def kandidaten(daten, shops, quellen):
    """Alle Varianten mit Datenpflege-Preis. Rückgabe (jobs, uebrige): jobs = abzufragende Varianten (Stufe 1, mit EAN),
    uebrige = {varianten-id: (status, domain, grund)} für alles, was nicht abgefragt wird."""
    jobs, uebrige = [], {}
    for dat in daten:
        for m in dat.get("modelle", []):
            for v in m.get("varianten", []):
                p = v.get("preis")
                if not isinstance(p, dict):
                    continue
                host = db.kanon_host(p.get("url", "")) or "?"
                if host not in shops or host not in quellen:
                    uebrige[v["id"]] = ("nicht_stufe1", host, "kein freigegebener Shop (Herstellershop: Stufe 2)")
                    continue
                if quellen[host].get("verkaeufer_nachweis"):
                    # Codex n3 (Besitzer 06.12.2026, „Paket neu schneiden“): Shops, deren Verkäufer nur über den
                    # Seitenzustand belegt ist (Galaxus, Saturn, MediaMarkt), werden nicht abgefragt, bis der Zustand
                    # wie im Browser zerlegt wird; der Rohtext-Nachweis gilt hier nicht als sicher. Alter Preis bleibt.
                    uebrige[v["id"]] = ("ausgesetzt", host, "Verkäufernachweis nur über Seitenzustand: ausgesetzt")
                    continue
                grund = db.preisquelle_fehler(p, m.get("hersteller"), shops)
                if grund:
                    uebrige[v["id"]] = ("verworfen", host, "Datenfehler: " + grund)
                    continue
                eans = [e for e in (v.get("ean") or []) if sa.norm_ean(e)]
                if not eans:
                    uebrige[v["id"]] = ("ean_fehlt", host, "Variante ohne EAN")
                    continue
                jobs.append({"id": v["id"], "domain": host, "url": p["url"], "basis": float(p["eur"]),
                             "haendler": shops[host], "eans": eans})
    return jobs, uebrige


def quellen_je_domain(quellen_liste):
    return {q["domain"]: q for q in quellen_liste if q.get("automatisch") is True and q.get("typ") == "shop"}


# ---------------------------------------------------------------- Regeln je Seite

def url_pruefen(url, quelle, rp, robots_text):
    """(ok, grund): Adressregeln vor jedem Abruf (shopabfrage.url_erlaubt plus Regeln aus abruf.py)."""
    if any(ord(c) <= 32 or ord(c) == 127 for c in url):
        return False, "URL mit Leer- oder Steuerzeichen"
    try:
        t = urllib.parse.urlsplit(url)
        port = t.port
    except ValueError:
        return False, "URL nicht lesbar"
    if t.fragment or "#" in url:
        return False, "URL mit Fragment"
    if "%" in t.netloc or "@" in t.netloc or port is not None:
        return False, "URL mit Port, Nutzerteil oder Kodierung im Host"
    ok, grund = sa.url_erlaubt(url, quelle, rp)
    if not ok:
        return False, grund
    for muster in abruf.GESPERRT_PFADE:
        if re.search(muster, t.path):
            return False, "Pfad laut robots-Regel gesperrt: " + muster
    if not abruf.robots_erlaubt(robots_text, sa.UA_TOKEN, url):
        return False, "robots.txt verbietet die URL (RFC 9309)"
    return True, ""


def bewerten(text, job, quelle):
    """Eine Seite auswerten. Rückgabe (status, preis_oder_None, grund, protokoll)."""
    ziel = {sa.norm_ean(e) for e in job["eans"]} - {""}
    modell = {"eans": job["eans"], "korridor": [db.KORRIDOR[0] * job["basis"], db.KORRIDOR[1] * job["basis"]]}
    gueltig, protokoll, klar_weg, unklar = set(), [], 0, 0
    prods = [p for b in sa.jsonld_bloecke(text) for p in sa.produkte(b)]
    for p in prods:
        if not sa.eans(p) & ziel:
            protokoll.append({"grund": f"EAN passt nicht ({', '.join(sorted(sa.eans(p))) or 'keine'})"})
            continue
        for o in sa.angebote_von(p):
            ok, grund, d = sa.pruefe_angebot(o, modell, quelle, text, p.get("sku"))
            protokoll.append(dict(d, grund=grund))
            if ok:
                gueltig.add(round(d["preis"], 2))
            elif d.get("entfall"):   # D36-03: strukturiertes Merkmal aus pruefe_angebot, nie aus dem Fehlertext
                klar_weg += 1
            else:
                unklar += 1
    if not prods:
        return "verworfen", None, "kein Product im JSON-LD", protokoll
    if gueltig and unklar:   # D36-04: ungeklärtes Angebot derselben EAN neben einem gültigen → nicht eindeutig
        return "verworfen", None, f"mehrdeutig: {unklar} ungeklärte(s) Angebot(e) neben gültigem Preis", protokoll
    if len(gueltig) == 1:
        preis = gueltig.pop()
        return ("bestaetigt" if abs(preis - job["basis"]) < 0.005 else "erneuert"), preis, "ok", protokoll
    if len(gueltig) > 1:
        return "verworfen", None, f"mehrdeutig: mehrere gültige Preise {sorted(gueltig)}", protokoll
    if klar_weg and not unklar:
        return "entfaellt", None, "nicht lieferbar oder nur Marktplatz/gebraucht", protokoll
    gruende = [x["grund"] for x in protokoll]
    return "verworfen", None, "; ".join(dict.fromkeys(gruende))[:300] or "kein Angebot", protokoll


# ---------------------------------------------------------------- Lauf

def lauf(jobs, quellen, holen=sa.abrufen, uhr=time.monotonic, schlafen=time.sleep, takt=TAKT, grenze=GRENZE):
    """Alle Jobs abarbeiten: Domains reihum, je Domain fester Abstand takt, robots.txt zuerst. Rückgabe
    (ergebnisse {id: {status, domain, eur?, grund}}, abrufe Counter, gesperrt {domain: grund})."""
    schlangen = {}
    for j in jobs:
        schlangen.setdefault(j["domain"], deque()).append(j)
    naechst = {d: float("-inf") for d in schlangen}
    abrufe, gesperrt, robots, erg = Counter(), {}, {}, {}

    def warten(d):
        w = naechst[d] - uhr()
        if w > 0:
            schlafen(w)

    def budget(d):
        """D36-01: vor jedem einzelnen Request (auch Wiederholung in shopabfrage.abrufen) zählen; Grenze erreicht →
        Obergrenze ohne Request."""
        def vor_versuch():
            if abrufe[d] >= grenze:
                raise Obergrenze(f"Obergrenze {grenze} Abrufe je Lauf")
            abrufe[d] += 1
        return vor_versuch

    while any(schlangen.values()):
        d = min((x for x in schlangen if schlangen[x]), key=lambda x: (naechst[x], x))
        if d in gesperrt:
            while schlangen[d]:
                j = schlangen[d].popleft()
                erg[j["id"]] = {"status": "nicht_abrufbar", "domain": d, "grund": gesperrt[d]}
            continue
        q = quellen[d]
        if d not in robots:
            warten(d)
            gelesen = {}

            def holen_merken(url):
                gelesen["text"] = holen(url, vor_versuch=budget(d))
                return gelesen["text"]
            try:
                rp = sa.robots_fuer(q, holen_merken)
            finally:
                naechst[d] = uhr() + takt
            if isinstance(rp, str):
                gesperrt[d] = rp
            else:
                robots[d] = (rp, gelesen["text"])
            continue
        j = schlangen[d].popleft()
        ok, grund = url_pruefen(j["url"], q, *robots[d])
        if not ok:
            erg[j["id"]] = {"status": "nicht_abgefragt", "domain": d, "grund": grund}
            continue
        if abrufe[d] >= grenze:
            erg[j["id"]] = {"status": "nicht_abgefragt", "domain": d, "grund": f"Obergrenze {grenze} Abrufe je Lauf"}
            continue
        warten(d)
        try:
            text = holen(j["url"], vor_versuch=budget(d))
        except Obergrenze as e:
            erg[j["id"]] = {"status": "nicht_abgefragt", "domain": d, "grund": str(e)}
            continue
        except sa.Weitergeleitet as e:
            erg[j["id"]] = {"status": "verworfen", "domain": d, "grund": str(e)}
            continue
        except sa.NichtAbrufbar as e:
            if nur_seite(str(e)):
                erg[j["id"]] = {"status": "verworfen", "domain": d, "grund": f"Seite nicht auswertbar ({e})"}
            else:
                gesperrt[d] = f"Domain gesperrt für diesen Lauf ({e})"
                erg[j["id"]] = {"status": "nicht_abrufbar", "domain": d, "grund": gesperrt[d]}
            continue
        finally:
            naechst[d] = uhr() + takt
        status, preis, grund, _ = bewerten(text, j, q)
        erg[j["id"]] = {"status": status, "domain": d, "grund": grund}
        if preis is not None:
            erg[j["id"]]["eur"] = preis
    return erg, abrufe, gesperrt


def ausgabe(erg, jobs, heute):
    """finder-preise.json: Preise für erneuert/bestätigt, entfällt-Einträge; alles andere fehlt (App nimmt den
    Datenpflege-Preis)."""
    je_id = {j["id"]: j for j in jobs}
    preise = {}
    for vid in sorted(erg):
        e = erg[vid]
        if e["status"] in ("erneuert", "bestaetigt"):
            j = je_id[vid]
            preise[vid] = {"eur": e["eur"], "haendler": j["haendler"], "url": j["url"], "stand": heute}
        elif e["status"] == "entfaellt":
            preise[vid] = {"entfaellt": True, "stand": heute}
    return {"stand": heute, "preise": preise}


def bericht(erg, uebrige, abrufe, gesperrt, heute):
    zaehler = {}
    alle = dict(erg)
    for vid, (status, dom, grund) in uebrige.items():
        alle[vid] = {"status": status, "domain": dom, "grund": grund}
    for e in alle.values():
        zaehler.setdefault(e["domain"], Counter())[e["status"]] += 1
    return {"stand": heute, "abrufe": dict(sorted(abrufe.items())), "gesperrt": gesperrt,
            "zaehler": {d: dict(sorted(c.items())) for d, c in sorted(zaehler.items())},
            "varianten": {vid: alle[vid] for vid in sorted(alle)}}


def schreiben(pfad, obj):
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n")
    os.replace(tmp, pfad)


def grundlagen():
    """Geprüfte Produktdaten, freigegebene Shops, Quellen je Domain. SystemExit, wenn die Datenbank Fehler hat."""
    daten, fehler, _ = db.alle_pruefen()
    if fehler:
        raise SystemExit("Produktdaten mit Fehlern (datenbank.py pruefen), kein Lauf:\n  " + "\n  ".join(fehler[:20]))
    shops = db.preis_shops()
    quellen = quellen_je_domain(sa.lade(sa.QUELLEN)["quellen"])
    return daten, shops, quellen


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    gruppe = ap.add_mutually_exclusive_group(required=True)
    gruppe.add_argument("--aus", help="finder-preise.json schreiben (Abruf aller Varianten)")
    gruppe.add_argument("--liste", action="store_true", help="nur zählen, was abgefragt würde (kein Abruf)")
    gruppe.add_argument("--zeige", metavar="VARIANTEN_ID", help="eine Variante mit allen Gründen zeigen")
    ap.add_argument("--bericht", help="mit --aus: Laufbericht (JSON) schreiben")
    ap.add_argument("--seite", help="mit --zeige: gespeicherte Seite statt Abruf")
    a = ap.parse_args(argv)
    daten, shops, quellen = grundlagen()
    jobs, uebrige = kandidaten(daten, shops, quellen)
    heute = date.today().isoformat()

    if a.liste:
        z = Counter((j["domain"], "abfragen") for j in jobs) + Counter((d, s) for s, d, _ in uebrige.values())
        for (d, s), n in sorted(z.items()):
            print(f"{d:24} {s:16} {n}")
        print(f"abzufragen {len(jobs)} · nicht abgefragt {len(uebrige)}")
        return 0

    if a.zeige:
        job = next((j for j in jobs if j["id"] == a.zeige), None)
        if job is None:
            print("nicht abgefragt:", uebrige.get(a.zeige, ("unbekannt", "-", "keine Variante mit Preis"))[2])
            return 3
        print(f"{job['id']}: {job['url']} | Basis {job['basis']} € | EAN {job['eans']}")
        if a.seite:
            with open(a.seite, encoding="utf-8") as f:
                status, preis, grund, prot = bewerten(f.read(), job, quellen[job["domain"]])
            print(json.dumps({"status": status, "eur": preis, "grund": grund, "geprueft": prot}, ensure_ascii=False, indent=1))
            return 0
        alt, sa.PAUSE = sa.PAUSE, max(sa.PAUSE, TAKT)
        try:
            erg, _, gesperrt = lauf([job], quellen)
        finally:
            sa.PAUSE = alt
        print(json.dumps({"ergebnis": erg.get(job["id"]), "gesperrt": gesperrt}, ensure_ascii=False, indent=1))
        return 0

    alt, sa.PAUSE = sa.PAUSE, max(sa.PAUSE, TAKT)   # Wiederholung in abrufen() auch im 10-s-Takt
    try:
        erg, abrufe, gesperrt = lauf(jobs, quellen)
    finally:
        sa.PAUSE = alt
    aus = ausgabe(erg, jobs, heute)
    schreiben(a.aus, aus)
    b = bericht(erg, uebrige, abrufe, gesperrt, heute)
    if a.bericht:
        schreiben(a.bericht, b)
    for d, c in b["zaehler"].items():
        print(f"{d:24} " + ", ".join(f"{s} {n}" for s, n in c.items()) + (f" | Abrufe {abrufe[d]}" if abrufe[d] else ""))
    for d, g in gesperrt.items():
        print(f"GESPERRT {d}: {g}")
    print(f"finder-preise: {len(aus['preise'])} Einträge geschrieben")
    return 0


if __name__ == "__main__":
    sys.exit(main())
