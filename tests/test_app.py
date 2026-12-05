# -*- coding: utf-8 -*-
"""Tests der App-Hülle: Build in einer Kopie, Manifest, Dateiliste des Service Workers, Symbole, Inhalt unverändert,
Rahmen der Live-Seite, preise_aktualisieren mit Testabruf. Nur Standardbibliothek; node nur für die Syntaxprüfung (falls da).
Aufruf: powershell -File tests/alle-tests.ps1  (oder python -I -m unittest discover -s tests)"""
import base64
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "werkzeuge"))
import app_bauen  # noqa: E402


def png_groesse(pfad):
    b = Path(pfad).read_bytes()[:24]
    assert b[:8] == b"\x89PNG\r\n\x1a\n", f"{pfad}: kein PNG"
    return struct.unpack(">II", b[16:24])


class Bau(unittest.TestCase):
    """Baut einmal in einer Kopie (app/, quelle/, werkzeuge/, daten/), damit dist/ im Projekt unberührt bleibt."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.kopie = Path(cls.tmp.name) / "kb"
        for d in ("app", "quelle", "werkzeuge", "daten"):
            shutil.copytree(WURZEL / d, cls.kopie / d, ignore=shutil.ignore_patterns("__pycache__"))
        cls.lauf = subprocess.run([sys.executable, "-I", str(cls.kopie / "werkzeuge" / "app_bauen.py")],
                                  capture_output=True, text=True, encoding="utf-8")
        cls.dist = cls.kopie / "dist"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_build_laeuft(self):
        self.assertEqual(self.lauf.returncode, 0, self.lauf.stderr)
        self.assertIn("gebaut: dist/", self.lauf.stdout)

    def test_bau_schreibt_nur_lf(self):
        """VER-03: alle Dateien, die der Bau selbst schreibt, haben LF (Windows- und Linux-Bau bytegleich)."""
        for d in ("finder-daten.json", "version.json", "finder-preise.json", "index.html", "ratgeber.html", "sw.js"):
            with self.subTest(datei=d):
                if d == "finder-preise.json" and not (self.dist / d).exists():
                    continue   # test_preise_bleiben_beim_neubau entfernt den Startstand
                roh = (self.dist / d).read_bytes()
                self.assertIn(b"\n", roh)
                self.assertNotIn(b"\r", roh)

    def test_manifest(self):
        m = json.loads((self.dist / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(m["name"], "Kaufberatung")
        self.assertTrue(m["short_name"])
        self.assertEqual(m["display"], "standalone")
        for k in ("start_url", "scope", "id"):
            self.assertTrue(m[k].startswith("./"), f"{k} nicht relativ: {m[k]}")
        paare = {(i["sizes"], i["purpose"]) for i in m["icons"]}
        for g in ("192x192", "512x512"):
            for p in ("any", "maskable"):
                self.assertIn((g, p), paare)
        for i in m["icons"]:
            w, h = png_groesse(self.dist / i["src"])
            self.assertEqual(f"{w}x{h}", i["sizes"], i["src"])

    def test_apple_symbol(self):
        self.assertEqual(png_groesse(self.dist / "icons" / "apple-touch-icon.png"), (180, 180))

    def dateien(self):
        sw = (self.dist / "sw.js").read_text(encoding="utf-8")
        self.assertNotIn("__VERSION__", sw)
        self.assertNotIn("__DATEIEN__", sw)
        m = re.search(r"const DATEIEN = (\[.*?\]);", sw)
        self.assertTrue(m, "DATEIEN fehlt in sw.js")
        return json.loads(m.group(1)), sw

    def test_sw_dateien_vorhanden(self):
        liste, sw = self.dateien()
        version = json.loads((self.dist / "version.json").read_text(encoding="utf-8"))["app"]
        self.assertIn(json.dumps(version), sw)
        self.assertIn("./", liste)
        for d in liste:
            if d == "./":
                continue
            pfad, _, abfrage = d.partition("?")
            self.assertTrue((self.dist / pfad).is_file(), f"{d} fehlt in dist/")
            if abfrage:
                self.assertEqual(abfrage, "v=" + version)
        self.assertNotIn("preise.json", liste, "preise.json gehört nicht in den App-Cache")

    def test_seite_verweist_auf_versionierte_dateien(self):
        liste, _ = self.dateien()
        seite = (self.dist / "ratgeber.html").read_text(encoding="utf-8")
        for d in liste:
            if d.startswith(("app.js", "app.css")):
                self.assertIn(d, seite)
        self.assertIn('<link rel="manifest" href="manifest.webmanifest">', seite)
        self.assertEqual(seite.count("<title>"), 1)
        self.assertEqual(seite.lower().count("<meta charset"), 1)

    def test_inhalt_unveraendert(self):
        f = (WURZEL / "quelle" / "kaufberatung.html").read_text(encoding="utf-8")
        f = f.replace('<meta charset="utf-8">\n', "", 1).replace("<title>Kaufberatung</title>\n", "", 1)
        seite = (self.dist / "ratgeber.html").read_text(encoding="utf-8")
        self.assertIn(f, seite, "Inhalt der Kaufberatung wurde verändert")
        # Hülle vor dem Inhalt: app.js muss vor den Seitenskripten laufen
        self.assertLess(seite.index("app.js?v="), seite.index(f[:200]))

    def test_js_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht vorhanden")
        for d in ["app.js", "sw.js"] + [x for x in app_bauen.FINDER if x.endswith(".js")]:
            r = subprocess.run([node, "--check", str(self.dist / d)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, f"{d}: {r.stderr}")

    def test_kein_geheimnis_keine_wunschpreise(self):
        for p in self.dist.rglob("*"):
            if p.suffix in (".js", ".json", ".html", ".css", ".webmanifest"):
                t = p.read_text(encoding="utf-8")
                self.assertNotRegex(t, r"gh[pousr]_[A-Za-z0-9]{20,}", p.name)
                self.assertNotRegex(t, r"sk-[A-Za-z0-9]{20,}", p.name)


    def test_finder_startseite(self):
        """D8: index.html ist der Finder mit Hülle und versionierten Verweisen; alle Verweise sind im App-Cache."""
        liste, _ = self.dateien()
        seite = (self.dist / "index.html").read_text(encoding="utf-8")
        version = json.loads((self.dist / "version.json").read_text(encoding="utf-8"))["app"]
        self.assertIn('<main id="inhalt"', seite)
        self.assertIn('<link rel="manifest" href="manifest.webmanifest">', seite)
        self.assertNotIn("Manifest, Symbole und app.js", seite, "Anker der Hülle steht noch in der Seite")
        for d in app_bauen.FINDER:   # P0: auch grundlage.js und ansichten/*.js
            self.assertIn(f"{d}?v={version}", seite)
            self.assertIn(f"{d}?v={version}", liste)
            self.assertTrue((self.dist / d).is_file(), d)
        # P0: Skripte in der Reihenfolge von FINDER, Grundlage vor den Ansichten, Router finder.js zuletzt
        skripte = re.findall(r'<script src="([^"?]+)\?v=', seite)
        self.assertEqual(skripte, ["finder-app.js"] + [d for d in app_bauen.FINDER if d.endswith(".js") and d != "finder-app.js"])
        self.assertEqual(skripte[-1], "finder.js")
        for d in ("index.html", "ratgeber.html"):
            self.assertIn(d, liste)
        # finder-app.js (Weiterleitung, Service Worker) vor finder.js
        self.assertLess(seite.index("finder-app.js?v="), seite.index("finder.js?v="))
        self.assertEqual(seite.count("<title>"), 1)

    def test_finder_daten(self):
        j = json.loads((self.dist / "finder-daten.json").read_text(encoding="utf-8"))
        self.assertEqual(len(j["kategorien"]), 16)  # D33: + kuechenmaschine, kuechenmaschine_kochen
        self.assertGreater(sum(len(k["modelle"]) for k in j["kategorien"]), 200)
        liste, _ = self.dateien()
        for d in ("finder-daten.json", "finder-preise.json", "preise.json"):
            self.assertNotIn(d, liste, f"{d} gehört nicht in den App-Cache (netz-zuerst)")

    def test_sw_ziele_ratgeber(self):
        _, sw = self.dateien()
        self.assertNotIn('ziel: "./#preiswecker"', sw)
        self.assertIn('"ratgeber.html#preiswecker"', sw)

    def test_preise_bleiben_beim_neubau(self):
        for d in ("preise.json", "finder-preise.json"):
            (self.dist / d).write_text('{"test": 1}', encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", str(self.kopie / "werkzeuge" / "app_bauen.py")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        for d in ("preise.json", "finder-preise.json"):
            self.assertEqual((self.dist / d).read_text(encoding="utf-8"), '{"test": 1}')
            (self.dist / d).unlink()

    def test_ziel_muss_neu_oder_leer_sein(self):
        """A1: `--ziel` auf ein vorhandenes, nicht leeres Verzeichnis (z. B. `--ziel .` im Projektordner) bricht vor
        dem ersten Löschen ab; ein leeres oder neues Verzeichnis ist erlaubt."""
        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t) / "projekt"
            (ordner / "app").mkdir(parents=True)
            (ordner / "wichtig.txt").write_text("x", encoding="utf-8")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(self.kopie / "werkzeuge" / "app_bauen.py"),
                                "--ziel", "."], cwd=ordner, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("nicht leer", r.stderr)
            self.assertEqual(sorted(p.name for p in ordner.iterdir()), ["app", "wichtig.txt"], "nichts gelöscht")
            datei = Path(t) / "datei.txt"
            datei.write_text("x", encoding="utf-8")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(self.kopie / "werkzeuge" / "app_bauen.py"),
                                "--ziel", str(datei)], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(r.returncode, 0, "eine Datei ist kein Ziel")
            self.assertIn("nicht leer", r.stderr, "Abbruch durch die Prüfung, nicht erst beim Schreiben")
            self.assertEqual(datei.read_text(encoding="utf-8"), "x")
            for name in ("leer", "neu"):
                z = Path(t) / name
                if name == "leer":
                    z.mkdir()
                r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(self.kopie / "werkzeuge" / "app_bauen.py"),
                                    "--ziel", str(z)], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue((z / "version.json").exists(), name)


class BauZiel(unittest.TestCase):
    def test_eigenes_ziel_wird_nie_aufgeraeumt_oder_ueberschrieben(self):
        """A1/Codex A1-01: Das Ziel ist bei der Leerprüfung leer, danach legt ein anderer Vorgang `wichtig.txt` und
        `version.json` (gleicher Name wie eine Bauausgabe) an. Der Bau löscht und überschreibt im eigenen Ziel nichts,
        bricht ab und lässt kein Bauverzeichnis liegen (aufgeräumt wird nur dist/)."""
        with tempfile.TemporaryDirectory() as t:
            z = Path(t) / "ziel"
            z.mkdir()
            echt, erster = Path.iterdir, []

            def iterdir(p):
                if p == z and not erster:
                    erster.append(1)
                    (z / "wichtig.txt").write_text("x", encoding="utf-8")   # nach der Leerprüfung sichtbar
                    (z / "version.json").write_text("fremd", encoding="utf-8")
                    return iter(())
                return echt(p)
            with mock.patch.object(Path, "iterdir", iterdir), self.assertRaises(SystemExit) as e:
                app_bauen.baue(daten_herkunft="a" * 40, ziel=z)
            self.assertIn("nicht mehr leer", str(e.exception))
            self.assertEqual(erster, [1])
            self.assertEqual((z / "wichtig.txt").read_text(encoding="utf-8"), "x")
            self.assertEqual((z / "version.json").read_text(encoding="utf-8"), "fremd", "nicht überschrieben")
            self.assertEqual(sorted(p.name for p in Path(t).iterdir()), ["ziel"], "kein Bauverzeichnis liegen geblieben")

    def test_gescheitertes_umbenennen_laesst_das_leere_ziel(self):
        """Codex R2-03: scheitert os.rename nach dem Entfernen des leeren Ziels, ist das Ziel danach wieder da (leer)
        und kein Bauverzeichnis bleibt liegen."""
        with tempfile.TemporaryDirectory() as t:
            z = Path(t) / "ziel"
            z.mkdir()
            with mock.patch.object(app_bauen.os, "rename", side_effect=PermissionError("gesperrt")), \
                    self.assertRaises(PermissionError):
                app_bauen.baue(daten_herkunft="a" * 40, ziel=z)
            self.assertTrue(z.is_dir())
            self.assertEqual(list(z.iterdir()), [])
            self.assertEqual(sorted(p.name for p in Path(t).iterdir()), ["ziel"])

    def test_rest_des_bauverzeichnisses_wird_gemeldet(self):
        """Codex R2-02: lässt sich das eigene Bauverzeichnis nach einem Abbruch nicht entfernen, meldet der Bau das."""
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as t:
            z, fehler = Path(t) / "neu", io.StringIO()
            with mock.patch.object(app_bauen, "_baue", side_effect=RuntimeError("Bau kaputt")), \
                    mock.patch.object(app_bauen.shutil, "rmtree"), contextlib.redirect_stderr(fehler), \
                    self.assertRaises(RuntimeError):
                app_bauen.baue(daten_herkunft="a" * 40, ziel=z)
            self.assertIn("nicht vollständig entfernt", fehler.getvalue())
            self.assertFalse(z.exists())

    def test_bau_schreibt_nur_ins_eigene_bauverzeichnis(self):
        """Codex A1-01: Bis zum Ersetzen am Ende entsteht im Ziel nichts; ein neues Ziel enthält danach den Bau."""
        with tempfile.TemporaryDirectory() as t:
            z = Path(t) / "neu"
            gesehen = []
            echt = app_bauen._baue

            def baue_und_pruefe(daten_herkunft, dist, anzeige, aufraeumen=False):
                ergebnis = echt(daten_herkunft, dist, anzeige, aufraeumen)
                gesehen.append((z.exists(), Path(dist).parent == Path(t), aufraeumen))
                return ergebnis
            with mock.patch.object(app_bauen, "_baue", baue_und_pruefe):
                app_bauen.baue(daten_herkunft="a" * 40, ziel=z)
            self.assertEqual(gesehen, [(False, True, False)])
            self.assertTrue((z / "version.json").exists())
            self.assertEqual(sorted(p.name for p in Path(t).iterdir()), ["neu"])


class Version(unittest.TestCase):
    def test_vorlagen_aendern_die_version(self):
        """F-12: eine Änderung nur an KOPF, FUSS oder FINDER_KOPF ergibt eine neue Service-Worker-Version."""
        v0 = app_bauen.versionshash("x", b"{}")
        self.assertEqual(v0, app_bauen.versionshash("x", b"{}"))
        for name in ("KOPF", "FUSS", "FINDER_KOPF"):
            with mock.patch.object(app_bauen, name, getattr(app_bauen, name) + "<!-- neu -->"):
                self.assertNotEqual(app_bauen.versionshash("x", b"{}"), v0, name)


class Veroeffentlichen(unittest.TestCase):
    """F-11: Veröffentlichung nur vom geprüften, sauberen Stand; neuere Online-Daten bleiben."""
    def setUp(self):
        sys.path.insert(0, str(WURZEL / "werkzeuge"))
        import veroeffentlichen
        self.v = veroeffentlichen

    def test_stand_bindung(self):
        h = "0680c2c" + "a" * 33
        self.assertEqual(self.v.stand_fehler("0680c2c", h, True, True), [])
        self.assertTrue(self.v.stand_fehler(None, h, True, True))
        self.assertTrue(self.v.stand_fehler("1111111", h, True, True))
        self.assertTrue(self.v.stand_fehler("0680", h, True, True))          # zu kurz
        self.assertTrue(self.v.stand_fehler("0680c2c", h, False, True))      # schmutziger Baum
        self.assertTrue(self.v.stand_fehler("0680c2c", h, True, False))      # origin/main fehlt

    def test_preisdateien_nie_aus_dist(self):
        """R2-01: lokale Preisdateien in dist/ (ignoriert, ungeprüft) gehen nie auf gh-pages."""
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "dist").mkdir(); (t / "seiten").mkdir()
            (t / "dist" / "finder-preise.json").write_text('{"stand": "2026-11-20", "preise": {"x": {"eur": 1}}}', encoding="utf-8")
            (t / "dist" / "preise.json").write_text('{"lokal": true}', encoding="utf-8")
            (t / "dist" / "index.html").write_text("<p>neu</p>", encoding="utf-8")
            with mock.patch.object(self.v, "WURZEL", t), mock.patch.object(self.v, "SEITEN", t / "seiten"):
                self.v.spiegeln()
                self.assertEqual(json.loads((t / "seiten" / "finder-preise.json").read_text(encoding="utf-8")),
                                 {"stand": None, "preise": {}}, "fehlende Datei: fester Startstand")
                self.assertFalse((t / "seiten" / "preise.json").exists(), "preise.json nie aus dist")
                (t / "seiten" / "finder-preise.json").write_text('{"online": 1}', encoding="utf-8")
                self.v.spiegeln()
                self.assertEqual((t / "seiten" / "finder-preise.json").read_text(encoding="utf-8"), '{"online": 1}')
                self.assertTrue((t / "seiten" / "index.html").exists())

    def test_bereitgestellte_daten_pruefen(self):
        """R3-01: vor dem Commit muss die bereitgestellte finder-daten.json die geprüfte Herkunft tragen und dem eigenen Bau
        gleichen."""
        h = "a" * 40
        gut = json.dumps({"herkunft": h, "kategorien": []})
        f = self.v.bereitgestellt_fehler
        self.assertIsNone(f(gut, gut, h))
        self.assertTrue(f(None, gut, h), "fehlt")
        self.assertTrue(f("kaputt", gut, h), "kein JSON")
        self.assertTrue(f(json.dumps({"kategorien": []}), gut, h), "ohne Herkunft (paralleler App-Bau)")
        self.assertTrue(f(json.dumps({"herkunft": "b" * 40}), json.dumps({"herkunft": "b" * 40}), h), "andere Herkunft")
        self.assertTrue(f(json.dumps({"herkunft": h, "kategorien": [1]}), gut, h), "anderer Inhalt als der eigene Bau")

    def _lauf(self, schreibe_daten, argv=None, hook_sperrt=False, vor_commit=None, vor=None, waehrend_bau=None,
              nach=None, vorher=None, vorlauf=None, online=None, kandidat_schema=None):
        """main() gegen echte lokale Test-Repositorys (R4-01/R4-02): Quelle mit origin (bare) und gh-pages; der Bau
        schreibt in sein Ziel und gleichzeitig ein paralleler App-Bau nach dist/. hook_sperrt: aktiver pre-commit-Hook,
        der jeden Commit ablehnt (wie der Projekt-Hook im Seitenbaum ohne tests/). vor_commit(seiten): läuft direkt vor
        jedem commit/commit-tree im Seitenbaum (paralleler Git-Vorgang). vor {git-Befehl: f(seiten, ursprung, eltern)}:
        läuft direkt vor diesem Befehl im Seitenbaum (R5-02/R5-03). waehrend_bau(quelle): ändert den Arbeitsbaum der
        Quelle während des Baus, danach wird er zurückgesetzt (R5-04). nach {git-Befehl: f(seiten, ergebnis)}: ersetzt das
        Ergebnis dieses Befehls im Seitenbaum (R6-01). vorher(quelle, head): läuft direkt vor main (R7-01). Der Bau
        liest app/seite.txt aus seiner Quelle
        (wie der echte Bau app/ liest) und schreibt sie in index.html.
        P2a-2 (Test 47(b)/(c)): die Quelle trägt daten/schema/kategorien.json (kandidat_schema, Standard das echte Schema);
        vorlauf(quelle, g) legt davor Commits an und gibt die Herkunft der Online-Datei zurück (Standard: head);
        online(herkunft) liefert den Text der Online-finder-daten.json (None = Datei fehlt)."""
        sauber = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        umgebung = mock.patch.dict(os.environ, sauber, clear=True)
        umgebung.start(); self.addCleanup(umgebung.stop)
        t = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, t, True)

        def g(cwd, *a):
            return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
        ursprung, quelle, seite = t / "ursprung.git", t / "quelle", t / "seite"
        g(t, "init", "-q", "--bare", str(ursprung))
        for r in (quelle, seite):
            g(t, "init", "-q", str(r))
            g(r, "config", "user.name", "Test"); g(r, "config", "user.email", "test@example.invalid")
            g(r, "config", "core.autocrlf", "false")
        (quelle / ".gitignore").write_text(".veroeffentlichung/\ndist/\n", encoding="utf-8")
        vor_herkunft = vorlauf(quelle, g) if vorlauf else None
        (quelle / "app").mkdir(exist_ok=True)
        (quelle / "app" / "seite.txt").write_text("geprüft", encoding="utf-8")
        (quelle / "daten" / "schema").mkdir(parents=True, exist_ok=True)
        (quelle / "daten" / "schema" / "kategorien.json").write_text(
            kandidat_schema if kandidat_schema is not None else (WURZEL / "daten" / "schema" / "kategorien.json")
            .read_text(encoding="utf-8"), encoding="utf-8")
        g(quelle, "add", "-A"); g(quelle, "commit", "-q", "-m", "quelle")
        head = g(quelle, "rev-parse", "HEAD")
        online_herkunft = vor_herkunft or head
        g(quelle, "remote", "add", "origin", str(ursprung)); g(quelle, "push", "-q", "origin", "HEAD:refs/heads/main")
        (seite / "uralt.txt").write_text("vorgaenger", encoding="utf-8")
        g(seite, "add", "-A"); g(seite, "commit", "-q", "-m", "seite davor")   # gh-pages hat einen Vorgänger (R5-03)
        (seite / "uralt.txt").unlink()
        (seite / "index.html").write_text("<p>alt</p>", encoding="utf-8")
        (seite / "alt.js").write_text("// alt", encoding="utf-8")
        (seite / "preise.json").write_text('{"online": 1}', encoding="utf-8")
        text = online(online_herkunft) if online else json.dumps({"herkunft": online_herkunft})
        if text is not None:
            (seite / "finder-daten.json").write_text(text, encoding="utf-8")
        g(seite, "add", "-A"); g(seite, "commit", "-q", "-m", "seite")
        eltern = g(seite, "rev-parse", "HEAD")
        g(seite, "push", "-q", str(ursprung), "HEAD:refs/heads/gh-pages")
        if hook_sperrt:
            (t / "hooks").mkdir()
            (t / "hooks" / "pre-commit").write_text("#!/bin/sh\necho 'tests/alle-tests.ps1 fehlt' >&2\nexit 127\n",
                                                    encoding="utf-8", newline="\n")
            g(quelle, "config", "core.hooksPath", str(t / "hooks"))
        (quelle / "dist").mkdir()
        ziele, seiten = [], quelle / ".veroeffentlichung"

        def bau(wurzel, daten_herkunft, ziel):
            ziele.append(ziel)
            z = Path(ziel)
            (z / "finder").mkdir(parents=True, exist_ok=True)
            if waehrend_bau:
                waehrend_bau(quelle)
            (z / "index.html").write_text("<p>" + (Path(wurzel) / "app" / "seite.txt").read_text(encoding="utf-8")
                                          + "</p>", encoding="utf-8")
            (quelle / "app" / "seite.txt").write_text("geprüft", encoding="utf-8")   # Arbeitsbaum wieder sauber
            (z / "finder" / "a.js").write_text("// neu", encoding="utf-8")
            (z / "preise.json").write_text('{"lokal": 1}', encoding="utf-8")   # nie aus dem Bau (R2-01)
            (z / "finder-daten.json").write_text(schreibe_daten(daten_herkunft), encoding="utf-8")
            (quelle / "dist" / "finder-daten.json").write_text('{"kategorien": []}', encoding="utf-8")   # paralleler Bau
            return "v1"
        echt = self.v.git

        def git(*a, **kw):
            if a and Path(kw.get("cwd") or "") == seiten:
                if vor_commit and a[0] in ("commit", "commit-tree"):
                    vor_commit(seiten)
                if vor and a[0] in vor:
                    vor[a[0]](seiten, ursprung, eltern)
                if nach and a[0] in nach:
                    return nach[a[0]](seiten, echt(*a, **kw))
            return echt(*a, **kw)
        # Bau im Prozess aus dem Arbeitsbaum (alter Weg) oder als eigener Lauf aus der Kopie des Commits (R5-04)
        with mock.patch.object(self.v, "WURZEL", quelle), mock.patch.object(self.v, "SEITEN", seiten), \
             mock.patch.object(self.v, "git", side_effect=git), \
             mock.patch.object(app_bauen, "baue", side_effect=lambda daten_herkunft=None, ziel=None:
                               bau(quelle, daten_herkunft, ziel)), \
             mock.patch.object(self.v, "app_bau_starten", create=True, side_effect=lambda kopie, ziel, h:
                               bau(kopie, h, ziel)):
            if vorher:
                vorher(quelle, head)
            code = self.v.main(["--stand", head] if argv is None else argv)
        r = subprocess.run(["git", "-C", str(ursprung), "rev-parse", "gh-pages"], capture_output=True, text=True, encoding="utf-8")
        oben = r.stdout.strip()
        zeige = lambda pfad: subprocess.run(["git", "-C", str(ursprung), "show", f"gh-pages:{pfad}"],
                                            capture_output=True, text=True, encoding="utf-8")
        return dict(code=code, ziele=ziele, quelle=quelle, seiten=seiten, head=head, eltern=eltern, oben=oben,
                    zeige=zeige, g=g, ursprung=ursprung)

    @staticmethod
    def _gut(h):
        return json.dumps({"herkunft": h, "kategorien": []})

    def test_baut_in_eigenes_verzeichnis(self):
        """R3-01: ein paralleler App-Bau in dist/ gelangt nicht in den Seitenbaum (Trockenlauf prüft den Baum)."""
        e = self._lauf(self._gut, argv=["--trocken"])
        self.assertEqual(e["code"], 0)
        self.assertEqual(len(e["ziele"]), 1)
        self.assertIsNotNone(e["ziele"][0], "Bau mit eigenem Ziel")
        self.assertNotEqual(Path(e["ziele"][0]).resolve(), (e["quelle"] / "dist").resolve(), "nicht das gemeinsame dist/")
        self.assertEqual(json.loads((e["seiten"] / "finder-daten.json").read_text(encoding="utf-8"))["herkunft"], e["head"])
        self.assertEqual(e["oben"], e["eltern"], "trocken: nichts gepusht")

    def test_falsche_herkunft_im_bau_bricht_ab(self):
        e = self._lauf(lambda h: json.dumps({"kategorien": []}))
        self.assertEqual(e["code"], 1, "Datei ohne geprüfte Herkunft wird nicht bereitgestellt")
        self.assertEqual(e["oben"], e["eltern"], "nichts gepusht")

    @staticmethod
    def _referenz(text):
        """vorlauf: ein Commit mit diesem Schema-Text (None = ohne Schema) vor dem geprüften Stand."""
        def vorlauf(quelle, g):
            p = quelle / "daten" / "schema" / "kategorien.json"
            if text is None:
                (quelle / "app").mkdir(exist_ok=True)
                (quelle / "app" / "seite.txt").write_text("vorher", encoding="utf-8")
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            g(quelle, "add", "-A"); g(quelle, "commit", "-q", "-m", "referenz")
            return g(quelle, "rev-parse", "HEAD")
        return vorlauf

    def _mit_ausgabe(self, **kw):
        import contextlib
        import io
        puffer = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")   # main() ruft stdout.reconfigure auf
        with contextlib.redirect_stdout(puffer):
            e = self._lauf(self._gut, **kw)
        puffer.flush()
        e["text"] = puffer.buffer.getvalue().decode("utf-8")
        return e

    def test_fassung_geaendert_bricht_vor_dem_bau_ab(self):
        """Test 47(b): Gewicht geändert bei gleicher Nummer, Online-Herkunft älter → Abbruch vor dem Bau."""
        echt = (WURZEL / "daten" / "schema" / "kategorien.json").read_text(encoding="utf-8")
        s = json.loads(echt)
        next(f for f in s["kategorien"][0]["felder"] if f["id"] == "bildtechnik")["gewicht"] = 31
        e = self._mit_ausgabe(vorlauf=self._referenz(echt), kandidat_schema=json.dumps(s, ensure_ascii=False))
        self.assertEqual(e["code"], 1, e["text"])
        self.assertEqual(e["ziele"], [], "kein Bau")
        self.assertEqual(e["oben"], e["eltern"], "nichts veröffentlicht")
        self.assertIn("Nummer", e["text"])
        e = self._mit_ausgabe(vorlauf=self._referenz(echt))
        self.assertEqual(e["code"], 0, "Gegenprobe: gleiche Projektion " + e["text"])

    def test_negative_referenzen_brechen_vor_dem_bau_ab(self):
        """Test 47(c), App-Publish: strikte Referenz, Abbruch mit SHA, kein Bau, kein Commit, kein Push."""
        faelle = {
            "Online-Datei fehlt": dict(online=lambda h: None),
            "Datei unlesbar": dict(online=lambda h: "kein json"),
            "herkunft fehlt": dict(online=lambda h: json.dumps({"kategorien": []})),
            "herkunft nicht auflösbar": dict(online=lambda h: json.dumps({"herkunft": "c" * 40})),
            "Schema fehlt": dict(vorlauf=self._referenz(None)),
            "Schema unlesbar": dict(vorlauf=self._referenz("kaputt{")),
        }
        for art, kw in faelle.items():
            with self.subTest(art=art):
                e = self._mit_ausgabe(**kw)
                self.assertEqual(e["code"], 1, (art, e["text"]))
                self.assertEqual(e["ziele"], [], "kein Bau")
                self.assertEqual(e["oben"], e["eltern"], "nichts veröffentlicht")
                shas = {"herkunft nicht auflösbar": "c" * 12}
                erwartet = shas.get(art)
                if erwartet is None and "vorlauf" in kw:
                    erwartet = e["g"](e["quelle"], "rev-parse", "HEAD~1")[:12]   # Herkunftscommit
                self.assertIn(erwartet or e["eltern"][:12], e["text"], art)

    def test_commit_genau_der_gepruefte_baum(self):
        """R4-01: gepusht wird genau der geprüfte Baum auf dem geprüften Elterncommit, als feste Commit-ID."""
        e = self._lauf(self._gut)
        self.assertEqual(e["code"], 0)
        self.assertNotEqual(e["oben"], e["eltern"])
        self.assertEqual(e["g"](e["ursprung"], "rev-parse", "gh-pages^"), e["eltern"], "Elterncommit = geprüfter Stand")
        self.assertEqual(json.loads(e["zeige"]("finder-daten.json").stdout)["herkunft"], e["head"])
        self.assertEqual(e["zeige"]("preise.json").stdout, '{"online": 1}', "Preisdatei von gh-pages bleibt")
        self.assertEqual(e["zeige"]("finder-preise.json").stdout.strip(), '{"stand": null, "preise": {}}')
        self.assertEqual(e["zeige"]("finder/a.js").stdout, "// neu")
        self.assertNotEqual(e["zeige"]("alt.js").returncode, 0, "alte Datei entfernt")
        self.assertEqual(e["g"](e["seiten"], "rev-parse", "HEAD"), e["oben"], "Seitenbaum steht auf dem Commit")
        self.assertEqual(e["g"](e["seiten"], "status", "--porcelain"), "", "Seitenbaum sauber")

    def test_indexaenderung_nach_pruefung_gelangt_nicht_in_den_commit(self):
        """R4-01: ein paralleler Git-Vorgang stellt nach der Prüfung eine andere finder-daten.json bereit."""
        def fremd(seiten):
            (seiten / "finder-daten.json").write_text('{"kategorien": ["fremd"]}', encoding="utf-8")
            subprocess.run(["git", "-C", str(seiten), "add", "-A"], check=True, capture_output=True)
        e = self._lauf(self._gut, vor_commit=fremd)
        self.assertEqual(e["code"], 0)
        self.assertEqual(json.loads(e["zeige"]("finder-daten.json").stdout)["herkunft"], e["head"],
                         "gepusht ist der geprüfte Inhalt, nicht der später bereitgestellte")

    def test_aktiver_hook_verhindert_den_seitencommit_nicht(self):
        """R4-02: der Projekt-Hook (tests/ fehlt im Seitenbaum) blockiert den Seitencommit nicht."""
        e = self._lauf(self._gut, hook_sperrt=True)
        self.assertEqual(e["code"], 0)
        self.assertEqual(json.loads(e["zeige"]("finder-daten.json").stdout)["herkunft"], e["head"])

    def test_baum_fehler(self):
        """R4-01/R5-02: der Baum muss genau dem Soll gleichen (keine fremde, fehlende oder abweichende Datei; Modus, Typ
        und Objekt-ID gemeinsam)."""
        f = self.v.baum_fehler
        d = lambda z: ("100644", "blob", z * 40)
        soll = {"index.html": d("1"), "finder-daten.json": d("2")}
        self.assertEqual(f(dict(soll), soll), [])
        self.assertTrue(f({**soll, "fremd.js": d("3")}, soll))
        self.assertTrue(f({"index.html": d("1")}, soll))
        self.assertTrue(f({**soll, "index.html": d("9")}, soll))
        self.assertTrue(f({**soll, "index.html": ("160000", "commit", "1" * 40)}, soll), "Untermodul statt Datei")
        self.assertTrue(f({**soll, "index.html": ("120000", "blob", "1" * 40)}, soll), "Link mit gleicher Blob-ID")
        self.assertTrue(f({**soll, "index.html": ("100755", "blob", "1" * 40)}, soll), "ausführbar")
        self.assertEqual(self.v.blob_sha(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391", "Git-Objekt-ID der leeren Datei")

    def test_moduswechsel_bei_gleicher_blob_id_bricht_ab(self):
        """R5-02: ein fremder Vorgang macht index.html vor write-tree zum symbolischen Link mit gleicher Blob-ID."""
        def link(seiten, ursprung, eltern):
            r = lambda *a: subprocess.run(["git", "-C", str(seiten), *a], check=True, capture_output=True,
                                          text=True, encoding="utf-8").stdout.strip()
            r("update-index", "--cacheinfo", "120000," + r("rev-parse", ":index.html") + ",index.html")
        e = self._lauf(self._gut, vor={"write-tree": link})
        self.assertEqual(e["code"], 1, "Moduswechsel wird erkannt")
        self.assertEqual(e["oben"], e["eltern"], "nichts gepusht")

    def test_push_nur_auf_den_geprueften_elterncommit(self):
        """R5-03: wird gh-pages vor dem Push zurückgesetzt oder gelöscht, wird nichts gepusht (Lease auf den Elterncommit)."""
        eingriffe = {
            "zurueckgesetzt": lambda s, u, e: subprocess.run(["git", "-C", str(u), "update-ref", "refs/heads/gh-pages",
                                                              e + "^"], check=True, capture_output=True),
            "geloescht": lambda s, u, e: subprocess.run(["git", "-C", str(u), "update-ref", "-d", "refs/heads/gh-pages"],
                                                        check=True, capture_output=True)}
        for name, eingriff in eingriffe.items():
            with self.subTest(name):
                e = self._lauf(self._gut, vor={"push": eingriff})
                self.assertEqual(e["code"], 1, "Push abgelehnt")
                r = subprocess.run(["git", "-C", str(e["ursprung"]), "rev-parse", "--verify", "-q", "gh-pages"],
                                   capture_output=True, text=True, encoding="utf-8")
                if name == "geloescht":
                    self.assertNotEqual(r.returncode, 0, "gh-pages nicht neu angelegt")
                else:
                    self.assertEqual(r.stdout.strip(), e["g"](e["ursprung"], "rev-parse", e["eltern"] + "^"),
                                     "gh-pages bleibt auf dem Vorgänger")

    def test_follow_tags_veroeffentlicht_keine_tags(self):
        """A3: push.followTags=true und ein annotiertes Tag am gh-pages-Elterncommit: gepusht wird nur gh-pages."""
        def vorher(quelle, head):
            for a in (("config", "push.followTags", "true"), ("fetch", "-q", "origin", "gh-pages"),
                      ("tag", "-a", "-m", "lokal", "lokal-ungeprueft", "FETCH_HEAD")):
                subprocess.run(["git", "-C", str(quelle), *a], check=True, capture_output=True, text=True, encoding="utf-8")
        e = self._lauf(self._gut, vorher=vorher)
        self.assertEqual(e["code"], 0)
        self.assertNotEqual(e["oben"], e["eltern"], "gh-pages gepusht")
        self.assertEqual(e["g"](e["ursprung"], "tag", "-l"), "", "kein Tag auf dem Server")

    def test_bau_liest_genau_den_geprueften_commit(self):
        """R5-04: eine vorübergehende Änderung im Arbeitsbaum während des Baus gelangt nicht auf gh-pages."""
        e = self._lauf(self._gut, waehrend_bau=lambda q: (q / "app" / "seite.txt").write_text("fremd", encoding="utf-8"))
        self.assertEqual(e["code"], 0)
        self.assertEqual(e["zeige"]("index.html").stdout, "<p>geprüft</p>", "gebaut aus dem geprüften Commit")

    def test_kopie_holen_entspricht_dem_commit(self):
        """R5-04: die Bauquelle ist genau der Inhalt des Commits (ohne Arbeitsbaumänderung, ohne unversionierte Dateien)."""
        e = self._lauf(self._gut, argv=["--trocken"])
        (e["quelle"] / "app" / "seite.txt").write_text("fremd", encoding="utf-8")
        (e["quelle"] / "app" / "neu.txt").write_text("unversioniert", encoding="utf-8")
        with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", e["quelle"]):
            self.v.kopie_holen(e["head"], k)
            self.assertEqual((Path(k) / "app" / "seite.txt").read_text(encoding="utf-8"), "geprüft")
            self.assertFalse((Path(k) / "app" / "neu.txt").exists())
            self.assertFalse((Path(k) / ".veroeffentlichung").exists())

    def test_kopie_holen_ohne_lokale_attribute(self):
        """R5-04: export-ignore in .git/info/attributes lässt keine Datei des Commits aus der Bauquelle fallen."""
        e = self._lauf(self._gut, argv=["--trocken"])
        info = e["quelle"] / ".git" / "info"; info.mkdir(exist_ok=True)
        (info / "attributes").write_text("app/seite.txt export-ignore\n", encoding="utf-8")
        with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", e["quelle"]):
            self.v.kopie_holen(e["head"], k)
            self.assertEqual((Path(k) / "app" / "seite.txt").read_text(encoding="utf-8"), "geprüft")

    def test_kopie_nur_normale_dateien(self):
        """R5-04: ein Stand mit Link (120000) wird nicht als Bauquelle ausgepackt."""
        e = self._lauf(self._gut, argv=["--trocken"])
        g, q = e["g"], e["quelle"]
        g(q, "update-index", "--add", "--cacheinfo", "120000," + g(q, "rev-parse", "HEAD:app/seite.txt") + ",app/link")
        stand = g(q, "commit-tree", g(q, "write-tree"), "-p", e["head"], "-m", "link")
        g(q, "reset", "-q")
        with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", q):
            with self.assertRaises(SystemExit):
                self.v.kopie_holen(stand, k)

    def test_kopie_fehler(self):
        """R5-04: Abgleich der Kopie mit dem Commit (Pfade und Objekt-IDs, nichts zusätzlich)."""
        with tempfile.TemporaryDirectory() as k:
            k = Path(k); (k / "a").mkdir(); (k / "a" / "x.txt").write_bytes(b"x")
            soll = {"a/x.txt": ("100644", "blob", self.v.blob_sha(b"x"))}
            f = self.v.kopie_fehler
            self.assertEqual(f(k, soll), [])
            self.assertTrue(f(k, {**soll, "b.txt": ("100644", "blob", self.v.blob_sha(b"b"))}), "fehlt")
            self.assertTrue(f(k, {"a/x.txt": ("100644", "blob", self.v.blob_sha(b"y"))}), "anderer Inhalt")
            (k / "fremd.txt").write_bytes(b"f")
            self.assertTrue(f(k, soll), "zusätzlich")

    def test_leerer_unterbaum_bricht_ab(self):
        """R6-01: ein zusätzlicher leerer Unterbaum im geschriebenen Seitenbaum (Plumbing) wird erkannt."""
        def leer(seiten, ergebnis):
            # Bytes und -z: der Textmodus von subprocess schreibt unter Windows CRLF in die Eingabe
            r = lambda *a, eingabe=b"": subprocess.run(["git", "-C", str(seiten), *a], check=True, capture_output=True,
                                                       input=eingabe).stdout
            leerbaum = r("mktree", "-z").strip()
            zeilen = r("ls-tree", "-z", ergebnis.stdout.strip()) + b"040000 tree " + leerbaum + b"\tleer\0"
            ergebnis.stdout = r("mktree", "-z", eingabe=zeilen).decode("ascii")
            return ergebnis
        e = self._lauf(self._gut, nach={"write-tree": leer})
        self.assertEqual(e["code"], 1, "Verzeichniseintrag außerhalb des eigenen Baus wird erkannt")
        self.assertEqual(e["oben"], e["eltern"], "nichts gepusht")

    @staticmethod
    def _stand_mit(q, eltern, eintraege):
        """Commit auf eltern, dessen Baum der von eltern ist plus eintraege {Pfad (Bytes): (Modus, Inhalt)}; über einen
        eigenen Index (Bytes und -z, unveränderte Pfade). Rückgabe Commit-ID."""
        with tempfile.TemporaryDirectory() as t:
            env = {**os.environ, "GIT_INDEX_FILE": str(Path(t) / "index")}
            r = lambda *a, eingabe=None: subprocess.run(["git", "-C", str(q), *a], check=True, capture_output=True,
                                                         input=eingabe, env=env).stdout.strip()
            r("read-tree", eltern)
            zeilen = b"".join(m.encode() + b" " + r("hash-object", "-w", "--stdin", eingabe=inhalt) + b"\t" + p + b"\0"
                              for p, (m, inhalt) in eintraege.items())
            r("update-index", "-z", "--add", "--index-info", eingabe=zeilen)
            return r("commit-tree", r("write-tree").decode(), "-p", eltern, "-m", "stand", eingabe=b"").decode()

    def _ersetzt(self, q, head):
        """R7-01: lokale Ersetzungsreferenz, die head durch einen Commit mit anderem app/seite.txt ersetzt."""
        fremd = self._stand_mit(q, head, {b"app/seite.txt": ("100644", b"fremd")})
        subprocess.run(["git", "-C", str(q), "replace", head, fremd], check=True, capture_output=True)
        r = subprocess.run(["git", "-C", str(q), "show", f"{head}:app/seite.txt"], check=True, capture_output=True)
        self.assertEqual(r.stdout, b"fremd", "Vorbedingung: Git liest über die Ersetzung")

    def test_kopie_ohne_ersetzungsreferenzen(self):
        """R7-01: eine lokale Ersetzungsreferenz (git replace) tauscht die Bauquelle nicht aus."""
        e = self._lauf(self._gut, argv=["--trocken"])
        self._ersetzt(e["quelle"], e["head"])
        with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", e["quelle"]):
            self.v.kopie_holen(e["head"], k)
            self.assertEqual((Path(k) / "app" / "seite.txt").read_text(encoding="utf-8"), "geprüft")

    def test_lauf_ohne_ersetzungsreferenzen(self):
        """R7-01: der ganze Lauf (Stand, Kopie, Seitenbaum) arbeitet mit den Originalobjekten des geprüften Commits."""
        e = self._lauf(self._gut, vorher=self._ersetzt)
        self.assertEqual(e["code"], 0)
        self.assertEqual(e["zeige"]("index.html").stdout, "<p>geprüft</p>", "gebaut aus dem Originalinhalt")

    def test_kopie_nicht_ausfuehrbar(self):
        """R7-02: ein Stand mit ausführbarer Datei (100755) wird nicht ausgepackt (das Ausführungsbit ginge verloren)."""
        e = self._lauf(self._gut, argv=["--trocken"])
        stand = self._stand_mit(e["quelle"], e["head"], {b"app/lauf.sh": ("100755", b"#!/bin/sh\n")})
        with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", e["quelle"]):
            with self.assertRaises(SystemExit):
                self.v.kopie_holen(stand, k)

    def _stand_roh(self, q, head, name):
        """Commit auf head mit zusätzlicher Datei app/<name> (Bytes), Baum direkt per mktree gebildet: Git für Windows
        lässt solche Pfade im Index aus ("Ignoring path"), mktree nimmt sie. Prüft die Vorbedingung."""
        r = lambda *a, eingabe=None: subprocess.run(["git", "-C", str(q), *a], check=True, capture_output=True,
                                                    input=eingabe).stdout
        blob = r("hash-object", "-w", "--stdin", eingabe=b"x").strip()
        app = r("mktree", "-z", eingabe=r("ls-tree", "-z", head + ":app") + b"100644 blob " + blob
                + b"\t" + name + b"\0").strip()
        wurzel = r("mktree", "-z", eingabe=b"".join(z + b"\0" for z in r("ls-tree", "-z", head).split(b"\0")
                                                    if z and not z.endswith(b"\tapp"))
                   + b"040000 tree " + app + b"\tapp\0").strip().decode()
        stand = r("commit-tree", wurzel, "-p", head, "-m", "roh", eingabe=b"").strip().decode()
        self.assertIn(b"\tapp/" + name + b"\0", r("ls-tree", "-r", "-z", stand), f"Vorbedingung: {name!r} im Stand")
        return stand

    def test_pfade_unveraendert_und_ohne_steuerzeichen(self):
        """R7-03/R8-02: Pfade kommen unverändert aus dem Baum (Umlaute); Steuer- und Formatzeichen (C0 \\r, C1 U+0085,
        Richtungswechsel U+202E) brechen ab statt durchzugehen oder zu \\n zu werden."""
        e = self._lauf(self._gut, argv=["--trocken"])
        q = e["quelle"]
        umlaut = self._stand_mit(q, e["head"], {"app/größe.txt".encode("utf-8"): ("100644", b"g")})
        self.assertIn("app/größe.txt", self.v.baum_eintraege(umlaut, q))
        for name in ("a\rb.txt", "a\u0085b.txt", "a‮b.txt"):
            with self.subTest(name=name):
                stand = self._stand_roh(q, e["head"], name.encode("utf-8"))
                with self.assertRaises(SystemExit):
                    self.v.baum_eintraege(stand, q)
                with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", q):
                    with self.assertRaises(SystemExit):
                        self.v.kopie_holen(stand, k)

    def test_windows_pfade_vor_dem_schreiben(self):
        """R8-03: unter Windows unzulässige oder kollidierende Namen brechen ab, bevor eine Datei geschrieben wird."""
        e = self._lauf(self._gut, argv=["--trocken"])
        q = e["quelle"]
        for name in (b"b\\c.txt", b"..\\raus.txt", b"a.", b"leer ", b"x:y.txt", b"a<b.txt", b'a"b.txt', b"a|b.txt",
                     b"a?b.txt", b"a*b.txt", b"nul.txt", b"CON", b"com1.json", b"Seite.txt",
                     b"z" * 256, b"veroef~1.py"):   # R9-01 Komponente > 255, R9-02 8.3-Kurzname
            with self.subTest(name=name):
                stand = self._stand_roh(q, e["head"], name)
                with tempfile.TemporaryDirectory() as k, mock.patch.object(self.v, "WURZEL", q):
                    with self.assertRaises(SystemExit):
                        self.v.kopie_holen(stand, k)
                    self.assertEqual(list(Path(k).rglob("*")), [], "nichts geschrieben")
        f = self.v.windows_pfad_fehler
        self.assertEqual(f([".gitignore", "app/größe.txt", "a.b/c.json", "console.txt", "nulli.txt"]), [])
        self.assertTrue(f(["app/A/x.txt", "app/a/y.txt"]), "Ordner unterscheiden sich nur in der Schreibweise")
        # R9-01: Grenze 255 UTF-16-Codeeinheiten je Komponente (ä = 1, 😀 = 2 Einheiten)
        self.assertEqual(f(["app/" + "ä" * 255, "a" * 255 + "/x.txt"]), [])
        self.assertTrue(f(["app/" + "😀" * 128]), "256 UTF-16-Einheiten")
        self.assertTrue(f(["z" * 256 + "/x.txt"]), "zu langer Ordnername")
        # R9-02: 8.3-Kurzname kann dieselbe Datei treffen wie der lange Name
        self.assertTrue(f(["werkzeuge/veroeffentlichen.py", "werkzeuge/veroef~1.py"]))
        self.assertTrue(f(["progra~12/x.txt"]), "Kurzname als Ordner")
        self.assertEqual(f(["a~b.txt", "app/~x.txt"]), [], "Tilde ohne Ziffer ist kein Kurzname")

    def test_laufzeitkonfiguration_bleibt(self):
        """R8-01: vorhandene Git-Laufzeitkonfiguration (GIT_CONFIG_COUNT/KEY/VALUE, z. B. safe.directory in CI) bleibt
        in jedem Git-Aufruf erhalten. Ohne die GIT_*-Variablen des Aufrufers: im Commit-Hook ist GIT_DIR gesetzt, und
        `git init` schriebe dann core.bare=true in die Konfiguration des echten Repos."""
        probe = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "kb.probe", "GIT_CONFIG_VALUE_0": "ja"}
        sauber = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        import herkunft
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {**sauber, **probe}, clear=True):
            subprocess.run(["git", "init", "-q", t], check=True)
            self.assertEqual(self.v.git("config", "--get", "kb.probe", cwd=t).stdout.strip(), "ja")
            self.assertEqual({**os.environ, **herkunft.OHNE_ERSATZ}.get("GIT_CONFIG_KEY_0"), "kb.probe")

    def test_ohne_stand_kein_push(self):
        with mock.patch.object(self.v, "stand_lesen", return_value=("a" * 40, True, True)), \
             mock.patch.object(self.v, "arbeitsbaum") as ab, mock.patch.object(app_bauen, "baue") as bau, \
             mock.patch.object(self.v, "baue_aus_stand", create=True) as bau2:
            self.assertEqual(self.v.main([]), 1)
            ab.assert_not_called(); bau.assert_not_called(); bau2.assert_not_called()


class Herkunft(unittest.TestCase):
    """R2-02/R2-07: finder-daten.json wird nur durch einen Stand ersetzt, der die Online-Herkunft enthält."""
    A, B = "a" * 40, "b" * 40

    def setUp(self):
        import herkunft
        self.h = herkunft

    def test_regeln(self):
        # ist_vorfahr(x, x) = Commit x vorhanden (git merge-base --is-ancestor x x)
        vorfahr = lambda alt, neu: (alt, neu) in {(self.A, self.B), (self.A, self.A), (self.B, self.B)}
        f = lambda online, neu: self.h.fehler(online, neu, vorfahr)
        self.assertIsNone(f(None, self.B), "keine Online-Datei")
        # R3-05: neuer Stand wird immer geprüft (Format und vorhandenes Commit), auch ohne oder mit unlesbarer Online-Datei
        U = "c" * 40
        self.assertTrue(f(None, "xyz"), "ohne Online-Datei, neuer Stand ungültig")
        self.assertTrue(f("kaputt", "B" * 40), "unlesbare Online-Datei, neuer Stand ungültig")
        self.assertTrue(f(None, U), "ohne Online-Datei, neuer Stand unbekannt")
        self.assertTrue(f(json.dumps({"herkunft": U}), U), "gleicher unbekannter SHA")
        self.assertIsNone(f("kaputt", self.B), "unlesbare Online-Datei darf ersetzt werden")
        self.assertIsNone(f(json.dumps({"herkunft": self.B}), self.B), "gleicher Stand")
        self.assertIsNone(f(json.dumps({"herkunft": self.A}), self.B), "Online ist Vorfahr")
        self.assertTrue(f(json.dumps({"herkunft": self.B}), self.A), "Online ist neuer")
        self.assertTrue(f(json.dumps({"stand": "2026-11-22"}), self.B), "Online ohne Herkunft")
        self.assertTrue(f(json.dumps({"herkunft": "<script>"}), self.B), "ungültige Herkunft")
        self.assertTrue(f(json.dumps({"herkunft": self.A}), None), "neuer Stand ohne Herkunft")

    def test_echtes_repo_und_cli(self):
        sauber = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        with mock.patch.dict(os.environ, sauber, clear=True), tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a: subprocess.run(["git", "-C", str(t), *a], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
            g("init", "-q"); g("config", "user.name", "Test"); g("config", "user.email", "test@example.invalid")
            g("commit", "-q", "--allow-empty", "-m", "a"); a = g("rev-parse", "HEAD")
            g("commit", "-q", "--allow-empty", "-m", "b"); b = g("rev-parse", "HEAD")
            online = t / "online.json"
            cli = lambda neu: subprocess.run([sys.executable, "-I", str(WURZEL / "werkzeuge" / "herkunft.py"), "pruefen",
                                              str(online), neu, str(t)], capture_output=True, text=True, encoding="utf-8").returncode
            self.assertEqual(cli(b), 0, "ohne Online-Datei")
            online.write_text(json.dumps({"herkunft": a}), encoding="utf-8")
            self.assertEqual(cli(b), 0)
            online.write_text(json.dumps({"herkunft": b}), encoding="utf-8")
            self.assertEqual(cli(a), 1, "alter Lauf darf neueren Stand nicht ersetzen")
            online.write_text(json.dumps({"herkunft": "c" * 40}), encoding="utf-8")
            self.assertEqual(cli(b), 1, "unbekannte Herkunft")
            online.write_text(json.dumps({"herkunft": "c" * 40}), encoding="utf-8")
            self.assertEqual(cli("c" * 40), 1, "R3-05: gleicher unbekannter SHA")
            online.unlink()
            self.assertEqual(cli("d" * 40), 1, "R3-05: ohne Online-Datei, unbekannter neuer SHA")
            self.assertEqual(cli("main"), 1, "R3-05: ohne Online-Datei, kein SHA")
            # R4-05: die Objekt-ID eines annotierten Tags ist kein Commit, weder als neuer Stand noch als Online-Herkunft
            g("tag", "-a", "t1", "-m", "Tag", b); tag = g("rev-parse", "t1")
            self.assertNotEqual(tag, b)
            self.assertEqual(cli(tag), 1, "R4-05: Tag-ID als neuer Stand")
            online.write_text(json.dumps({"herkunft": tag}), encoding="utf-8")
            self.assertEqual(cli(b), 1, "R4-05: Tag-ID als Online-Herkunft")
            # R7-01: eine lokale Ersetzung von b durch einen Commit ohne Vorfahr a ändert die Prüfung nicht
            x = g("commit-tree", g("rev-parse", f"{b}^{{tree}}"), "-m", "ohne Vorfahr")
            g("replace", b, x)
            self.assertNotEqual(subprocess.run(["git", "-C", str(t), "merge-base", "--is-ancestor", a, b]).returncode, 0,
                                "Vorbedingung: Git folgt der Ersetzung")
            self.assertTrue(self.h.git_vorfahr(t)(a, b), "R7-01: Vorfahr nach den Originalobjekten")
            online.write_text(json.dumps({"herkunft": a}), encoding="utf-8")
            self.assertEqual(cli(b), 0, "R7-01: CLI nach den Originalobjekten")
            # R7-01 (gleiche Klasse): ein Graft gibt einem Commit einen fremden Elterncommit
            c = g("commit-tree", g("rev-parse", f"{a}^{{tree}}"), "-m", "fremd")
            (t / ".git" / "info").mkdir(exist_ok=True)
            (t / ".git" / "info" / "grafts").write_text(f"{b} {c}\n", encoding="utf-8")
            self.assertEqual(subprocess.run(["git", "-C", str(t), "-c", "advice.graftFileDeprecated=false", "merge-base",
                                             "--is-ancestor", c, b], env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"},
                                            capture_output=True).returncode, 0, "Vorbedingung: Git folgt dem Graft")
            self.assertFalse(self.h.git_vorfahr(t)(c, b), "R7-01: Graft macht keinen fremden Commit zum Vorfahr")
            online.write_text(json.dumps({"herkunft": c}), encoding="utf-8")
            self.assertEqual(cli(b), 1, "R7-01: CLI ohne Grafts")

    def test_bau_schreibt_herkunft(self):
        import datenbank
        with tempfile.TemporaryDirectory() as t:
            z = Path(t) / "d.json"
            _, fehler, _ = datenbank.bauen(z, herkunft=self.A)
            self.assertEqual(fehler, [])
            self.assertEqual(json.loads(z.read_text(encoding="utf-8"))["herkunft"], self.A)
            with self.assertRaises(ValueError):
                datenbank.bauen(z, herkunft="main")

    # P2a-2: Der Veröffentlichungsschritt des Datenworkflows ist jetzt werkzeuge/freigabe.py daten-push (Herkunft und
    # Fassung vor jedem Commit, Lease auf den geprüften Elterncommit); Tests in tests/test_freigabe.py (DatenPush, WorkflowText).


class Rahmen(unittest.TestCase):
    def test_fragment_bleibt(self):
        f = (WURZEL / "quelle" / "kaufberatung.html").read_text(encoding="utf-8")
        self.assertEqual(app_bauen.rahmen_entfernen(f), f)

    def test_live_rahmen_wird_entfernt(self):
        # Form der von "Artifact read" gespeicherten Live-Seite: doctype, head, <body>, Fragment, </body></html>
        f = (WURZEL / "quelle" / "kaufberatung.html").read_text(encoding="utf-8")
        live = ("﻿<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><style>:root{}</style></head><body>\n"
                + f + "\n</body></html>\n")
        aus = app_bauen.rahmen_entfernen(live)
        self.assertEqual(aus.strip("\n"), f.strip("\n"))
        app_bauen.pruefe_fragment(aus)

    def test_herkunft_passt(self):
        import hashlib
        f = (WURZEL / "quelle" / "kaufberatung.html").read_bytes()
        h = json.loads((WURZEL / "quelle" / "herkunft.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(f).hexdigest(), h["sha256"])

    def test_falsche_datei_abgelehnt(self):
        with self.assertRaises(AssertionError):
            app_bauen.pruefe_fragment("<p>irgendwas</p><script></script>")


def angebot(g, h="haendler.de"):
    return {"gesamt": g, "artikel": g, "versand": 0.0, "haendler": h, "sterne": "4,0 (10)", "lieferung": "sofort"}


class Preise(unittest.TestCase):
    SKRIPT = WURZEL / "werkzeuge" / "preiswecker.py"

    def lauf(self, abruf, ziel, wunsch=None, code=0):
        a = Path(self.tmp.name) / "abruf.json"
        a.write_text(json.dumps(abruf, ensure_ascii=False), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "WUNSCHPREISE"}
        if wunsch is not None:
            env["WUNSCHPREISE"] = wunsch if isinstance(wunsch, str) else json.dumps(wunsch)
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                            "--abruf", str(a), "--ziel", str(ziel), "--skript", str(self.SKRIPT), "--meldung", str(self.meldung)],
                           capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(r.returncode, code, r.stderr)
        self.ausgabe = self.ohne_pfade(r.stdout + r.stderr, a, ziel, self.SKRIPT, self.meldung, WURZEL, self.tmp.name)
        return json.loads(ziel.read_text(encoding="utf-8")), json.loads(r.stdout.strip().splitlines()[-1])

    @staticmethod
    def ohne_pfade(text, *pfade):
        """Eigene Pfade (roh und JSON-maskiert) durch <pfad> ersetzen: Spurensuchen wie „777“ sollen
        Wunschpreise finden, nicht Ziffern im Ordnernamen (Fehlalarm im Worktree …-f77722…, 03.12.2026)."""
        formen = set()
        for p in pfade:
            s = str(p)
            formen.update((s, json.dumps(s)[1:-1], json.dumps(s, ensure_ascii=False)[1:-1]))
        for f in sorted(formen, key=len, reverse=True):   # längste zuerst, sonst bleiben Reste
            text = text.replace(f, "<pfad>")
        return text

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.meldung = Path(self.tmp.name) / "meldung.txt"

    def test_fortschreiben(self):
        ziel = Path(self.tmp.name) / "seiten" / "preise.json"
        modelle = ["lg_c6elb", "lg_c69lb", "sam_s90h", "tcl_c8l", "sam_qn90f"]
        # Größenvarianten seit 15.11.2026 im Wecker (Preise 900–1899 €)
        modelle += [f"{m}_{g}" for m in ("lg_c6elb", "sam_s90h", "tcl_c8l") for g in ("55", "65", "77")]
        af = {"af_cosori_tt": 249.0, "af_medion_p20": 79.95, "af_cosori_r901": 119.0}   # Air Fryer seit 09.11.2026 im Wecker
        af.update({"af_caso_3186": 137.09, "af_aeg_aafd11b": 169.0, "af_rh_27680": 124.3, "af_ninja_dz400": 135.9,
                   "af_tefal_ey942": 124.59, "af_gastroback_42586": 132.42, "af_ninja_af500": 169.0})   # ab V21 alle Top 10
        tag1 = {"zeit": "2026-11-07T10:00:00+01:00", "modelle": {m: {"sicher": angebot((900.0 if "_" in m[4:] else 2000.0) + i)}
                                                                 for i, m in enumerate(modelle)}}
        tag1["modelle"].update({m: {"sicher": angebot(p)} for m, p in af.items()})
        modelle = modelle + list(af)
        p1, b1 = self.lauf(tag1, ziel)
        self.assertEqual(b1["status"], "ok")
        self.assertEqual(set(p1["preise"]), set(modelle))
        self.assertEqual(p1["lauf"]["letzter"], tag1["zeit"])
        # Tag 2: LG C6ELB teurer (Tiefstpreis bleibt), TCL billiger (neuer Tiefstpreis), Samsung QN90F ohne belegtes Angebot
        tag2 = {"zeit": "2026-11-08T10:00:00+01:00", "modelle": {
            "lg_c6elb": {"sicher": angebot(2100.0)}, "lg_c69lb": {"sicher": angebot(2001.0)},
            "sam_s90h": {"sicher": angebot(2002.0)}, "tcl_c8l": {"sicher": angebot(1900.0, "billig.de")}, "sam_qn90f": {},
            "af_cosori_tt": {"sicher": angebot(239.0, "saturn")}, "af_medion_p20": {"sicher": angebot(79.95)},
            "af_cosori_r901": {"sicher": angebot(119.0)}}}
        p2, b2 = self.lauf(tag2, ziel)
        self.assertEqual(b2["status"], "teilweise")
        lg = p2["preise"]["lg_c6elb"]
        self.assertEqual(lg["aktuell"]["gesamt"], 2100.0)
        self.assertEqual(lg["tief"], {"gesamt": 2000.0, "datum": "2026-11-07", "haendler": "haendler.de"})
        self.assertEqual([v["d"] for v in lg["verlauf"]], ["2026-11-07", "2026-11-08"])
        tcl = p2["preise"]["tcl_c8l"]
        self.assertEqual(tcl["tief"], {"gesamt": 1900.0, "datum": "2026-11-08", "haendler": "billig.de"})
        self.assertEqual(p2["preise"]["sam_qn90f"], p1["preise"]["sam_qn90f"], "ohne Angebot bleibt der alte Stand")
        tt = p2["preise"]["af_cosori_tt"]
        self.assertEqual(tt["tief"], {"gesamt": 239.0, "datum": "2026-11-08", "haendler": "saturn"})
        self.assertEqual(p2["preise"]["af_medion_p20"]["name"], "Medion P20 XXL Twin")
        for d in p2["preise"].values():
            self.assertNotIn("meldung", d, "Wunschpreis-Abgleich gehört aufs Handy")
        # gleicher Tag noch einmal: Verlauf ohne Doppel
        p3, _ = self.lauf(tag2, ziel)
        self.assertEqual(len(p3["preise"]["lg_c6elb"]["verlauf"]), 2)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "", "gleicher Tiefstpreis: keine zweite Meldung")

    def test_meldung_tiefstpreis_einmal(self):
        ziel = Path(self.tmp.name) / "preise.json"
        self.lauf({"zeit": "2026-11-07T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(2000.0)}}}, ziel)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "", "erster Tag: kein Tiefstpreis-Treffer")
        p, b = self.lauf({"zeit": "2026-11-08T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1900.0)}}}, ziel)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "TCL C8L 1.900 € neuer Tiefstpreis")
        self.assertTrue(b["meldung"])
        self.assertIn("neuer Tiefstpreis", p["lauf"]["meldung"], "Tiefstpreis-Treffer darf öffentlich sein")
        self.lauf({"zeit": "2026-11-09T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1900.0)}}}, ziel)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "")

    def test_wunschpreis_bleibt_privat(self):
        ziel = Path(self.tmp.name) / "preise.json"
        w = {"tcl_c8l": 1950.5}
        self.lauf({"zeit": "2026-11-07T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(2000.0)}}}, ziel, w)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "")
        p, b = self.lauf({"zeit": "2026-11-08T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1900.0)}}}, ziel, w)
        m = self.meldung.read_text(encoding="utf-8")
        self.assertIn("unter Wunschpreis 1.950,50 €", m)
        self.assertEqual(b["wunschpreise"], 1)
        for spur in ("1950", "1.950", "Wunschpreis"):
            self.assertNotIn(spur, ziel.read_text(encoding="utf-8"), "Wunschpreis darf nicht in preise.json")
            self.assertNotIn(spur, self.ausgabe, "Wunschpreis darf nicht ins (öffentliche) Log")
        self.assertNotIn("meldung", p["preise"]["tcl_c8l"])
        # nächster Tag, Preis bleibt unter dem Wunschpreis: keine zweite Meldung
        self.lauf({"zeit": "2026-11-09T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1920.0)}}}, ziel, w)
        self.assertEqual(self.meldung.read_text(encoding="utf-8"), "")
        # wieder darüber und erneut darunter: neue Meldung
        self.lauf({"zeit": "2026-11-10T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1990.0)}}}, ziel, w)
        self.lauf({"zeit": "2026-11-11T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1940.0)}}}, ziel, w)
        self.assertIn("unter Wunschpreis", self.meldung.read_text(encoding="utf-8"))

    def test_meldung_alle_treffer_ungekuerzt(self):
        """Codex R1 B1: fünf Modelle mit neuem Tiefstpreis und Wunschpreis-Treffer -> zehn vollständige Zeilen."""
        ziel = Path(self.tmp.name) / "preise.json"
        modelle = ["lg_c6elb", "lg_c69lb", "sam_s90h", "tcl_c8l", "sam_qn90f"]
        w = {m: 1950.5 for m in modelle}
        self.lauf({"zeit": "2026-11-07T07:00:00+01:00", "modelle": {m: {"sicher": angebot(2000.0)} for m in modelle}}, ziel, w)
        self.lauf({"zeit": "2026-11-08T07:00:00+01:00", "modelle": {m: {"sicher": angebot(1900.0)} for m in modelle}}, ziel, w)
        zeilen = self.meldung.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(zeilen), 10, zeilen)
        for kurz in ("LG C6ELB", "LG C69LB", "Samsung S90H", "TCL C8L", "Samsung QN90F"):
            self.assertIn(f"{kurz} 1.900 € neuer Tiefstpreis", zeilen)
            self.assertIn(f"{kurz} 1.900 € unter Wunschpreis 1.950,50 €", zeilen)

    def test_wunschpreise_ungueltig(self):
        ziel = Path(self.tmp.name) / "preise.json"
        _, b = self.lauf({"zeit": "2026-11-07T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(2000.0)}}},
                         ziel, '{"tcl_c8l": "teuer", "unbekannt": 777}')
        self.assertEqual(b["wunschpreise"], 0)
        self.assertNotIn("777", self.ausgabe, "auch ungültige Werte nie ausgeben")
        self.lauf({"zeit": "2026-11-08T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(1999.0)}}}, ziel, "kein json 4711")
        self.assertIn("kein JSON", self.ausgabe)
        self.assertNotIn("4711", self.ausgabe)

    def test_alles_fehler_exit3_alte_preise_bleiben(self):
        ziel = Path(self.tmp.name) / "preise.json"
        p1, _ = self.lauf({"zeit": "2026-11-07T07:00:00+01:00", "modelle": {"tcl_c8l": {"sicher": angebot(2000.0)}}}, ziel)
        gesperrt = {"zeit": "2026-11-08T07:00:00+01:00",
                    "modelle": {m: {"fehler": "HTTPError: HTTP Error 403: Forbidden"} for m in ("lg_c6elb", "lg_c69lb", "sam_s90h", "tcl_c8l", "sam_qn90f")}}
        p2, b = self.lauf(gesperrt, ziel, code=3)
        self.assertEqual(b["status"], "fehler")
        self.assertIn("403", b["modelle"]["tcl_c8l"])
        self.assertEqual(p2["lauf"]["status"], "fehler")
        self.assertEqual(p2["preise"]["tcl_c8l"], p1["preise"]["tcl_c8l"])

    def test_unplausibler_preis_bricht_ab(self):
        ziel = Path(self.tmp.name) / "preise.json"
        a = Path(self.tmp.name) / "abruf.json"
        a.write_text(json.dumps({"zeit": "2026-11-08T10:00:00+01:00", "modelle": {"lg_c6elb": {"sicher": angebot(0.0)}}}),
                     encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                            "--abruf", str(a), "--ziel", str(ziel), "--skript", str(self.SKRIPT)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(ziel.exists(), "bei unplausiblem Preis darf nichts geschrieben werden")

    def test_push_nur_im_arbeitsbaum(self):
        ziel = Path(self.tmp.name) / "preise.json"
        a = Path(self.tmp.name) / "abruf.json"
        a.write_text(json.dumps({"zeit": "2026-11-08T10:00:00+01:00", "modelle": {"lg_c6elb": {"sicher": angebot(2000.0)}}}),
                     encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                            "--abruf", str(a), "--ziel", str(ziel), "--skript", str(self.SKRIPT), "--push"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--push nur mit dem gh-pages-Arbeitsbaum", r.stderr)
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                            "--ziel", str(ziel), "--nur-push"], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--push nur mit dem gh-pages-Arbeitsbaum", r.stderr)


class PushSchutz(unittest.TestCase):
    """B2/B3 der Codex-Erstprüfung: Push nur aus eigenem gh-pages-Arbeitsbaum, Commit nur mit preise.json."""

    def setUp(self):
        # Bei "git commit -a" setzt Git GIT_INDEX_FILE & Co. auf den Hook; eigene Git-Aufrufe der Tests
        # (auch die im Prüfling) würden sonst den falschen Index treffen -> GIT_* für diesen Test entfernen.
        umgebung = mock.patch.dict(os.environ)
        umgebung.start()
        self.addCleanup(umgebung.stop)
        for k in [k for k in os.environ if k.startswith("GIT_")]:
            del os.environ[k]
        import preise_aktualisieren
        self.pa = preise_aktualisieren
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "seiten"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "gh-pages")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "preise.json").write_text('{"zeit": "2026-11-07T10:00:00+01:00"}\n', encoding="utf-8")
        self.git("add", "preise.json")
        self.git("commit", "-q", "-m", "start")

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True, text=True, encoding="utf-8").stdout

    def test_kein_arbeitsbaum(self):
        leer = Path(self.tmp.name) / "leer"
        leer.mkdir()
        with self.assertRaises(SystemExit):
            self.pa.arbeitsbaum_pruefen(leer)
        unter = self.repo / "unter"
        unter.mkdir()
        with self.assertRaises(SystemExit):   # Unterordner eines anderen Repos zählt nicht
            self.pa.arbeitsbaum_pruefen(unter)

    def test_falscher_zweig(self):
        self.git("checkout", "-q", "-b", "main")
        with self.assertRaises(SystemExit):
            self.pa.arbeitsbaum_pruefen(self.repo)


class PreisPush(unittest.TestCase):
    """Preis-Push (P2a-2, P2A2-05, Entwurf §9.3 und Test 47(i)–(k)) mit einem lokalen Bare-Repository als origin:
    Commit nur aus dem Remote-Stand `eltern`, genau preise.json geändert, Push mit Lease auf `eltern`."""

    FINDER = '{"herkunft": "abc", "kategorien": []}\n'

    def setUp(self):
        umgebung = mock.patch.dict(os.environ)   # wie PushSchutz: GIT_* des Commit-Hooks nicht erben
        umgebung.start()
        self.addCleanup(umgebung.stop)
        for k in [k for k in os.environ if k.startswith("GIT_")]:
            del os.environ[k]
        import preise_aktualisieren
        self.pa = preise_aktualisieren
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.origin = t / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "gh-pages", str(self.origin)], check=True)
        self.repo = self.klon("seiten")
        (self.repo / "preise.json").write_text('{"zeit": "2026-11-06T10:00:00+01:00"}\n', encoding="utf-8")
        (self.repo / "finder-daten.json").write_text(self.FINDER, encoding="utf-8")
        self.git(self.repo, "add", "preise.json", "finder-daten.json")
        self.git(self.repo, "commit", "-q", "-m", "vorher")
        (self.repo / "preise.json").write_text('{"zeit": "2026-11-07T10:00:00+01:00"}\n', encoding="utf-8")
        self.git(self.repo, "commit", "-q", "-am", "start")
        self.git(self.repo, "push", "-q", "origin", "gh-pages")
        self.start = self.remote()
        self.ziel = self.repo / "preise.json"

    def klon(self, name):
        ordner = Path(self.tmp.name) / name
        if self.origin.joinpath("refs", "heads", "gh-pages").exists():
            subprocess.run(["git", "clone", "-q", "-b", "gh-pages", str(self.origin), str(ordner)], check=True)
        else:
            ordner.mkdir()
            self.git(ordner, "init", "-q", "-b", "gh-pages")
            self.git(ordner, "remote", "add", "origin", str(self.origin))
        self.git(ordner, "config", "user.name", "Test")
        self.git(ordner, "config", "user.email", "test@example.invalid")
        return ordner

    def git(self, ordner, *a):
        return subprocess.run(["git", "-C", str(ordner), *a], check=True, capture_output=True, text=True,
                              encoding="utf-8").stdout

    def remote(self):
        return self.git(self.origin, "rev-parse", "refs/heads/gh-pages").strip()

    def neue_preise(self):
        self.ziel.write_text('{"zeit": "2026-11-08T10:00:00+01:00"}\n', encoding="utf-8")

    def lokaler_finder_commit(self):
        """Unveröffentlichter lokaler Commit mit geänderter finder-daten.json (der Fall aus P2A2-05)."""
        (self.repo / "finder-daten.json").write_text('{"herkunft": "ungeprueft"}\n', encoding="utf-8")
        self.git(self.repo, "commit", "-q", "-m", "lokal, nicht veröffentlicht", "--", "finder-daten.json")

    def pruefe_gepusht(self):
        """Remote = genau ein neuer Commit auf `start`, der nur preise.json ändert; finder-daten.json bytegleich."""
        neu = self.remote()
        self.assertNotEqual(neu, self.start)
        self.assertEqual(self.git(self.origin, "rev-list", "--parents", "-n", "1", neu).split()[1:], [self.start])
        self.assertEqual(self.git(self.origin, "diff-tree", "--no-renames", "-r", "--name-only", self.start, neu).split(),
                         ["preise.json"])
        self.assertEqual(self.git(self.origin, "show", f"{neu}:finder-daten.json"), self.FINDER)
        self.assertIn("2026-11-08", self.git(self.origin, "show", f"{neu}:preise.json"))
        return neu

    def test_47i_lokaler_commit_vor_dem_abruf_kommt_nicht_mit(self):
        self.lokaler_finder_commit()
        self.neue_preise()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()

    def test_47i_lokaler_commit_nach_dem_abruf_kommt_nicht_mit(self):
        echt = self.pa.eltern_holen

        def dann_lokal_committen(ordner, url):   # Haken zwischen Abruf von `eltern` und Commit
            sha = echt(ordner, url)
            self.lokaler_finder_commit()
            return sha
        self.neue_preise()
        with mock.patch.object(self.pa, "eltern_holen", side_effect=dann_lokal_committen):
            self.pa.push(self.ziel)
        self.pruefe_gepusht()

    def test_47i_gestagte_fremde_datei_kommt_nicht_mit(self):
        (self.repo / "privat.txt").write_text("x", encoding="utf-8")
        self.git(self.repo, "add", "privat.txt")
        self.neue_preise()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()

    def test_ersetzungsreferenz_wird_ignoriert(self):
        """Codex P2A2-05-01: `git replace` für `eltern` mit anderer finder-daten.json darf nicht in den Push gelangen."""
        (self.repo / "finder-daten.json").write_text('{"herkunft": "ersatz"}\n', encoding="utf-8")
        self.git(self.repo, "add", "finder-daten.json")
        baum = self.git(self.repo, "write-tree").strip()
        self.git(self.repo, "reset", "-q", "--hard", "HEAD")
        ersatz = self.git(self.repo, "commit-tree", baum, "-p", f"{self.start}^", "-m", "ersatz").strip()
        self.git(self.repo, "replace", self.start, ersatz)
        self.neue_preise()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()

    def test_gestagte_preisfassung_bleibt_erhalten(self):
        """Codex P2A2-05-03: drei Fassungen (eltern, Index, Datei); gepusht wird die Datei, der Index behält seine."""
        self.ziel.write_text('{"zeit": "2026-11-08T09:00:00+01:00"}\n', encoding="utf-8")
        self.git(self.repo, "add", "preise.json")
        gestagt = self.git(self.repo, "ls-files", "-s", "--", "preise.json").split()[1]
        self.neue_preise()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()
        self.assertEqual(self.git(self.repo, "ls-files", "-s", "--", "preise.json").split()[1], gestagt)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD").strip(), self.start)

    def test_clean_filter_wirkt_nicht(self):
        """Codex P2A2-05-04: gepusht werden genau die Bytes der Datei, kein Ergebnis eines Clean-Filters."""
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "attributes").write_text("preise.json filter=zeiger\n", encoding="utf-8")
        self.git(self.repo, "config", "filter.zeiger.clean", "cat >/dev/null; echo zeiger")
        self.neue_preise()
        self.pa.push(self.ziel)
        neu = self.pruefe_gepusht()
        self.assertEqual(self.git(self.origin, "show", f"{neu}:preise.json"), self.ziel.read_text(encoding="utf-8"))

    def test_symlink_auf_gh_pages_bricht_ab(self):
        """Codex P2A2-05-04: ist preise.json auf gh-pages kein reguläres Blob (120000), kein Push."""
        blob = self.git(self.repo, "rev-parse", f"{self.start}:preise.json").strip()
        self.git(self.repo, "update-index", "--cacheinfo", f"120000,{blob},preise.json")
        baum = self.git(self.repo, "write-tree").strip()
        link = self.git(self.repo, "commit-tree", baum, "-p", self.start, "-m", "link").strip()
        self.git(self.repo, "push", "-q", "origin", f"{link}:refs/heads/gh-pages")
        self.git(self.repo, "reset", "-q", "--hard", link)
        self.ziel.unlink(missing_ok=True)
        self.neue_preise()
        with self.assertRaises(SystemExit) as fehler:
            self.pa.push(self.ziel)
        self.assertIn("keine reguläre Datei", str(fehler.exception))
        self.assertEqual(self.remote(), link)

    def test_geerbte_git_umleitung_wirkt_nicht(self):
        """Codex P2A2-05-05: GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE aus der Umgebung lenken nicht auf ein anderes Repo."""
        anders_origin = Path(self.tmp.name) / "anders.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "gh-pages", str(anders_origin)], check=True)
        anders = Path(self.tmp.name) / "anders"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(anders)], check=True)
        self.git(anders, "remote", "set-url", "origin", str(anders_origin))
        self.git(anders, "push", "-q", "origin", "gh-pages")
        anders_vorher = self.git(anders_origin, "rev-parse", "gh-pages").strip()
        (self.repo / "privat.txt").write_text("x", encoding="utf-8")
        self.git(self.repo, "add", "privat.txt")
        self.neue_preise()
        os.environ.update(GIT_DIR=str(anders / ".git"), GIT_WORK_TREE=str(self.repo),
                          GIT_INDEX_FILE=str(Path(self.tmp.name) / "fremder-index"))
        self.pa.push(self.ziel)
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            del os.environ[k]
        self.pruefe_gepusht()
        self.assertEqual(self.git(anders_origin, "rev-parse", "gh-pages").strip(), anders_vorher)
        self.assertIn("privat.txt", self.git(self.repo, "ls-files", "--", "privat.txt"))

    def lokaler_stand(self):
        return (self.git(self.repo, "rev-parse", "HEAD", "refs/heads/gh-pages"),
                self.git(self.repo, "ls-files", "-s"))

    def test_index_und_head_bleiben_nach_jedem_push_unveraendert(self):
        """Codex R2-01: kein Nachziehen; HEAD, lokaler Zweig und Index sind nach dem Push bytegleich wie davor."""
        self.neue_preise()
        vorher = self.lokaler_stand()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()
        self.assertEqual(self.lokaler_stand(), vorher)
        self.assertEqual(self.git(self.repo, "status", "--porcelain").strip(), "M preise.json")

    def test_konfliktstufen_im_index_bleiben(self):
        """R2-01: preise.json mit Konfliktstufen 1–3 (Stufe 1 = Fassung in `eltern`) bleibt im Index, wie sie ist."""
        alt = self.git(self.repo, "rev-parse", f"{self.start}:preise.json").strip()
        uns, ihr = (subprocess.run(["git", "-C", str(self.repo), "hash-object", "-w", "--stdin"], input=t,
                                   capture_output=True, text=True, check=True).stdout.strip()
                    for t in ('{"zeit": "a"}\n', '{"zeit": "b"}\n'))
        stufen = (f"0 {'0' * 40}\tpreise.json\n100644 {alt} 1\tpreise.json\n"
                  f"100644 {uns} 2\tpreise.json\n100644 {ihr} 3\tpreise.json\n")
        subprocess.run(["git", "-C", str(self.repo), "update-index", "--index-info"], input=stufen.encode(), check=True)
        self.neue_preise()
        vorher = self.lokaler_stand()
        self.assertEqual(len(vorher[1].splitlines()), 4, "drei Konfliktstufen plus finder-daten.json")
        self.pa.push(self.ziel)
        self.pruefe_gepusht()
        self.assertEqual(self.lokaler_stand(), vorher)

    def test_paralleles_add_nach_dem_push_bleibt(self):
        """R2-01: ein paralleles `git add` nach dem Push bleibt stehen, auch wenn es direkt nach einer Indexabfrage
        (`ls-files`) kommt, also im Fenster vor einem früheren `reset`."""
        echt = self.pa.git_lauf
        gestagt = []

        def stagen():
            self.ziel.write_text('{"zeit": "2026-11-08T11:00:00+01:00"}\n', encoding="utf-8")
            self.git(self.repo, "add", "preise.json")
            gestagt.append(self.git(self.repo, "ls-files", "-s", "--", "preise.json"))

        def nach_indexabfrage_stagen(ordner, *a, **k):
            r = echt(ordner, *a, **k)
            if a[0] == "ls-files" and not gestagt:
                stagen()
            return r
        self.neue_preise()
        with mock.patch.object(self.pa, "git_lauf", side_effect=nach_indexabfrage_stagen):
            self.pa.push(self.ziel)
        if not gestagt:   # push() fragt den Index nicht ab: das add kommt nach dem Ende
            stagen()
        self.assertEqual(self.git(self.repo, "ls-files", "-s", "--", "preise.json"), gestagt[0])
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD").strip(), self.start)

    def zweites_origin(self):
        """Bare-Repo mit demselben Stand wie origin (Ziel einer Umlenkung)."""
        zweit = Path(self.tmp.name) / "zweit.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "gh-pages", str(zweit)], check=True)
        self.git(self.repo, "push", "-q", str(zweit), f"{self.start}:refs/heads/gh-pages")
        return zweit

    def test_pushurl_lenkt_nicht_um(self):
        """Codex R2-04: remote.origin.pushurl (lokale Konfiguration) bringt den Push nicht an ein anderes Ziel."""
        zweit = self.zweites_origin()
        self.git(self.repo, "config", "remote.origin.pushurl", str(zweit))
        self.neue_preise()
        self.pa.push(self.ziel)
        self.pruefe_gepusht()
        self.assertEqual(self.git(zweit, "rev-parse", "gh-pages").strip(), self.start)

    def test_konfiguration_aus_der_umgebung_wirkt_nicht(self):
        """R2-04: GIT_CONFIG_COUNT/KEY/VALUE und GIT_CONFIG_PARAMETERS lenken weder URL (insteadOf, pushInsteadOf)
        noch pushurl um; ohne Entfernen ginge der Push an `zweit` oder bräche ab."""
        for art in ("insteadOf", "pushInsteadOf", "parameter", "pushurl"):
            with self.subTest(art=art):
                self.setUp()
                zweit = self.zweites_origin()
                z, o = zweit.as_posix(), str(self.origin)
                werte = {"insteadOf": {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{z}.insteadOf",
                                       "GIT_CONFIG_VALUE_0": o},
                         "pushInsteadOf": {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{z}.pushInsteadOf",
                                           "GIT_CONFIG_VALUE_0": o},
                         "parameter": {"GIT_CONFIG_PARAMETERS": f"'url.{z}.insteadof'='{o}'"},
                         "pushurl": {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "remote.origin.pushurl",
                                     "GIT_CONFIG_VALUE_0": z}}[art]
                self.neue_preise()
                with mock.patch.dict(os.environ, werte):
                    self.pa.push(self.ziel)
                self.pruefe_gepusht()
                self.assertEqual(self.git(zweit, "rev-parse", "gh-pages").strip(), self.start)

    def test_pushinsteadof_bricht_ab(self):
        """R2-04: url.<x>.pushInsteadOf würde nur den Push umschreiben → Abbruch, nirgends etwas gepusht."""
        zweit = self.zweites_origin()
        self.git(self.repo, "config", f"url.{zweit}.pushInsteadOf", str(self.origin))
        self.neue_preise()
        with self.assertRaises(SystemExit) as fehler:
            self.pa.push(self.ziel)
        self.assertIn("pushInsteadOf", str(fehler.exception))
        self.assertEqual(self.remote(), self.start)
        self.assertEqual(self.git(zweit, "rev-parse", "gh-pages").strip(), self.start)

    def test_remote_mit_namen_der_url_bricht_ab(self):
        """Codex R3-01: eine Remote, die genau wie die URL von origin heißt, lenkt über url/pushurl um oder schreibt über
        ihren Fetch-Refspec den lokalen Zweig → Abbruch, beide Repos und der lokale Stand unverändert."""
        for art in ("pushurl", "refspec"):
            with self.subTest(art=art):
                self.setUp()
                zweit = self.zweites_origin()
                name = self.git(self.repo, "remote", "get-url", "origin").strip()
                self.git(self.repo, "config", f"remote.{name}.url", str(zweit))
                if art == "pushurl":
                    self.git(self.repo, "config", f"remote.{name}.pushurl", str(zweit))
                else:
                    self.git(self.repo, "config", f"remote.{name}.fetch", "+refs/heads/gh-pages:refs/heads/gh-pages")
                self.neue_preise()
                vorher = self.lokaler_stand()
                with self.assertRaises(SystemExit) as fehler:
                    self.pa.push(self.ziel)
                self.assertIn("heißt wie die URL", str(fehler.exception))
                self.assertEqual(self.remote(), self.start)
                self.assertEqual(self.git(zweit, "rev-parse", "gh-pages").strip(), self.start)
                self.assertEqual(self.lokaler_stand(), vorher)

    def test_geerbtes_git_config_umgeht_die_pruefung_nicht(self):
        """Codex R3-02: GIT_CONFIG auf eine leere Datei, pushInsteadOf in der Repo-Konfiguration → trotzdem Abbruch;
        ein Prüffehler von `git config` (Code ≠ 0/1) bricht ebenfalls ab."""
        zweit = self.zweites_origin()
        self.git(self.repo, "config", f"url.{zweit}.pushInsteadOf", str(self.origin))
        leer = Path(self.tmp.name) / "leer.gitconfig"
        leer.write_text("", encoding="utf-8")
        self.neue_preise()
        with mock.patch.dict(os.environ, {"GIT_CONFIG": str(leer)}):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("pushInsteadOf", str(fehler.exception))
        self.assertEqual(self.remote(), self.start)
        self.assertEqual(self.git(zweit, "rev-parse", "gh-pages").strip(), self.start)
        self.git(self.repo, "config", "--unset", f"url.{zweit}.pushInsteadOf")
        echt = self.pa.git_lauf

        def config_scheitert(ordner, *a, **k):
            if a[0] == "config":
                return subprocess.CompletedProcess(a, 3, "", "kaputt")
            return echt(ordner, *a, **k)
        with mock.patch.object(self.pa, "git_lauf", side_effect=config_scheitert):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("nicht prüfbar", str(fehler.exception))
        self.assertEqual(self.remote(), self.start)

    def test_meldung_gleich_ziel_bricht_vor_dem_abruf_ab(self):
        """Codex R3-03: --meldung auf dieselbe Datei wie --ziel (auch anders geschrieben) → Abbruch, nichts gelesen."""
        abruf = Path(self.tmp.name) / "abruf.json"
        abruf.write_text('{"zeit": "2026-11-08T10:00:00+01:00", "modelle": {}}', encoding="utf-8")
        vorher = self.ziel.read_bytes()
        anders = self.repo / "unter" / ".." / "preise.json"
        hart = Path(self.tmp.name) / "hardlink-meldung.txt"   # VER-04: anderer Pfad, dieselbe Datei
        os.link(self.ziel, hart)
        self.assertFalse(self.pa.dieselbe_datei(abruf, self.ziel), "zwei verschiedene Dateien")
        self.assertFalse(self.pa.dieselbe_datei(Path(self.tmp.name) / "fehlt.txt", self.ziel), "neue Meldedatei")
        for meldung, argv in ((self.ziel, ("--abruf", str(abruf))), (anders, ("--push",)), (anders, ()),
                              (hart, ("--abruf", str(abruf))), (hart, ())):
            with self.subTest(meldung=str(meldung), argv=argv):
                verboten = mock.Mock(side_effect=AssertionError("weitergelaufen"))
                with mock.patch.object(self.pa, "SEITEN", self.repo), \
                        mock.patch.object(self.pa, "aktualisiere", verboten), \
                        mock.patch.object(self.pa, "lade_skript", verboten), \
                        mock.patch.object(sys, "argv", ["preise_aktualisieren.py", "--ziel", str(self.ziel),
                                                        "--meldung", str(meldung), *argv]):
                    with self.assertRaises(SystemExit) as fehler:
                        self.pa.main()
                self.assertIn("dieselbe Datei", str(fehler.exception))
                verboten.assert_not_called()
                self.assertEqual(self.ziel.read_bytes(), vorher)

    def mktree(self, eintraege):
        """Baum aus Einträgen (Modus, Typ, SHA, Pfad als Bytes), bytegenau über `mktree -z`."""
        roh = b"".join(f"{m} {t} {s}\t".encode() + p + b"\0" for m, t, s, p in eintraege)
        return subprocess.run(["git", "-C", str(self.repo), "mktree", "-z"], input=roh, capture_output=True,
                              check=True).stdout.decode().strip()

    def ls_tree(self, c):
        aus = subprocess.run(["git", "-C", str(self.repo), "ls-tree", "-z", c], capture_output=True, check=True).stdout
        return [tuple(k.decode().split()) + (p,) for k, p in (z.split(b"\t", 1) for z in aus.split(b"\0") if z)]

    def test_wurzelpfade_bytegenau(self):
        """Codex R2-03: CRLF/CR in einem Pfad und ungültiges UTF-8 – jede Umbenennung oder Ergänzung bricht ab."""
        for alt, neu_pfad in ((b"a\r\nb", b"a\nb"), (b"c\rd", b"c\nd"), (None, b"x\xff"), (b"y\xfe", b"y\xff")):
            with self.subTest(alt=alt, neu=neu_pfad):
                self.setUp()
                self.git(self.repo, "config", "core.protectNTFS", "false")   # Git für Windows lehnt CR in Pfaden sonst ab
                blob = self.git(self.repo, "rev-parse", f"{self.start}:finder-daten.json").strip()
                basis = self.ls_tree(self.start)
                if alt is not None:   # gh-pages auf origin bekommt zuerst den Pfad `alt`
                    baum = self.mktree(basis + [("100644", "blob", blob, alt)])
                    self.start = self.git(self.repo, "commit-tree", baum, "-p", self.start, "-m", "Pfad").strip()
                    self.git(self.repo, "push", "-q", "origin", f"{self.start}:refs/heads/gh-pages")
                echt = self.pa.preis_commit

                def umbenannt(ordner, eltern, ziel):
                    k = self.ls_tree(echt(ordner, eltern, ziel))
                    k = [e for e in k if e[3] != alt] + [("100644", "blob", blob, neu_pfad)]
                    return self.git(ordner, "commit-tree", self.mktree(k), "-p", eltern, "-m", "umbenannt").strip()
                self.neue_preise()
                with mock.patch.object(self.pa, "preis_commit", side_effect=umbenannt):
                    with self.assertRaises(SystemExit) as fehler:
                        self.pa.push(self.ziel)
                self.assertIn("nicht genau preise.json", str(fehler.exception))
                self.assertEqual(self.remote(), self.start)

    def test_kandidat_ohne_preise_json(self):
        """Codex R2-05: preise.json im Kandidaten gelöscht oder als Verzeichnis → gezielte Meldung, kein KeyError."""
        leer = self.mktree([])
        for ersatz in (None, ("040000", "tree", leer)):
            with self.subTest(ersatz=ersatz):
                echt = self.pa.preis_commit

                def ohne(ordner, eltern, ziel):
                    k = [e for e in self.ls_tree(echt(ordner, eltern, ziel)) if e[3] != b"preise.json"]
                    k += [ersatz + (b"preise.json",)] if ersatz else []
                    return self.git(ordner, "commit-tree", self.mktree(k), "-p", eltern, "-m", "ohne").strip()
                self.neue_preise()
                with mock.patch.object(self.pa, "preis_commit", side_effect=ohne):
                    with self.assertRaises(SystemExit) as fehler:
                        self.pa.push(self.ziel)
                self.assertIn("fehlt im Commit" if ersatz is None else "keine reguläre Datei", str(fehler.exception))
                self.assertEqual(self.remote(), self.start)

    def main_mit(self, *argv, **kw):
        """main() im Prozess mit SEITEN = Testrepo; aktualisiere/lade_skript/lies_alt dürfen nicht laufen."""
        verboten = mock.Mock(side_effect=AssertionError("Ziel gelesen oder geschrieben"))
        with mock.patch.object(self.pa, "SEITEN", self.repo), \
                mock.patch.object(self.pa, "aktualisiere", verboten), \
                mock.patch.object(self.pa, "lies_alt", verboten), \
                mock.patch.object(self.pa, "lade_skript", verboten), \
                mock.patch.object(sys, "argv", ["preise_aktualisieren.py", "--ziel", str(self.ziel), *argv]):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.main()
        self.assertIn("keine reguläre Datei", str(fehler.exception))
        verboten.assert_not_called()
        self.assertEqual(self.remote(), self.start)

    def test_main_prueft_ziel_vor_jedem_lesen_und_schreiben(self):
        """Codex R2-02: preise.json als Verzeichnis oder Symlink → Abbruch, bevor main() das Ziel liest oder schreibt."""
        abruf = Path(self.tmp.name) / "abruf.json"
        abruf.write_text('{"zeit": "2026-11-08T10:00:00+01:00", "modelle": {}}', encoding="utf-8")
        self.ziel.unlink()
        self.ziel.mkdir()
        for argv in (("--push", "--abruf", str(abruf)), ("--push",), ("--nur-push",)):
            with self.subTest(fall="Verzeichnis", argv=argv):
                self.main_mit(*argv)
        self.ziel.rmdir()
        aussen = Path(self.tmp.name) / "aussen.json"
        aussen.write_text("unberührt\n", encoding="utf-8")
        try:
            os.symlink(aussen, self.ziel)
        except OSError:
            self.skipTest("Symlink ohne Recht (Windows ohne Entwicklermodus)")
        for argv in (("--push", "--abruf", str(abruf)), ("--push",), ("--nur-push",)):
            with self.subTest(fall="Symlink", argv=argv):
                self.main_mit(*argv)
        self.assertEqual(aussen.read_text(encoding="utf-8"), "unberührt\n")

    def test_unveraendert_kein_commit(self):
        self.pa.push(self.ziel)
        self.assertEqual(self.remote(), self.start)

    def test_flacher_klon_holt_fremden_stand_nach(self):
        """Actions: flacher Abruf, danach ein fremder Push; der Preiscommit baut auf dem neuen Remote-Stand auf."""
        flach = Path(self.tmp.name) / "flach"
        subprocess.run(["git", "clone", "-q", "--depth=1", "-b", "gh-pages", self.origin.as_uri(), str(flach)], check=True)
        self.git(flach, "config", "user.name", "Test")
        self.git(flach, "config", "user.email", "test@example.invalid")
        fremd = self.klon("fremd")
        (fremd / "app.js").write_text("// neu\n", encoding="utf-8")
        self.git(fremd, "add", "app.js")
        self.git(fremd, "commit", "-q", "-m", "App")
        self.git(fremd, "push", "-q", "origin", "gh-pages")
        mitte = self.remote()
        (flach / "preise.json").write_text('{"zeit": "2026-11-08T10:00:00+01:00"}\n', encoding="utf-8")
        self.pa.push(flach / "preise.json")
        neu = self.remote()
        self.assertEqual(self.git(self.origin, "rev-list", "--parents", "-n", "1", neu).split()[1:], [mitte])
        self.assertEqual(self.git(self.origin, "diff-tree", "--no-renames", "-r", "--name-only", mitte, neu).split(),
                         ["preise.json"])
        # lokaler Zweig bleibt unverändert (R2-01), preise.json bleibt als Änderung stehen
        self.assertEqual(self.git(flach, "rev-parse", "HEAD").strip(), self.start)
        self.assertEqual(self.git(flach, "status", "--porcelain").strip(), "M preise.json")

    def test_47j_eingeschleuste_zweite_datei_bricht_ab(self):
        echt = self.pa.preis_commit

        def mit_zweiter_datei(ordner, eltern, ziel):
            neu = echt(ordner, eltern, ziel)
            baum = self.git(ordner, "rev-parse", f"{neu}^{{tree}}").strip()
            blob = subprocess.run(["git", "-C", str(ordner), "hash-object", "-w", "--stdin"], input="fremd\n",
                                  capture_output=True, text=True, check=True).stdout.strip()
            eintraege = self.git(ordner, "ls-tree", baum) + f"100644 blob {blob}\tfremd.js\n"
            baum2 = subprocess.run(["git", "-C", str(ordner), "mktree"], input=eintraege, capture_output=True,
                                   text=True, check=True).stdout.strip()
            return self.git(ordner, "commit-tree", baum2, "-p", eltern, "-m", "eingeschleust").strip()
        self.neue_preise()
        with mock.patch.object(self.pa, "preis_commit", side_effect=mit_zweiter_datei):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("fremd.js", str(fehler.exception))
        self.assertEqual(self.remote(), self.start, "es darf nichts gepusht werden")

    def test_47j_leerer_unterbaum_bricht_ab(self):
        """Codex P2A2-05-02: ein zusätzlicher leerer Unterbaum meldet `diff-tree -r` nicht; die Prüfung muss ihn sehen."""
        echt = self.pa.preis_commit

        def mit_leerem_baum(ordner, eltern, ziel):
            neu = echt(ordner, eltern, ziel)
            leer = subprocess.run(["git", "-C", str(ordner), "mktree"], input="", capture_output=True, text=True,
                                  check=True).stdout.strip()
            eintraege = self.git(ordner, "ls-tree", f"{neu}^{{tree}}") + f"040000 tree {leer}\tleer\n"
            baum = subprocess.run(["git", "-C", str(ordner), "mktree"], input=eintraege, capture_output=True,
                                  text=True, check=True).stdout.strip()
            return self.git(ordner, "commit-tree", baum, "-p", eltern, "-m", "leerer Unterbaum").strip()
        self.neue_preise()
        with mock.patch.object(self.pa, "preis_commit", side_effect=mit_leerem_baum):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("leer", str(fehler.exception))
        self.assertEqual(self.remote(), self.start)

    def test_47j_falscher_elternteil_bricht_ab(self):
        echt = self.pa.preis_commit
        vorher = self.git(self.repo, "rev-parse", f"{self.start}^").strip()

        def auf_vorfahr(ordner, eltern, ziel):   # gleicher Baum, aber zusätzlich ein zweiter Elternteil
            neu = echt(ordner, eltern, ziel)
            baum = self.git(ordner, "rev-parse", f"{neu}^{{tree}}").strip()
            return self.git(ordner, "commit-tree", baum, "-p", eltern, "-p", vorher, "-m", "zwei Eltern").strip()
        self.neue_preise()
        with mock.patch.object(self.pa, "preis_commit", side_effect=auf_vorfahr):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("Elternteil", str(fehler.exception))
        self.assertEqual(self.remote(), self.start)

    def versetzt(self, wie):
        echt = self.pa.commit_fehler

        def dann_versetzen(ordner, eltern, neu, name="preise.json"):   # Haken zwischen Abruf und Push
            wie()
            return echt(ordner, eltern, neu, name)
        self.neue_preise()
        with mock.patch.object(self.pa, "commit_fehler", side_effect=dann_versetzen):
            with self.assertRaises(SystemExit) as fehler:
                self.pa.push(self.ziel)
        self.assertIn("Push abgelehnt", str(fehler.exception))

    def test_47k_remote_weitergeschoben_lease_scheitert(self):
        fremd = self.klon("fremd")

        def weiter():
            (fremd / "app.js").write_text("// neu\n", encoding="utf-8")
            self.git(fremd, "add", "app.js")
            self.git(fremd, "commit", "-q", "-m", "App")
            self.git(fremd, "push", "-q", "origin", "gh-pages")
        self.versetzt(weiter)
        self.assertEqual(self.git(self.origin, "log", "-1", "--format=%s", "gh-pages").strip(), "App")

    def test_47k_remote_auf_vorfahr_zurueckgesetzt_lease_scheitert(self):
        """Ohne Lease wäre der Push hier ein Fast-forward und ginge durch."""
        vorher = self.git(self.repo, "rev-parse", f"{self.start}^").strip()
        self.versetzt(lambda: self.git(self.origin, "update-ref", "refs/heads/gh-pages", vorher))
        self.assertEqual(self.remote(), vorher)

    def test_47k_remote_geloescht_kein_zweig_angelegt(self):
        self.versetzt(lambda: self.git(self.origin, "update-ref", "-d", "refs/heads/gh-pages"))
        self.assertFalse(self.git(self.origin, "for-each-ref", "refs/heads/gh-pages").strip())

    def test_remote_zweig_fehlt_vor_dem_abruf(self):
        self.git(self.origin, "update-ref", "-d", "refs/heads/gh-pages")
        self.neue_preise()
        with self.assertRaises(SystemExit) as fehler:
            self.pa.push(self.ziel)
        self.assertIn("gh-pages fehlt auf origin", str(fehler.exception))
        self.assertFalse(self.git(self.origin, "for-each-ref", "refs/heads/gh-pages").strip())


class Workflow(unittest.TestCase):
    """Tägliche Preisabfrage in GitHub Actions: Auslöser, Rechte, Secrets nur als Verweis, kein Topic im Klartext."""

    def setUp(self):
        self.t = (WURZEL / ".github" / "workflows" / "preise.yml").read_text(encoding="utf-8")

    def test_ausloeser_und_rechte(self):
        self.assertRegex(self.t, r'(?m)^  schedule:\n    - cron: "\d+ \d+ \* \* \*"')
        self.assertIn("workflow_dispatch:", self.t)
        self.assertRegex(self.t, r"(?m)^permissions:\n  contents: write")
        self.assertIn("git worktree add -B gh-pages .veroeffentlichung origin/gh-pages", self.t)

    def test_reihenfolge_versand_vor_push(self):
        """Codex R1 B2: Secret prüfen -> schreiben -> senden -> erst dann pushen; kein kombiniertes --push."""
        t = self.t
        stellen = [t.index('if [ -z "$NTFY_TOPIC" ]'), t.index("preise_aktualisieren.py --meldung"),
                   t.index("ntfy.sh/$NTFY_TOPIC"), t.index("preise_aktualisieren.py --nur-push")]
        self.assertEqual(stellen, sorted(stellen))
        self.assertNotIn("--push ", t.replace("--nur-push", ""))
        self.assertEqual(t.count("exit 1"), 4, "fehlendes Secret, falscher VAPID-Schlüssel, Totalausfall und ungültiges Abo machen den Lauf rot")
        self.assertNotIn("continue-on-error", t)

    def test_secrets_nur_als_verweis(self):
        self.assertIn("NTFY_TOPIC: ${{ secrets.NTFY_TOPIC }}", self.t)
        self.assertIn("WUNSCHPREISE: ${{ secrets.WUNSCHPREISE }}", self.t)
        self.assertEqual(re.findall(r"ntfy\.sh/[^\s\"']+", self.t), ["ntfy.sh/$NTFY_TOPIC"])
        # Ausdrücke nur als env-Zuweisung (NAME: ${{ ... }}), nie in run-Zeilen (Einschleusen von Befehlen)
        for zeile in self.t.splitlines():
            if "${{" in zeile:
                self.assertRegex(zeile, r"^\s+[A-Z_]+: \$\{\{ [\w.]+ \}\}$", "Ausdruck außerhalb von env")

    def test_webpush_vor_push_und_abo_fehler_blockiert_nicht(self):
        """Web Push (D6): nach ntfy, vor dem Push; 404/410 (Exit 4) blockiert die Preise nicht, macht den Lauf aber rot."""
        t = self.t
        stellen = [t.index("ntfy.sh/$NTFY_TOPIC"), t.index("webpush.mjs --senden"), t.index("preise_aktualisieren.py --nur-push"),
                   t.index("steps.webpush.outputs.ungueltig == '1'")]
        self.assertEqual(stellen, sorted(stellen))
        self.assertIn("PUSH_ABO: ${{ secrets.PUSH_ABO }}", t)
        self.assertIn("VAPID_PRIVAT: ${{ secrets.VAPID_PRIVAT }}", t)
        self.assertIn('if [ "$rc" = 4 ]; then echo "ungueltig=1" >> "$GITHUB_OUTPUT"; elif [ "$rc" != 0 ]; then exit "$rc"; fi', t)
        self.assertIn("webpush.mjs --oeffentlich", t)
        # Codex B3: Treffer und Test mit eigener Art, damit der Test keinen Treffer verdrängt
        self.assertIn('--art "$3"', t)
        self.assertIn('"TV-Preiswecker" treffer', t)
        self.assertIn('"Kaufberatung: Test" test', t)

    def test_anleitung_ohne_zustellungszusage(self):
        """Codex B1: keine feste Zustellzeit und keine Zuverlässigkeitszusage in der Anleitung."""
        a = (WURZEL / "docs" / "anleitung-handy.md").read_text(encoding="utf-8")
        for verboten in ("ein bis zwei Minuten", "Damit es zuverlässig ankommt"):
            self.assertNotIn(verboten, a)
        self.assertIn("Eine Zustellung ist nicht garantiert", a)

    def test_ohne_laufzeitgrenze(self):
        """Besitzer 03.12.2026: Preiswecker ohne Enddatum. Keine Datumsabschaltung im Workflow, kein Schritt-Überspringen;
        das angezeigte Ende (preiswecker.ENDE, Ratgeber „bis einschließlich …“) ist ein gültiges Datum nach der alten
        Grenze 01.12.2026. Bewusst nicht gegen das heutige Datum (PW-R2-02: sonst wird der Test am Stichtag von selbst
        rot); die Neuentscheidung vor dem angezeigten Ende steht in STATUS.md."""
        self.assertNotIn("date +%F", self.t)
        self.assertNotIn("steps.ende", self.t)
        self.assertNotRegex(self.t, r"\b20\d\d-\d\d-\d\d\b")
        m = re.search(r'(?m)^ENDE = "(\d{4}-\d{2}-\d{2})"$',
                      (WURZEL / "werkzeuge" / "preiswecker.py").read_text(encoding="utf-8"))
        self.assertIsNotNone(m)
        self.assertGreater(datetime.date.fromisoformat(m.group(1)), datetime.date(2026, 12, 1))


class WebPush(unittest.TestCase):
    """Eigene Benachrichtigung: Sende-Werkzeug (node --test), Schlüssel in der App, Empfang im Service Worker."""

    def test_node_tests(self):
        r = subprocess.run(["node", "--test", "tests/webpush.test.mjs"], cwd=WURZEL, capture_output=True, text=True,
                           encoding="utf-8", timeout=180)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-1500:])
        r = subprocess.run(["node", "werkzeuge/webpush.mjs", "--selbsttest"], cwd=WURZEL, capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-800:])

    def test_oeffentlicher_schluessel_in_app(self):
        js = (WURZEL / "app" / "app.js").read_text(encoding="utf-8")
        k = re.findall(r'VAPID_OEFFENTLICH = "([A-Za-z0-9_-]+)"', js)
        self.assertEqual(len(k), 1)
        roh = base64.urlsafe_b64decode(k[0] + "=" * (-len(k[0]) % 4))
        self.assertEqual((len(roh), roh[0]), (65, 4), "unkomprimierter P-256-Punkt")
        self.assertIn("userVisibleOnly: true", js)
        # Codex B2: lokales Abo ist keine fertige Einrichtung; Secret und Testlauf bleiben im Status genannt
        self.assertNotIn("Push ist auf diesem Handy eingerichtet", js)
        self.assertIn("Dieses Handy ist für Push angemeldet. Meldungen kommen erst, wenn der Einrichtungscode als Secret PUSH_ABO", js)
        # Passt der private Schlüssel (nur auf dem Rechner des Besitzers, außerhalb des Repos) zum öffentlichen in der App?
        privat = WURZEL.parent / "Kaufberatung-App-privat" / "vapid-privat.json"
        if not privat.exists():
            self.skipTest("privater Schlüssel nicht auf diesem Rechner")
        env = dict(os.environ, VAPID_PRIVAT=privat.read_text(encoding="utf-8"))
        r = subprocess.run(["node", "werkzeuge/webpush.mjs", "--oeffentlich"], cwd=WURZEL, capture_output=True, text=True,
                           encoding="utf-8", timeout=60, env=env)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, k[0]))

    def test_service_worker_zeigt_jede_push_nachricht(self):
        sw = (WURZEL / "app" / "sw.js").read_text(encoding="utf-8")
        teil = sw[sw.index('addEventListener("push"'):sw.index('addEventListener("pushsubscriptionchange"')]
        self.assertIn("e.waitUntil(self.registration.showNotification(", teil)
        self.assertIn(r"^\.\/(#[A-Za-z0-9_-]+)?$", teil, "Ziel nur innerhalb der App")


BESITZER_PROBE = r"""
// Lädt app/app.js in node:vm mit nachgebautem Browser (nur was die Hülle braucht) und meldet, was sichtbar wird.
const vm = require("node:vm"), fs = require("node:fs");
const [datei, hash, merker] = process.argv.slice(2);
const speicher = new Map();
if (merker === "1") speicher.set("kb-app:besitzer", "1");
speicher.set("kb-app:wunsch", JSON.stringify({ tcl_c8l: { preis: 2400, gesetzt: "x" } }));
const localStorage = { getItem: k => (speicher.has(k) ? speicher.get(k) : null), setItem: (k, v) => speicher.set(k, String(v)),
  removeItem: k => speicher.delete(k) };
