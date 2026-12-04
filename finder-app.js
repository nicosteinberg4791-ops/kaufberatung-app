/* App-Hülle der Startseite „Finden & Vergleichen“ (läuft vor finder.js).
   1. Alte Sprungmarken des Ratgebers (#preiswecker, #besitzer, #tv …) führen weiter auf ratgeber.html:
      Der Finder schreibt seinen Zustand immer als „#k=…&…“, also mit „=“. Alles ohne „=“ gehört dem Ratgeber.
   2. Service Worker anmelden, neue Fassung melden („Neu laden“), wie app.js im Ratgeber. */
(function () {
  "use strict";
  function zumRatgeber() {
    try {
      const h = String(location.hash || "");
      // #inhalt ist die eigene Sprungmarke der Seite („Zum Inhalt springen“)
      if (/^#[A-Za-z0-9_-]+$/.test(h) && h !== "#inhalt") { location.replace("ratgeber.html" + h); return true; }
    } catch (e) { /* ohne Adresse: Finder bleibt */ }
    return false;
  }
  if (zumRatgeber()) return;
  // Auch wenn nur der Hash in der offenen Seite wechselt (Link, Benachrichtigung auf dieselbe Seite)
  window.addEventListener("hashchange", zumRatgeber);

  function hinweis(w, setzeGewuenscht) {
    if (document.getElementById("app-neu")) return;
    const k = document.createElement("div");
    k.id = "app-neu"; k.className = "app-hinweis karte"; k.setAttribute("role", "status");
    const t = document.createElement("p"); t.className = "gross"; t.textContent = "Neue Fassung bereit";
    const reihe = document.createElement("div"); reihe.className = "app-hinweis-reihe";
    const ja = document.createElement("button"); ja.type = "button"; ja.className = "knopf haupt"; ja.textContent = "Neu laden";
    ja.addEventListener("click", () => { setzeGewuenscht(); w.postMessage("jetzt"); });
    const nein = document.createElement("button"); nein.type = "button"; nein.className = "knopf neben"; nein.textContent = "Später";
    nein.addEventListener("click", () => k.remove());
    reihe.append(ja, nein); k.append(t, reihe);
    document.body.appendChild(k);
  }

  function swAnmelden() {
    if (!("serviceWorker" in navigator)) return;
    let neuGeladen = false, gewuenscht = false;
    let gesteuert = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (!gesteuert && !gewuenscht) { gesteuert = true; return; }
      if (!neuGeladen) { neuGeladen = true; location.reload(); }
    });
    navigator.serviceWorker.register("sw.js").then(reg => {
      const melde = w => hinweis(w, () => { gewuenscht = true; });
      if (reg.waiting && navigator.serviceWorker.controller) melde(reg.waiting);
      reg.addEventListener("updatefound", () => {
        const w = reg.installing;
        if (w) w.addEventListener("statechange", () => { if (w.state === "installed" && navigator.serviceWorker.controller) melde(w); });
      });
      document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") reg.update().catch(() => {}); });
    }).catch(e => console.warn("Service Worker nicht angemeldet:", e && e.message));
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", swAnmelden); else swAnmelden();
})();

/* 3. Hintergrund „Nebel“ wie im Ratgeber (Look-Angleichung 01.12.2026): gleiche Logik wie dort (ratgeber.html, Skript
   „Hintergrund Nebel“, V29). Nur im dunklen Thema, fest hinter dem Inhalt: Türkis unten links, Lila oben rechts, kaum
   sichtbare stehende Sterne. Beim Laden gleitet der Nebel einmal 1,6 s ausklingend in die Ruhelage, dann steht er;
   bei „Bewegung reduzieren“ sofort die Ruhelage. Verdeckter Tab bricht das Gleiten ab.
   Stufe 2 (03.12.2026, Codex F04/F05 aus der Finder-Look-Prüfung): Canvas-Elemente und 2D-Kontexte entstehen erst beim
   ersten sichtbaren Zeichnen (dunkel, Tab sichtbar), hell gibt es keinen Canvas; vor jedem Zeichnen werden Fenstergröße
   und Pixeldichte geprüft, eine reine Änderung der Pixeldichte (anderer Bildschirm, Zoom) zeichnet neu. */
