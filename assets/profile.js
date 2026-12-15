// Produkt-Check: Bewertung, Profil-Link, Risikoregister und Bericht.
// Alles läuft im Browser. Das Profil steht nur im Fragment der URL (#p=…) und wird nie an einen Server gesendet.
{
  const dataEl = document.getElementById('profile-data');
  if (dataEl) {
    const D = JSON.parse(dataEl.textContent);
    const P = D.P;
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const LV = Object.fromEntries(P.levels.map((l) => [l.id, l.name]));
    const ORDER = P.levels.map((l) => l.id);
    const G = Object.fromEntries(P.groups.map((g) => [g.id, g]));
    const TYPES = G.type.opts;
    const REACH = G.reach.opts;
    const ALL = new Set(Object.keys(P.opts));
    const TAC = Object.fromEntries(D.tac.map((t, i) => [t.id, { ...t, i }]));
    const CRA = Object.fromEntries(D.cra.map((c) => [c.id, c]));

    const parse = (expr) => (expr.trim()
      ? expr.split(';').map((alt) => alt.split('&').map((g) => g.split('|').map((c) => c.trim()).filter(Boolean)))
      : []);
    const RULE = Object.fromEntries(D.T.map((t) => [t.id, { ...t.r, alts: parse(t.r.when), no: t.r.not ? t.r.not.split('|') : [] }]));

    const match = (alts, s) => {
      if (!alts.length) return [true, []];
      for (const alt of alts) {
        const hit = [];
        let ok = true;
        for (const g of alt) {
          const got = g.filter((c) => s.has(c));
          if (!got.length) { ok = false; break; }
          got.forEach((c) => { if (!hit.includes(c)) hit.push(c); });
        }
        if (ok) return [true, hit];
      }
      return [false, []];
    };
    const level = (r) => (P.levels.find((l) => r >= l.min) || P.levels[P.levels.length - 1]).id;

    // Wahrscheinlichkeit × Auswirkung je Technik (Regeln in matrix.json, Feld "rule")
    const evaluate = (s) => {
      const reach = REACH.find((c) => s.has(c)) || 'it';
      return D.T.map((t) => {
        const r = RULE[t.id];
        let [ok, why] = match(r.alts, s);
        if (ok && r.no.some((c) => s.has(c))) ok = false;
        if (!ok) return { t, ok: false };
        const ex = P.exposure[t.acc];
        let e = typeof ex === 'number' ? ex : (t.acc === 'Netzwerk' ? ex[reach] : (s.has('pub') ? ex.pub : ex['']));
        if (r.adj) e = Math.min(e, 2);
        let w = Math.max(1, Math.min(3, e + P.effort[t.eff]));
        if (r.pre) w = Math.max(1, w - 1);
        if (r.inv) w = s.has(r.inv) ? 1 : 3;
        w = Math.max(w, r.wmin);
        let a = r.imp;
        if (r.proc && !s.has('ctrl')) a = Math.max(1, a - 1);
        return { t, ok: true, w, a, r: w * a, lvl: level(w * a), why };
      });
    };
    const sorted = (res) => res.filter((x) => x.ok).sort((x, y) => y.r - x.r || y.a - x.a || TAC[x.t.ta].i - TAC[y.t.ta].i || x.t.id.localeCompare(y.t.id));
    const counts = (res) => {
      const c = Object.fromEntries(ORDER.map((k) => [k, 0]));
      res.forEach((x) => { if (x.ok) c[x.lvl]++; });
      return c;
    };
    const short = (c) => P.opts[c]?.short ?? c;
    const label = (c) => P.opts[c]?.label ?? c;
    const why = (x) => (x.why.length ? x.why.map(short).join(', ') : 'jedes Produkt');

    // CRA-Anforderungen: wie stark trifft das Profil jede Anforderung?
    const craLoad = (res) => D.cra.map((c) => {
      const hits = res.filter((x) => x.ok && x.t.cra.includes(c.id));
      const top = hits.reduce((m, x) => Math.max(m, x.r), 0);
      return { c, n: hits.length, sum: hits.reduce((m, x) => m + x.r, 0), lvl: top ? level(top) : '' };
    });

    // Profil <-> URL-Fragment
    const canon = (s) => P.groups.flatMap((g) => g.opts.filter((c) => s.has(c)));
    const encode = (s, name) => 'p=' + canon(s).join('.') + (name ? '&n=' + encodeURIComponent(name) : '');
    const decode = (hash) => {
      const h = String(hash || '').replace(/^#/, '');
      if (!h.startsWith('p=')) return null;
      const q = new URLSearchParams(h);
      const s = new Set((q.get('p') || '').split('.').filter((c) => ALL.has(c)));
      const type = TYPES.find((c) => s.has(c));
      if (!type) return null;
      TYPES.forEach((c) => { if (c !== type) s.delete(c); });
      const reach = REACH.find((c) => s.has(c)) || 'it';
      REACH.forEach((c) => s.delete(c));
      s.add(reach);
      return { s, name: (q.get('n') || '').trim().slice(0, 60) };
    };
    const typeOf = (s) => TYPES.find((c) => s.has(c));
    const reachOf = (s) => REACH.find((c) => s.has(c));

    // Risikoregister als CSV (Semikolon, UTF-8 mit BOM – öffnet sauber in Excel)
    const cell = (v) => {
      const x = String(v ?? '');
      return /[;"\r\n]/.test(x) ? '"' + x.replace(/"/g, '""') + '"' : x;
    };
    const register = (s) => {
      const res = evaluate(s);
      const on = sorted(res);
      const off = res.filter((x) => !x.ok);
      const head = ['Rang', 'ID', 'Technik', 'Taktik', 'Ausgelöst durch', 'Zugang', 'Angreiferaufwand',
        'Wahrscheinlichkeit (Vorschlag 1–3)', 'Auswirkung (Vorschlag 1–3)', 'Risiko (Vorschlag)', 'Stufe (Vorschlag)',
        'Relevant (Vorschlag)', 'CRA Anhang I', 'IEC 62443-4-2', 'Gegenmaßnahmen', 'Nachweis / Test', 'Link',
        'Bewertung bestätigt (ja/nein)', 'Begründung', 'Umgesetzte Maßnahme', 'Nachweis-Dokument', 'Verantwortlich', 'Status'];
      const base = (x) => [x.t.id, x.t.n, TAC[x.t.ta].n];
      const tail = (x) => [x.t.cra.join(', '), x.t.iec.join(', '), x.t.mit.join(' | '), x.t.tests.join(' | '), D.site + 't/' + x.t.s + '.html'];
      const rows = [head];
      on.forEach((x, i) => rows.push([i + 1, ...base(x), why(x), x.t.acc, x.t.eff, x.w, x.a, x.r, LV[x.lvl], 'ja', ...tail(x), '', '', '', '', '', '']));
      off.forEach((x) => rows.push(['', ...base(x), 'Kein passendes Merkmal im Profil', x.t.acc, x.t.eff, '', '', '', '', 'nein', ...tail(x), '', '', '', '', '', '']));
      return '﻿' + rows.map((r) => r.map(cell).join(';')).join('\r\n') + '\r\n';
    };
    const slug = (x) => x.toLowerCase().replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/ß/g, 'ss')
      .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
    const today = () => new Date().toISOString().slice(0, 10);
    const fileName = (s, name) => `cra-bedrohungsprofil-${slug(name || short(typeOf(s))) || 'produkt'}-${today()}.csv`;

    // Datei speichern: im Claude-Viewer über die Download-Fähigkeit, sonst als normaler Download
    const save = async (filename, text) => {
      if (window.claude && typeof window.claude.use === 'function') {
        try {
          const dl = await window.claude.use('downloads');
          if (dl) { await dl.save({ filename, data: text }); return; }
        } catch (_) { /* weiter mit dem normalen Download */ }
      }
      const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    };

    const daysTo = (iso) => Math.ceil((Date.parse(iso + 'T00:00:00Z') - Date.now()) / 86400000);
    const deDate = (d) => d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });
    const badge = (x) => `<span class="rk lv-${x.lvl}" title="Risiko ${x.r} (${LV[x.lvl]})"><span aria-hidden="true">${x.r}</span><span class="sr">Risiko ${x.r}, ${LV[x.lvl]}</span></span>`;

    window.CTM = { D, P, LV, ORDER, G, TAC, CRA, esc, evaluate, sorted, counts, craLoad, encode, decode, register, fileName, save, short, label, why, typeOf, reachOf, badge, daysTo };

    // ---------------------------------------------------------------- Bericht (profil.html)
    const rep = document.getElementById('report');
    if (rep) {
      const btnPrint = document.getElementById('r-print');
      const btnCsv = document.getElementById('r-csv');
      const btnLink = document.getElementById('r-link');
      const edit = document.getElementById('r-edit');
      const empty = document.getElementById('r-empty');
      let cur = null;

      const fingerprint = (res) => {
        const by = Object.fromEntries(res.map((x) => [x.t.id, x]));
        return D.tac.map((ta) => {
          const ts = D.T.filter((t) => t.ta === ta.id);
          const boxes = ts.map((t) => {
            const x = by[t.id];
            const tip = x.ok ? `${t.id} ${t.n} – Risiko ${x.r} (${LV[x.lvl]})` : `${t.id} ${t.n} – trifft nicht zu`;
            return `<a class="fp-c ${x.ok ? 'lv-' + x.lvl : 'na'}" href="t/${t.s}.html" title="${esc(tip)}">${t.id.slice(5)}<span class="sr"> ${esc(tip)}</span></a>`;
          }).join('');
          return `<div class="fp-col"><p class="fp-h" title="${esc(ta.n)}">${esc(ta.n)}</p>${boxes}</div>`;
        }).join('');
      };

      const render = () => {
        cur = decode(location.hash);
        const has = !!cur;
        empty.hidden = has;
        [btnPrint, btnCsv, btnLink].forEach((b) => { b.hidden = !has; });
        rep.querySelectorAll('.rbody').forEach((n) => n.remove());
        if (!has) { edit.href = 'index.html#profil'; document.title = 'CRA-Bedrohungsprofil | CRA Threat Matrix'; return; }
        const { s, name } = cur;
        const hash = '#' + encode(s, name);
        edit.href = 'index.html' + hash;
        const res = evaluate(s);
        const on = sorted(res);
        const cnt = counts(res);
        const load = craLoad(res);
        const part1 = load.filter((l) => l.c.part === 'I');
        const hit1 = part1.filter((l) => l.n > 0).length;
        const type = typeOf(s);
        const title = name || label(type);
        document.title = `CRA-Bedrohungsprofil: ${title} | CRA Threat Matrix`;
        const feats = (gid) => G[gid].opts.filter((c) => s.has(c)).map(label);
        const list = (arr) => (arr.length ? arr.map(esc).join(' · ') : '–');
        const days = daysTo('2027-12-11');
        const daysTxt = days > 0 ? `<b>${days}</b><span>Tage bis 11.12.2027 – dann gelten die Hauptpflichten</span>` : '<b>gilt</b><span>Die Hauptpflichten gelten seit 11.12.2027</span>';
        const segs = ORDER.map((k) => (cnt[k] ? `<span class="seg lv-${k}" style="flex-grow:${cnt[k]}"></span>` : '')).join('');
        const legend = ORDER.map((k) => `<li><i class="dot lv-${k}"></i>${cnt[k]} ${LV[k]}</li>`).join('');
        const rows = on.map((x, i) => `<tr>
  <td class="num">${i + 1}</td>
  <td>${badge(x)}<span class="lvtxt">${LV[x.lvl]}</span></td>
  <td><a href="t/${x.t.s}.html"><span class="tid">${x.t.id.slice(4)}</span> ${esc(x.t.n)}</a><span class="sub">${esc(TAC[x.t.ta].n)}</span></td>
  <td>${esc(why(x))}</td>
  <td class="cra">${x.t.cra.map((c) => `<span>${esc(c)}</span>`).join(' ')}</td>
  <td>${esc(x.t.tests[0])}</td>
 </tr>`).join('');
        const craRows = load.map((l) => `<tr>
  <td><a href="anforderung/${l.c.slug}.html"><b>${esc(l.c.id)}</b> ${esc(l.c.s)}</a>${l.c.part === 'II' ? '<span class="sub">Prozess – gilt für jedes Produkt</span>' : ''}</td>
  <td class="num">${l.n ? `${l.n} <span class="rk lv-${l.lvl}" title="Höchstes Risiko: ${LV[l.lvl]}"><span aria-hidden="true">${l.lvl.toUpperCase()}</span><span class="sr">höchste Stufe ${LV[l.lvl]}</span></span>` : '–'}</td>
  <td>${esc(l.c.ev)}</td>
 </tr>`).join('');
        const top3 = on.filter((x) => x.lvl === 'k' || x.lvl === 'h').slice(0, 3).map((x) => esc(x.t.n));
        const html = `<div class="rbody">
<header class="rhead">
 <p class="kick">CRA-Bedrohungsprofil · Entwurf</p>
 <h1>${esc(title)}</h1>
 <p class="rmeta">${name ? esc(label(type)) + ' · ' : ''}${esc(label(reachOf(s)))} · Stand ${deDate(new Date())} · CRA Threat Matrix v${esc(D.v)} von CYKEN</p>
</header>
<section class="rkpis" aria-label="Kennzahlen">
 <div><b>${on.length}</b><span>von ${D.T.length} Techniken treffen das Produkt</span></div>
 <div><b>${cnt.k + cnt.h}</b><span>davon kritisch oder hoch</span></div>
 <div><b>${hit1}/${part1.length}</b><span>Produktanforderungen aus Anhang I Teil I betroffen</span></div>
 <div>${daysTxt}</div>
</section>
<section class="rsec">
 <h2>Kurzfassung</h2>
 <p>${on.length} von ${D.T.length} Angriffstechniken passen zu diesem Profil, ${cnt.k} davon kritisch und ${cnt.h} hoch.${top3.length ? ` Zuerst angehen: ${top3.join(', ')}.` : ''} Die Vorschläge beruhen auf Erreichbarkeit, Angreiferaufwand und Auswirkung. Prüfen Sie jede Zeile im Risikoregister.</p>
 <div class="pdist" role="img" aria-label="${ORDER.map((k) => `${cnt[k]} ${LV[k]}`).join(', ')}">${segs}</div>
 <ul class="plegend">${legend}</ul>
 <dl class="rprof">
  <div><dt>Schnittstellen</dt><dd>${list(feats('if'))}</dd></div>
  <div><dt>Funktionen</dt><dd>${list(feats('fn'))}</dd></div>
  <div><dt>Technik</dt><dd>${list(feats('tech'))}</dd></div>
 </dl>
</section>
<section class="rsec">
 <h2>Bedrohungsbild</h2>
 <p class="note">Jedes Feld ist eine Technik der Matrix, gefärbt nach Risiko. Grau: trifft dieses Profil nicht.</p>
 <div class="fp">${fingerprint(res)}</div>
 <ul class="plegend">${ORDER.map((k) => `<li><i class="dot lv-${k}"></i>${LV[k]}</li>`).join('')}<li><i class="dot na"></i>trifft nicht zu</li></ul>
</section>
<section class="rsec">
 <h2>Prioritäten</h2>
 <div class="tscroll"><table class="rtab">
  <thead><tr><th scope="col">#</th><th scope="col">Risiko</th><th scope="col">Technik</th><th scope="col">Ausgelöst durch</th><th scope="col">CRA</th><th scope="col">Erster Nachweis</th></tr></thead>
  <tbody>${rows}</tbody>
 </table></div>
</section>
<section class="rsec">
 <h2>CRA Anhang I: Was ein Prüfer sehen will</h2>
 <div class="tscroll"><table class="rtab rcra">
  <thead><tr><th scope="col">Anforderung</th><th scope="col">Techniken</th><th scope="col">Nachweis</th></tr></thead>
  <tbody>${craRows}</tbody>
 </table></div>
</section>
<section class="rsec">
 <h2>Nächste Schritte</h2>
 <ol class="rsteps">
  <li><b>Vorschläge prüfen.</b> Das Risikoregister (CSV) enthält jede Technik mit Begründung. Bestätigen oder ändern Sie Wahrscheinlichkeit und Auswirkung.</li>
  <li><b>Mit den kritischen Techniken beginnen.</b> Gegenmaßnahmen festlegen und mit den genannten Tests belegen.</li>
  <li><b>Ergebnis dokumentieren.</b> Die Risikobewertung nach Art. 13 Abs. 2 CRA gehört in die technische Dokumentation.</li>
  <li><b>Meldewege bereithalten.</b> Aktiv ausgenutzte Schwachstellen und schwere Vorfälle sind seit 11.09.2026 zu melden – die Frühwarnung binnen 24 Stunden (Art. 14).</li>
 </ol>
</section>
<section class="rcta">
 <div>
  <h2>Profil mit CYKEN durchgehen</h2>
  <p>Wir prüfen Ihr Produkt gegen dieses Profil – mit Pentest, Firmware- und Hardware-Analyse – und liefern Befunde und Nachweise für die technische Dokumentation.</p>
 </div>
 <p class="rcta-act"><a class="btn btn-cta" href="${esc(D.book)}" rel="noopener">Erstgespräch buchen</a><span>${esc(D.mail)}</span></p>
</section>
<p class="note rlegal">Erstellt mit der CRA Threat Matrix (${esc(D.site)}). Die Einstufung ist ein Vorschlag nach einem offenen, vereinfachten Modell und ersetzt weder Ihre Risikobewertung noch eine Rechtsberatung. Verbindlich ist die Verordnung (EU) 2024/2847.</p>
</div>`;
        rep.insertAdjacentHTML('beforeend', html);
      };

      btnPrint.addEventListener('click', () => { try { window.print(); } catch (_) { /* Druck nicht verfügbar */ } });
      btnCsv.addEventListener('click', () => { if (cur) save(fileName(cur.s, cur.name), register(cur.s)); });
      btnLink.addEventListener('click', async () => {
        const url = D.site + 'profil.html' + location.hash;
        const old = btnLink.textContent;
        try { await navigator.clipboard.writeText(url); btnLink.textContent = 'Kopiert'; } catch (_) { btnLink.textContent = url; }
        setTimeout(() => { btnLink.textContent = old; }, 2200);
      });
      window.addEventListener('hashchange', render);
      render();
    }
  }
}