const eingefuegt = [];
function knoten(tag) {
  return { tag, id: "", kinder: [], hidden: false, textContent: "", style: {}, className: "", parentNode: null,
    setAttribute() {}, getAttribute() { return null; }, addEventListener() {}, remove() {},
    append(...k) { for (const x of k) { x.parentNode = this; this.kinder.push(x); } },
    appendChild(x) { this.append(x); return x; },
    insertAdjacentElement(_, x) { eingefuegt.push(x); return x; },
    get lastElementChild() { return this.kinder[this.kinder.length - 1] || this; } };
}
const pw = knoten("section"); pw.id = "preiswecker";
const body = knoten("body");
const alleKnoten = () => [...eingefuegt, ...body.kinder, ...body.kinder.flatMap(x => x.kinder)];
const document = { readyState: "complete", body, createElement: knoten, addEventListener() {},
  getElementById: id => (id === "preiswecker" ? pw : alleKnoten().find(x => x.id === id) || null) };
const location = { hash, pathname: "/kaufberatung-app/", search: "", hostname: "beispiel.github.io", reload() {} };
const history = { replaceState() { location.hash = ""; } };
const Notification = { permission: "default", requestPermission: async () => "default" };
const window = { addEventListener() {}, Notification, PushManager: function () {} };
const preise = { preise: { tcl_c8l: { name: "TCL C8L", aktuell: { gesamt: 1900, haendler: "h" } } }, lauf: null };
const ctx = { window, document, location, history, localStorage, Notification, console, setTimeout, clearTimeout,
  navigator: { serviceWorker: { ready: Promise.resolve({ pushManager: { getSubscription: async () => null } }), controller: null,
    addEventListener() {}, register: () => new Promise(() => {}) } },
  atob, fetch: async () => ({ ok: true, json: async () => preise }), caches: undefined, Response: function () {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(datei, "utf8"), ctx);
(async () => {
  const user = await ctx.window.claude.use("user");
  const db = await ctx.window.claude.use("db");
  let wunsch = null;
  db.collection("wunsch").onSnapshot(s => { wunsch = s.docs.map(d => d.id); });
  let setzen = "ok";
  try { await db.doc("wunsch/tcl_c8l").set({ preis: 2400 }); } catch (e) { setzen = e.code; }
  await new Promise(r => setTimeout(r, 50));
  const texte = JSON.stringify(alleKnoten().map(function t(x) { return [x.id, x.textContent, (x.kinder || []).map(t)]; }));
  console.log(JSON.stringify({ besitzer: await user.isOwner(), wunsch, setzen,
    wecker: alleKnoten().some(x => x.id === "kbapp-wecker"), treffer: alleKnoten().some(x => x.id === "kbapp-treffer"),
    push: texte.includes("Push"), merker: speicher.get("kb-app:besitzer") || null, hash: location.hash }));
})();
"""


class Besitzer(unittest.TestCase):
    """Besitzerfunktionen (Wunschpreise, Push einrichten) nur mit lokalem Merker kb-app:besitzer (Sichtbarkeit, keine Sicherheit)."""

    def probe(self, hash="", merker=""):
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht vorhanden")
        with tempfile.TemporaryDirectory() as tmp:
            s = Path(tmp) / "probe.cjs"
            s.write_text(BESITZER_PROBE, encoding="utf-8")
            r = subprocess.run([node, str(s), str(WURZEL / "app" / "app.js"), hash, merker],
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_ohne_merker_kein_wunschpreis_kein_push(self):
        e = self.probe()
        self.assertIs(e["besitzer"], False)
        self.assertEqual(e["wunsch"], [], "gespeicherte Wunschpreise bleiben ohne Merker unsichtbar")
        self.assertNotEqual(e["setzen"], "ok", "Wunschpreis setzen nur mit Merker")
        self.assertFalse(e["wecker"], "kein Wunschpreis-/Push-Hinweis im Preiswecker")
        self.assertFalse(e["treffer"], "kein Wunschpreis-Treffer")
        self.assertFalse(e["push"], "kein „Push einrichten“")

    def test_mit_merker_besitzer(self):
        e = self.probe(merker="1")
        self.assertIs(e["besitzer"], True)
        self.assertEqual(e["setzen"], "ok")
        self.assertIn("tcl_c8l", e["wunsch"])
        self.assertTrue(e["wecker"])
        self.assertTrue(e["push"])
        self.assertTrue(e["treffer"])

    def test_fragment_setzt_und_loescht_merker(self):
        e = self.probe(hash="#besitzer")
        self.assertEqual((e["besitzer"], e["merker"], e["hash"]), (True, "1", ""), "Fragment wird nach dem Setzen entfernt")
        e = self.probe(hash="#kein-besitzer", merker="1")
        self.assertEqual((e["besitzer"], e["merker"]), (False, None))

    def test_keine_konto_url_im_code(self):
        js = (WURZEL / "app" / "app.js").read_text(encoding="utf-8") + (WURZEL / "app" / "sw.js").read_text(encoding="utf-8")
        self.assertNotRegex(js, r"github\.com/[A-Za-z0-9-]+/kaufberatung-app")
        self.assertIn("Sichtbarkeit, keine Sicherheit", js)


class AirFryerImWecker(unittest.TestCase):
    """Air Fryer im Preiswecker (Entscheidung 09.11.2026): Modelle, Preisgrenzen je Modell, Ids der App-Hülle."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pw_af", WURZEL / "werkzeuge" / "preiswecker.py")
        cls.pw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.pw)

    # Ab V21 alle zehn Modelle der Air Fryer Top 10 (Entscheidung 09.11.2026)
    AF = ["af_cosori_tt", "af_medion_p20", "af_cosori_r901", "af_caso_3186", "af_aeg_aafd11b", "af_rh_27680",
          "af_ninja_dz400", "af_tefal_ey942", "af_gastroback_42586", "af_ninja_af500"]
    TV = ["lg_c6elb", "lg_c69lb", "sam_s90h", "tcl_c8l", "sam_qn90f"]
    # Größenwahl (Entscheidung 15.11.2026): C6ELB, S90H, C8L in 55/65/75–77″, kein C69LB
    GR = [f"{m}_{g}" for m in ("lg_c6elb", "sam_s90h", "tcl_c8l") for g in ("55", "65", "77")]

    def test_genau_zehn_air_fryer_und_fernseher_mit_groessen(self):
        """Grenzen werden aus dem Präfix af_ abgeleitet: kein Fernseher darf die Air-Fryer-Grenze bekommen."""
        self.assertEqual(list(self.pw.MODELLE), self.TV + self.GR + self.AF)
        self.assertEqual(sorted(self.pw.GRENZEN), sorted(self.AF))
        self.assertEqual(len(set(self.pw.MODELLE.values())), 24, "jede heise-Seite nur einmal")

    def test_groessen_seiten(self):
        """Größenvarianten: heise-Seite passt zur Modellnummer der Größe, kein C69LB, Fernsehergrenze."""
        nummer = {"lg_c6elb": "oled{g}c6elb", "sam_s90h": None, "tcl_c8l": "{g}c8l"}
        for gid in self.GR:
            m, g = gid.rsplit("_", 1)
            url = self.pw.MODELLE[gid]
            self.assertTrue(url.startswith("https://preisvergleich.heise.de/"), gid)
            if nummer[m]:
                self.assertIn(nummer[m].format(g="75" if (m == "tcl_c8l" and g == "77") else g), url, gid)
            self.assertNotIn(gid, self.pw.GRENZEN)
            self.assertIn(gid, self.pw.NAMEN)
            self.assertIn(gid, self.pw.KURZ)
        self.assertFalse([k for k in self.pw.MODELLE if k.startswith("lg_c69lb_")])

    def test_groessen_ohne_meldung(self):
        """Neuer Tiefstpreis bzw. Wunschpreis: Meldung nur für 83/85″, Größenvarianten speichern nur (Vorprüfung B1)."""
        akt = {"gesamt": 900.0, "artikel": 900.0, "versand": 0.0, "haendler": "H", "sterne": "", "lieferung": ""}
        erg = {"zeit": "2026-11-16T06:30:00+01:00", "modelle": {m: {"sicher": dict(akt)} for m in ("lg_c6elb", "lg_c6elb_65")}}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp, "db")
            for m in self.pw.MODELLE:
                (db / "preise").mkdir(parents=True, exist_ok=True)
                (db / "preise" / f"{m}.json").write_text(json.dumps(
                    {"version": 1, "tief": {"gesamt": 1000.0, "datum": "2026-11-15"}}), encoding="utf-8")
            for m in ("lg_c6elb", "lg_c6elb_65"):
                (db / "wunsch").mkdir(exist_ok=True)
                (db / "wunsch" / f"{m}.json").write_text(json.dumps({"version": 1, "preis": 950}), encoding="utf-8")
            erg_ = self.pw.abgleich(erg, str(db), str(Path(tmp, "aus")))
        self.assertTrue(any(t.startswith(self.pw.KURZ["lg_c6elb"] + " ") for t in erg_["treffer"]), erg_["treffer"])
        self.assertFalse([t for t in erg_["treffer"] if self.pw.KURZ["lg_c6elb_65"] in t], erg_["treffer"])
        self.assertTrue(self.pw.ist_groesse("tcl_c8l_77") and not self.pw.ist_groesse("tcl_c8l"))

    def test_429_wird_einmal_wiederholt(self):
        """B-429 (15.11.2026): heise drosselt ab ~19 Abrufen; nach HTTP 429 warten und genau einmal wiederholen."""
        import urllib.error
        fehler429 = urllib.error.HTTPError("https://x", 429, "Too Many Requests", {"Retry-After": "7"}, None)
        aufrufe = []

        def abrufen(url, bis=None):
            self.assertIsNotNone(bis, "abruf_alle übergibt den Termin der Lauffrist")
            aufrufe.append(url)
            if len(aufrufe) == 1:
                raise fehler429
            return "seite"
        ergebnis = {"angebote": 1, "sicher": {"gesamt": 1.0}, "roh": None}
        with mock.patch.dict(self.pw.MODELLE, {"tcl_c8l": "https://x"}, clear=True), \
                mock.patch.object(self.pw, "abrufen", side_effect=abrufen), \
                mock.patch.object(self.pw, "auswerten", return_value=ergebnis), \
                mock.patch.object(self.pw.time, "sleep") as schlaf:
            erg = self.pw.abruf_alle()
        self.assertEqual(len(aufrufe), 2)
        self.assertNotIn("fehler", erg["modelle"]["tcl_c8l"])
        self.assertIn(mock.call(7), schlaf.call_args_list, "Retry-After wird beachtet")
        # zweimal 429: Fehler bleibt stehen, keine Endlosschleife
        with mock.patch.dict(self.pw.MODELLE, {"tcl_c8l": "https://x"}, clear=True), \
                mock.patch.object(self.pw, "abrufen", side_effect=fehler429) as ab, \
                mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle()
        self.assertEqual(ab.call_count, 2)
        self.assertIn("429", erg["modelle"]["tcl_c8l"]["fehler"])

    def test_abruffehler_eigene_meldung(self):
        """Abruffehler (z. B. 429) heißt nicht „kein Angebot“: eigene Zeile in der Laufmeldung (B-429)."""
        erg = {"zeit": "2026-11-16T06:30:00+01:00", "modelle": {
            "lg_c6elb": {"fehler": "HTTPError: HTTP Error 429: Too Many Requests"}, "tcl_c8l": {"angebote": 3, "sicher": None}}}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp, "db")
            (db / "preise").mkdir(parents=True)
            for m in self.pw.MODELLE:
                (db / "preise" / f"{m}.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
            erg_ = self.pw.abgleich(erg, str(db), str(Path(tmp, "aus")), anlegen=True)
            gespeichert = json.loads(Path(tmp, "aus", "wecker_lauf.json").read_text(encoding="utf-8"))["meldung"]
        self.assertEqual(erg_["status"], "fehler")  # kein Modell mit Preis
        # gespeicherte (auf 300 Zeichen begrenzte) Meldung: Abruffehler sichtbar, Rest gekürzt statt verdrängt (B429-02)
        self.assertLessEqual(len(erg_["lauf"]), 300)
        self.assertEqual(gespeichert, erg_["lauf"])
        self.assertTrue(gespeichert.startswith("Abruf fehlgeschlagen, alter Preis bleibt: " + self.pw.KURZ["lg_c6elb"] + " (HTTP 429)."), gespeichert)
        kein = gespeichert.split("Kein Angebot mit belegtem Versand")[1]
        self.assertIn("(23):", kein)
        self.assertIn("weitere.", kein)
        self.assertNotIn(self.pw.KURZ["lg_c6elb"] + ",", kein)

    def test_meldung_viele_abruffehler_gekuerzt(self):
        """B429-02: auch 20 Abruffehler + kein Angebot + Problem bleiben in 300 Zeichen, jeder Teil sichtbar."""
        erg = {"zeit": "2026-11-16T06:30:00+01:00", "modelle": {
            m: {"fehler": "HTTPError: HTTP Error 429: Too Many Requests"} for m in list(self.pw.MODELLE)[:20]}}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp, "db")
            (db / "preise").mkdir(parents=True)
            for m in self.pw.MODELLE:
                (db / "preise" / f"{m}.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
            (db / "preise" / f"{list(self.pw.MODELLE)[-1]}.json").write_text("kaputt", encoding="utf-8")
            erg_ = self.pw.abgleich(erg, str(db), str(Path(tmp, "aus")), anlegen=True)
        t = erg_["lauf"]
        self.assertLessEqual(len(t), 300, t)
        self.assertTrue(t.startswith("Abruf fehlgeschlagen, alter Preis bleibt (20): "), t)
        self.assertIn("Fehler", t.split("(20):")[1])
        self.assertIn("Kein Angebot mit belegtem Versand", t)
        self.assertEqual(erg_["status"], "fehler")  # kein Modell gelesen

    def test_429_grenzen_und_andere_fehler(self):
        """B-429: andere Fehler nicht wiederholen; ungültiges Retry-After → 30 s; Budget und Lauffrist begrenzen."""
        import urllib.error

        def h429(wert):
            return urllib.error.HTTPError("https://x", 429, "Too Many Requests", {"Retry-After": wert} if wert is not None else {}, None)
        for wert in (None, "0", "-5", "121", "Wed, 21 Oct 2026 07:28:00 GMT", "abc"):
            self.assertEqual(self.pw._warte_429(h429(wert)), 30, wert)
        self.assertEqual(self.pw._warte_429(urllib.error.HTTPError("https://x", 429, "x", None, None)), 30)
        self.assertEqual(self.pw._warte_429(h429("120")), 120)
        ein = {"tcl_c8l": "https://x"}
        for fehler in (urllib.error.HTTPError("https://x", 503, "Unavailable", {}, None), TimeoutError("timed out")):
            with mock.patch.dict(self.pw.MODELLE, ein, clear=True), \
                    mock.patch.object(self.pw, "abrufen", side_effect=fehler) as ab, \
                    mock.patch.object(self.pw.time, "sleep"):
                erg = self.pw.abruf_alle()
            self.assertEqual(ab.call_count, 1, fehler)
            self.assertIn("fehler", erg["modelle"]["tcl_c8l"])
        # Wartebudget: 240 s / 120 s je Wiederholung → nur die ersten zwei Modelle werden wiederholt
        drei = {"tcl_c8l": "https://a", "lg_c6elb": "https://b", "sam_s90h": "https://c"}
        with mock.patch.dict(self.pw.MODELLE, drei, clear=True), \
                mock.patch.object(self.pw, "abrufen", side_effect=h429("120")) as ab, \
                mock.patch.object(self.pw.time, "sleep") as schlaf:
            erg = self.pw.abruf_alle()
        self.assertEqual(ab.call_count, 5)
        self.assertEqual(schlaf.call_args_list.count(mock.call(120)), 2)
        self.assertEqual(len(erg["modelle"]), 3)
        # Lauffrist: Uhr springt nach dem ersten Modell auf 400 s → zweites und drittes nicht abgerufen
        uhr = iter([0, 0, 400, 400, 400, 400, 400])
        with mock.patch.dict(self.pw.MODELLE, drei, clear=True), \
                mock.patch.object(self.pw, "abrufen", return_value="seite") as ab, \
                mock.patch.object(self.pw, "auswerten", return_value={"angebote": 1, "sicher": None, "roh": None}), \
                mock.patch.object(self.pw.time, "monotonic", side_effect=lambda: next(uhr)), \
                mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle()
        self.assertEqual(ab.call_count, 1)
        self.assertIn("Lauffrist", erg["modelle"]["lg_c6elb"]["fehler"])
        self.assertIn("Lauffrist", erg["modelle"]["sam_s90h"]["fehler"])
        # Lauffrist verhindert die Wiederholung, wenn Warten + Abruf nicht mehr hineinpassen
        uhr = iter([0, 0, 300, 300])
        with mock.patch.dict(self.pw.MODELLE, ein, clear=True), \
                mock.patch.object(self.pw, "abrufen", side_effect=h429("100")) as ab, \
                mock.patch.object(self.pw.time, "monotonic", side_effect=lambda: next(uhr)), \
                mock.patch.object(self.pw.time, "sleep") as schlaf:
            erg = self.pw.abruf_alle()
        self.assertEqual(ab.call_count, 1)
        self.assertNotIn(mock.call(100), schlaf.call_args_list)

    def test_abruf_endet_am_termin(self):
        """Codex B429-01: eine tröpfelnde Antwort endet am Termin mit TimeoutError; Socket-Timeout ≤ Rest, ≤ 30 s."""
        import itertools

        class Tropf:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read1(self, n=-1):
                return b"x"
        uhr = itertools.count(0, 10)
        with mock.patch.object(self.pw.urllib.request, "urlopen", return_value=Tropf()) as uo, \
                mock.patch.object(self.pw.time, "monotonic", side_effect=lambda: next(uhr)):
            with self.assertRaises(TimeoutError):
                self.pw.abrufen("https://x", bis=25)
        self.assertEqual(uo.call_args.kwargs["timeout"], 25)
        with mock.patch.object(self.pw.urllib.request, "urlopen", return_value=Tropf()) as uo, \
                mock.patch.object(self.pw.time, "monotonic", return_value=0):
            with mock.patch.object(Tropf, "read1", side_effect=[b"<html>", b""]):
                self.assertEqual(self.pw.abrufen("https://x", bis=1000), "<html>")
        self.assertEqual(uo.call_args.kwargs["timeout"], 30)

    def test_blockierender_abruf_endet_mit_lauffrist(self):
        """Codex B429-01 R3: ein Abruf, der in einem einzigen Aufruf hängt (z. B. read() über einen ganzen Block),
        wird von der Lauffrist abgebrochen; der Lauf geht weiter, Fehler aus dem Thread kommen unverändert an."""
        import threading
        import time
        import urllib.error
        frei = threading.Event()
        self.addCleanup(frei.set)

        def haengt(url, bis=None):
            frei.wait(30)
            return "zu spät"
        drei = {"tcl_c8l": "https://a", "lg_c6elb": "https://b"}
        t0 = time.monotonic()
        with mock.patch.dict(self.pw.MODELLE, drei, clear=True), \
                mock.patch.object(self.pw, "LAUF_FRIST", 0.3), mock.patch.object(self.pw, "ABRUF_MAX", 0.1), \
                mock.patch.object(self.pw, "abrufen", side_effect=haengt), \
                mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle()
        self.assertLess(time.monotonic() - t0, 5)
        self.assertIn("abgebrochen", erg["modelle"]["tcl_c8l"]["fehler"])
        self.assertIn("Lauffrist", erg["modelle"]["lg_c6elb"]["fehler"])
        f = urllib.error.HTTPError("https://x", 429, "x", {}, None)
        with self.assertRaises(urllib.error.HTTPError):
            self.pw._mit_frist(mock.Mock(side_effect=f), 5)
        self.assertEqual(self.pw._mit_frist(lambda: "ok", 5), "ok")

    def test_oeffentliche_meldung_behaelt_abruffehler(self):
        """Codex B429-03: 1 × HTTP 429 und 23 Tiefstpreis-Treffer → veröffentlichte Meldung nennt den Abruffehler."""
        import preise_aktualisieren as pa
        text = "Abruf fehlgeschlagen, alter Preis bleibt: Ninja AF500 (HTTP 429). Treffer: x"
        treffer = [f"{self.pw.KURZ[m]} 100 € neuer Tiefstpreis" for m in list(self.pw.MODELLE)[:23]]
        t = pa.oeffentlicher_lauftext(text, treffer + ["LG C6ELB unter Wunschpreis 999 €"], self.pw._kurzliste)
        self.assertLessEqual(len(t), 300, t)
        self.assertTrue(t.startswith("Abruf fehlgeschlagen, alter Preis bleibt: Ninja AF500 (HTTP 429). Treffer (23): "), t)
        self.assertIn("weitere.", t)
        self.assertNotIn("Wunschpreis", t)
        # viele Abruffehler + Kein Angebot + Treffer: alle drei Teile sichtbar, Abruffehler auf 150 Zeichen begrenzt
        lang = ("Abruf fehlgeschlagen, alter Preis bleibt: " + ", ".join(f"{self.pw.KURZ[m]} (HTTP 429)" for m in list(self.pw.MODELLE)[:9])
                + ". Kein Angebot mit belegtem Versand: TCL C8L.")
        t = pa.oeffentlicher_lauftext(lang, treffer[:3], self.pw._kurzliste)
        self.assertLessEqual(len(t), 300, t)
        self.assertIn(" …", t.split("Treffer")[0])
        self.assertIn("Kein Angebot", t)
        self.assertIn("Treffer: " + treffer[0], t)
        # ohne Abruffehler bleibt das bisherige Verhalten: Text, dann Treffer
        self.assertEqual(pa.oeffentlicher_lauftext("Kein Angebot mit belegtem Versand: TCL C8L.", treffer[:1], self.pw._kurzliste),
                         "Kein Angebot mit belegtem Versand: TCL C8L. Treffer: " + treffer[0] + ".")

    def test_groessenknoepfe_44px(self):
        """Größenleiste (Seite: .gr-leiste .segx button 36 px) bekommt bei grobem Zeiger 44 px Tippfläche."""
        css = (WURZEL / "app" / "app.css").read_text(encoding="utf-8")
        grob = css[css.index("@media (pointer: coarse)"):]
        grob = grob[:grob.index("\n}\n")]
        self.assertRegex(grob, r"\.gr-leiste \.segx button \{ min-height: 44px; \}")

    @staticmethod
    def seite(*preise):
        return " ".join('{"raw_price": %s, "merchant_name": "H%d", "merchant_free_shipping": true}' % (p, i)
                        for i, p in enumerate(preise))

    def test_modelle_und_namen(self):
        for m in self.AF:
            self.assertIn(m, self.pw.MODELLE)
            self.assertTrue(self.pw.MODELLE[m].startswith("https://preisvergleich.heise.de/"))
            self.assertIn(m, self.pw.NAMEN)
            self.assertIn(m, self.pw.KURZ)
        self.assertEqual(set(self.pw.NAMEN), set(self.pw.MODELLE))
        self.assertEqual(set(self.pw.KURZ), set(self.pw.MODELLE))

    def test_preisgrenze_je_modell(self):
        t = self.seite(12.0, 79.95, 5000)   # Zubehör 12 €, Fehlwert 5000 €
        af = self.pw.auswerten(t, self.pw.GRENZEN["af_medion_p20"])
        self.assertEqual(af["angebote"], 1)
        self.assertEqual(af["sicher"]["gesamt"], 79.95)
        # Standard (Fernseher) verwirft dasselbe Angebot weiterhin
        self.assertEqual(self.pw.auswerten(t)["angebote"], 1)
        self.assertEqual(self.pw.auswerten(self.seite(79.95))["angebote"], 0)
        self.assertEqual(self.pw.auswerten(self.seite(2000))["angebote"], 1)

    def test_grenzen_exakt_und_abruf_alle(self):
        """Codex R1 B1: alle Air-Fryer-Grenzen exakt (Rand drin, knapp außerhalb draußen) und Übergabe durch abruf_alle()."""
        for m in self.AF:
            self.assertEqual(self.pw.GRENZEN[m], (30, 1000))
            g = self.pw.GRENZEN[m]
            self.assertEqual(self.pw.auswerten(self.seite(29.99, 30, 1000, 1000.01), g)["angebote"], 2)
        self.assertEqual(self.pw.GRENZE_STANDARD, (500, 20000))
        self.assertEqual(self.pw.auswerten(self.seite(499.99, 500, 20000, 20000.01))["angebote"], 2)
        # abruf_alle: Air Fryer mit 150 € gilt, derselbe Wert beim Fernseher nicht; Zubehör 12 € fällt beim Air Fryer weg
        seite = self.seite(12, 150)
        with mock.patch.object(self.pw, "abrufen", return_value=seite), mock.patch.object(self.pw.time, "sleep"),                 mock.patch.object(self.pw, "ABRUF_JE_LAUF", 99):   # Grenzen aller Modelle, Kontingent hier nicht Gegenstand
            erg = self.pw.abruf_alle()
        for m in self.AF:
            self.assertEqual(erg["modelle"][m]["angebote"], 1, m)
            self.assertEqual(erg["modelle"][m]["sicher"]["gesamt"], 150.0, m)
        for m in set(self.pw.MODELLE) - set(self.AF):
            self.assertEqual(erg["modelle"][m]["angebote"], 0, m)

    def test_app_ids_gleich_modelle(self):
        js = (WURZEL / "app" / "app.js").read_text(encoding="utf-8")
        m = re.search(r"const IDS = \[([^\]]*)\];", js)
        self.assertIsNotNone(m)
        self.assertEqual(re.findall(r'"([a-z0-9_]+)"', m.group(1)), list(self.pw.MODELLE))


class Kontingent(unittest.TestCase):
    """heise-Kontingent (Livelauf 15.11.2026: genau 18 Abrufe je Fenster): höchstens ABRUF_JE_LAUF Abrufe je Lauf,
    älteste Preise zuerst, Nachläufe holen nur, was heute noch fehlt."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("pw_k", WURZEL / "werkzeuge" / "preiswecker.py")
        cls.pw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.pw)
        import preise_aktualisieren
        cls.pa = preise_aktualisieren

    ERG = {"angebote": 1, "sicher": {"gesamt": 100.0, "artikel": 100.0, "versand": 0.0, "haendler": "H",
                                      "sterne": "", "lieferung": ""}, "roh": None}

    def test_hoechstens_16_abrufe_rest_verschoben(self):
        self.assertLess(self.pw.ABRUF_JE_LAUF, 18, "Reserve unter dem gemessenen Kontingent")
        ids = list(self.pw.MODELLE)
        with mock.patch.object(self.pw, "abrufen", return_value="seite") as ab,                 mock.patch.object(self.pw, "auswerten", return_value=self.ERG),                 mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle(list(reversed(ids)))
        self.assertEqual(ab.call_count, self.pw.ABRUF_JE_LAUF)
        reihe = list(reversed(ids))
        self.assertEqual([c.args[0] for c in ab.call_args_list], [self.pw.MODELLE[m] for m in reihe[:16]], "Reihenfolge des Aufrufers")
        self.assertTrue(all(erg["modelle"][m].get("verschoben") for m in reihe[16:]))
        # Teilreihe: übrige Modelle gelten als heute schon gelesen, werden nicht abgerufen
        with mock.patch.object(self.pw, "abrufen", return_value="seite") as ab,                 mock.patch.object(self.pw, "auswerten", return_value=self.ERG),                 mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle(ids[:2])
        self.assertEqual(ab.call_count, 2)
        self.assertTrue(all(erg["modelle"][m].get("heute_schon") for m in ids[2:]))
        self.assertEqual(len(erg["modelle"]), len(ids))

    def test_429_meldung_mit_messwerten(self):
        import urllib.error
        f = urllib.error.HTTPError("https://x", 429, "Too Many Requests", {"Retry-After": "300"}, None)
        with mock.patch.dict(self.pw.MODELLE, {"tcl_c8l": "https://x"}, clear=True),                 mock.patch.object(self.pw, "abrufen", side_effect=f), mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle()
        self.assertRegex(erg["modelle"]["tcl_c8l"]["fehler"], r"HTTP Error 429.*\[Retry-After 300, Anfrage 2\]")

    def _abgleich(self, modelle):
        erg = {"zeit": "2026-11-16T07:30:00+01:00", "modelle": modelle}
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp, "db")
            (db / "preise").mkdir(parents=True)
            (db / "wecker").mkdir()
            for m in self.pw.MODELLE:
                (db / "preise" / f"{m}.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
            (db / "wecker" / "lauf.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
            return self.pw.abgleich(erg, str(db), str(Path(tmp, "aus")))

    def test_status_teilweise_bis_alles_da_dann_ok(self):
        ids = list(self.pw.MODELLE)
        erster = {m: dict(self.ERG) for m in ids[:16]} | {m: {"verschoben": True} for m in ids[16:]}
        r = self._abgleich(erster)
        self.assertEqual(r["status"], "teilweise")
        self.assertIn("Folgt im nächsten Lauf", r["lauf"])
        self.assertNotIn("Abruf fehlgeschlagen", r["lauf"])
        self.assertNotIn("Kein Angebot", r["lauf"])
        nachlauf = {m: {"heute_schon": True} for m in ids[:16]} | {m: dict(self.ERG) for m in ids[16:]}
        r = self._abgleich(nachlauf)
        self.assertEqual(r["status"], "ok", r["lauf"])
        self.assertEqual(r["writes"], len(ids) - 16 + 1, "nur nachgeholte Preise und wecker/lauf")

    def test_abrufreihe_aelteste_zuerst_nur_ohne_heutigen_preis(self):
        ids = list(self.pw.MODELLE)
        def doc(z):
            return {"aktuell": {"gesamt": 100.0, "zeit": z}}
        alt = {"preise": {ids[0]: doc("2026-11-16T06:30:00+01:00"), ids[1]: doc("2026-11-15T06:30:00+01:00"),
                          ids[2]: doc("2026-11-14T06:30:00+01:00"), ids[3]: {"aktuell": {"gesamt": None, "zeit": "2026-11-16T06:30:00+01:00"}}}}
        reihe = self.pa.abrufreihe(alt, ids, "2026-11-16")
        self.assertNotIn(ids[0], reihe, "heute schon gelesen")
        self.assertEqual(reihe[:len(ids) - 3], [m for m in ids if m not in ids[:3]], "ohne Preis zuerst, MODELLE-Reihenfolge")
        self.assertEqual(reihe[-2:], [ids[2], ids[1]], "dann älteste zuerst")
        self.assertEqual(self.pa.abrufreihe({"preise": {m: doc("2026-11-16T06:30:00+01:00") for m in ids}}, ids, "2026-11-16"), [])
        self.assertEqual(self.pa.abrufreihe({}, ids, "2026-11-16"), ids)

    def test_heute_schon_ohne_heutigen_preis_ist_fehler(self):
        """Schutz: „heute schon gelesen“ zählt nur, wenn preise.json wirklich einen Preis von heute hat."""
        ids = list(self.pw.MODELLE)
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp, "preise.json")
            ziel.write_text(json.dumps({"preise": {ids[0]: {"name": "x", "aktuell": dict(self.ERG["sicher"], zeit="2026-11-15T06:30:00+01:00")}}}), encoding="utf-8")
            erg = {"zeit": "2026-11-16T07:30:00+01:00", "modelle": {m: {"heute_schon": True} for m in ids}}
            bericht, lauf = self.pa.aktualisiere(self.pw, erg, ziel)
        self.assertEqual(bericht["status"], "fehler")
        self.assertIn("Abruf fehlgeschlagen", lauf["meldung"])

    def test_nachlauf_ohne_offene_modelle_ruft_nichts_ab(self):
        ids = list(self.pw.MODELLE)
        heute = __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds")
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp, "preise.json")
            inhalt = json.dumps({"preise": {m: {"aktuell": {"gesamt": 100.0, "zeit": heute}} for m in ids},
                                 "lauf": {"status": "ok"}})
            ziel.write_text(inhalt, encoding="utf-8")
            meld = Path(tmp, "m.txt")
            r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                                "--ziel", str(ziel), "--meldung", str(meld)], capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('"abgerufen": 0', r.stdout)
            self.assertEqual(ziel.read_text(encoding="utf-8"), inhalt, "preise.json unverändert")
            self.assertEqual(meld.read_text(encoding="utf-8"), "")
            # Livelauf 15.11.2026: alle Preise von heute, aber Status eines früheren Laufs „teilweise“ -> ohne Abruf ok
            akt = dict(self.ERG["sicher"], zeit=heute)
            ziel.write_text(json.dumps({"preise": {m: {"name": "x", "aktuell": akt} for m in ids},
                                        "lauf": {"status": "teilweise", "meldung": "Abruf fehlgeschlagen, alter Preis bleibt: x."}}),
                            encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(WURZEL / "werkzeuge" / "preise_aktualisieren.py"),
                                "--ziel", str(ziel), "--meldung", str(meld)], capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            neu = json.loads(ziel.read_text(encoding="utf-8"))
            self.assertEqual(neu["lauf"]["status"], "ok", neu["lauf"])
            self.assertEqual(neu["lauf"]["meldung"], f"Alle {len(ids)} Preise gelesen.")
            self.assertEqual(json.loads(r.stdout)["modelle"], {m: "heute schon gelesen" for m in ids}, "keine Anfrage")
            self.assertEqual(meld.read_text(encoding="utf-8"), "")

    def test_wiederholung_zaehlt_gegen_kontingent(self):
        """Codex KONT-01: 429-Wiederholungen zählen mit; je Lauf höchstens ABRUF_JE_LAUF HTTP-Anfragen."""
        import urllib.error
        f = urllib.error.HTTPError("https://x", 429, "Too Many Requests", {"Retry-After": "1"}, None)
        aufrufe = []

        def abrufen(url, bis=None):
            aufrufe.append(url)
            if len(aufrufe) == 1:
                raise f
            return "seite"
        ids = list(self.pw.MODELLE)
        with mock.patch.object(self.pw, "abrufen", side_effect=abrufen),                 mock.patch.object(self.pw, "auswerten", return_value=self.ERG), mock.patch.object(self.pw.time, "sleep"):
            erg = self.pw.abruf_alle(ids)
        self.assertEqual(len(aufrufe), self.pw.ABRUF_JE_LAUF)
        self.assertEqual(sum(1 for m in ids if erg["modelle"][m].get("verschoben")), len(ids) - 15)
        # 429 auf der letzten erlaubten Anfrage: keine Wiederholung mehr
        aufrufe.clear()
        with mock.patch.object(self.pw, "abrufen", side_effect=f) as ab, mock.patch.object(self.pw.time, "sleep"),                 mock.patch.object(self.pw, "ABRUF_JE_LAUF", 1):
            erg = self.pw.abruf_alle(ids[:3])
        self.assertEqual(ab.call_count, 1)
        self.assertIn("429", erg["modelle"][ids[0]]["fehler"])

    def test_scheiternde_modelle_blockieren_nicht(self):
        """Codex KONT-02: Abrufversuch wird gespeichert; gerade versuchte Modelle rücken hinter die übrigen."""
        ids = list(self.pw.MODELLE)
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp, "preise.json")
            erg = {"zeit": "2026-11-16T06:30:00+01:00",
                   "modelle": {m: {"angebote": 0, "sicher": None} for m in ids[:16]} | {m: {"verschoben": True} for m in ids[16:]}}
            _, lauf = self.pa.aktualisiere(self.pw, erg, ziel)
            self.assertEqual(sorted(lauf["versuche"]), sorted(ids[:16]))
            alt = self.pa.lies_alt(ziel)
        reihe = self.pa.abrufreihe(alt, ids, "2026-11-16")
        self.assertEqual(reihe[:8], ids[16:], "nie versuchte Modelle zuerst")
        self.assertEqual(sorted(reihe[8:]), sorted(ids[:16]))

    def test_lauffrist_gibt_keinen_versuchszeitpunkt(self):
        """Codex KONT-02 R2: wegen Lauffrist nicht abgerufene Modelle bleiben vorn (kein Versuchszeitpunkt)."""
        ids = list(self.pw.MODELLE)
        uhr = iter([0] + [self.pw.LAUF_FRIST] * 1000)   # Frist sofort erschöpft
        with mock.patch.object(self.pw, "abrufen") as ab, mock.patch.object(self.pw.time, "sleep"),                 mock.patch.object(self.pw.time, "monotonic", side_effect=lambda: next(uhr)):
            erg = self.pw.abruf_alle(ids[:3])
        self.assertEqual(ab.call_count, 0)
        self.assertTrue(all(erg["modelle"][m].get("nicht_versucht") for m in ids[:3]))
        with tempfile.TemporaryDirectory() as tmp:
            erg["zeit"] = "2026-11-16T06:30:00+01:00"
            _, lauf = self.pa.aktualisiere(self.pw, erg, Path(tmp, "preise.json"))
        self.assertEqual(lauf["versuche"], {})
        self.assertTrue(lauf["meldung"].startswith("Abruf fehlgeschlagen"), lauf["meldung"])

    def test_workflow_hat_nachlaeufe(self):
        t = (WURZEL / ".github" / "workflows" / "preise.yml").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(re.findall(r'(?m)^    - cron: "\d+ \d+ \* \* \*"', t)), 3)


if __name__ == "__main__":
    unittest.main()