(function () {
  "use strict";
  let begonnen = false;
  function himmel() {
    if (begonnen || document.getElementById("himmel")) return;
    begonnen = true;
    const T = [63, 224, 214], L = [157, 116, 255], W = [220, 232, 250];
    const rgba = (f, a) => "rgba(" + f[0] + "," + f[1] + "," + f[2] + "," + a + ")";
    const mqDunkel = matchMedia("(prefers-color-scheme: dark)");
    const mqRuhig = matchMedia("(prefers-reduced-motion: reduce)");
    const NS = 4;   // Nebel in viertel Auflösung, beim Hochskalieren geglättet
    let c = null, g = null, neb = null, gn = null, ohneCanvas = false;
    let w = 0, h = 0, d = 0, sterne = [], mqDichte = null;
    // F04: erst hier entstehen Canvas und Kontexte; scheitert es einmal, bleibt die Seite ohne Himmel (schwarz)
    function bereit() {
      if (g) return true;
      if (ohneCanvas) return false;
      c = document.createElement("canvas");
      c.id = "himmel"; c.className = "himmel"; c.setAttribute("aria-hidden", "true");
      neb = document.createElement("canvas");
      g = c.getContext ? c.getContext("2d") : null;
      gn = neb.getContext ? neb.getContext("2d") : null;
      if (!g || !gn) { ohneCanvas = true; g = null; return false; }
      document.body.insertBefore(c, document.body.firstChild);
      return true;
    }
    const dichte = () => Math.min(2, devicePixelRatio || 1);
    function zufall(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }
    function groesse() {
      w = innerWidth; h = innerHeight; d = dichte();
      c.width = Math.round(w * d); c.height = Math.round(h * d);
      neb.width = Math.max(1, Math.round(w / NS)); neb.height = Math.max(1, Math.round(h / NS));
      const z = zufall(7), n = Math.round(40 * Math.pow(Math.max(1, (w * h) / (340 * 700)), .5));
      sterne = Array.from({ length: n }, () => ({ x: z() * w, y: z() * h, r: .3 + z() * .8, f: .3 + z() * .7 }));
      dichteBeobachten();
    }
    // F05: reine Änderung der Pixeldichte löst kein resize aus; die Abfrage auf die aktuelle Dichte meldet den Wechsel.
    // Bei jedem Wechsel neu stellen, auch wenn die begrenzte Puffergröße gleich bleibt (3 → 2,5 → 1,5; Codex D38-05)
    function dichteGeaendert() { dichteBeobachten(); nachzeichnen(); }
    function dichteBeobachten() {
      if (mqDichte && mqDichte.removeEventListener) mqDichte.removeEventListener("change", dichteGeaendert);
      try { mqDichte = matchMedia("(resolution: " + (devicePixelRatio || 1) + "dppx)"); } catch (e) { mqDichte = null; }
      if (mqDichte && mqDichte.addEventListener) mqDichte.addEventListener("change", dichteGeaendert);
    }
    // F05: vor jedem Zeichnen; kleine Höhenänderungen (Adressleiste am Handy) bauen den Puffer nicht neu auf
    function groessePruefen() {
      if (d && d === dichte() && innerWidth === w && Math.abs(innerHeight - h) <= 150) return;
      groesse();
    }
    function fleck(k, x, y, r, f, a) {
      const v = k.createRadialGradient(x, y, 0, x, y, r);
      v.addColorStop(0, rgba(f, a)); v.addColorStop(1, rgba(f, 0));
      k.fillStyle = v; k.fillRect(0, 0, w, h);
    }
    function zeichne(t) {
      if (!bereit()) return;
      groessePruefen();
      const s = 1 / NS;
      gn.setTransform(s, 0, 0, s, 0, 0);
      gn.fillStyle = "#000"; gn.fillRect(0, 0, w, h);
      const b = Math.max(Math.min(w, h * .6), w * .45);
      fleck(gn, w * (.15 + .08 * Math.sin(t / 23)), h * (.82 + .04 * Math.cos(t / 29)), b, T, .16 + .04 * Math.sin(t / 11));
      fleck(gn, w * (.9 + .07 * Math.cos(t / 31)), h * (.35 + .06 * Math.sin(t / 37)), b * .95, L, .18 + .04 * Math.cos(t / 13));
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
      g.drawImage(neb, 0, 0, c.width, c.height);
      g.setTransform(d, 0, 0, d, 0, 0);
      for (const st of sterne) { g.fillStyle = rgba(W, .25 * st.f); g.fillRect(st.x, st.y, st.r, st.r); }
    }
    const RUHE = 20, VON = 8, DAUER = 1600;
    const aus = x => 1 - Math.pow(1 - x, 3);
    let start = 0, letzt = 0, lauf = 0, gelaufen = false;
    const aktiv = () => mqDunkel.matches && !document.hidden;
    function bild(jetzt) {
      lauf = 0;
      if (!aktiv()) { ruhe(); return; }
      if (!start) start = jetzt;
      const x = Math.min(1, (jetzt - start) / DAUER);
      if (x >= 1) { zeichne(RUHE); return; }
      lauf = requestAnimationFrame(bild);
      if (jetzt - letzt < 33) return;   // rund 30 Bilder pro Sekunde
      letzt = jetzt;
      zeichne(VON + (RUHE - VON) * aus(x));
    }
    function ruhe() { cancelAnimationFrame(lauf); lauf = 0; gelaufen = true; if (aktiv()) zeichne(RUHE); }
    function steuere() {
      if (lauf && aktiv() && !mqRuhig.matches) return;
      if (!gelaufen && aktiv() && !mqRuhig.matches) { gelaufen = true; start = 0; letzt = 0; lauf = requestAnimationFrame(bild); return; }
      ruhe();
    }
    // stehender Himmel: nach Größen- oder Dichtewechsel einmal neu zeichnen (zeichne prüft selbst, ob der Puffer passt);
    // während des Gleitens prüft jedes Bild ohnehin
    function nachzeichnen() { if (aktiv() && !lauf) zeichne(RUHE); }
    let rz = 0;
    addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(nachzeichnen, 150); });
    document.addEventListener("visibilitychange", steuere);
    [mqDunkel, mqRuhig].forEach(m => m.addEventListener ? m.addEventListener("change", steuere) : m.addListener(steuere));
    steuere();
  }
  // Höhe der Glasleiste messen: bei großer Schrift bricht sie um; mit festen 52 px läge der klebende Vergleichskopf
  // darunter und Sprungziele unter der Leiste (Codex F03, 02.12.2026). Ohne ResizeObserver bleibt der CSS-Wert.
  function leisteMessen() {
    const l = document.querySelector(".leiste-band");
    if (!l || typeof ResizeObserver !== "function") return;
    const setze = () => document.documentElement.style.setProperty("--leiste-h", Math.ceil(l.getBoundingClientRect().height) + "px");
    new ResizeObserver(setze).observe(l, { box: "border-box" });   // auch Rand (Kontrastmodus) zählt
    setze();
  }
  function start() {
    try { leisteMessen(); } catch (e) { /* CSS-Wert bleibt */ }
    try { himmel(); } catch (e) { /* ohne Himmel bleibt die Seite schwarz */ }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
