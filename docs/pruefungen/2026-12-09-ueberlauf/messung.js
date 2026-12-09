// Messlauf „kein waagrechter Überlauf“ (Codex F3): in der Konsole der lokalen Vorschau (dist/, z. B. http://localhost:8790/)
// einfügen, dann `await ueberlaufLauf([16, 32], [320, 375], true)`. Lädt jede Ansicht in ein iframe, setzt die Wurzelschrift
// und meldet Seitenüberlauf (scrollWidth > clientWidth) sowie Elemente, die über den Inhaltsrand ihres Elternelements ragen.
// sb = true: klassische Bildlaufleiste bleibt sichtbar (Windows), false: ausgeblendet (wie Android).
// Vorher den Service Worker der Vorschau abmelden, sonst misst das iframe einen alten Stand.
async function frisch() {
  for (const r of await navigator.serviceWorker.getRegistrations()) await r.unregister();
  for (const k of await caches.keys()) await caches.delete(k);
}
function messe(hash, w, fs, sb) {
  return new Promise(res => {
    const f = document.createElement("iframe");
    f.style.cssText = `width:${w}px;height:700px;border:0;position:fixed;left:0;top:0;opacity:0.01`;
    f.src = "/index.html?x=" + Date.now() + hash;
    f.onload = () => setTimeout(() => {
      const d = f.contentDocument, W = d.defaultView;
      d.documentElement.style.fontSize = fs + "px";
      if (!sb) d.documentElement.style.scrollbarWidth = "none";
      setTimeout(() => {
        const cw = d.documentElement.clientWidth, sw = d.documentElement.scrollWidth, ragt = [];
        for (const el of d.body.querySelectorAll("*")) {
          const r = el.getBoundingClientRect(); if (!r.width) continue;
          const cs = W.getComputedStyle(el); if (cs.position === "absolute" || cs.position === "fixed") continue;
          const p = el.parentElement; if (!p || p === d.body) continue;
          const pr = p.getBoundingClientRect(), pcs = W.getComputedStyle(p);
          const innen = pr.right - parseFloat(pcs.paddingRight) - parseFloat(pcs.borderRightWidth);
          const name = e => (typeof e.className === "string" ? e.className.split(" ")[0] : e.tagName);
          // gewollt: .rang-eintrag.erste ragt 4 px, der klebende Modellkopf .vgl-modelle 11 px (negative Ränder)
          const gewollt = (el.classList.contains("erste") && Math.round(r.right - innen) === 4) || (el.classList.contains("vgl-modelle") && Math.round(r.right - innen) === 11);
          if (r.right > innen + 2 && pcs.overflowX === "visible" && !/visuell-weg|leiste-lang|leiste-name|pille/.test(el.className) && !gewollt)
            ragt.push(name(el) + ">" + name(p) + ":" + Math.round(r.right - innen));
        }
        f.remove(); res({ hash, w, fs, sb, ueber: sw - cw, ragt: [...new Set(ragt)] });
      }, 400);
    }, 700);
    document.body.appendChild(f);
  });
}
async function ueberlaufLauf(schriften, breiten, sb) {
  await frisch();
  const daten = await fetch("/finder-daten.json").then(r => r.json());
  const fehler = []; let n = 0;
  for (const fs of schriften) for (const w of breiten) {
    const ziele = ["", "#s=methodik"];
    for (const k of daten.kategorien) {
      const v = k.modelle.slice(0, 3).map(m => m.id).join("~");
      ziele.push(`#k=${k.id}&s=budget`, `#k=${k.id}&s=fragen`, `#k=${k.id}&s=ergebnis&v=${v}`);
    }
    for (const h of ziele) { const r = await messe(h, w, fs, sb); n++; if (r.ueber > 1 || r.ragt.length) fehler.push(r); }
  }
  return { ansichten: n, fehler };
}
