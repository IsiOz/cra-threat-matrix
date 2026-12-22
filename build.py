#!/usr/bin/env python3
"""Baut die statische Seite der CRA Threat Matrix nach docs/.

Nur Python-Standardbibliothek. Aufruf:  python3 build.py
Datenquelle: data/matrix.json  ·  Ausgabe: docs/ (für GitHub Pages)
"""
import csv, hashlib, html, io, json, pathlib, shutil, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent
D = json.loads((ROOT / "data" / "matrix.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs"

M = D["meta"]
SITE = M["site_url"].rstrip("/") + "/"
TAC = {t["id"]: t for t in D["tactics"]}
CRA = {c["id"]: c for c in D["cra"]}
COMP = {c["id"]: c["name"] for c in D["components"]}
TECH = D["techniques"]
TBY = {t["id"]: t for t in TECH}
I42, I41, ATT, EMB, CWE = D["iec62443_4_2"], D["iec62443_4_1"], D["attack_ics"], D["emb3d"], D["cwe"]
UPDATED = M["updated"]
UPDATED_DE = ".".join(reversed(UPDATED.split("-")))
PREVIEW = "--preview" in sys.argv
def _v(name):
    return hashlib.sha256((pathlib.Path(__file__).parent / "assets" / name).read_bytes()).hexdigest()[:10]
V = {n: _v(n) for n in ("style.css", "app.js", "profile.js")}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'; upgrade-insecure-requests")


def e(s):
    return html.escape(str(s), quote=True)


def attack_url(i):
    base, _, sub = i.partition(".")
    return f"https://attack.mitre.org/techniques/{base}/" + (f"{sub}/" if sub else "")


def emb3d_url(i):
    return f"https://emb3d.mitre.org/threats/{i}.html"


def cwe_url(i):
    return f"https://cwe.mitre.org/data/definitions/{i.split('-')[1]}.html"


def req_slug(cid):
    return cid.lower().replace(".", "-")


def tech_path(t):
    return f"t/{t['slug']}.html"


def req_path(cid):
    return f"anforderung/{req_slug(cid)}.html"


def kurz(satz, *zusatz, n=155):
    """Beschreibung für Suchergebnisse: Satz plus Zusatz, solange beides passt. Sonst an einer Wortgrenze gekürzt."""
    for z in (*zusatz, ""):
        if len(t := f"{satz} {z}".strip()) <= n:
            return t
    return satz[:n - 1].rsplit(" ", 1)[0].rstrip(" ,;:–") + "…"


def titel(name, *enden, n=62):
    return next((name + x for x in enden if len(name + x) <= n), name)


def ext(url, label):
    return f'<a href="{e(url)}" rel="noopener">{e(label)}</a>'


# ------------------------------------------------------------------ Layout
def head(title, desc, path, rel, jsonld=None, search=None, og_title=None, noindex=False):
    canon = SITE + ("" if path == "index.html" else path)
    csp = "" if PREVIEW else f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
    robots = '<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{e(canon)}">\n<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">'
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    sm = f'<meta name="claude:search" content="{e(search)}">' if search else ""
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
{csp}
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{e(title)}</title>
{sm}
<meta name="description" content="{e(desc)}">
{robots}
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="CRA Threat Matrix · CYKEN">
<meta property="og:title" content="{e(og_title or title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
<meta property="og:image" content="{e(SITE)}assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F6F2">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{rel}assets/fonts/ibm-plex-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{rel}assets/style.css?v={V['style.css']}">
{ld}
</head>
<body>
<a class="skip" href="#main">Zum Inhalt springen</a>
<header class="top">
 <div class="in">
  <div class="brand"><a class="logo" href="https://cyken.de/" rel="noopener"><img src="{rel}assets/cyken-logo.png" alt="CYKEN – zur Unternehmensseite" width="141" height="32"></a><a class="prod" href="{rel}index.html">CRA Threat Matrix</a></div>
  <nav class="nav" aria-label="Hauptnavigation">
   <a href="{rel}index.html#profil">Produkt-Check</a>
   <a href="{rel}index.html#matrix">Matrix</a>
   <a href="{rel}index.html#ketten">Angriffsketten</a>
   <a href="{rel}index.html#cra">CRA-Anforderungen</a>
   <a href="{rel}index.html#methode">Methode</a>
  </nav>
  <a class="btn btn-cta" href="{e(M['booking_url'])}" rel="noopener">Erstgespräch buchen</a>
 </div>
</header>
"""


def cta_band():
    return f"""<section class="band ctaband" aria-labelledby="cta-h">
 <div class="in ctagrid">
  <div>
   <h2 id="cta-h">Test first. Launch safe.</h2>
   <p>Wir prüfen Ihr Produkt gegen diese Matrix – mit Pentest, Firmware- und Hardware-Analyse. Sie erhalten Befunde, Maßnahmen und Nachweise für die technische Dokumentation nach CRA.</p>
  </div>
  <div class="ctaact">
   <a class="btn btn-cta btn-lg" href="{e(M['booking_url'])}" rel="noopener">Erstgespräch buchen</a>
   <p class="mail">oder per E-Mail: <a href="mailto:{e(M['contact'])}">{e(M['contact'])}</a></p>
  </div>
 </div>
</section>"""


def foot(rel, with_js=True):
    js = (f'<script src="{rel}assets/profile.js?v={V["profile.js"]}" defer></script>\n<script src="{rel}assets/app.js?v={V["app.js"]}" defer></script>') if with_js else ""
    return f"""<footer class="foot">
 <div class="in ftr">
  <div>
   <a class="flogo" href="https://cyken.de/" rel="noopener"><img src="{rel}assets/cyken-logo.png" alt="CYKEN" width="115" height="26" loading="lazy"></a>
   <address>CYKEN GmbH<br>Bilker Straße 29a<br>40221 Düsseldorf<br><a href="mailto:{e(M['contact'])}">{e(M['contact'])}</a></address>
  </div>
  <div>
   <p class="fh">CRA Threat Matrix</p>
   <p>Version {e(M['version'])} · Stand {UPDATED_DE}<br>Daten: <a href="{e(M['license_data_url'])}" rel="license">{e(M['license_data'])}</a> · Code: {e(M['license_code'])}<br>Keine Cookies, kein Tracking, keine externen Ressourcen.</p>
  </div>
  <nav aria-label="Rechtliches und Links">
   <a href="{rel}cra-risikobewertung.html">CRA-Risikobewertung: Vorlage</a>
   <a href="https://cyken.de/cyberangriffe/">Aktuelle Cyberangriffe</a>
   <a href="{e(M['impressum_url'])}">Impressum</a>
   <a href="{e(M['privacy_url'])}">Datenschutz</a>
   <a href="{e(M['repo_url'])}" rel="noopener">Quellcode auf GitHub</a>
   <a href="https://cyken.de/">cyken.de</a>
  </nav>
  <p class="legal">© 2026 CYKEN GmbH. Test first. Launch safe. · ATT&amp;CK® ist eine eingetragene Marke und EMB3D™ eine Marke der MITRE Corporation. Unabhängiges Projekt, nicht mit MITRE, ISA oder IEC verbunden. Keine Rechtsberatung.</p>
 </div>
</footer>
{js}
</body>
</html>
"""


# ------------------------------------------------------------------ Technik-Artikel
def ref_list(items, names, urlf=None, prefix=""):
    lis = []
    for i in items:
        label = f'<span class="code">{e(prefix + i)}</span>'
        if urlf:
            label = f'<a class="code" href="{e(urlf(i))}" rel="noopener">{e(prefix + i)}</a>'
        lis.append(f"<li>{label} {e(names[i])}</li>")
    return "<ul>" + "".join(lis) + "</ul>"


def tech_article(t, rel):
    tac = TAC[t["tactic"]]
    tags = "".join(f"<li>{e(COMP[c])}</li>" for c in t["comps"])
    tags += f'<li class="acc">Zugang: {e(t["access"])}</li><li class="eff">Angriffsaufwand: {e(t["effort"])}</li>'
    ex = ""
    if t["examples"]:
        lis = []
        for x in t["examples"]:
            src = f' {ext(x["url"], "Quelle")}' if x.get("url") else ""
            lis.append(f"<li>{e(x['t'])}{src}</li>")
        ex = f'<section><h2>Aus der Praxis</h2><ul class="ex">{"".join(lis)}</ul></section>'
    cra = "".join(
        f'<li><a class="chip" href="{rel}{req_path(c)}">{e(c)}</a> <span><b>{e(CRA[c]["short"])}</b> – {e(CRA[c]["plain"])}</span></li>'
        for c in t["cra"])
    note = f'<p class="note">{e(t["note"])}</p>' if t.get("note") else ""
    mit = "".join(f"<li>{e(m)}</li>" for m in t["mit"])
    tests = "".join(f"<li>{e(m)}</li>" for m in t["tests"])
    refs = f'<dt>IEC 62443-4-2</dt><dd>{ref_list(t["iec"], I42)}</dd>'
    if t["iec41"]:
        refs += f'<dt>IEC 62443-4-1</dt><dd>{ref_list(t["iec41"], I41)}</dd>'
    if t["attack"]:
        refs += f'<dt>MITRE ATT&amp;CK® for ICS</dt><dd>{ref_list(t["attack"], ATT, attack_url)}</dd>'
    if t["emb3d"]:
        refs += f'<dt>MITRE EMB3D™</dt><dd>{ref_list(t["emb3d"], EMB, emb3d_url)}</dd>'
    if t["cwe"]:
        refs += f'<dt>CWE</dt><dd>{ref_list(t["cwe"], CWE, cwe_url)}</dd>'
    return f"""<article class="tech" data-id="{e(t['id'])}">
 <header class="thead">
  <p class="tmeta"><span class="tid">{e(t['id'])}</span><span>{e(tac['name'])}</span></p>
  <h1 class="tname" id="h-{e(t['slug'])}">{e(t['name'])}</h1>
  <p class="ten" lang="en">{e(t['en'])}</p>
  <ul class="tags">{tags}</ul>
 </header>
 <p class="sum">{e(t['summary'])}</p>
 <section><h2>So läuft der Angriff</h2><p>{e(t['how'])}</p></section>
 {ex}
 <section><h2>Anforderungen aus CRA Anhang I</h2><ul class="cra">{cra}</ul>{note}</section>
 <section><h2>Gegenmaßnahmen im Design</h2><ul class="dots">{mit}</ul></section>
 <section class="proof"><h2>Nachweis: So wird getestet</h2><ul class="dots">{tests}</ul>
  <p class="proofcta"><a class="btn btn-cta" href="{e(M['booking_url'])}" rel="noopener">Diesen Nachweis anfragen</a></p>
 </section>
 <section><h2>Normen und Referenzen</h2><dl class="refs">{refs}</dl></section>
</article>"""


# ------------------------------------------------------------------ Produkt-Check
P = D["profile"]
LVNAME = {lv["id"]: lv["name"] for lv in P["levels"]}


def profile_json():
    data = {"v": M["version"], "site": SITE, "book": M["booking_url"], "mail": M["contact"],
            "tac": [{"id": x["id"], "n": x["name"]} for x in D["tactics"]],
            "cra": [{"id": c["id"], "s": c["short"], "ev": c["evidence"], "part": c["part"], "slug": req_slug(c["id"])} for c in D["cra"]],
            "P": P,
            "T": [{"id": t["id"], "n": t["name"], "ta": t["tactic"], "acc": t["access"], "eff": t["effort"], "r": t["rule"],
                   "cra": t["cra"], "iec": t["iec"], "mit": t["mit"], "tests": t["tests"], "s": t["slug"]} for t in TECH]}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def evaluate_py(sel):
    def match(expr):
        if not expr.strip():
            return True
        for alt in expr.split(";"):
            if all(any(c.strip() in sel for c in g.split("|")) for g in alt.split("&")):
                return True
        return False
    reach = next((c for c in ("ot", "it", "inet") if c in sel), "it")
    out = {}
    for t in TECH:
        r = t["rule"]
        ok = match(r["when"]) and not (r["not"] and any(c in sel for c in r["not"].split("|")))
        if not ok:
            out[t["id"]] = None
            continue
        ex = P["exposure"][t["access"]]
        e_ = ex if isinstance(ex, int) else (ex[reach] if t["access"] == "Netzwerk" else (ex["pub"] if "pub" in sel else ex[""]))
        if r["adj"]:
            e_ = min(e_, 2)
        w = max(1, min(3, e_ + P["effort"][t["effort"]]))
        if r["pre"]:
            w = max(1, w - 1)
        if r["inv"]:
            w = 1 if r["inv"] in sel else 3
        w = max(w, r["wmin"])
        a = r["imp"]
        if r["proc"] and "ctrl" not in sel:
            a = max(1, a - 1)
        out[t["id"]] = next(lv["id"] for lv in P["levels"] if w * a >= lv["min"])
    return out


def hero_art():
    lv = evaluate_py({"sps", *P["presets"]["sps"]})
    W, H, G = 30, 18, 6
    rects = []
    for ci, ta in enumerate(D["tactics"]):
        ts = [t for t in TECH if t["tactic"] == ta["id"]]
        rects.append(f'<rect class="tk" x="{ci * (W + G)}" y="0" width="{W}" height="3"/>')
        for ri, t in enumerate(ts):
            cls = f'lv-{lv[t["id"]]}' if lv[t["id"]] else "na"
            rects.append(f'<rect class="{cls}" x="{ci * (W + G)}" y="{12 + ri * (H + G)}" width="{W}" height="{H}" rx="4"/>')
    vw = 12 * (W + G) - G
    vh = 12 + max(sum(1 for t in TECH if t["tactic"] == ta["id"]) for ta in D["tactics"]) * (H + G) - G
    return (f'<svg class="fpart" viewBox="0 0 {vw} {vh}" role="img" aria-label="Beispiel: Bedrohungsbild einer Steuerung, '
            f'jedes Feld ist eine Angriffstechnik, gefärbt nach Risiko">{"".join(rects)}</svg>')


def opt_input(code, name, kind):
    o = P["opts"][code]
    return (f'<label class="opt"><input type="{kind}" name="{name}" value="{code}">'
            f'<span>{e(o["label"])}</span></label>')


def profile_section():
    g = {x["id"]: x for x in P["groups"]}
    types = "".join(opt_input(c, "p-type", "radio") for c in g["type"]["opts"])
    reach = "".join(opt_input(c, "p-reach", "radio") for c in g["reach"]["opts"])
    def multi(gid):
        return "".join(opt_input(c, f"p-{c}", "checkbox") for c in g[gid]["opts"])
    n = len(TECH)
    return f"""<section id="profil" class="band alt pband" aria-labelledby="p-h">
 <div class="in">
  <div class="sechead"><p class="kick">01 · Prüfen</p><h2 id="p-h">Ihr Produkt in einer Minute bewertet.</h2></div>
  <ol class="process">
   <li class="step"><span class="sn" aria-hidden="true">01</span><h3>Produkt wählen</h3><p>Produktart anklicken. Die Annahmen passen Sie bei Bedarf an.</p></li>
   <li class="step"><span class="sn" aria-hidden="true">02</span><h3>Risiken sehen</h3><p>Die Matrix zeigt, welche der {n} Angriffe Ihr Produkt treffen – priorisiert.</p></li>
   <li class="step"><span class="sn" aria-hidden="true">03</span><h3>Ergebnis mitnehmen</h3><p>Bericht als PDF und Risikoregister als CSV – Ihr Entwurf für Art. 13 CRA.</p></li>
  </ol>
  <p class="pstart" id="p-start">Womit fangen wir an?</p>
  <fieldset class="pq ptype" aria-describedby="p-start"><legend class="sr">Produktart</legend>{types}</fieldset>
  <p class="passume" id="p-assume" hidden></p>
  <details class="pmore" id="pmore">
   <summary>Profil verfeinern: Erreichbarkeit, Schnittstellen, Funktionen, Technik</summary>
   <div class="pgroups">
    <fieldset class="pq"><legend>{e(g['reach']['label'])}</legend><p class="phint">{e(g['reach']['hint'])}</p>{reach}</fieldset>
    <fieldset class="pq"><legend>{e(g['if']['label'])}</legend>{multi('if')}</fieldset>
    <fieldset class="pq"><legend>{e(g['fn']['label'])}</legend>{multi('fn')}</fieldset>
    <fieldset class="pq"><legend>{e(g['tech']['label'])}</legend>{multi('tech')}</fieldset>
    <label class="pname"><span>Produktname für den Bericht (optional)</span>
     <input id="p-name" type="text" maxlength="60" autocomplete="off" placeholder="z. B. Steuerung X200"></label>
   </div>
  </details>
  <div class="pres" id="pres">
   <div class="pempty" id="p-empty">
    <p><b>Hier erscheint Ihr Ergebnis:</b> Zahl der Treffer, die wichtigsten Risiken, Bericht und Risikoregister.</p>
    <div class="pdist ghost" aria-hidden="true"><span class="seg lv-k"></span><span class="seg lv-h"></span><span class="seg lv-m"></span><span class="seg lv-n"></span></div>
   </div>
   <div class="pout" id="p-out" hidden>
    <div class="pkpi">
     <p class="pbig"><b id="p-n">0</b><span>von {n} Techniken treffen Ihr Produkt</span></p>
     <div class="pdist" id="p-dist" role="img" aria-label="Verteilung nach Risiko"></div>
     <ul class="plegend" id="p-legend"></ul>
     <p class="mfp-h">Ihr Bedrohungsbild über die zwölf Taktiken</p>
     <div class="mfp" id="p-fp" aria-hidden="true"></div>
    </div>
    <div class="ptop"><h3>Zuerst angehen</h3><ol id="p-top"></ol></div>
    <div class="pside">
     <h3>Am stärksten gefordert</h3><ul class="pcra" id="p-cra"></ul>
     <div class="pact">
      <a class="btn btn-cta" id="p-report" href="profil.html">Bericht öffnen</a>
      <button type="button" class="btn btn-line" id="p-csv">Risikoregister (CSV)</button>
      <button type="button" class="lnk" id="p-link">Link kopieren</button>
      <button type="button" class="lnk" id="p-reset">Zurücksetzen</button>
     </div>
    </div>
   </div>
   <p class="sr" id="p-live" aria-live="polite"></p>
  </div>
  <p class="pnote">Die Priorität ist ein Vorschlag aus Erreichbarkeit, Angriffsaufwand und Auswirkung – <a href="#modell">so rechnen wir</a>. Sie ersetzt nicht Ihre Risikobewertung.</p>
 </div>
</section>"""


def model_html():
    ex = P["exposure"]
    return f"""<div class="model" id="modell">
   <h3>So entsteht die Priorität</h3>
   <p>Der Produkt-Check wählt die Techniken aus, die zu den Merkmalen Ihres Produkts passen. Jede passende Technik erhält einen Vorschlag nach dem Schema <b>Risiko = Wahrscheinlichkeit × Auswirkung</b>, beide auf einer Skala von 1 bis 3.</p>
   <ul class="dots">
    <li><b>Wahrscheinlichkeit</b>: Erreichbarkeit über das Netz – Maschinennetz {ex['Netzwerk']['ot']}, Firmennetz {ex['Netzwerk']['it']}, Internet {ex['Netzwerk']['inet']}; Funk {ex['Funk']}; physischer Zugang {ex['Physisch']['']}, für Fremde erreichbar {ex['Physisch']['pub']}; Lieferkette {ex['Lieferkette']}. Geringer Angriffsaufwand +1, hoher −1. Techniken, die schon Zugriff voraussetzen, −1.</li>
    <li><b>Auswirkung</b>: aus der Technik (1 bis 3). Wirkt eine Technik auf den Prozess und steuert Ihr Produkt keinen Prozess, −1.</li>
    <li><b>Stufen</b>: 9 kritisch · 6 hoch · 3–4 mittel · 1–2 niedrig. Angriffe auf Schutzfunktionen haben mindestens die Wahrscheinlichkeit 2.</li>
   </ul>
   <p>Die Regeln je Technik stehen offen in <a href="data/matrix.json">matrix.json</a> (Feld <span class="code">rule</span>). Das Ergebnis ist ein Startpunkt für Ihre Risikobewertung nach Art. 13 CRA, nicht ihr Ersatz.</p>
  </div>"""


# ------------------------------------------------------------------ Seiten
def write(path, text):
    p = OUT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def org():
    return {"@type": "Organization", "@id": "https://cyken.de/#organisation", "name": M["publisher"], "url": "https://cyken.de/"}


def build_tech_pages():
    order = []
    for ta in D["tactics"]:
        order += [t for t in TECH if t["tactic"] == ta["id"]]
    for i, t in enumerate(order):
        rel = "../"
        tac = TAC[t["tactic"]]
        prev_t = order[i - 1] if i > 0 else None
        next_t = order[i + 1] if i + 1 < len(order) else None
        pn = '<nav class="pn" aria-label="Weitere Techniken">'
        pn += f'<a href="{rel}{tech_path(prev_t)}">← {e(prev_t["id"])} {e(prev_t["name"])}</a>' if prev_t else "<span></span>"
        pn += f'<a href="{rel}{tech_path(next_t)}">{e(next_t["id"])} {e(next_t["name"])} →</a>' if next_t else "<span></span>"
        pn += "</nav>"
        title = titel(t["name"], " | CRA Threat Matrix", " | CYKEN")
        desc = kurz(t["summary"], "Mit CRA-Bezug, Gegenmaßnahmen und Test.", "Mit Gegenmaßnahmen und Test.")
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "TechArticle", "headline": f"{t['name']} ({t['id']})", "description": t["summary"],
             "inLanguage": "de", "dateModified": UPDATED, "author": org(), "publisher": org(),
             "url": SITE + tech_path(t), "isPartOf": {"@type": "WebSite", "name": "CRA Threat Matrix", "url": SITE},
             "keywords": ", ".join(["Cyber Resilience Act", "IEC 62443", t["en"]] + t["attack"] + t["emb3d"])},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "CRA Threat Matrix", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": tac["name"], "item": SITE + "#matrix"},
                {"@type": "ListItem", "position": 3, "name": t["name"], "item": SITE + tech_path(t)}]}]}
        body = f"""<main id="main" class="band page">
 <div class="in narrow">
  <nav class="crumbs" aria-label="Brotkrumen"><a href="{rel}index.html#matrix">Matrix</a> › <span>{e(tac['name'])}</span></nav>
  {tech_article(t, rel)}
  <p class="share"><button type="button" class="lnk" data-copy="{e(SITE + tech_path(t))}">Link kopieren</button> · <a href="{rel}index.html#{e(t['slug'])}">In der Matrix zeigen</a></p>
  {pn}
 </div>
</main>
{cta_band()}"""
        write(tech_path(t), head(title, desc, tech_path(t), rel, ld) + body + foot(rel))


def build_req_pages():
    for c in D["cra"]:
        rel = "../"
        ts = [t for t in TECH if c["id"] in t["cra"]]
        iec = Counter(i for t in ts for i in t["iec"]).most_common(6)
        lis = "".join(
            f'<li><a href="{rel}{tech_path(t)}"><span class="tid">{e(t["id"])}</span> {e(t["name"])}</a>'
            f'<span class="ttac">{e(TAC[t["tactic"]]["name"])}</span><p>{e(t["summary"])}</p></li>' for t in ts)
        iecl = "".join(f'<li><span class="code">{e(i)}</span> {e(I42[i])}</li>' for i, _ in iec)
        title = titel(f"CRA {c['id']}: {c['short']}", " | CRA Threat Matrix", " | CYKEN")
        desc = kurz(c["plain"], f"{len(ts)} Angriffe, gegen die diese CRA-Anforderung schützt, mit Test.", f"Schützt gegen {len(ts)} Angriffe.")
        ld = {"@context": "https://schema.org", "@type": "TechArticle", "headline": f"{c['ref']}: {c['short']}",
              "description": c["plain"], "inLanguage": "de", "dateModified": UPDATED, "author": org(), "publisher": org(),
              "url": SITE + req_path(c["id"])}
        body = f"""<main id="main" class="band page">
 <div class="in narrow">
  <nav class="crumbs" aria-label="Brotkrumen"><a href="{rel}index.html#cra">CRA-Anforderungen</a> › <span>{e(c['id'])}</span></nav>
  <article class="req">
   <p class="tmeta"><span class="chip">{e(c['id'])}</span><span>CRA {e(c['ref'])}</span></p>
   <h1>{e(c['short'])}</h1>
   <p class="sum">{e(c['plain'])}</p>
   <section><h2>Was ein Prüfer sehen will</h2><p>{e(c['evidence'])}</p></section>
   <section><h2>Angriffe, gegen die diese Anforderung schützt ({len(ts)})</h2><ul class="tlist">{lis}</ul></section>
   <section><h2>Häufige Controls aus IEC 62443-4-2</h2><ul class="dots">{iecl}</ul></section>
   <p class="note">Sinngemäße Zusammenfassung, kein Gesetzestext. Verbindlich ist die Verordnung (EU) 2024/2847: {ext(M['cra_url'], 'Volltext auf EUR-Lex')}.</p>
  </article>
 </div>
</main>
{cta_band()}"""
        write(req_path(c["id"]), head(title, desc, req_path(c["id"]), rel, ld) + body + foot(rel))


SHY = {"Wechseldatenträger": "Wechsel\u00addaten\u00adträger", "Backend": "Back\u00adend", "Fingerprinting": "Finger\u00adprinting",
       "Rechteausweitung": "Rechte\u00adausweitung", "Seitwärtsbewegung": "Seitwärts\u00adbewegung", "Lieferkette": "Liefer\u00adkette",
       "Drittkomponente": "Dritt\u00adkomponente", "Codeausführung": "Code\u00adausführung", "Schnittstelle": "Schnitt\u00adstelle",
       "Exponierung": "Expo\u00adnierung", "Engineering": "Engi\u00adneering", "Workstation": "Work\u00adstation",
       "Infolecks": "Info\u00adlecks", "Zugangsdaten": "Zugangs\u00addaten", "Speicherfehler": "Speicher\u00adfehler"}


def shy(s):
    for k, v in SHY.items():
        s = s.replace(k, v)
    return s


def matrix_html():
    cols = []
    for ta in D["tactics"]:
        ts = [t for t in TECH if t["tactic"] == ta["id"]]
        cells = []
        for t in ts:
            q = " ".join([t["id"], t["name"], t["en"], t["summary"]] + t["attack"] + t["emb3d"] + t["cwe"] + t["cra"]
                         + t["iec"] + [x["t"] for x in t["examples"]] + [COMP[c] for c in t["comps"]]).lower()
            cells.append(
                f'<a class="cell" id="c-{e(t["id"])}" href="{tech_path(t)}" data-id="{e(t["id"])}" '
                f'data-comps="{e(" ".join(t["comps"]))}" data-cra="{e(" ".join(t["cra"]))}" data-q="{e(q)}">'
                f'<span class="nm">{e(shy(t["name"]))}</span><span class="tid">{e(t["id"][4:])}</span><span class="rkw"></span></a>')
        cols.append(f'<section class="col" data-tactic="{ta["id"]}" aria-label="{e(ta["name"])}">'
                    f'<h3 title="{e(ta["goal"])}"><span>{e(shy(ta["name"]))}</span><small>{len(ts)}</small></h3>'
                    f'{"".join(cells)}</section>')
    return "".join(cols)


WORT = {8: "Acht", 9: "Neun", 10: "Zehn", 11: "Elf", 12: "Zwölf"}


def build_index():
    rel = ""
    n = len(TECH)
    opt1 = "".join(f'<option value="{c["id"]}">{c["id"]} · {e(c["short"])}</option>' for c in D["cra"] if c["part"] == "I")
    opt2 = "".join(f'<option value="{c["id"]}">{c["id"]} · {e(c["short"])}</option>' for c in D["cra"] if c["part"] == "II")
    chain_opts = "".join(f'<option value="{ch["id"]}">{e(ch["name"])} ({ch["year"]})</option>' for ch in D["chains"])
    chains_json = json.dumps([{**ch, "steps": [{**s, "name": TBY[s["t"]]["name"]} for s in ch["steps"]]}
                              for ch in D["chains"]], ensure_ascii=False).replace("</", "<\\/")

    # Angriffsketten-Karten
    cards = []
    for ch in D["chains"]:
        steps = "".join(
            f'<li><a href="{tech_path(TBY[s["t"]])}">{e(TBY[s["t"]]["name"])}</a><span>{e(s["n"])}</span></li>'
            for s in ch["steps"])
        cards.append(f"""<article class="chain">
  <h3>{e(ch['name'])} <span class="yr">{ch['year']}</span></h3>
  <p>{e(ch['summary'])}</p>
  <ol class="steps">{steps}</ol>
  <p class="chainact"><button type="button" class="btn btn-line" data-chain="{ch['id']}">In der Matrix zeigen</button> <a href="{e(ch['source']['url'])}" rel="noopener">Quelle: {e(ch['source']['label'])}</a></p>
 </article>""")

    # CRA-Liste mit Balken
    maxn = max(sum(1 for t in TECH if c["id"] in t["cra"]) for c in D["cra"])
    def req_rows(part):
        rows = []
        for c in D["cra"]:
            if c["part"] != part:
                continue
            ts = [t for t in TECH if c["id"] in t["cra"]]
            chips = "".join(f'<a href="{tech_path(t)}" title="{e(t["name"])}" data-t="{t["id"]}">{e(t["id"][4:])}</a>' for t in ts)
            rows.append(f"""<li class="req-row" data-id="{c['id']}" data-n="{len(ts)}">
  <a class="chip" href="{req_path(c['id'])}">{e(c['id'])}</a>
  <div class="req-txt"><a href="{req_path(c['id'])}"><b>{e(c['short'])}</b></a><span>{e(c['plain'])}</span></div>
  <div class="req-bar"><span class="track"><span class="bar" style="width:{round(100 * len(ts) / maxn)}%" data-w="{round(100 * len(ts) / maxn)}"></span></span><b>{len(ts)}</b></div>
  <div class="req-ts">{chips}</div>
 </li>""")
        return "".join(rows)

    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": "CRA Threat Matrix", "url": SITE, "inLanguage": "de", "publisher": org()},
        {"@type": "Dataset", "name": "CRA Threat Matrix",
         "description": f"Offene Wissensbasis mit {n} Angriffstechniken gegen industrielle Produkte (SPS, Gateways, HMIs, Engineering-Software, Backends), gemappt auf den Cyber Resilience Act (Verordnung (EU) 2024/2847, Anhang I), IEC 62443-4-2, MITRE ATT&CK for ICS und MITRE EMB3D.",
         "url": SITE, "license": "https://creativecommons.org/licenses/by/4.0/", "creator": org(),
         "dateModified": UPDATED, "version": M["version"], "inLanguage": "de",
         "keywords": ["Cyber Resilience Act", "CRA", "IEC 62443", "OT Security", "Produktsicherheit", "Threat Matrix", "MITRE ATT&CK for ICS", "EMB3D"],
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "data/matrix.json"},
             {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + "export/cra-threat-matrix.csv"}]}]}

    search = (f"Interaktive Bedrohungsmatrix im Stil von MITRE ATT&CK für Hersteller industrieller Produkte. "
              f"Ein Produkt-Check bewertet {n} Angriffstechniken für das eigene Produkt und erzeugt Bericht und Risikoregister. "
              f"Man filtert nach CRA-Anforderung, sieht reale Angriffsketten als Pfad "
              f"und öffnet Details mit Gegenmaßnahmen und Prüfmethoden. Helles Papierweiß mit Navy und orangefarbenen Angriffspfaden. "
              f"Auch: Threat Matrix, CRA-Mapping, Cyber Resilience Act, IEC 62443.")
    desc = f"Kostenloser Check zum Cyber Resilience Act: Welche von {n} realen Angriffen treffen Ihr Produkt? Mit Priorität, Test und Bericht, ohne Anmeldung."

    body = f"""<main id="main">
<section class="band hero" aria-labelledby="h1">
 <div class="in herogrid">
  <div class="herocopy">
   <p class="kick">CRA Threat Matrix</p>
   <h1 id="h1">Welche Angriffe treffen Ihr Produkt?</h1>
   <p class="h1sub">Der kostenlose Produkt-Check für den Cyber Resilience Act. Produktart wählen – und in einer Minute sehen, welche von {n} realen Angriffstechniken Ihr Produkt treffen. Mit Priorität, CRA-Bezug und dem Test, der den Schutz beweist.</p>
   <div class="ctarow"><a class="btn btn-cta btn-lg" href="#profil">Produkt-Check starten</a><a class="btn btn-lg" href="#matrix">Matrix ansehen</a></div>
   <p class="ctanote">Ohne Anmeldung. Ihre Angaben verlassen den Browser nicht. Leere Vorlage gesucht? <a href="cra-risikobewertung.html">CRA-Risikobewertung</a>. Neu: <a href="{tech_path(TBY["CTM-T059"])}">Angriffe auf KI im Produkt</a>.</p>
   <ul class="trust"><li>Gemappt auf:</li><li>CRA Anhang I</li><li>IEC 62443-4-2</li><li>MITRE ATT&amp;CK® for ICS</li><li>MITRE EMB3D™</li></ul>
  </div>
  <figure class="heroart">
   {hero_art()}
   <figcaption>Beispiel: Bedrohungsbild einer Steuerung. Jedes Feld ist eine Angriffstechnik.
    <span class="leg"><i class="dot lv-k"></i>kritisch <i class="dot lv-h"></i>hoch <i class="dot lv-m"></i>mittel <i class="dot lv-n"></i>niedrig</span></figcaption>
  </figure>
 </div>
 <div class="in">
  <ul class="dates">
   <li><span class="num">11.09.2026</span><span class="lbl">Meldepflicht für aktiv ausgenutzte Schwachstellen und schwere Vorfälle (Art. 14)</span></li>
   <li><span class="num">24 h</span><span class="lbl">Frist für die Frühwarnung an CSIRT und ENISA</span></li>
   <li><span class="num">11.12.2027</span><span class="lbl">Die Hauptpflichten gelten. Ohne Konformität kein CE-Zeichen.</span></li>
  </ul>
 </div>
</section>

{profile_section()}

<section id="matrix" class="band mxband" aria-labelledby="mx-h">
 <div class="in">
  <div class="sechead"><p class="kick">02 · Verstehen</p><h2 id="mx-h">Alle {n} Angriffe auf einen Blick.</h2>
   <p class="lead2">Spalten sind Angriffsziele, Karten sind Techniken. Ein Klick zeigt Praxisfall, CRA-Anforderung, Gegenmaßnahme und Test.</p></div>
  <div class="tools" id="tools" role="search">
   <label class="srch"><span class="sr">Techniken durchsuchen</span>
    <input id="q" type="search" placeholder="Suchen: Firmware, T1694, TID-211, CVE-2023-6448 …" autocomplete="off"></label>
   <label class="sel"><span class="sr">CRA-Anforderung</span>
    <select id="cra-sel"><option value="">Alle CRA-Anforderungen</option><optgroup label="Anhang I Teil I – Eigenschaften">{opt1}</optgroup><optgroup label="Anhang I Teil II – Schwachstellen">{opt2}</optgroup></select></label>
   <label class="sel"><span class="sr">Angriffskette</span>
    <select id="chain-sel"><option value="">Keine Angriffskette</option>{chain_opts}</select></label>
   <p class="count"><label class="only" id="only-wrap" hidden><input type="checkbox" id="only"> Nur zutreffende zeigen</label><span id="count" aria-live="polite">{n} von {n} Techniken</span> <button type="button" class="lnk" id="reset">Filter zurücksetzen</button></p>
  </div>
  <div class="chaininfo" id="chaininfo" hidden></div>
 </div>
 <div class="mxwrap" id="mxwrap" tabindex="0" role="region" aria-label="Matrix, horizontal scrollbar">
  <div class="mx" id="mx">{matrix_html()}<svg class="paths" id="paths" aria-hidden="true"></svg></div>
 </div>
</section>

<section id="ketten" class="band alt" aria-labelledby="k-h">
 <div class="in">
  <div class="sechead"><p class="kick">03 · Lernen</p><h2 id="k-h">Echte Angriffe, Schritt für Schritt.</h2>
  <p class="lead2">{WORT.get(len(D["chains"]), len(D["chains"]))} dokumentierte Vorfälle, zerlegt in Techniken der Matrix. Jede Kette zeigt, welche Produkteigenschaft den Angriff möglich gemacht hat.</p></div>
  <div class="chains">{"".join(cards)}</div>
  <p class="note">Zuordnung zu den Techniken: unsere Einschätzung auf Basis der verlinkten Quellen.</p>
 </div>
</section>

<section id="cra" class="band" aria-labelledby="c-h">
 <div class="in">
  <div class="sechead"><p class="kick">04 · Nachweisen</p><h2 id="c-h">Jede CRA-Anforderung, jeder Nachweis.</h2>
  <p class="lead2">Jede Anforderung aus Anhang I der Verordnung (EU) 2024/2847 – und die Techniken, gegen die sie schützt. Der Balken zeigt die Zahl der Techniken.</p></div>
  <p class="pflag" id="cra-flag" hidden></p>
  <h3 class="grp">Teil I – Cybersicherheitsanforderungen an die Produkteigenschaften</h3>
  <ul class="reqs">{req_rows("I")}</ul>
  <h3 class="grp">Teil II – Anforderungen an die Behandlung von Schwachstellen</h3>
  <ul class="reqs">{req_rows("II")}</ul>
 </div>
</section>

<section id="methode" class="band alt" aria-labelledby="m-h">
 <div class="in">
  <div class="sechead"><p class="kick">05 · Methode</p><h2 id="m-h">Methode und Grenzen.</h2></div>
 </div>
 <div class="in method">
  <div>
   <p>Die Matrix beschreibt Angriffe aus Sicht des <b>Herstellers</b>: Welche Eigenschaft des Produkts macht einen Angriff möglich – und welche Anforderung aus dem CRA schließt sie? Die Taktiken lehnen sich an MITRE ATT&amp;CK® for ICS an, die Bedrohungen an MITRE EMB3D™. Die Controls stammen aus IEC 62443-4-2, die Prozesse aus IEC 62443-4-1.</p>
   <p>Alle Zuordnungen sind fachliche Einschätzungen von CYKEN. Sie ersetzen weder Ihre Risikobewertung noch harmonisierte Normen oder eine Rechtsberatung. CRA-Texte auf dieser Seite sind sinngemäß zusammengefasst; verbindlich ist der {ext(M['cra_url'], 'Volltext auf EUR-Lex')}.</p>
   <p>Die Praxisfälle stützen sich auf öffentliche Quellen und beschreiben den Stand zum Zeitpunkt der Veröffentlichung. Sie zeigen Muster, keine Bewertung aktueller Produkte. Zu den meisten genannten Schwachstellen haben die Hersteller inzwischen Updates oder Empfehlungen veröffentlicht.</p>
   <p>Wird eine Schwachstelle Ihres Produkts aktiv ausgenutzt, müssen Sie das nach Art. 14 CRA melden – die Frühwarnung binnen 24 Stunden nach Kenntnis.</p>
   {model_html()}
  </div>
  <div>
   <h3>Daten</h3>
   <p>Alle Techniken als Register für Excel (CSV, Semikolon, UTF-8) oder als JSON. Das Register für Ihr Produkt erzeugt der <a href="#profil">Produkt-Check</a>.</p>
   <p class="dl"><a class="btn" href="export/cra-threat-matrix.csv" download>Register als CSV</a> <a class="btn" href="data/matrix.json" download>Daten als JSON</a></p>
   <h3>Mitmachen</h3>
   <p>Fehler gefunden, Praxisfall ergänzen, Technik fehlt? Eröffnen Sie ein Issue oder einen Pull Request auf {ext(M['repo_url'], 'GitHub')}. Daten unter {e(M['license_data'])}: Nutzung frei, mit Namensnennung „CYKEN CRA Threat Matrix“.</p>
   <h3>Quellen</h3>
   <ul class="dots">
    <li>{ext(M['cra_url'], 'Verordnung (EU) 2024/2847 (Cyber Resilience Act)')}</li>
    <li>{ext('https://attack.mitre.org/matrices/ics/', 'MITRE ATT&CK® for ICS')}</li>
    <li>{ext('https://emb3d.mitre.org/', 'MITRE EMB3D™ Threat Model')}</li>
    <li>IEC 62443-4-1 und 62443-4-2 (kostenpflichtige Normen; hier nur Kennungen und Kurztitel)</li>
   </ul>
  </div>
 </div>
</section>
{cta_band()}
</main>

<dialog id="dlg" class="drawer" aria-labelledby="dlg-title">
 <div class="dlgbar">
  <a id="dlg-open" class="lnk" href="#">Eigene Seite öffnen</a>
  <button type="button" class="lnk" id="dlg-copy">Link kopieren</button>
  <button type="button" class="x" id="dlg-x" aria-label="Schließen">×</button>
 </div>
 <div id="dlg-body" class="dlgbody"></div>
</dialog>
<script type="application/json" id="chains-data">{chains_json}</script>
<script type="application/json" id="profile-data">{profile_json()}</script>
"""
    write("index.html", head("CRA-Produkt-Check: Welche Angriffe treffen Ihr Produkt? | CYKEN", desc, "index.html", rel, jsonld, search,
                             og_title="Kostenloser CRA-Produkt-Check: Welche Angriffe treffen Ihr Produkt?") + body + foot(rel))


def build_profile_page():
    rel = ""
    title = "CRA-Bedrohungsprofil | CRA Threat Matrix"
    desc = ("Ihr Bedrohungsprofil nach dem Cyber Resilience Act: zutreffende Angriffstechniken, Prioritäten, betroffene "
            "Anforderungen aus Anhang I und Nachweise – erstellt im Browser, ohne Datenübertragung.")
    body = f"""<main id="main" class="band page">
 <div class="in rep">
  <div class="repbar">
   <a class="lnk" id="r-edit" href="index.html#profil">← Profil bearbeiten</a>
   <span class="grow"></span>
   <button type="button" class="btn btn-line" id="r-print" hidden>Als PDF speichern</button>
   <button type="button" class="btn btn-line" id="r-csv" hidden>Risikoregister (CSV)</button>
   <button type="button" class="lnk" id="r-link" hidden>Link kopieren</button>
  </div>
  <article class="report" id="report">
   <div class="rempty" id="r-empty">
    <h1>CRA-Bedrohungsprofil</h1>
    <p class="sum">Noch kein Profil gewählt. Starten Sie den <a href="index.html#profil">Produkt-Check</a>. Der Bericht entsteht in Ihrem Browser.</p>
    <noscript><p>Der Bericht braucht JavaScript.</p></noscript>
   </div>
  </article>
 </div>
</main>
<script type="application/json" id="profile-data">{profile_json()}</script>
"""
    write("profil.html", head(title, desc, "profil.html", rel, noindex=True) + body + foot(rel))  # leer ohne Profil, gehört nicht in die Suche


def build_landing():
    rel = ""
    n = len(TECH)
    path = "cra-risikobewertung.html"
    title = "CRA-Risikobewertung: kostenlose Vorlage nach Art. 13 | CYKEN"
    desc = f"Kostenlose Vorlage für die Risikobewertung nach Art. 13 CRA: {n} Angriffstechniken, vorausgefüllt für Ihr Produkt, als Bericht (PDF) und Register (CSV)."
    faq = [
        ("Was ist die Risikobewertung nach dem Cyber Resilience Act?",
         "Hersteller müssen für jedes Produkt mit digitalen Elementen die Cybersicherheitsrisiken bewerten (Art. 13 Abs. 2 CRA). "
         "Die Bewertung gehört in die technische Dokumentation. Sie berücksichtigt die bestimmungsgemäße und die vernünftigerweise "
         "vorhersehbare Verwendung und zeigt, ob und wie die Anforderungen aus Anhang I Teil I zutreffen (Art. 13 Abs. 3 CRA)."),
        ("Ab wann gilt die Pflicht?",
         "Die Hauptpflichten des CRA gelten ab 11.12.2027. Die Meldepflicht für aktiv ausgenutzte Schwachstellen und schwere Vorfälle gilt "
         "bereits seit 11.09.2026 (Art. 14)."),
        ("Was enthält die Vorlage?",
         f"Ein Register mit {n} Angriffstechniken auf industrielle Produkte. Je Technik: Taktik, Zugang, Angriffsaufwand, "
         "betroffene CRA-Anforderungen, Controls aus IEC 62443-4-2, Gegenmaßnahmen und der Test, der den Schutz belegt. "
         "Der Produkt-Check füllt Relevanz, Wahrscheinlichkeit und Auswirkung als Vorschlag für Ihr Produkt aus."),
        ("Ersetzt die Vorlage meine Risikobewertung?",
         "Nein. Sie liefert einen begründeten Entwurf. Sie prüfen jede Zeile, bestätigen oder ändern die Bewertung und ergänzen "
         "Maßnahmen und Nachweise. Die Verantwortung für die Bewertung bleibt beim Hersteller."),
        ("Gilt der CRA auch für Luft- und Raumfahrt?",
         "Teilweise. Nach Verordnung (EU) 2018/1139 zertifizierte Luftfahrtprodukte sind ausgenommen (Art. 2 CRA). "
         "Nicht zertifizierte Produkte fallen darunter, etwa Bodengeräte, Prüf- und Engineering-Werkzeuge und voraussichtlich "
         "viele Drohnen. Für die Raumfahrt gibt es keine eigene Ausnahme: Bodensegment-Software, Nutzerterminals und verkaufte "
         "Komponenten sind Produkte mit digitalen Elementen, außer sie dienen ausschließlich der Verteidigung oder der nationalen "
         "Sicherheit. Der geplante EU Space Act regelt die Cybersicherheit der Betreiber; er war im Dezember 2026 noch in Verhandlung."),
        ("Werden meine Angaben gespeichert?",
         "Nein. Der Produkt-Check läuft vollständig im Browser. Es gibt keine Anmeldung, keine Cookies und kein Tracking."),
    ]
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "url": SITE + path, "inLanguage": "de", "dateModified": UPDATED, "publisher": org(),
         "description": desc},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "HowTo", "name": "CRA-Risikobewertung mit dem Produkt-Check erstellen", "totalTime": "PT5M", "step": [
            {"@type": "HowToStep", "name": "Produkt beschreiben", "text": "Produktart wählen und die Annahmen zu Erreichbarkeit, Schnittstellen und Funktionen anpassen."},
            {"@type": "HowToStep", "name": "Vorschläge prüfen", "text": "Das Register zeigt je Technik Relevanz, Wahrscheinlichkeit, Auswirkung und Begründung."},
            {"@type": "HowToStep", "name": "Dokumentieren", "text": "Bericht und Register in die technische Dokumentation übernehmen und Nachweise ergänzen."}]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "CRA Threat Matrix", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": "CRA-Risikobewertung", "item": SITE + path}]}]}
    cols = [("Relevanz", "ja oder nein – mit Begründung, warum eine Technik Ihr Produkt trifft"),
            ("Wahrscheinlichkeit", "1 bis 3, aus Erreichbarkeit und Angriffsaufwand"),
            ("Auswirkung", "1 bis 3, aus der Technik und ob Ihr Produkt einen Prozess steuert"),
            ("CRA Anhang I", "die Anforderungen, die gegen die Technik schützen"),
            ("IEC 62443-4-2", "die Controls, mit denen Sie die Anforderung umsetzen"),
            ("Nachweis", "der Test, der die Wirksamkeit belegt – für Prüfer und Marktaufsicht"),
            ("Ihre Spalten", "bestätigt, Begründung, Maßnahme, Nachweis-Dokument, verantwortlich, Status")]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    body = f"""<main id="main">
<section class="band hero" aria-labelledby="h1">
 <div class="in narrowl">
  <p class="kick">CRA-Risikobewertung</p>
  <h1 id="h1">Die Vorlage für Ihre Risikobewertung nach dem Cyber Resilience Act.</h1>
  <p class="h1sub">Art. 13 CRA verlangt für jedes Produkt eine Bewertung der Cybersicherheitsrisiken. Statt mit einer leeren Tabelle beginnen Sie mit {n} realen Angriffstechniken – vorausgefüllt für Ihr Produkt, mit Begründung, CRA-Bezug und Nachweis.</p>
  <div class="ctarow"><a class="btn btn-cta btn-lg" href="index.html#profil">Vorlage für mein Produkt erstellen</a><a class="btn btn-lg" href="export/cra-threat-matrix.csv" download>Leere Vorlage (CSV)</a></div>
  <p class="ctanote">Kostenlos, ohne Anmeldung. Ihre Angaben verlassen den Browser nicht.</p>
 </div>
</section>

<section class="band alt" aria-labelledby="s1">
 <div class="in">
  <div class="sechead"><p class="kick">01 · Pflicht</p><h2 id="s1">Was der CRA verlangt.</h2>
   <p class="lead2">Hersteller bewerten die Cybersicherheitsrisiken jedes Produkts mit digitalen Elementen und legen das Ergebnis in die technische Dokumentation (Art. 13 Abs. 2). Die Bewertung berücksichtigt auch die vernünftigerweise vorhersehbare Verwendung und zeigt, welche Anforderungen aus Anhang I Teil I zutreffen (Art. 13 Abs. 3).</p></div>
  <ul class="dates">
   <li><span class="num">11.09.2026</span><span class="lbl">Meldepflicht für aktiv ausgenutzte Schwachstellen und schwere Vorfälle (Art. 14)</span></li>
   <li><span class="num">24 h</span><span class="lbl">Frist für die Frühwarnung an CSIRT und ENISA</span></li>
   <li><span class="num">11.12.2027</span><span class="lbl">Die Hauptpflichten gelten. Ohne Konformität kein CE-Zeichen.</span></li>
  </ul>
 </div>
</section>

<section class="band" aria-labelledby="s2">
 <div class="in">
  <div class="sechead"><p class="kick">02 · Vorgehen</p><h2 id="s2">In drei Schritten zum Entwurf.</h2></div>
  <ol class="process">
   <li class="step"><span class="sn" aria-hidden="true">01</span><h3>Produkt beschreiben</h3><p>Produktart wählen, Annahmen zu Erreichbarkeit, Schnittstellen und Funktionen anpassen.</p></li>
   <li class="step"><span class="sn" aria-hidden="true">02</span><h3>Vorschläge prüfen</h3><p>Je Technik: Relevanz, Wahrscheinlichkeit, Auswirkung und Begründung bestätigen oder ändern.</p></li>
   <li class="step"><span class="sn" aria-hidden="true">03</span><h3>Dokumentieren</h3><p>Bericht und Register in die technische Dokumentation übernehmen, Nachweise ergänzen.</p></li>
  </ol>
  <p><a class="btn btn-cta btn-lg" href="index.html#profil">Produkt-Check starten</a></p>
 </div>
</section>

<section class="band alt" aria-labelledby="s3">
 <div class="in">
  <div class="sechead"><p class="kick">03 · Inhalt</p><h2 id="s3">Was im Register steht.</h2>
   <p class="lead2">Eine Zeile je Angriffstechnik, {n} Zeilen insgesamt – auch die Techniken, die nicht zutreffen, mit Begründung. Genau diese Begründung fragen Prüfer nach.</p></div>
  <dl class="cols">{"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in cols)}</dl>
  <p class="note">Excel öffnet die Datei direkt (Semikolon, UTF-8). Den Bericht als PDF erzeugt der Produkt-Check auf Knopfdruck.</p>
 </div>
</section>

<section class="band" aria-labelledby="s4">
 <div class="in narrowl">
  <div class="sechead"><p class="kick">04 · Fragen</p><h2 id="s4">Häufige Fragen.</h2></div>
  <div class="faq">{faq_html}</div>
  <p class="note">Keine Rechtsberatung. Verbindlich ist der {ext(M['cra_url'], 'Text der Verordnung (EU) 2024/2847')}.</p>
 </div>
</section>
{cta_band()}
</main>
"""
    write(path, head(title, desc, path, rel, jsonld=jsonld) + body + foot(rel))


def build_404():
    body = """<main id="main" class="band page"><div class="in narrow">
<h1>Seite nicht gefunden</h1>
<p class="sum">Diese Adresse gibt es nicht (mehr). Zur <a href="/index.html">Matrix</a>.</p>
</div></main>"""
    write("404.html", head("Seite nicht gefunden | CRA Threat Matrix", "Seite nicht gefunden.", "404.html", "/", noindex=True) + body + foot("/", with_js=False))


def build_csv():
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["ID", "Technik", "Taktik", "Komponenten", "Zugang", "Angriffsaufwand (Einschätzung)", "Kurzbeschreibung",
                "CRA Anhang I", "IEC 62443-4-2", "IEC 62443-4-1", "MITRE ATT&CK for ICS", "MITRE EMB3D", "CWE",
                "Gegenmaßnahmen", "Nachweis / Test", "Link",
                "Relevant (ja/nein)", "Begründung", "Eintrittswahrscheinlichkeit", "Auswirkung", "Risiko",
                "Umgesetzte Maßnahme", "Nachweis-Dokument", "Verantwortlich", "Status"])
    for ta in D["tactics"]:
        for t in [t for t in TECH if t["tactic"] == ta["id"]]:
            w.writerow([t["id"], t["name"], ta["name"], ", ".join(COMP[c] for c in t["comps"]), t["access"], t["effort"],
                        t["summary"], ", ".join(t["cra"]), ", ".join(t["iec"]), ", ".join(t["iec41"]),
                        ", ".join(t["attack"]), ", ".join(t["emb3d"]), ", ".join(t["cwe"]),
                        " | ".join(t["mit"]), " | ".join(t["tests"]), SITE + tech_path(t)] + [""] * 9)
    p = OUT / "export" / "cra-threat-matrix.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("﻿" + buf.getvalue(), encoding="utf-8")


def build_meta_files():
    urls = ["", "cra-risikobewertung.html", *[tech_path(t) for t in TECH], *[req_path(c["id"]) for c in D["cra"]]]
    sm = "".join(f"<url><loc>{e(SITE + u)}</loc><lastmod>{UPDATED}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    host = SITE.split("//")[1].strip("/")
    write("CNAME", host + "\n")
    write(".nojekyll", "")
    write(".well-known/security.txt", f"Contact: mailto:{M['contact']}\nExpires: 2027-11-30T23:00:00.000Z\n"
          f"Preferred-Languages: de, en\nCanonical: {SITE}.well-known/security.txt\n")
    lines = [f"# CRA Threat Matrix", "",
             f"> Offene Wissensbasis ({M['license_data']}) von {M['publisher']}: {len(TECH)} Angriffstechniken gegen industrielle Produkte "
             f"(SPS, Gateways, HMIs, Engineering-Software, Backends), gemappt auf den EU Cyber Resilience Act (Verordnung (EU) 2024/2847, Anhang I), "
             f"IEC 62443-4-2, MITRE ATT&CK for ICS und MITRE EMB3D. Stand: {UPDATED}.", "",
             "## Produkt-Check",
             f"- [Startseite mit Produkt-Check]({SITE}#profil): Produktart und Merkmale wählen; die Seite bewertet jede Technik mit Wahrscheinlichkeit × Auswirkung (je 1–3) und erzeugt Bericht ({SITE}profil.html) und Risikoregister. Alles läuft im Browser.", "",
             f"- [CRA-Risikobewertung: Vorlage]({SITE}cra-risikobewertung.html): was Art. 13 CRA verlangt, Aufbau des Registers, FAQ.", "",
             "## Daten", f"- [Alle Daten als JSON]({SITE}data/matrix.json)", f"- [Risiko-Register als CSV]({SITE}export/cra-threat-matrix.csv)", "",
             "## Techniken"]
    for ta in D["tactics"]:
        for t in [t for t in TECH if t["tactic"] == ta["id"]]:
            lines.append(f"- [{t['id']} {t['name']}]({SITE}{tech_path(t)}): {t['summary']}")
    lines += ["", "## CRA-Anforderungen (Anhang I)"]
    for c in D["cra"]:
        lines.append(f"- [{c['id']} {c['short']}]({SITE}{req_path(c['id'])}): {c['plain']}")
    lines += ["", "## Mehr von CYKEN", "- [Aktuelle Cyberangriffe in Deutschland, Österreich und der Schweiz](https://cyken.de/cyberangriffe/): laufend aktualisiert, jeder Fall mit Quelle",
              "- [Cyberangriffe mit KI](https://cyken.de/cyberangriffe/ki-angriffe.html)", "- [Cyber Resilience Act: Umsetzung für Hersteller](https://cyken.de/cyber-resilience-act.html)"]
    lines += ["", "## Kontakt", f"- {M['publisher']}, Düsseldorf: {M['publisher_url']} · {M['contact']}"]
    write("llms.txt", "\n".join(lines) + "\n")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / "data").mkdir()
    shutil.copy2(ROOT / "data" / "matrix.json", OUT / "data" / "matrix.json")
    build_index()
    build_profile_page()
    build_landing()
    build_tech_pages()
    build_req_pages()
    build_404()
    build_csv()
    build_meta_files()
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"docs/ gebaut: {n} Dateien, {len(TECH)} Techniken, {len(D['cra'])} Anforderungen.")


if __name__ == "__main__":
    main()
