# -*- coding: utf-8 -*-
"""Shopabfrage (Pilot Bestpreis-Mix, D7, Bauplan docs/recherche-eigene-preissuche.md Abschnitt 8).

Liest für die Pilotmodelle (daten/pilot_modelle.json) die festen Produktseiten der freigegebenen Quellen
(daten/quellen.json) und schreibt das Ergebnis getrennt nach pilot-preise.json. Kein Einfluss auf preise.json,
den Preiswecker oder Push.

Aufruf:  python -X utf8 -I werkzeuge/shopabfrage.py                    (Abruf, schreibt pilot-preise.json)
         python -X utf8 -I werkzeuge/shopabfrage.py --aus <datei>       (anderer Ausgabeort)
         python -X utf8 -I werkzeuge/shopabfrage.py --zeige <quelle> <url-oder-datei>
                                                                    (eine Seite auswerten und alle Angebote mit Grund zeigen)

Regeln (Abschnitt 6, Punkt 5): Ein Angebot zählt nur, wenn
  - die EAN des Produkts im JSON-LD zu einer EAN des Modells passt (führende Nullen egal, GTIN-8/12/13/14),
  - itemCondition NewCondition ist (fehlt die Angabe, gilt Neuware),
  - availability InStock ist,
  - die Währung EUR ist und der Preis im Korridor des Modells liegt,
  - der Verkäufer der Shop selbst ist (Name aus quellen.json „verkaeufer“), kein Marktplatzhändler. Saturn nennt im
    JSON-LD keinen Verkäufer; dort gilt ein Angebot nur, wenn das eingebettete Preisfeld des Artikels
    (CofrPriceFeature, id Saturn:de:<sku>) isProductOfTypeMarketplace=false und denselben Preis zeigt
    („verkaeufer_nachweis“: „mms_preisfeld“). Fehlt der Nachweis, zählt das Angebot nicht. MediaMarkt gleich, mit
    Präfix Media:de: (D34). Galaxus nennt im JSON-LD ebenfalls keinen Verkäufer; dort gilt ein Angebot nur, wenn
    der eingebettete Seitenzustand (__NEXT_DATA__) für den Artikel (databaseId = sku) überall shopOfferType RETAIL
    und denselben Preis zeigt („verkaeufer_nachweis“: „galaxus_angebotstyp“, D34); MARKETPLACE, REFURBISHED oder
    widersprüchliche Angaben zählen nicht. Bei Quellen mit „verkaeufer_nachweis“ ist der Seitenzustand Pflicht, auch
    wenn das JSON-LD einen Verkäufer nennt (D34-01); ein dort genannter fremder Verkäufer verwirft das Angebot.
  Abgelehnte Angebote tragen in daten["entfall"] ein strukturiertes Merkmal, wenn sie eindeutig nicht beim Shop als
  Neuware kaufbar sind („marktplatz“, „gebraucht“, „ausverkauft“; D36-03); alles andere bleibt unklar.
Versand: aus dem JSON-LD (shippingDetails, Ziel DE oder ohne Ziel), sonst Versandregel der Quelle (mit Beleg),
sonst unbekannt („zzgl. Versand“). Die Herkunft steht in versand_herkunft.

Abruf: nur Quellen mit "automatisch": true; je Quelle robots.txt live gelesen (nicht lesbar = nicht abfragen),
URL ohne Query und auf der Domain der Quelle, je Abruf 3 s Pause je Quelle, Timeout 25 s, höchstens eine
Wiederholung nur bei Netzfehler/Zeitüberschreitung ohne Status, nie bei 5xx (Codex n3). 403, 429, 503, Captcha oder Challenge-Seite: Quelle für
diesen Lauf „nicht abrufbar“, nie umgangen. Nicht freigegebene Quellen erscheinen nur als Link.
heise: bei Freigabe wird die heise-Produktseite mit werkzeuge/preiswecker.auswerten gelesen (nur importiert,
nicht geändert); der Link führt auf die heise-Seite, nie auf /redir/.
Nur Standardbibliothek.
"""
import argparse
import html
import html.parser
import http.client
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUELLEN = os.path.join(WURZEL, "daten", "quellen.json")
MODELLE = os.path.join(WURZEL, "daten", "pilot_modelle.json")
AUSGABE = os.path.join(WURZEL, "pilot-preise.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Kaufberatung-Preispilot (privat, nicht kommerziell)"
UA_TOKEN = "Kaufberatung-Preispilot"  # Name für robots.txt-Regeln (sonst gilt User-agent *)
PAUSE = 3.0
TIMEOUT = 25
# D36-03: nur diese Werte belegen „nicht beim Shop als Neuware kaufbar“ (Preis-Erneuerer: entfällt). Vorbestellung und
# Nachlieferung gehören dazu (Besitzer, 03.12.2026); unbekannte Werte (z. B. UnknownCondition) bleiben unklar.
ENTFALL_LIEFERBAR = {"OutOfStock", "SoldOut", "Discontinued", "PreOrder", "PreSale", "BackOrder", "InStoreOnly"}
ENTFALL_ZUSTAND = {"UsedCondition", "RefurbishedCondition", "DamagedCondition"}
ENTFALL_GALAXUS = {"MARKETPLACE": "marktplatz", "REFURBISHED": "gebraucht"}
VERKAEUFER_UNKLAR = "(Verkäufer ohne lesbaren Namen)"   # N1-04
MAX_BYTES = 6_000_000
# Sperrseitenerkennung (D7-03, D7-11, D7-17): HTML wird mit html.parser zerlegt in sichtbaren Text, Attributwerte
# aktiver Elemente und Inhalt aktiver Inline-Skripte. Inhalte in <template>, <noscript>, Kommentaren und Skriptstrings
# zählen nicht als sichtbarer Text; eine echte robots.txt ist nie eine Sperrseite.
# Sichtbare Aufforderungen (Text, auch <title>)
SPERRE_TEXT = re.compile(r"Access Denied|Pardon Our Interruption|Attention Required|"
                         r"complete the captcha|solve the captcha|captcha (eingeben|lösen|ausfüllen)|"
                         r"Ich bin kein Roboter|I'?m not a robot|"
                         r"verify (that )?you are (a )?human|(bestätigen|beweisen) Sie, dass Sie kein Roboter sind", re.I)
# Nur im Titeltext, dort am Anfang (D7-R6-02: Titel getrennt erfasst, Position im übrigen Text egal)
SPERRE_TITEL = re.compile(r"^\s*Just a moment", re.I)
# Technische Merkmale in Attributwerten aktiver Elemente (Skript-src, id, class, iframe-src, Formular-action)
SPERRE_ATTRIBUT = re.compile(r"challenge-platform/h/[a-z]/orchestrate|chl_page|cf-chl|px-captcha|_Incapsula_", re.I)
# Technische Merkmale in aktiven Inline-Skripten: nur die Zuweisung der Challenge-Konfiguration (Funktion, kein Text);
# gesucht wird im Skript ohne Zeichenketten und Kommentare (js_maskiert, D7-17)
SPERRE_SKRIPT = re.compile(r"\b_cf_chl_opt\s*=\s*\{")
# Ausführbare Inline-Skripte: ohne type oder mit JavaScript-Typ, ohne src (sonst ignoriert der Browser den Inhalt)
# JavaScript-MIME-Typen der Norm (WHATWG MIME Sniffing, „JavaScript MIME type“); Vorprüfung SZ-N01: alle im Browser
# (Chromium 156, 12.12.2026) ausgeführt, „text/javascript1.6“ und Typen mit Parametern nicht
JS_TYPEN = {"", "module", "text/javascript", "application/javascript", "text/ecmascript", "application/ecmascript",
            "application/x-ecmascript", "application/x-javascript", "text/javascript1.0", "text/javascript1.1",
            "text/javascript1.2", "text/javascript1.3", "text/javascript1.4", "text/javascript1.5", "text/jscript",
            "text/livescript", "text/x-ecmascript", "text/x-javascript"}
# Content-Length nur aus ASCII-Ziffern (D7-R6-04: isdigit() ließe z. B. „²“ durch)
LAENGE = re.compile(r"[0-9]{1,15}")
# Schwache Merkmale: auch normale Produktseiten verweisen passiv darauf (Cloudflare-Skript, Captcha im Formular);
# nur ohne JSON-LD eine Sperrseite
CHALLENGE_SCHWACH = re.compile(r"challenge-platform|captcha", re.I)
ROBOTS_ZEILE = re.compile(r"\s*(#.*)?|\s*[A-Za-z][A-Za-z-]*\s*:.*")


# ---------------------------------------------------------------- JSON-LD lesen

def jsonld_bloecke(text):
    """Alle JSON-LD-Blöcke der Seite als Python-Objekte (unlesbare Blöcke werden übersprungen)."""
    out = []
    for m in re.finditer(r'<script\b[^>]*type\s*=\s*["\']?application/ld\+json["\']?[^>]*>(.*?)</script\s*>',
                         text, re.I | re.S):
        roh = m.group(1).strip()
        if roh.startswith("<!--"):
            roh = roh[4:]
        if roh.endswith("-->"):
            roh = roh[:-3]
        roh = roh.strip()
        if not roh:
            continue
        try:
            out.append(json.loads(roh))
        except ValueError:
            try:  # manche Shops escapen HTML-Entities im Block
                out.append(json.loads(html.unescape(roh)))
            except ValueError:
                continue
    return out


def _typen(o):
    t = o.get("@type") if isinstance(o, dict) else None
    if isinstance(t, str):
        return {t.rsplit("/", 1)[-1]}
    if isinstance(t, list):
        return {str(x).rsplit("/", 1)[-1] for x in t}
    return set()


def produkte(o, tiefe=0):
    """Rekursiv alle Objekte mit @type Product (auch in @graph, BuyAction, ProductGroup.hasVariant usw.)."""
    if tiefe > 40:
        return []
    out = []
    if isinstance(o, list):
        for x in o:
            out += produkte(x, tiefe + 1)
    elif isinstance(o, dict):
        if "Product" in _typen(o) or "IndividualProduct" in _typen(o):
            out.append(o)
        for k, v in o.items():
            if isinstance(v, (dict, list)) and k != "offers":
                out += produkte(v, tiefe + 1)
    return out


def norm_ean(x):
    s = re.sub(r"\D", "", str(x or ""))
    return s.lstrip("0") if len(s) in (8, 12, 13, 14) else ""


def eans(p):
    out = set()
    for k in ("gtin13", "gtin", "gtin14", "gtin12", "gtin8", "ean"):
        v = p.get(k)
        for x in (v if isinstance(v, list) else [v]):
            e = norm_ean(x)
            if e:
                out.add(e)
    return out


def _genau_typ(o, typ):
    """@type ist genau ein Text „typ“ oder „http(s)://schema.org/typ“ (kein fremder Namensraum, keine Typliste)."""
    t = o.get("@type") if isinstance(o, dict) else None
    # N1-03b: exakter Vergleich ohne Leerraumangleichung (" Offer " ist kein Offer)
    return isinstance(t, str) and t in (typ, "http://schema.org/" + typ, "https://schema.org/" + typ)


# R3 (Neuansatz): Ein AggregateOffer ist nur eine Zusammenfassung seiner Unterangebote. Erlaubt sind allein diese
# Schlüssel; eigener Preis, Verkäufer, Zustand oder Lieferbarkeit am Aggregat machen es ungeklärt (R3-03/R3-04).
AGGREGAT_SCHLUESSEL = {"@type", "@id", "@context", "offers", "lowPrice", "highPrice", "offerCount", "priceCurrency",
                       "url", "name"}


def _einzelangebot(o):
    return _genau_typ(o, "Offer") and "offers" not in o


def angebote_von(p):
    """offers nach Positivliste (R3, Neuansatz statt Normalisieren beliebiger Formen):
    - ein Offer (Objekt mit @type genau Offer, ohne eigene offers) oder eine Liste davon;
    - ein AggregateOffer nur mit den Schlüsseln AGGREGAT_SCHLUESSEL, dessen offers ein Offer oder eine nicht leere
      Liste von Offer ist.
    Jeder andere vorhandene Eintrag (Verweis als Text, Zahl, false, Liste, verschachteltes oder preisführendes
    Aggregat, fremder Typ) wird nie still verworfen, sondern als leeres Angebot {} weitergegeben; pruefe_angebot wertet
    es als ungeklärt („kein Preis“). Nur ein fehlender Schlüssel offers heißt „keine Angebote“.
    N1-03: offers wird als Ganzes eingeordnet. Passt es auf keine der Formen (auch null, leere Liste, eine Liste mit
    einem Aggregat oder einem fremden Eintrag), ist das Ergebnis genau ein ungeklärtes Angebot [{}]."""
    if "offers" not in p:
        return []
    roh = p["offers"]
    if _einzelangebot(roh):
        return [roh]
    if isinstance(roh, list) and roh and all(_einzelangebot(x) for x in roh):
        return list(roh)
    if _genau_typ(roh, "AggregateOffer") and set(roh) <= AGGREGAT_SCHLUESSEL:
        innen = roh.get("offers")
        innen = [innen] if isinstance(innen, dict) else innen
        if isinstance(innen, list) and innen and all(_einzelangebot(x) for x in innen):
            return list(innen)
    return [{}]


def zahl(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        s = x.strip().replace("€", "").replace(" ", "").strip()
        if re.fullmatch(r"\d+(\.\d+)?|\.\d+", s):  # auch ".00" (Proshop-Versand, D7-08)
            return float(s)
        if re.fullmatch(r"\d{1,3}(\.\d{3})*(,\d{1,2})?", s):
            return float(s.replace(".", "").replace(",", "."))
        if re.fullmatch(r"\d+,\d{1,2}", s):
            return float(s.replace(",", "."))
    return None


def betrag_ok(x):
    """Endlicher, nicht negativer Betrag (D7-10: NaN, Unendlich, negative Werte verwerfen)."""
    return x is not None and math.isfinite(x) and x >= 0


def _endung(x):
    return str(x or "").rsplit("/", 1)[-1].strip()


_SCHEMA_WERT = re.compile(r"(?:https?://schema\.org/)?([A-Za-z]+)")
# Codex n4 (N1-03b): feldspezifische Positivlisten (schema.org OfferItemCondition bzw. ItemAvailability); ein vorhandener
# Wert außerhalb seiner Liste – Tippfehler oder Wert aus dem anderen Feld – ist ungeklärt
SCHEMA_FELDWERTE = {
    "itemCondition": {"NewCondition", "UsedCondition", "RefurbishedCondition", "DamagedCondition"},
    "availability": {"InStock", "OutOfStock", "SoldOut", "Discontinued", "PreOrder", "PreSale", "BackOrder",
                     "InStoreOnly", "OnlineOnly", "LimitedAvailability", "MadeToOrder", "Reserved"},
}


def _schema_wert(x):
    """R2 (D36-03): Kurzwert nur aus „Wert“ oder „http(s)://schema.org/Wert“; fremde Namensräume bleiben unverändert
    (passen damit auf keine Positivliste und gelten als ungeklärt). N1-03b (Klasse): ohne Leerraumangleichung,
    „ InStock “ ist kein bekannter Wert."""
    s = str(x or "")
    m = _SCHEMA_WERT.fullmatch(s)
    return m.group(1) if m else s


def preis_von(o):
    p = zahl(o.get("price"))
    if p is None and isinstance(o.get("priceSpecification"), (dict, list)):
        ps = o["priceSpecification"]
        for s in (ps if isinstance(ps, list) else [ps]):
            if not isinstance(s, dict) or _endung(s.get("priceType")) in ("ListPrice", "StrikethroughPrice", "MSRP", "SRP"):
                continue  # Streich-/Listenpreis ist kein Angebotspreis
            if zahl(s.get("price")) is not None:
                return zahl(s.get("price")), str(s.get("priceCurrency") or o.get("priceCurrency") or "")
    return p, str(o.get("priceCurrency") or "")


def verkaeufer_alle(o):
    """R2-01: alle im JSON-LD genannten Verkäufernamen. N1-04: Fehlt seller ganz (oder null), gibt es keine Namen.
    Jede andere Angabe ohne lesbaren Namen (Referenz {"@id": …}, leerer Name, Zahl, leere Liste) wird zu
    VERKAEUFER_UNKLAR; dieser Name ist nie erlaubt, das Angebot wird also als fremd verworfen (nie „entfällt“)."""
    if o.get("seller") is None:
        return []
    s = o["seller"]
    out = []
    for x in (s if isinstance(s, list) and s else [s]):
        n = x.get("name") if isinstance(x, dict) else x
        out.append(n.strip() if isinstance(n, str) and n.strip() else VERKAEUFER_UNKLAR)
    return out


def verkaeufer_von(o):
    s = o.get("seller")
    if isinstance(s, list):
        s = s[0] if s else None
    if isinstance(s, dict):
        return str(s.get("name") or "").strip()
    if isinstance(s, str):
        return s.strip()
    return ""


def versand_von(o):
    """Versandbetrag aus shippingDetails (Ziel DE oder ohne Ziel); None = nicht angegeben."""
    sd = o.get("shippingDetails")
    werte = []
    for d in (sd if isinstance(sd, list) else [sd]):
        if not isinstance(d, dict):
            continue
        ziel = d.get("shippingDestination")
        laender = set()
        for z in (ziel if isinstance(ziel, list) else [ziel]):
            if isinstance(z, dict) and z.get("addressCountry"):
                laender.add(str(z["addressCountry"]).upper())
        if laender and "DE" not in laender:
            continue
        r = d.get("shippingRate")
        for rr in (r if isinstance(r, list) else [r]):
            if isinstance(rr, dict):
                w = zahl(rr.get("value"))
                cur = str(rr.get("currency") or "EUR")
                if betrag_ok(w) and cur == "EUR":
                    werte.append(w)
    # Mehrere verschiedene Sätze (z. B. Abholung 0 € neben Spedition): nicht raten, Versand bleibt unbekannt
    return werte[0] if werte and len(set(werte)) == 1 else None


def _name_norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


class DoppelterSchluessel(ValueError):
    pass


def _ohne_doppelte(paare):
    """object_pairs_hook: doppelte Schlüssel im selben Objekt sind mehrdeutig (D7-14)."""
    obj = {}
    for k, v in paare:
        if k in obj:
            raise DoppelterSchluessel(k)
        obj[k] = v
    return obj


# D7-R7-02: enge Positivliste nach der echten Seite: das Skript beginnt mit genau dieser Zuweisung.
# D7-R8-02: nur ASCII-Leerraum (Python-\s umfasst z. B. U+0085, das in JavaScript ein Syntaxfehler ist)
_WS = r"[ \t\n\r\f\v]"
_ZUSTAND_START = re.compile(rf"{_WS}*window\.__PRELOADED_STATE__{_WS}*={_WS}*(?=\{{)")
_ZUSTAND_ENDE = re.compile(rf"{_WS}*;?{_WS}*")
_JS_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\bundefined\b|[{}\[\]]', re.S)
# Passive Teile eines Skripts: Zeichenketten ("…", '…', `…` ohne Verschachtelung) und Kommentare (// …, /* … */,
# HTML-artige Zeilenkommentare <!-- … und --> … am Zeilenanfang klassischer Skripte, D7-R7-03). Zeilenende sind alle
# JavaScript-Zeilentrenner LF, CR, U+2028, U+2029 (D7-R8-04)
_JS_PASSIV = re.compile(r'"(?:[^"\\\n\r]|\\.)*"|' r"'(?:[^'\\\n\r]|\\.)*'|`(?:[^`\\]|\\.)*`|"
                        r"//[^\n\r  ]*|/\*.*?(?:\*/|\Z)|<!--[^\n\r  ]*|"
                        r"(?:^|(?<=[\r  ]))[ \t]*-->[^\n\r  ]*", re.S | re.M)


def js_maskiert(skript):
    """Skript mit Zeichenketten und Kommentaren durch gleich viele Leerzeichen ersetzt (Positionen bleiben gleich).
    Nur darin wird das Challenge-Merkmal gesucht (D7-17). Leitplanke (D7-R7-03): Regex-Literale und verschachtelte
    Template-Literale werden nicht erkannt; dort kann passiver Text eine Fehlsperre auslösen oder Code verdecken.
    Fehlsperre = sichere Richtung (Quelle in diesem Lauf nicht abgefragt, kein falscher Preis)."""
    return _JS_PASSIV.sub(lambda m: " " * len(m.group(0)), skript)


# Seitenzustand wie im Browser (Folgeaufgabe Codex n3, Klasse N1-02; ersetzt die Rohtextprüfung aus R3-02): Die Seite
# wird nach dem Tokenizer der HTML-Norm (WHATWG HTML, Abschnitt 13.2.5 „Tokenization“) zerlegt. Der Teil des
# Baumaufbaus, der den Tokenizer umschaltet (Rohtext-, RCDATA- und Skriptelemente, Fremdinhalt SVG mit CDATA) oder
# Inhalte inert macht (template), ist nur für eine enge Positivliste nachgebaut, die die echten Seiten abdeckt. Alles
# andere (select, frameset, math, plaintext, andere SVG-Elemente, ein Element in einer Vorlage, ein End-Tag im SVG ohne
# sicheres Ergebnis, NUL) heißt: Zerlegung nicht sicher → kein Nachweis (sichere Richtung). Leitplanke: Skripte der
# Seite selbst (document.write) sind nicht nachgebaut; dafür müsste der Shop seine eigene Seite so bauen.
class _Unsicher(Exception):
    """Konstrukt außerhalb der Positivliste: Zerlegung wie im Browser nicht sicher nachgebaut."""


_LEER = " \t\n\f"   # ASCII-Leerraum der Norm (CR ist nach der Vorverarbeitung schon LF)
# Codex SZ-N01-01: in dekodierten Attributwerten kann CR über „&#13;“ wieder stehen; der Browser entfernt ihn am Rand
_ATTR_LEER = _LEER + "\r"
# SZ-NACH-R4-01: html.unescape verschluckt manche Zeichenreferenzen (z. B. „&#1;“), der Browser behält das Zeichen
_ZEICHENREF = re.compile(r"&#(?:[xX][0-9a-fA-F]+|[0-9]+);?")


def _ref_verschluckt(roh):
    """True, wenn der rohe Starttag eine Zeichenreferenz enthält, die html.unescape ersatzlos entfernt."""
    try:
        return any(html.unescape(m.group()) == "" for m in _ZEICHENREF.finditer(roh or ""))
    except ValueError:   # SZ-N02: riesige Dezimalreferenz – strengere Lesart
        return True
_KLEIN = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")   # nur ASCII, wie die Norm
_BUCHSTABEN = re.compile(r"[A-Za-z]*")
_TAGNAME = re.compile(r"[^\t\n\f />]*")
_ATTRNAME = re.compile(r"[^\t\n\f />=]*")
_ATTR_OHNE = re.compile(r"[^\t\n\f >]*")
_KOMMENTAR_SPRUNG = re.compile(r"[<-]")
_ROHTEXT = {"style", "xmp", "iframe", "noembed", "noframes", "noscript"}   # noscript: Skripte sind an
_RCDATA = {"title", "textarea"}
_HTML_UNSICHER = {"select", "frameset", "math", "plaintext"}
_SVG_ERLAUBT = {"svg", "g", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "defs", "clippath",
                "mask", "use", "symbol", "lineargradient", "radialgradient", "stop", "pattern", "title", "desc"}
_SVG_INTEGRATION = {"title", "desc"}   # HTML-Integrationspunkte: darin nur Text und Kommentare
# HTML-Elemente, die nie offen auf dem Stapel liegen, während der Tokenizer Markup liest (Rohtext, RCDATA, Skript,
# leere Elemente außer br): ein solches End-Tag im SVG ohne passendes SVG-Element ignoriert der Browser
_NIE_OFFEN = _ROHTEXT | _RCDATA | {"script", "area", "base", "basefont", "bgsound", "col", "embed", "hr", "img",
                                   "input", "keygen", "link", "meta", "param", "source", "track", "wbr"}


def _tag(t, i):
    """Tag ab dem ersten Zeichen des Namens (Zustände „tag name“ bis „self-closing start tag“). Rückgabe (name,
    attribute [(name, wert)] ohne spätere Doppelte, doppelt, selbstschließend, Ende) oder None bei Dateiende im Tag.
    Zeichenreferenzen in Werten bleiben roh (ändern keine Grenze)."""
    n = len(t)
    m = _TAGNAME.match(t, i)
    name, i = m.group(0).translate(_KLEIN), m.end()
    attrs, namen = [], set()
    doppelt, k, z = False, None, "vor_name"

    def fertig(wert=""):
        nonlocal k, doppelt
        if k is not None:
            if k in namen:
                doppelt = True   # die Norm verwirft das spätere Attribut
            else:
                namen.add(k)
                attrs.append((k, wert))
        k = None

    while i < n:
        c = t[i]
        if z == "vor_name":                     # before attribute name
            if c in _LEER:
                i += 1
            elif c in "/>":
                z = "nach_name"
            else:
                fertig()
                anfang = i
                if c == "=":
                    i += 1                      # „=“ am Anfang gehört zum Namen
                i = _ATTRNAME.match(t, i).end()
                k = t[anfang:i].translate(_KLEIN)
                z = "nach_name"
                if i < n and t[i] == "=":
                    z, i = "vor_wert", i + 1
        elif z == "nach_name":                  # after attribute name
            if c in _LEER:
                i += 1
            elif c == "/":
                z, i = "selbst", i + 1
            elif c == "=":
                if k is None:
                    raise _Unsicher("Attributwert ohne Namen")
                z, i = "vor_wert", i + 1
            elif c == ">":
                fertig()
                return name, attrs, doppelt, False, i + 1
            else:
                z = "vor_name"
        elif z == "vor_wert":                   # before attribute value
            if c in _LEER:
                i += 1
            elif c in "\"'":
                e = t.find(c, i + 1)
                if e < 0:
                    return None
                fertig(t[i + 1:e])
                z, i = "nach_wert", e + 1
            elif c == ">":
                fertig()
                return name, attrs, doppelt, False, i + 1
            else:                               # unquoted: endet an Leerraum oder „>“
                e = _ATTR_OHNE.match(t, i).end()
                fertig(t[i:e])
                z, i = "vor_name", e
        elif z == "nach_wert":                  # after attribute value (quoted)
            if c in _LEER:
                z, i = "vor_name", i + 1
            elif c == "/":
                z, i = "selbst", i + 1
            elif c == ">":
                fertig()
                return name, attrs, doppelt, False, i + 1
            else:
                z = "vor_name"
        else:                                   # self-closing start tag
            if c == ">":
                fertig()
                return name, attrs, doppelt, True, i + 1
            z = "vor_name"
    return None


def _kommentar(t, i):
    """Kommentar ab dem Zeichen nach „<!--“ (Zustände „comment start“ bis „comment end bang“). Rückgabe: Ende."""
    n, z = len(t), "start"
    while i < n:
        c = t[i]
        if z == "inhalt":
            m = _KOMMENTAR_SPRUNG.search(t, i)
            if not m:
                return n
            i, c = m.start(), m.group(0)
            z = "lt" if c == "<" else "ende_strich"
        elif z == "start":
            if c == ">":
                return i + 1                    # <!-->
            if c != "-":
                z = "inhalt"
                continue
            z = "start_strich"
        elif z == "start_strich":
            if c == ">":
                return i + 1                    # <!--->
            if c != "-":
                z = "inhalt"
                continue
            z = "ende"
        elif z == "lt":
            if c == "!":
                z = "lt_bang"
            elif c != "<":
                z = "inhalt"
                continue
        elif z == "lt_bang":
            if c != "-":
                z = "inhalt"
                continue
            z = "lt_bang_strich"
        elif z == "lt_bang_strich":
            if c != "-":
                z = "ende_strich"
                continue
            z = "lt_bang_strich2"
        elif z == "lt_bang_strich2":
            z = "ende"                          # „>“ wie alles andere: in „comment end“ neu lesen
            continue
        elif z == "ende_strich":
            if c != "-":
                z = "inhalt"
                continue
            z = "ende"
        elif z == "ende":
            if c == ">":
                return i + 1
            if c == "!":
                z = "ende_bang"
            elif c != "-":
                z = "inhalt"
                continue
        else:                                   # comment end bang
            if c == ">":
                return i + 1
            if c != "-":
                z = "inhalt"
                continue
            z = "ende_strich"
        i += 1
    return n


def _passendes_ende(t, i, name):
    """Steht ab i (nach „</“) ein passendes End-Tag für name (Buchstabenfolge genau name, danach Leerraum, „/“ oder
    „>“)? Rückgabe: Position des Namens oder None."""
    m = _BUCHSTABEN.match(t, i)
    if m.group(0).translate(_KLEIN) == name and m.end() < len(t) and t[m.end()] in _LEER + "/>":
        return i
    return None


def _skriptdaten(t, i):
    """Skriptinhalt ab i bis zum passenden </script> (Zustände „script data“ samt Escape-Zuständen). Rückgabe (inhalt,
    Position des Namens im End-Tag) oder (None, None) bei Dateiende."""
    n, a, z, puffer = len(t), i, "daten", ""
    while i < n:
        c = t[i]
        if z == "daten":
            k = t.find("<", i)
            if k < 0:
                return None, None
            z, i = "daten_lt", k + 1
            continue
        if z in ("daten_lt", "esc_lt"):
            if c == "/":
                if _passendes_ende(t, i + 1, "script") is not None:
                    return t[a:i - 1], i + 1
                z = "daten" if z == "daten_lt" else "esc"   # „</“ und Buchstaben sind dort nur Text
                i += 1
                continue
            if z == "daten_lt":
                z = "esc_start" if c == "!" else "daten"
                i += c == "!"
                continue
            if "a" <= c.lower() <= "z" and c.isascii():
                z, puffer = "dbl_start", ""
            else:
                z = "esc"
            continue
        if z == "esc_start":
            z = "esc_start_strich" if c == "-" else "daten"
            i += c == "-"
            continue
        if z == "esc_start_strich":
            z = "esc_strich2" if c == "-" else "daten"
            i += c == "-"
            continue
        if z in ("esc", "esc_strich", "esc_strich2"):
            if c == "-":
                z = "esc_strich" if z == "esc" else "esc_strich2"
            elif c == "<":
                z = "esc_lt"
            elif c == ">" and z == "esc_strich2":
                z = "daten"
            else:
                z = "esc"
            i += 1
            continue
        if z in ("dbl_start", "dbl_ende"):
            if c in _LEER + "/>":
                if z == "dbl_start":
                    z = "dbl" if puffer == "script" else "esc"
                else:
                    z = "esc" if puffer == "script" else "dbl"
                i += 1
            elif "a" <= c.lower() <= "z" and c.isascii():
                puffer += c.translate(_KLEIN)
                i += 1
            else:
                z = "esc" if z == "dbl_start" else "dbl"
            continue
        if z in ("dbl", "dbl_strich", "dbl_strich2"):
            if c == "-":
                z = "dbl_strich" if z == "dbl" else "dbl_strich2"
            elif c == "<":
                z = "dbl_lt"
            elif c == ">" and z == "dbl_strich2":
                z = "daten"
            else:
                z = "dbl"
            i += 1
            continue
        # dbl_lt
        if c == "/":
            z, puffer, i = "dbl_ende", "", i + 1
        else:
            z = "dbl"
    return None, None


def _bis_ende(t, i, name):
    """RCDATA/RAWTEXT ab i bis zum passenden End-Tag für name. Rückgabe: Position des Namens im End-Tag oder None."""
    while True:
        k = t.find("</", i)
        if k < 0:
            return None
        if _passendes_ende(t, k + 2, name) is not None:
            return k + 2
        i = k + 2


def browser_skripte(text, funde=None):
    """Alle Skript-Elemente (HTML-Namensraum), wie der Browser sie aus dem Dokument baut: Liste von Dicts mit
    attribute (erste Werte), doppelt, starttag (Rohtext), inhalt, vorlage (in template, also inert; zweite Sicherung,
    denn ein Element in einer Vorlage ist schon unsicher). Wirft _Unsicher, wenn die Seite die Positivliste verlässt;
    eine übergebene Liste funde enthält dann die bis dahin vollständig gelesenen Skripte (Codex SZ-NACH-R2-03)."""
    t = re.sub(r"\r\n?", "\n", text)   # Vorverarbeitung des Eingabestroms wie seitenzerlegung
    if "\x00" in t:
        raise _Unsicher("NUL")
    n, i, stapel, skripte = len(t), 0, [], ([] if funde is None else funde)   # stapel: offene template (False) und SVG-Elemente (Name, True)

    def fremd():
        return bool(stapel) and stapel[-1] is not False

    while True:
        k = t.find("<", i)
        if k < 0 or k + 1 >= n:
            return skripte
        c, i = t[k + 1], k + 2
        if c == "!":                                            # markup declaration open
            if t.startswith("--", i):
                i = _kommentar(t, i + 2)
            elif t[i:i + 7].translate(_KLEIN) == "doctype":
                e = t.find(">", i)                              # DOCTYPE endet in jedem Zustand am ersten „>“
                i = n if e < 0 else e + 1
            elif t.startswith("[CDATA[", i) and fremd():        # CDATA nur im Fremdinhalt
                if stapel[-1][0] in _SVG_INTEGRATION:
                    # Codex SZ-03: ältere Chromium-Stände lesen hier „<!“ als Kommentar bis „>“ (HTML-Kontext)
                    raise _Unsicher("CDATA im SVG-Integrationspunkt")
                e = t.find("]]>", i + 7)
                i = n if e < 0 else e + 3
            else:                                               # bogus comment
                e = t.find(">", i)
                i = n if e < 0 else e + 1
            continue
        if c == "?":                                            # bogus comment
            e = t.find(">", i)
            i = n if e < 0 else e + 1
            continue
        if c == "/":                                            # end tag open
            if i >= n:
                return skripte
            if t[i] == ">":
                i += 1
                continue
            if not ("a" <= t[i].lower() <= "z" and t[i].isascii()):
                e = t.find(">", i)                              # bogus comment
                i = n if e < 0 else e + 1
                continue
            tag = _tag(t, i)
            if tag is None:
                return skripte
            name, i = tag[0], tag[4]
            if fremd():
                # Fremdinhalt „any other end tag“: passendes SVG-Element im Fremdteil des Stapels → bis dahin schließen
                for tiefe in range(len(stapel) - 1, -1, -1):
                    if stapel[tiefe] is False:
                        break
                    if stapel[tiefe][0] == name:
                        del stapel[tiefe:]
                        break
                else:
                    if name not in _NIE_OFFEN:
                        raise _Unsicher(f"End-Tag </{name}> im SVG")
                    # sonst: kein solches HTML-Element offen, der Browser ignoriert das End-Tag
                    continue
            elif name == "template" and stapel:
                stapel.pop()
            continue
        if not ("a" <= c.lower() <= "z" and c.isascii()):       # „<“ als Text
            i = k + 1
            continue
        tag = _tag(t, k + 1)
        if tag is None:
            return skripte
        name, attrs, doppelt, selbst, i = tag
        if fremd():
            if stapel[-1][0] in _SVG_INTEGRATION or name not in _SVG_ERLAUBT:
                raise _Unsicher(f"<{name}> im SVG")
            if not selbst:
                stapel.append((name, True))
            continue
        if stapel:                                              # in einer Vorlage nur Text und Kommentare
            raise _Unsicher(f"<{name}> in template")
        if name in _HTML_UNSICHER:
            raise _Unsicher(f"<{name}>")
        if name == "svg":
            if not selbst:
                stapel.append(("svg", True))
        elif name == "template":
            stapel.append(False)
        elif name == "script":
            inhalt, e = _skriptdaten(t, i)
            if inhalt is None:
                return skripte                                  # nicht geschlossen: kein Skript
            ende = _tag(t, e)
            if ende is None:
                return skripte                                  # End-Tag bis Dateiende offen: kein Skript
            skripte.append({"attribute": dict(attrs), "doppelt": doppelt, "starttag": t[k:i], "inhalt": inhalt,
                            "vorlage": False})
            i = ende[4]
        elif name in _ROHTEXT or name in _RCDATA:
            e = _bis_ende(t, i, name)
            if e is None:
                return skripte
            ende = _tag(t, e)
            if ende is None:
                return skripte
            i = ende[4]


def zustand_browser(text, merkmal):
    """Zustandsskript, wie der Browser es liest, oder None. Bedingungen: „merkmal“ steht im Rohtext genau einmal, auch
    nach Auflösen aller Zeichenreferenzen (sonst könnte ein Element mit dieser id davor stehen), und zwar im Starttag
    oder Inhalt genau eines Skript-Elements außerhalb jeder Vorlage, ohne doppeltes Attribut; die ganze Seite bleibt in
    der Positivliste (browser_skripte). Rückgabe: (attribute, inhalt). Der Aufrufer verlangt zusätzlich, dass html.parser
    denselben Inhalt als Zustand gelesen hat."""
    t = re.sub(r"\r\n?", "\n", text)
    try:
        aufgeloest = html.unescape(t)
    except ValueError:   # Codex SZ-02: Zahl-Zeichenreferenz über der Ziffernsgrenze von int() → unsicher
        return None
    if t.count(merkmal) != 1 or aufgeloest.count(merkmal) != 1:
        return None
    try:
        skripte = browser_skripte(t)
    except _Unsicher:
        return None
    treffer = [s for s in skripte if merkmal in s["starttag"] or merkmal in s["inhalt"]]
    if len(treffer) != 1 or treffer[0]["vorlage"] or treffer[0]["doppelt"]:
        return None
    return treffer[0]["attribute"], treffer[0]["inhalt"]


def _ausfuehrbar(attrs):
    """Inline-Skript, das der Browser als klassisches oder Modulskript ausführt: Attribute nur nonce und type, type
    fehlt oder ist ein JavaScript-Typ (kein src, kein nomodule, kein language).
    Codex SZ-01 (HTML, prepare the script element): type fehlt oder ist exakt leer → klassisch; Rand-Leerraum entfernt
    die Norm nur für den Vergleich mit JavaScript-Typen; „module“ gilt nur ohne Rand (sonst Datenblock)."""
    if not set(attrs) <= {"nonce", "type"}:
        return False
    return _js_typ(attrs.get("type"))


def _js_typ(typ):
    """Typauswertung für klassische und Modulskripte (Codex SZ-01, gemeinsam genutzt seit SZ-N01): type fehlt oder ist
    exakt leer → klassisch; JavaScript-Typ nach Entfernen von ASCII-Rand-Leerraum → klassisch; exakt „module“ (ASCII-
    Großschreibung egal, ohne Rand) → Modul; alles andere ist ein Datenblock. Die übrigen Attributbedingungen (src,
    nonce, language) prüft der jeweilige Verbraucher."""
    if typ is None or typ == "":
        return True
    klassisch = typ.strip(_ATTR_LEER).translate(_KLEIN)
    return (klassisch != "" and klassisch != "module" and klassisch in JS_TYPEN) or typ.translate(_KLEIN) == "module"


def mms_zustand(text):
    """D7-15/D7-18/D7-R6-01/D7-R7-02: eingebetteten Seitenzustand der MMS-Plattform vollständig lesen. Enge
    Positivliste nach der echten Seite: genau ein ausführbares Inline-Skript (nicht in HTML-Kommentaren, <template>,
    <noscript>, Daten-Skripten, Skripten mit src) beginnt mit `window.__PRELOADED_STATE__ = {`; danach nur das
    Objektliteral, optional „;“ und Leerraum bis zum Skriptende. Kein anderes ausführbares Skript nennt den Zustand im
    Code. Das Objektliteral muss außer `undefined` (-> null) gültiges JSON sein, Klammern ausgeglichen, keine doppelten
    Schlüssel. Sonst None (kein Nachweis).
    D7-R8-03: Ein anderes ausführbares Skript, das `__PRELOADED_STATE__` irgendwo enthält (Rohtext, auch in Zeichenketten,
    Template-Interpolationen oder window["…"]), verwirft den Nachweis. D7-R8-01: ebenso ein Skript-Tag mit mehrfach
    gesetztem Attribut irgendwo auf der Seite. Leitplanke: zusammengesetzte Namen, Escapes oder externe Skripte (src)
    erkennt das nicht; dafür müsste die Saturn-Seite gezielt manipuliert sein, und EAN, Preis gleich JSON-LD, Korridor
    und Lieferbarkeit müssen trotzdem stimmen."""
    seite = seitenzerlegung(text)
    if seite.mehrdeutig or seite.abgebrochen:
        return None
    funde, andere = [], 0
    for skript in seite.skripte:
        m = _ZUSTAND_START.match(skript)
        if m:
            funde.append((skript, m.end()))
        elif "__PRELOADED_STATE__" in skript:
            andere += 1
    if len(funde) != 1 or andere:
        return None
    skript, anfang = funde[0]
    # Browserzerlegung und Parser müssen dasselbe ausführbare Skript liefern (ersetzt R3-02 Rohtext)
    zb = zustand_browser(text, "__PRELOADED_STATE__")
    if zb is None or zb[1] != skript or not _ausfuehrbar(zb[0]):
        return None
    teile, pos, tiefe = [], anfang, 0
    for m in _JS_TOKEN.finditer(skript, anfang):
        tok = m.group(0)
        if tok == "undefined":
            teile.append(skript[pos:m.start()] + "null")
            pos = m.end()
            continue
        if tok in "{[":
            tiefe += 1
        elif tok in "}]":
            tiefe -= 1
            if tiefe == 0:
                teile.append(skript[pos:m.end()])
                break
    else:
        return None  # Objekt nicht abgeschlossen
    if not _ZUSTAND_ENDE.fullmatch(skript[m.end():]):
        return None  # angehängter Ausdruck („.artikel“, „|| x“, Template-Literal) oder weiterer Code
    try:
        zustand = json.loads("".join(teile), object_pairs_hook=_ohne_doppelte)
    except ValueError:  # auch DoppelterSchluessel
        return None
    return zustand if isinstance(zustand, dict) else None


def _alle_objekte(wurzel):
    stapel = [wurzel]
    while stapel:
        x = stapel.pop()
        if isinstance(x, dict):
            yield x
            stapel.extend(x.values())
        elif isinstance(x, list):
            stapel.extend(x)


def _ist_preisobjekt(o):
    preis = o.get("price")
    return (o.get("__typename") == "CofrPriceFeature"
            or (isinstance(preis, dict) and preis.get("__typename") == "CofrPriceFeaturePrice")
            or (o.get("__typename") is None and ("currency" in o or "isProductOfTypeMarketplace" in o)))


def mms_preisfeld(text, praefix, sku):
    """Saturn/MediaMarkt (Plattform MMS): JSON-LD nennt keinen Verkäufer. Der eingebettete Seitenzustand enthält je
    Artikel ein Preisfeld „CofrPriceFeature“ mit id "<praefix><sku>" und isProductOfTypeMarketplace. Rückgabe
    (marktplatz: bool, betrag, versand) des Hauptangebots oder None, falls nicht eindeutig belegt.
    Strukturell (D7-15/D7-18): alle Preisobjekte der Ziel-SKU im gesamten Zustand, jede Feldfolge, müssen gültig sein
    und übereinstimmen. Andere Merkmale derselben SKU (Abholung, Lieferung, Medien, Verweise) zählen nicht."""
    if not sku:
        return None
    zustand = mms_zustand(text)
    if zustand is None:
        return None
    ziel = f"{praefix}{sku}"
    funde = set()
    for o in _alle_objekte(zustand):
        if o.get("id") != ziel or not _ist_preisobjekt(o):
            continue
        preis = o.get("price")
        if (o.get("__typename") not in (None, "CofrPriceFeature") or o.get("currency") != "EUR"
                or not isinstance(o.get("isProductOfTypeMarketplace"), bool)):
            return None  # widersprüchlich oder unvollständig: kein Nachweis
        betrag = versand = None
        if isinstance(preis, dict) and preis.get("__typename") == "CofrPriceFeaturePrice":
            betrag, versand = zahl(preis.get("amount")), zahl(preis.get("shippingCost"))
        funde.add((o["isProductOfTypeMarketplace"], betrag if betrag_ok(betrag) else None,
                   versand if betrag_ok(versand) else None))
    return funde.pop() if len(funde) == 1 else None


def next_zustand(text):
    """D34: eingebetteten Seitenzustand von Galaxus (Next.js) lesen. Enge Positivliste nach der echten Seite vom
    03.12.2026: genau ein echtes Skript-Element (laut HTML-Parser, nicht in Kommentar/<template>/<noscript>) mit
    id genau "__NEXT_DATA__" und type "application/json", vollständig geschlossen, Inhalt ist ein JSON-Objekt ohne
    doppelte Schlüssel. Ein Skript-Tag, das „__NEXT_DATA__“ anders trägt (data-id, anderer type), oder ein Skript-Tag
    mit mehrfach gesetztem Attribut (D7-R8-01) verwirft den Nachweis (R2, D34-01). Sonst None (kein Nachweis)."""
    seite = seitenzerlegung(text)
    if seite.mehrdeutig or seite.abgebrochen or seite.next_fremd or len(seite.next_daten) != 1:
        return None
    # Browserzerlegung und Parser müssen dasselbe Datenskript liefern (ersetzt R3-02 Rohtext)
    zb = zustand_browser(text, "__NEXT_DATA__")
    if (zb is None or zb[1] != seite.next_daten[0] or zb[0].get("id") != "__NEXT_DATA__"
            or zb[0].get("type", "").strip(_ATTR_LEER).translate(_KLEIN) != "application/json"):
        return None
    try:
        zustand = json.loads(seite.next_daten[0], object_pairs_hook=_ohne_doppelte)
    except ValueError:  # auch DoppelterSchluessel
        return None
    return zustand if isinstance(zustand, dict) else None


def galaxus_angebot(text, sku):
    """Galaxus (D34): JSON-LD nennt keinen Verkäufer. Im Seitenzustand trägt jedes Produktobjekt des Artikels
    (databaseId = sku) das Hauptangebot (offer.shopOfferType: RETAIL = Galaxus selbst, MARKETPLACE = Händler,
    REFURBISHED) und dessen Preis (price.amountInclusive, currency EUR). Rückgabe (angebotstyp, betrag) oder None,
    falls nicht eindeutig belegt: Alle Objekte des Artikels mit offer oder price müssen beides vollständig tragen und
    übereinstimmen."""
    # Codex n5: nur kanonische SKU (keine führende Null, kein Leerzeichen, kein Vorzeichen) und databaseId nur als
    # echte Ganzzahl; so stimmen Text der SKU und Zahl im Seitenzustand eins zu eins überein.
    if not isinstance(sku, str) or not re.fullmatch(r"[1-9][0-9]{0,11}", sku):
        return None
    zustand = next_zustand(text)
    if zustand is None:
        return None
    ziel = int(sku)
    funde = set()
    for o in _alle_objekte(zustand):
        did = o.get("databaseId")
        if isinstance(did, bool) or did != ziel or not ("offer" in o or "price" in o):
            continue
        if type(did) is not int:
            return None  # gleicher Zahlenwert, aber keine Ganzzahl (z. B. 37855289.0): mehrdeutig, kein Nachweis
        offer, preis = o.get("offer"), o.get("price")
        if not (isinstance(offer, dict) and isinstance(offer.get("shopOfferType"), str)
                and isinstance(preis, dict) and preis.get("currency") == "EUR"):
            return None  # unvollständig: kein Nachweis
        betrag = zahl(preis.get("amountInclusive"))
        if not betrag_ok(betrag):
            return None
        funde.add((offer["shopOfferType"], betrag))
    return funde.pop() if len(funde) == 1 else None


def pruefe_angebot(o, modell, quelle, text="", sku=None):
    """(gueltig, grund, daten) für ein einzelnes Offer. daten["entfall"] nur bei eindeutig nicht beim Shop als
    Neuware kaufbar (D36-03): „marktplatz“ (Seitenzustand), „gebraucht“ (ENTFALL_ZUSTAND), „ausverkauft“
    (ENTFALL_LIEFERBAR). R3-05: Der Verkäufer wird vor jedem Entfallmerkmal geprüft; „gebraucht“ und „ausverkauft“
    gelten nur für ein Angebot, dessen Verkäufer belegt der Shop selbst ist."""
    preis, cur = preis_von(o)
    zustand = _schema_wert(o.get("itemCondition"))
    lieferbar = _schema_wert(o.get("availability"))
    verk = verkaeufer_von(o)
    alle_verk = verkaeufer_alle(o)
    daten = {"preis": preis, "waehrung": cur, "zustand": zustand or None, "lieferbar": lieferbar or None,
             "verkaeufer": verk or None}
    erlaubt = {_name_norm(n) for n in quelle.get("verkaeufer", [])}
    fremd = [n for n in alle_verk if _name_norm(n) not in erlaubt]   # R2-01: jeder genannte Verkäufer zählt
    if fremd:   # R3-05: vor jedem Entfallmerkmal, bei allen Shops: ein fremder Verkäufer verwirft (nie „entfällt“)
        return False, f"Verkäufer {fremd[0]} (Marktplatz?)", daten
    # Codex n3 (N1-03b): ein vorhandener Zustand bzw. eine vorhandene Lieferbarkeit muss genau ein Schema-Text sein
    # („Wert“ oder „http(s)://schema.org/Wert“); false, null, 0, [], "" oder Leerraum sind ungeklärt – vor jedem
    # Entfallmerkmal und vor jeder Preisfreigabe. Ein fehlender Zustand bleibt wie bisher Neuware.
    for k in ("itemCondition", "availability"):
        if k in o and not (isinstance(o[k], str) and _SCHEMA_WERT.fullmatch(o[k])
                           and _schema_wert(o[k]) in SCHEMA_FELDWERTE[k]):   # Codex n4: Liste je Feld
            return False, f"{k} ungeklärt ({str(o[k])[:40]!r})", daten
    if quelle.get("verkaeufer_nachweis"):
        verk = ""   # D34-01: Seitenzustand ist Pflicht; ein Name im JSON-LD ersetzt ihn nie
    if quelle.get("verkaeufer_nachweis") == "mms_preisfeld" and preis is not None:
        f = mms_preisfeld(text, quelle["mms_praefix"], sku)
        if f is None:
            daten["verkaeufer"] = None
        elif f[0]:
            daten["entfall"] = "marktplatz"
            return False, "Marktplatzangebot (Seitenzustand)", daten
        elif f[1] is None or not betrag_ok(preis) or abs(f[1] - preis) > 0.005:
            return False, f"Preis im Seitenzustand ({f[1]}) passt nicht zum JSON-LD", daten
        else:
            verk = quelle["name"]
            daten["verkaeufer"] = verk + " (Seitenzustand: kein Marktplatz)"
            daten["versand_seite"] = f[2]
    if quelle.get("verkaeufer_nachweis") == "galaxus_angebotstyp" and preis is not None:
        f = galaxus_angebot(text, sku)
        if f is None:
            daten["verkaeufer"] = None
        elif f[0] != "RETAIL":
            # N1-05: „gebraucht“ nur mit belegtem Shop-Verkäufer (alle Namen erlaubt, da fremd leer); Marktplatz nach D36 E5b
            if f[0] in ENTFALL_GALAXUS and (ENTFALL_GALAXUS[f[0]] != "gebraucht" or alle_verk):
                daten["entfall"] = ENTFALL_GALAXUS[f[0]]
            return False, f"Angebot nicht vom Shop ({f[0]}, Seitenzustand)", daten
        elif not betrag_ok(preis) or abs(f[1] - preis) > 0.005:
            return False, f"Preis im Seitenzustand ({f[1]}) passt nicht zum JSON-LD", daten
        else:
            verk = quelle["name"]
            daten["verkaeufer"] = verk + " (Seitenzustand: Eigenangebot)"
    if not betrag_ok(preis):
        return False, "kein Preis", daten
    if cur != "EUR":
        return False, f"Währung {cur or 'fehlt'}", daten
    # Ab hier ist verk entweder ein erlaubter Name (fremd ist leer) oder der Seitenzustand-Nachweis, sonst leer
    if zustand and zustand != "NewCondition":
        if zustand in ENTFALL_ZUSTAND and verk:   # R3-05: Entfall nur mit belegtem Shop-Verkäufer
            daten["entfall"] = "gebraucht"
        return False, f"Zustand {zustand}", daten
    if lieferbar != "InStock":
        if lieferbar in ENTFALL_LIEFERBAR and verk:   # R3-05
            daten["entfall"] = "ausverkauft"
        return False, f"nicht lieferbar ({lieferbar or 'keine Angabe'})", daten
    if not verk:
        return False, "Verkäufer fehlt oder nicht belegt", daten
    lo, hi = modell["korridor"]
    if not lo <= preis <= hi:
        return False, f"Preis {preis} außerhalb Korridor {lo}–{hi}", daten
    return True, "ok", daten


def auswerten_seite(text, modell, quelle, link, zeit):
    """Alle Angebote der Seite prüfen. Rückgabe: (gültige Angebote, Protokoll aller geprüften Angebote)."""
    ziel = {norm_ean(e) for e in modell["eans"]} - {""}
    gueltig, protokoll, unklar = [], [], 0
    prods = [p for b in jsonld_bloecke(text) for p in produkte(b)]
    if not prods:
        protokoll.append({"grund": "kein Product im JSON-LD"})
    for p in prods:
        pe = eans(p)
        passt = bool(pe & ziel)
        for o in angebote_von(p):
            if not passt:
                protokoll.append({"grund": f"EAN passt nicht ({', '.join(sorted(pe)) or 'keine'})"})
                continue
            ok, grund, d = pruefe_angebot(o, modell, quelle, text, p.get("sku"))
            protokoll.append(dict(d, grund=grund))
            if not ok:
                if not d.get("entfall"):
                    unklar += 1
                continue
            v = versand_von(o)
            herkunft = "json-ld"
            if v is None and d.get("versand_seite") is not None:
                v, herkunft = d["versand_seite"], "seitenzustand"
            if v is None:
                v, herkunft = versand_regel(quelle, d["preis"])
            gueltig.append({"quelle": "eigen", "shop": quelle["id"], "haendler": quelle["name"],
                            "preis": round(d["preis"], 2), "versand": None if v is None else round(v, 2),
                            "versand_herkunft": herkunft,
                            "gesamt": None if v is None else round(d["preis"] + v, 2), "link": link, "zeit": zeit})
    if gueltig and unklar:   # N1-03a: wie Erneuerer (D36-04) – ungeklärtes Angebot passender EAN → kein Preis
        protokoll.append({"grund": f"mehrdeutig: {unklar} ungeklärte(s) Angebot(e) neben gültigem Preis"})
        return [], protokoll
    return gueltig, protokoll


def versand_regel(quelle, preis):
    """Rückfall-Versandregel aus quellen.json: {"frei_ab": X, "sonst": Y} mit Beleg; sonst unbekannt."""
    r = quelle.get("versandregel")
    if not isinstance(r, dict) or not r.get("beleg"):
        return None, "unbekannt"
    if r.get("frei_ab") is not None and preis >= r["frei_ab"]:
        return 0.0, "shopregel"
    if r.get("sonst") is not None:
        return float(r["sonst"]), "shopregel"
    return None, "unbekannt"


# ---------------------------------------------------------------- heise (nur bei Freigabe)

def heise_auswerten(text, modell, link, zeit):
    sys.path.insert(0, os.path.join(WURZEL, "werkzeuge"))
    import preiswecker  # nur lesend genutzt (angebote, versand wie in preiswecker.auswerten)
    lo, hi = modell["korridor"]
    out = []
    # Alle Angebote im Korridor, keine Vorauswahl: ausgewählt wird erst nach der Dublettenbereinigung (D7-06)
    for o in preiswecker.angebote(text):
        preis = o.get("raw_price")
        if isinstance(preis, bool) or not isinstance(preis, (int, float)) or not lo <= preis <= hi:
            continue
        v, _ = preiswecker.versand(o)
        out.append({"quelle": "heise", "shop": "heise", "haendler": str(o.get("merchant_name") or "?")[:60],
                    "preis": round(float(preis), 2), "versand": v,
                    "versand_herkunft": "heise" if v is not None else "unbekannt",
                    "gesamt": None if v is None else round(preis + v, 2), "link": link, "zeit": zeit})
    return out, [{"grund": f"heise: {len(out)} Angebote im Korridor"}]


# ---------------------------------------------------------------- Abruf

class NichtAbrufbar(Exception):
    pass


class Weitergeleitet(NichtAbrufbar):
    """Antwort kam von einer anderen URL (Weiterleitung): nicht auswerten, Quelle aber nicht für den Lauf sperren."""


class _Seitenteile(html.parser.HTMLParser):
    """Zerlegt HTML in sichtbaren Text, Titeltexte, Attributwerte aktiver Elemente und die Inhalte ausführbarer
    Inline-Skripte (je Skript ein Eintrag)."""
    UNSICHTBAR = {"template", "noscript"}
    INLINE = {"a", "abbr", "b", "bdi", "bdo", "cite", "code", "data", "dfn", "em", "font", "i", "kbd", "mark", "q", "s",
              "samp", "small", "span", "strong", "sub", "sup", "time", "u", "var", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.attribute, self.skripte, self.titel = [], [], [], []
        self.jsonld = False  # echter JSON-LD-Skriptblock (nicht in Kommentar/<template>/<noscript>, D7-R7-05)
        self.mehrdeutig = False  # Skript-Tag mit mehrfach gesetztem Attribut (D7-R8-01)
        self.abgebrochen = False  # SZ-N02: Zerlegung vorzeitig abgebrochen, Rest der Seite ungelesen
        self._unsichtbar = 0
        self._in = None  # "skript" (ausführbares Inline-Skript) oder "stumm" (Stil, Daten-Skript, Skript mit src)
        self._skript = self._titel = None
        self.next_daten, self.next_fremd, self._next = [], False, None   # Galaxus-Seitenzustand (R2, D34-01)

    def handle_starttag(self, tag, attrs):
        if tag in self.UNSICHTBAR:
            self._unsichtbar += 1
        if self._unsichtbar:
            return
        self.attribute.extend(v for _, v in attrs if v)
        if tag in ("script", "style"):
            a = {}
            for k, v in attrs:  # D7-R8-01: wie im Browser gilt der erste Wert eines mehrfach gesetzten Attributs
                if k in a and tag == "script":
                    self.mehrdeutig = True
                a.setdefault(k, v)
            # D7-R8-05: nur der vollständige JSON-LD-Medientyp, kein Teilstring; Vorprüfung SZ-N01: Rand nur ASCII-Leerraum.
            # SZ-NACH-R3-02: ohne CR (aus „&#13;“) – JSON-LD unterdrückt schwache Sperrmerkmale, also hier die strengere Lesart
            if (tag == "script" and (a.get("type") or "").strip(_LEER).translate(_KLEIN) == "application/ld+json"
                    and not _ref_verschluckt(self.get_starttag_text())):
                self.jsonld = True
            if tag == "script" and any("__NEXT_DATA__" in (v or "") for _, v in attrs):
                if a.get("id") == "__NEXT_DATA__" and (a.get("type") or "").strip(_ATTR_LEER).translate(_KLEIN) == "application/json":
                    self._next = []
                else:
                    self.next_fremd = True
            # SZ-N01: dieselbe Typauswertung wie die Seitenzustand-Zerlegung („ module “, „ “ sind Datenblöcke)
            aktiv = tag == "script" and _js_typ(a.get("type")) and "src" not in a
            self._in = "skript" if aktiv else "stumm"
            self._skript = [] if aktiv else None
        elif tag == "title":
            self._titel = []
        elif tag not in self.INLINE:
            self.text.append(" ")

    def handle_startendtag(self, tag, attrs):
        if tag == "title" and not self._unsichtbar and self._titel is None:
            self._titel = []   # Codex SZ-NACH-R2-01: der Browser ignoriert „/>“ an <title>, der Titel beginnt
        if not self._unsichtbar:
            self.attribute.extend(v for _, v in attrs if v)
            if tag not in self.INLINE:
                self.text.append(" ")

    def handle_endtag(self, tag):
        if tag in self.UNSICHTBAR:
            self._unsichtbar = max(0, self._unsichtbar - 1)
        elif tag in ("script", "style"):
            self._skript_ende()
            if self._next is not None and tag == "script":
                self.next_daten.append("".join(self._next))
                self._next = None
            self._in = None
        elif tag == "title" and self._titel is not None:
            self.titel.append(re.sub(r"\s+", " ", "".join(self._titel)))  # D7-R7-04: Umbrüche wie Leerzeichen
            self._titel = None
            self.text.append(" ")
        elif tag not in self.INLINE and not self._unsichtbar:
            self.text.append(" ")

    def _skript_ende(self):
        if self._skript is not None:
            self.skripte.append("".join(self._skript))
            self._skript = None

    def handle_data(self, data):
        if self._unsichtbar:
            return
        if self._next is not None:
            self._next.append(data)
        if self._in == "skript":
            self._skript.append(data)
        elif self._in is None:
            self.text.append(data)
            if self._titel is not None:
                self._titel.append(data)


def seitenzerlegung(text):
    """Seitenteile einer Antwort (Parser-Objekt mit text, titel, attribute, skripte)."""
    p = _Seitenteile()
    try:
        p.feed(re.sub(r"\r\n?", "\n", text))  # D7-R8-04: CR/CRLF wie in der HTML-Vorverarbeitung des Browsers
        p.close()
    except Exception:  # html.parser ist tolerant; im Zweifel mit dem bis dahin Gelesenen weiter, aber vermerkt
        # SZ-N02: z. B. ValueError aus int() bei einer Zahl-Zeichenreferenz über der Ziffernsgrenze; der Rest der Seite
        # fehlt dann, die Verbraucher müssen die Antwort als unsicher behandeln
        p.abgebrochen = True
    p._skript_ende()  # nicht geschlossenes letztes Skript (Antwort endet im Skript)
    return p


def seitenteile(text):
    """(sichtbarer Text, Attributwerte, Inline-Skripte) einer Antwort; Leerraum im Text zusammengefasst."""
    p = seitenzerlegung(text)
    return re.sub(r"\s+", " ", "".join(p.text)), "\n".join(p.attribute), "\n".join(p.skripte)


def _sperrskript_browser(text):
    """Codex SZ-ALT-01/SZ-NACH-03: html.parser liest <script /> als leeres Element und beendet Skripte am ersten
    </script>, auch im doppelt maskierten Zustand; der Browser nicht. Zusätzlich die Skripte der browsergetreuen Zerlegung
    prüfen (nur ergänzend: jedes gefundene Merkmal sperrt, die Sichtbarkeitslogik von _Seitenteile bleibt unberührt).
    Verlässt die Seite die Positivliste (_Unsicher), bleibt es bei _Seitenteile."""
    skripte = []
    try:
        browser_skripte(text, skripte)
    except _Unsicher:
        pass   # Codex SZ-NACH-R2-03: vor dem Abbruch vollständig gelesene Skripte trotzdem prüfen

    def typ(x):   # Codex SZ-NACH-R2-02: Attributwerte liest _tag roh; Zeichenreferenzen wie der Browser auflösen
        try:
            return html.unescape(x) if x is not None else None
        except ValueError:
            return "text/javascript"   # unlesbar: als ausführbar werten (sichere Richtung)
    return any(not x["vorlage"] and _js_typ(typ(x["attribute"].get("type"))) and "src" not in x["attribute"]
               and SPERRE_SKRIPT.search(js_maskiert(x["inhalt"])) for x in skripte)


def ist_challenge(text, inhaltstyp):
    """Sperr-/Challenge-Seite? Eine echte robots.txt nie (gleiche Prüfung wie robots_gueltig, D7-R6-03; Kommentare und
    passive Pfade zählen nicht, D7-11/D7-17). Sonst sperren sichtbare Aufforderungen (auch Titel) und technische
    Merkmale aktiver Elemente immer, unabhängig von Inhaltstyp, Position und Auszeichnung; schwache Merkmale nur bei
    HTML ohne JSON-LD, und auch dann nur in denselben gefilterten Seitenteilen (D7-17). SZ-N02: Bricht die Zerlegung
    vorzeitig ab, bleibt der Rest ungeprüft; die Antwort gilt dann als gesperrt (unsicher, kein Angebot)."""
    if robots_gueltig(text):
        return False
    p = seitenzerlegung(text)
    if p.abgebrochen:
        return True
    sichtbar = re.sub(r"\s+", " ", "".join(p.text))
    attribute = "\n".join(p.attribute)
    code = "\n".join(js_maskiert(x) for x in p.skripte)
    if (SPERRE_TEXT.search(sichtbar) or any(SPERRE_TITEL.search(x) for x in p.titel)
            or SPERRE_ATTRIBUT.search(attribute) or SPERRE_SKRIPT.search(code) or _sperrskript_browser(text)):
        return True
    if "html" not in (inhaltstyp or "").lower():
        return False
    schwach = "\n".join((sichtbar, attribute, code))
    return bool(CHALLENGE_SCHWACH.search(schwach)) and not p.jsonld


class _KeineWeiterleitung(urllib.request.HTTPRedirectHandler):
    """3xx nicht verfolgen (D7-01): urllib löst dann HTTPError mit dem 3xx-Code aus, das Ziel wird nie abgerufen."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class UnklarerRahmen(http.client.HTTPException):
    """Antwortende nicht eindeutig belegt (D7-02/D7-16). status: HTTP-Status der Antwort (D36-02: eine Sperrantwort
    wie 429 mit unklarem Rahmen bleibt eine Sperre)."""

    def __init__(self, meldung, status=None):
        super().__init__(meldung)
        self.status = status


SPERR_STATUS = (401, 403, 429, 503)   # nie umgehen: Quelle bzw. Domain für den Lauf gesperrt


class _ZeilenMerker:
    """N1-01: reicht readline durch und merkt die zuletzt gelesene Zeile; alles andere geht an die Quelle."""

    def __init__(self, fp):
        self._fp, self.letzte = fp, None

    def readline(self, *a):
        self.letzte = self._fp.readline(*a)
        return self.letzte

    def __getattr__(self, name):
        return getattr(self._fp, name)


class _StrengeAntwort(http.client.HTTPResponse):
    """D7-02/D7-16: Antwortende muss eindeutig belegt sein. Erlaubt sind genau zwei Rahmen:
    - Content-Length (ohne Transfer-Encoding): gelesene Länge wird in abrufen() verglichen;
    - Transfer-Encoding chunked (Wert nach Leerraum-/Großschreibangleichung genau „chunked“): jede Größenzeile,
      jedes Chunk-Ende und der Abschluss (Trailer, Leerzeile) streng mit CRLF.
    Alles andere (anderes Transfer-Encoding, beides zugleich, Ende nur durch Verbindungsabbau) = UnklarerRahmen.
    Überschreibt die internen Methoden `_get_chunk_left` und `_read_and_discard_trailer` (Python 3.11–3.13);
    `test_d7_02_gekuerzte_200_antwort` sichert das Verhalten ab, falls sich die Interna ändern."""

    def begin(self):
        roh_fp = self.fp
        self.fp = _ZeilenMerker(roh_fp)   # N1-01: letzte Kopfzeile merken (http.client meldet EOF vor Kopfende nicht)
        try:
            super().begin()
            if self.fp.letzte not in (b"\r\n", b"\n"):
                raise http.client.IncompleteRead(b"")   # Kopf ohne abschließende Leerzeile
        except Exception as e:
            # R3-01: Ist der Status schon gelesen und ein Sperr- oder Serverstatus, wird jeder weitere Lesefehler
            # (Headerparser, Zeitüberschreitung, Verbindungsabbau) zur Sperre mit diesem Status, ohne Wiederholung.
            st = self.status if isinstance(self.status, int) else None
            if st is not None and (st in SPERR_STATUS or st >= 500):
                raise UnklarerRahmen(f"Kopf nach HTTP {st} nicht lesbar ({type(e).__name__})", st) from e
            if isinstance(e, http.client.HTTPException) and st is not None \
                    and not isinstance(getattr(e, "status", None), int):
                e.status = st   # R2 (D36-02): gelesenen Status weitergeben
            raise
        finally:
            self.fp = roh_fp
        werte = self.headers.get_all("Transfer-Encoding") or []
        laenge = self.headers.get_all("Content-Length") or []
        if werte:
            if len(werte) != 1 or werte[0].strip().lower() != "chunked" or laenge:
                raise UnklarerRahmen(f"Transfer-Encoding {werte!r}, Content-Length {laenge!r}", self.status)
            self.chunked, self.chunk_left, self.length = True, None, None
        elif (self.status == 200 or laenge) and (len(laenge) != 1 or not LAENGE.fullmatch(laenge[0].strip(" \t"))):
            # N1-01: vorhandene Längenangaben bei jedem Status prüfen (Sperr-/5xx-Status bleibt in abrufen() Sperre)
            raise UnklarerRahmen(f"weder chunked noch eindeutige Content-Length ({laenge!r})", self.status)

    def _zeile(self):
        z = self.fp.readline(http.client._MAXLINE + 1)
        if len(z) > http.client._MAXLINE:
            raise http.client.LineTooLong("chunk")
        if not z.endswith(b"\r\n"):
            raise http.client.IncompleteRead(b"")
        return z[:-2]

    def _get_chunk_left(self):
        chunk_left = self.chunk_left
        if not chunk_left:
            if chunk_left is not None and self._safe_read(2) != b"\r\n":
                raise http.client.IncompleteRead(b"")
            groesse = self._zeile().split(b";", 1)[0].strip(b" \t")
            if not re.fullmatch(rb"[0-9A-Fa-f]{1,16}", groesse):
                raise http.client.IncompleteRead(b"")
            chunk_left = int(groesse, 16)
            if chunk_left == 0:
                self._read_and_discard_trailer()
                self._close_conn()
                chunk_left = None
            self.chunk_left = chunk_left
        return chunk_left

    def _read_and_discard_trailer(self):
        while self._zeile() != b"":
            pass


class _StrengHTTP(http.client.HTTPConnection):
    response_class = _StrengeAntwort


class _StrengHTTPS(http.client.HTTPSConnection):
    response_class = _StrengeAntwort


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_StrengHTTP, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        kw = {"context": self._context}
        if getattr(self, "_check_hostname", None) is not None:
            kw["check_hostname"] = self._check_hostname
        return self.do_open(_StrengHTTPS, req, **kw)


_OPENER = urllib.request.build_opener(_KeineWeiterleitung, _HTTPHandler, _HTTPSHandler)


def abrufen(url, vor_versuch=None):
    """GET mit ehrlichem User-Agent, ohne Weiterleitungen. 403/429/503/Challenge -> NichtAbrufbar (nie umgehen).
    vor_versuch(): wird vor jedem einzelnen Request aufgerufen, auch vor der Wiederholung (D36-01: Abrufbudget je
    Request); eine Ausnahme daraus bricht ohne Request ab."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de-DE,de;q=0.9",
                                               "Accept": "text/html,application/xhtml+xml"})
    for versuch in (1, 2):
        if vor_versuch is not None:
            vor_versuch()
        try:
            with _OPENER.open(req, timeout=TIMEOUT) as r:
                roh = r.read(MAX_BYTES + 1)
                if getattr(r, "status", 200) != 200:  # D7-02: Teilantworten (206) u. ä. nicht auswerten
                    raise NichtAbrufbar(f"HTTP {r.status} (keine vollständige Antwort)")
                if len(roh) > MAX_BYTES:
                    raise NichtAbrufbar("Antwort über der Lesegrenze (abgeschnitten)")
                laenge = r.headers.get("Content-Length")
                if laenge is not None:
                    laenge = laenge.strip(" \t")
                if laenge is not None and (not LAENGE.fullmatch(laenge) or int(laenge) != len(roh)):
                    raise NichtAbrufbar("Antwort unvollständig (Länge passt nicht zu Content-Length)")  # D7-02
                text = roh.decode(r.headers.get_content_charset() or "utf-8", "replace")
                typ = r.headers.get("Content-Type", "")
                if r.geturl() != url:  # zweite Sicherung, falls doch eine Weiterleitung verfolgt wurde
                    raise Weitergeleitet(f"Weiterleitung auf {r.geturl()[:120]}")
        except http.client.HTTPException as e:  # D7-02/D7-16: vorzeitiges Ende oder unklarer Rahmen
            st = getattr(e, "status", None)
            if isinstance(st, int) and (st in SPERR_STATUS or st >= 500):   # D36-02: Sperrstatus nicht verlieren
                raise NichtAbrufbar(f"HTTP {st} (Rahmen unklar)")
            raise NichtAbrufbar(f"Antwort unvollständig oder Rahmen unklar ({type(e).__name__})")
        except urllib.error.HTTPError as e:
            if 300 <= e.code < 400:
                raise Weitergeleitet(f"Weiterleitung (HTTP {e.code}) auf {str(e.headers.get('Location') or '?')[:120]}")
            if e.code in SPERR_STATUS:
                raise NichtAbrufbar(f"HTTP {e.code}")
            # Codex n3 (Besitzer 06.12.2026, „Paket neu schneiden“): 5xx nie wiederholen – der Inhalt einer
            # Fehlerantwort wird nicht gelesen, ihr Rahmen ist also nie belegt; jeder 5xx sperrt (nur_seite False)
            raise NichtAbrufbar(f"HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if versuch == 1:
                time.sleep(PAUSE)
                continue
            raise NichtAbrufbar(f"Netzfehler: {getattr(e, 'reason', e)}")
        if ist_challenge(text, typ):
            raise NichtAbrufbar("Bot-Prüfung/Challenge-Seite")
        return text
    raise NichtAbrufbar("kein Ergebnis")


def robots_fuer(quelle, holen=abrufen):
    """robots.txt live lesen; Rückgabe RobotFileParser oder Grund (str), falls nicht lesbar."""
    url = f"https://{quelle['domain']}/robots.txt"
    try:
        text = holen(url)
    except NichtAbrufbar as e:
        return f"robots.txt nicht lesbar ({e})"
    if not robots_gueltig(text):
        return "robots.txt nicht lesbar (keine gültigen Regeln, z. B. HTML-Seite)"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp


def robots_gueltig(text):
    """D7-02: nur echte robots.txt auswerten. Jede Zeile leer, Kommentar oder „Feld: Wert“, mindestens eine
    User-agent-Zeile. HTML-Wartungsseiten, Fließtext oder leere Antworten gelten als nicht lesbar."""
    zeilen = (text or "").splitlines()
    return (all(ROBOTS_ZEILE.fullmatch(z) for z in zeilen)
            and any(re.match(r"\s*user-agent\s*:", z, re.I) for z in zeilen))


def url_erlaubt(url, quelle, rp):
    t = urllib.parse.urlsplit(url)
    if t.scheme != "https" or t.hostname != quelle["domain"]:
        return False, "URL nicht auf der Domain der Quelle"
    if t.query or "?" in url:   # D36-06: auch leeres Query („…html?“)
        return False, "URL mit Query (nicht erlaubt)"
    if t.fragment or "#" in url:   # R2 (D36-06): auch leeres Fragment („…html#“)
        return False, "URL mit Fragment (nicht erlaubt)"
    for pfad in quelle.get("gesperrte_pfade", []):
        if t.path.startswith(pfad):
            return False, f"Pfad {pfad} laut robots.txt gesperrt"
    # robotparser kennt keine Wildcards (*, $) mitten im Pfad: dafür gesperrte_pfade und der Query-Ausschluss oben
    if not rp.can_fetch(UA_TOKEN, url):
        return False, "robots.txt verbietet die URL"
    return True, ""


# ---------------------------------------------------------------- Zusammenführung

def _haendler_norm(s):
    """D7-07: nur Groß-/Kleinschreibung und Leerraum angleichen; andere Schreibweisen nur über Aliase."""
    return " ".join(str(s or "").lower().split())


def haendler_aliase(quellen):
    """Normalisierter Händlername -> Quellen-id, nur aus quellen.json (name, verkaeufer) der Shops (D7-07)."""
    out = {}
    for q in quellen:
        if q.get("typ") == "shop":
            for n in [q.get("name"), q.get("id")] + list(q.get("verkaeufer") or []):
                if _haendler_norm(n):
                    out[_haendler_norm(n)] = q["id"]
    return out


def bestpreis(angebote, aliase=None):
    """Günstigstes Angebot nach Gesamtpreis; ohne bekannten Versand nur, wenn kein Angebot mit Versand billiger ist.
    Dubletten (gleicher Händler laut vollem Namen oder Alias, gleicher Artikelpreis) fallen weg; das eigene Angebot
    hat Vorrang vor heise, bei gleichem Vorrang gewinnt der niedrigere belegte Gesamtpreis."""
    aliase = aliase or {}
    gesehen, eindeutig = set(), []
    for a in sorted(angebote, key=lambda a: (a["quelle"] != "eigen", a["preis"], a["gesamt"] is None,
                                             a["gesamt"] or 0)):
        n = _haendler_norm(a["haendler"])
        k = (aliase.get(n, n), a["preis"])
        if k in gesehen:
            continue
        gesehen.add(k)
        eindeutig.append(a)
    sicher = sorted((a for a in eindeutig if a["gesamt"] is not None), key=lambda a: a["gesamt"])
    offen = sorted((a for a in eindeutig if a["gesamt"] is None), key=lambda a: a["preis"])
    best = sicher[0] if sicher else (offen[0] if offen else None)
    hinweis = offen[0] if offen and sicher and offen[0]["preis"] < sicher[0]["gesamt"] else None
    return best, hinweis, eindeutig


def lauf(quellen, modelle, holen=abrufen, pause=PAUSE, jetzt=None):
    zeit = jetzt or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    qmap = {q["id"]: q for q in quellen}
    aliase = haendler_aliase(quellen)
    status_quelle, robots = {}, {}
    letzter = {}
    for q in quellen:
        if q.get("automatisch") is not True:
            status_quelle[q["id"]] = "nur Link (nicht freigegeben)"
    erg = {}
    for m in modelle:
        alle, je = [], {}
        for qid, url in m.get("urls", {}).items():
            q = qmap.get(qid)
            if q is None:
                je[qid] = {"status": "unbekannte Quelle", "link": url}
                continue
            if q.get("automatisch") is not True:
                je[qid] = {"status": "nur Link", "link": url}
                continue
            if qid in status_quelle:
                je[qid] = {"status": status_quelle[qid], "link": url}
                continue
            if qid not in robots:
                robots[qid] = robots_fuer(q, holen)
                letzter[qid] = time.monotonic()
                if isinstance(robots[qid], str):
                    status_quelle[qid] = "nicht abrufbar: " + robots[qid]
                    je[qid] = {"status": status_quelle[qid], "link": url}
                    continue
            ok, grund = url_erlaubt(url, q, robots[qid])
            if not ok:
                je[qid] = {"status": "nicht abgefragt: " + grund, "link": url}
                continue
            warte = pause - (time.monotonic() - letzter.get(qid, -1e9))
            if warte > 0:
                time.sleep(warte)
            try:
                text = holen(url)
            except Weitergeleitet as e:
                je[qid] = {"status": f"nicht ausgewertet: {e}", "link": url}
                continue
            except NichtAbrufbar as e:
                status_quelle[qid] = f"nicht abrufbar: {e}"
                je[qid] = {"status": status_quelle[qid], "link": url}
                continue
            finally:
                letzter[qid] = time.monotonic()
            if qid == "heise":
                gueltig, prot = heise_auswerten(text, m, url, zeit)
            else:
                gueltig, prot = auswerten_seite(text, m, q, url, zeit)
            alle += gueltig
            je[qid] = {"status": "ok" if gueltig else "kein gültiges Angebot", "link": url,
                       "angebote": gueltig, "geprueft": prot[:10]}
        best, hinweis, eindeutig = bestpreis(alle, aliase)
        erg[m["id"]] = {"name": m["name"], "kategorie": m["kategorie"], "bestpreis": best, "hinweis_ohne_versand": hinweis,
                        "angebote": eindeutig, "quellen": je}
    return {"stand": zeit, "hinweis": "Pilot: günstigster Preis bei den geprüften Quellen, kein Marktbestpreis.",
            "quellen_status": status_quelle, "modelle": erg}


def lade(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def pruefe_daten(quellen, modelle):
    """Pflichtfelder prüfen; Fehlerliste (leer = ok)."""
    fehler = []
    ids = set()
    for q in quellen:
        for k in ("id", "name", "domain", "automatisch", "pruefung"):
            if k not in q:
                fehler.append(f"Quelle {q.get('id', '?')}: {k} fehlt")
        if not isinstance(q.get("automatisch"), bool):
            fehler.append(f"Quelle {q.get('id')}: automatisch muss true oder false sein")
        if q.get("automatisch") is True and not (q.get("pruefung") or {}).get("datum"):
            fehler.append(f"Quelle {q.get('id')}: automatisch ohne Prüfdatum")
        ids.add(q.get("id"))
    for m in modelle:
        for k in ("id", "name", "kategorie", "eans", "korridor", "urls"):
            if k not in m:
                fehler.append(f"Modell {m.get('id', '?')}: {k} fehlt")
        if not all(norm_ean(e) for e in m.get("eans", [])) or not m.get("eans"):
            fehler.append(f"Modell {m.get('id')}: EAN ungültig")
        for qid in m.get("urls", {}):
            if qid not in ids:
                fehler.append(f"Modell {m.get('id')}: unbekannte Quelle {qid}")
    return fehler


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aus", default=AUSGABE)
    ap.add_argument("--quellen", default=QUELLEN)
    ap.add_argument("--modelle", default=MODELLE)
    ap.add_argument("--zeige", nargs=2, metavar=("QUELLE", "URL_ODER_DATEI"))
    ap.add_argument("--modell", help="mit --zeige: Modell-id für EAN und Korridor")
    a = ap.parse_args(argv)
    quellen = lade(a.quellen)["quellen"]
    modelle = lade(a.modelle)["modelle"]
    fehler = pruefe_daten(quellen, modelle)
    if fehler:
        print("Datenfehler:\n  " + "\n  ".join(fehler), file=sys.stderr)
        return 2
    if a.zeige:
        qid, ziel = a.zeige
        q = {x["id"]: x for x in quellen}[qid]
        if os.path.exists(ziel):
            text = open(ziel, encoding="utf-8").read()
        else:  # Abruf nur wie im Lauf: freigegebene Quelle, robots.txt und URL-Regeln
            rp = robots_fuer(q) if q.get("automatisch") is True else "Quelle nicht freigegeben"
            ok, grund = (False, rp) if isinstance(rp, str) else url_erlaubt(ziel, q, rp)
            if not ok:
                print("nicht abgerufen:", grund, file=sys.stderr)
                return 3
            time.sleep(PAUSE)
            text = abrufen(ziel)
        for b in jsonld_bloecke(text):
            for p in produkte(b):
                print("Product:", str(p.get("name"))[:80], "| EAN", sorted(eans(p)), "| MPN", p.get("mpn"))
                for o in angebote_von(p):
                    pr, cur = preis_von(o)
                    print("   ", pr, cur, _endung(o.get("availability")), _endung(o.get("itemCondition")),
                          "| Verkäufer:", verkaeufer_von(o) or "-", "| Versand:", versand_von(o))
        if a.modell:
            m = {x["id"]: x for x in modelle}[a.modell]
            g, prot = auswerten_seite(text, m, q, ziel, "jetzt")
            print(json.dumps({"gueltig": g, "geprueft": prot}, ensure_ascii=False, indent=1))
        return 0
    erg = lauf(quellen, modelle)
    tmp = a.aus + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(erg, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, a.aus)
    for mid, e in erg["modelle"].items():
        b = e["bestpreis"]
        print(f"{mid:14} " + (f"{b['gesamt'] if b['gesamt'] is not None else b['preis']} € bei {b['haendler']} ({b['quelle']})"
                              if b else "kein gültiges Angebot"),
              "|", ", ".join(f"{k}: {v['status']}" for k, v in e["quellen"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
