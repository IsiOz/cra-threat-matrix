{
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const flash = (btn, txt) => {
    const old = btn.textContent;
    btn.textContent = txt;
    setTimeout(() => { btn.textContent = old; }, 1800);
  };
  document.addEventListener('click', async (ev) => {
    const b = ev.target.closest('[data-copy]');
    if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copy); flash(b, 'Kopiert'); }
    catch (_) { flash(b, b.dataset.copy); }
  });

  // Downloads im Claude-Artifact-Viewer. Auf GitHub Pages greift der normale Link.
  const dlLinks = $$('a[download]');
  if (dlLinks.length && window.claude && typeof window.claude.use === 'function') {
    window.claude.use('downloads').then((dl) => {
      if (!dl) return;
      const cache = {};
      dlLinks.forEach((a) => {
        const href = a.getAttribute('href');
        fetch(href).then((r) => (r.ok ? r.text() : null)).then((t) => { if (t) cache[href] = t; }).catch(() => {});
        a.addEventListener('click', async (ev) => {
          ev.preventDefault();
          const data = cache[href] ?? await fetch(href).then((r) => r.text()).catch(() => '');
          if (!data) return;
          try { await dl.save({ filename: href.split('/').pop(), data }); } catch (_) { /* abgelehnt oder nicht verfügbar */ }
        });
      });
    }).catch(() => {});
  }

  const mx = $('#mx');
  if (mx) {
    const C = window.CTM;
    const cells = $$('.cell', mx);
    const cols = $$('.col', mx);
    const svg = $('#paths');
    const wrap = $('#mxwrap');
    const q = $('#q');
    const craSel = $('#cra-sel');
    const chainSel = $('#chain-sel');
    const count = $('#count');
    const info = $('#chaininfo');
    const only = $('#only');
    const onlyWrap = $('#only-wrap');
    const chains = JSON.parse($('#chains-data').textContent);
    const CH = Object.fromEntries(chains.map((c) => [c.id, c]));
    const st = { cra: '', q: '', chain: '', autoChain: false };
    const prof = { s: null, name: '', res: null, by: {} };

    // ------------------------------------------------------------ Matrix filtern
    const apply = () => {
      const s = st.q.trim().toLowerCase();
      let n = 0;
      let hit = 0;
      mx.classList.toggle('prof', !!prof.s);
      for (const c of cells) {
        const x = prof.s ? prof.by[c.dataset.id] : null;
        const na = !!x && !x.ok;
        c.classList.toggle('na', na);
        const rk = c.querySelector('.rkw');
        if (x && x.ok) {
          c.dataset.lvl = x.lvl;
          rk.innerHTML = C.badge(x);
          hit++;
        } else {
          delete c.dataset.lvl;
          rk.replaceChildren();
        }
        const on = (!st.cra || c.dataset.cra.split(' ').includes(st.cra))
          && (!s || c.dataset.q.includes(s))
          && !(na && only.checked);
        c.classList.toggle('off', !on);
        if (on) n++;
      }
      for (const col of cols) col.querySelector('h3 small').textContent = col.querySelectorAll('.cell:not(.off)').length;
      count.textContent = `${n} von ${cells.length} Techniken` + (prof.s ? ` · ${hit} treffen Ihr Produkt` : '');
      draw();
    };

    // ------------------------------------------------------------ Angriffsketten
    const draw = () => {
      for (const c of cells) { c.classList.remove('hot'); c.removeAttribute('data-step'); }
      const ch = CH[st.chain];
      mx.classList.toggle('chaining', !!ch);
      if (!ch) { svg.replaceChildren(); return; }
      const b = mx.getBoundingClientRect();
      const pts = [];
      ch.steps.forEach((s, i) => {
        const c = document.getElementById('c-' + s.t);
        if (!c) return;
        c.classList.add('hot');
        c.dataset.step = c.dataset.step ? c.dataset.step + ' · ' + (i + 1) : String(i + 1);
        if (c.classList.contains('off')) return;
        const r = c.getBoundingClientRect();
        pts.push([r.left - b.left + r.width / 2, r.top - b.top + r.height / 2]);
      });
      svg.setAttribute('viewBox', `0 0 ${Math.round(b.width)} ${Math.round(b.height)}`);
      if (pts.length < 2) { svg.replaceChildren(); return; }
      let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
      for (let i = 1; i < pts.length; i++) {
        const [x0, y0] = pts[i - 1];
        const [x1, y1] = pts[i];
        const mid = (x0 + x1) / 2;
        d += ` C${mid.toFixed(1)},${y0.toFixed(1)} ${mid.toFixed(1)},${y1.toFixed(1)} ${x1.toFixed(1)},${y1.toFixed(1)}`;
      }
      svg.innerHTML = `<path d="${d}"/>` + pts.map((p) => `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="4"/>`).join('');
    };

    const renderInfo = () => {
      const ch = CH[st.chain];
      if (!ch) { info.hidden = true; info.replaceChildren(); return; }
      info.hidden = false;
      info.innerHTML = `<b>Angriffskette: ${esc(ch.name)} (${esc(ch.year)})</b>`
        + `<span class="ci-s">${esc(ch.summary)} Die Nummern zeigen die Reihenfolge.</span>`
        + `<a href="${esc(ch.source.url)}" rel="noopener">Quelle: ${esc(ch.source.label)}</a>`
        + `<button type="button" class="lnk" data-chainoff>Ausblenden</button>`;
    };

    const setChain = (id, scroll, auto = false) => {
      st.chain = CH[id] ? id : '';
      st.autoChain = auto && !!st.chain;
      chainSel.value = st.chain;
      renderInfo();
      draw();
      if (st.chain && scroll) {
        const first = document.getElementById('c-' + CH[st.chain].steps[0].t);
        if (first) {
          const left = first.getBoundingClientRect().left - mx.getBoundingClientRect().left;
          wrap.scrollTo({ left: Math.max(0, left - 48), behavior: calm ? 'auto' : 'smooth' });
        }
      }
    };

    // ------------------------------------------------------------ Detail-Dialog
    const dlg = $('#dlg');
    const body = $('#dlg-body');
    const openLink = $('#dlg-open');
    const copyBtn = $('#dlg-copy');
    let opening = false;
    const openT = async (id, setHash) => {
      const cell = document.getElementById('c-' + id);
      if (!cell || opening) return;
      opening = true;
      const href = cell.getAttribute('href');
      try {
        const res = await fetch(href);
        if (!res.ok) throw new Error('http');
        const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
        const art = doc.querySelector('article.tech');
        if (!art) throw new Error('kein Artikel');
        const base = new URL(href, location.href);
        art.querySelectorAll('a[href]').forEach((a) => a.setAttribute('href', new URL(a.getAttribute('href'), base).href));
        const h = art.querySelector('h1');
        if (h) {
          const h2 = document.createElement('h2');
          h2.className = h.className;
          h2.id = 'dlg-title';
          h2.textContent = h.textContent;
          h.replaceWith(h2);
        }
        const x = prof.s ? prof.by[id] : null;
        if (x && x.ok) {
          const tags = art.querySelector('.tags');
          if (tags) tags.insertAdjacentHTML('beforebegin', `<p class="pfor">Für Ihr Produkt: ${C.badge(x)} <b>${esc(C.LV[x.lvl])}</b> · Wahrscheinlichkeit ${x.w} × Auswirkung ${x.a} · ausgelöst durch ${esc(C.why(x))}</p>`);
        } else if (x) {
          const tags = art.querySelector('.tags');
          if (tags) tags.insertAdjacentHTML('beforebegin', '<p class="pfor na">Trifft Ihr Produktprofil nicht.</p>');
        }
        body.replaceChildren(document.importNode(art, true));
        openLink.href = base.href;
        copyBtn.dataset.copy = doc.querySelector('link[rel=canonical]')?.href || base.href;
        if (!dlg.open) dlg.showModal();
        dlg.scrollTop = 0;
        if (setHash && !prof.s) history.replaceState(null, '', '#' + id.toLowerCase());
      } catch (_) {
        location.href = href;
      } finally {
        opening = false;
      }
    };
    $('#dlg-x').addEventListener('click', () => dlg.close());
    dlg.addEventListener('click', (ev) => { if (ev.target === dlg) dlg.close(); });
    dlg.addEventListener('close', () => {
      if (/^#ctm-t\d{3}$/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
    });

    mx.addEventListener('click', (ev) => {
      const c = ev.target.closest('.cell');
      if (!c || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0) return;
      ev.preventDefault();
      openT(c.dataset.id, true);
    });
    info.addEventListener('click', (ev) => {
      if (ev.target.closest('[data-chainoff]')) setChain('', false);
    });
    document.addEventListener('click', (ev) => {
      const o = ev.target.closest('[data-open]');
      if (o) { ev.preventDefault(); openT(o.dataset.open, true); return; }
      const b = ev.target.closest('[data-chain]');
      if (!b) return;
      setChain(b.dataset.chain, true);
      $('#matrix').scrollIntoView({ behavior: calm ? 'auto' : 'smooth' });
    });

    q.addEventListener('input', () => { st.q = q.value; apply(); });
    craSel.addEventListener('change', () => { st.cra = craSel.value; apply(); });
    chainSel.addEventListener('change', () => setChain(chainSel.value, true));
    only.addEventListener('change', apply);
    $('#reset').addEventListener('click', () => {
      st.cra = ''; st.q = '';
      q.value = ''; craSel.value = ''; only.checked = false;
      setChain('', false);
      apply();
    });

    // ------------------------------------------------------------ Produkt-Check
    const pOut = $('#p-out');
    const pEmpty = $('#p-empty');
    const pName = $('#p-name');
    const pMore = $('#pmore');
    const pAssume = $('#p-assume');
    const typeIn = $$('input[name="p-type"]');
    const reachIn = $$('input[name="p-reach"]');
    const featIn = $$('#pmore input[type="checkbox"]');
    const reqRows = $$('.req-row');
    const craFlag = $('#cra-flag');

    const readForm = () => {
      const t = typeIn.find((i) => i.checked);
      if (!t) return null;
      const s = new Set([t.value]);
      const r = reachIn.find((i) => i.checked);
      s.add(r ? r.value : 'it');
      featIn.forEach((i) => { if (i.checked) s.add(i.value); });
      return s;
    };
    const writeForm = (s) => {
      [...typeIn, ...reachIn, ...featIn].forEach((i) => { i.checked = !!s && s.has(i.value); });
    };

    const renderCra = () => {
      if (!prof.s) {
        craFlag.hidden = true;
        reqRows.forEach((row) => {
          const bar = row.querySelector('.bar');
          bar.style.width = bar.dataset.w + '%';
          row.querySelector('.req-bar b').textContent = row.dataset.n;
          row.classList.remove('na');
          row.querySelectorAll('.req-ts a').forEach((a) => a.classList.remove('na'));
        });
        return;
      }
      const load = Object.fromEntries(C.craLoad(prof.res).map((l) => [l.c.id, l]));
      const max = Math.max(1, ...Object.values(load).map((l) => l.n));
      reqRows.forEach((row) => {
        const l = load[row.dataset.id];
        row.querySelector('.bar').style.width = Math.round(100 * l.n / max) + '%';
        row.querySelector('.req-bar b').textContent = l.n;
        row.classList.toggle('na', l.n === 0);
        row.querySelectorAll('.req-ts a').forEach((a) => a.classList.toggle('na', !prof.by[a.dataset.t]?.ok));
      });
      const p1 = Object.values(load).filter((l) => l.c.part === 'I');
      craFlag.hidden = false;
      craFlag.innerHTML = `<b>Ihr Profil:</b> ${p1.filter((l) => l.n).length} von ${p1.length} Produktanforderungen betroffen. Zahlen und Balken zeigen nur die Techniken, die Ihr Produkt treffen. <a href="#profil">Profil ändern</a>`;
    };

    const renderResult = () => {
      const has = !!prof.s;
      pOut.hidden = !has;
      pEmpty.hidden = has;
      pAssume.hidden = !has;
      if (!has) { $('#p-live').textContent = ''; return; }
      const on = C.sorted(prof.res);
      const cnt = C.counts(prof.res);
      $('#p-n').textContent = on.length;
      const dist = $('#p-dist');
      dist.innerHTML = C.ORDER.map((k) => (cnt[k] ? `<span class="seg lv-${k}" style="flex-grow:${cnt[k]}"></span>` : '')).join('');
      dist.setAttribute('aria-label', C.ORDER.map((k) => `${cnt[k]} ${C.LV[k]}`).join(', '));
      $('#p-legend').innerHTML = C.ORDER.map((k) => `<li><i class="dot lv-${k}"></i>${cnt[k]} ${C.LV[k]}</li>`).join('');
      $('#p-fp').innerHTML = C.D.tac.map((ta) => `<span class="mfp-col">${C.D.T.filter((t) => t.ta === ta.id).map((t) => { const x = prof.by[t.id]; return `<i class="${x.ok ? 'lv-' + x.lvl : 'na'}"></i>`; }).join('')}</span>`).join('');
      $('#p-top').innerHTML = on.slice(0, 5).map((x) => `<li><button type="button" class="ptop-b" data-open="${x.t.id}">${C.badge(x)}<span class="nm">${esc(x.t.n)}</span></button><span class="why">${esc(C.why(x))}</span></li>`).join('');
      const load = C.craLoad(prof.res).filter((l) => l.c.part === 'I' && l.n).sort((a, b) => b.n - a.n || b.sum - a.sum).slice(0, 3);
      $('#p-cra').innerHTML = load.map((l) => `<li><a href="anforderung/${l.c.slug}.html"><b>${esc(l.c.id)}</b> ${esc(l.c.s)}</a><span>${l.n} Techniken</span></li>`).join('');
      const hash = '#' + C.encode(prof.s, prof.name);
      $('#p-report').href = 'profil.html' + hash;
      const g = (gid) => C.G[gid].opts.filter((c) => prof.s.has(c)).map(C.short);
      const parts = [C.short(C.reachOf(prof.s)), g('if').join(', '), g('fn').join(', '), g('tech').join(', ')].filter(Boolean);
      pAssume.innerHTML = `<b>Annahmen:</b> ${esc(parts.join(' · '))} <button type="button" class="lnk" id="p-adjust">anpassen</button>`;
      $('#p-live').textContent = `${on.length} von ${prof.res.length} Techniken treffen Ihr Produkt, ${cnt.k} kritisch, ${cnt.h} hoch.`;
    };

    let hashTimer = 0;
    const update = (writeHash = true) => {
      prof.s = readForm();
      prof.name = pName.value.trim().slice(0, 60);
      prof.res = prof.s ? C.evaluate(prof.s) : null;
      prof.by = prof.res ? Object.fromEntries(prof.res.map((x) => [x.t.id, x])) : {};
      onlyWrap.hidden = !prof.s;
      if (!prof.s) only.checked = false;
      if (prof.s && st.autoChain) setChain('', false);
      renderResult();
      renderCra();
      apply();
      if (writeHash) {
        clearTimeout(hashTimer);
        hashTimer = setTimeout(() => {
          const url = location.pathname + location.search + (prof.s ? '#' + C.encode(prof.s, prof.name) : '');
          history.replaceState(null, '', url);
        }, 120);
      }
    };

    if (C) {
      typeIn.forEach((i) => i.addEventListener('change', () => {
        const s = new Set([i.value, ...C.P.presets[i.value]]);
        writeForm(s);
        update();
      }));
      [...reachIn, ...featIn].forEach((i) => i.addEventListener('change', () => {
        if (!typeIn.some((x) => x.checked)) return;
        update();
      }));
      pName.addEventListener('input', () => update());
      pAssume.addEventListener('click', (ev) => {
        if (!ev.target.closest('#p-adjust')) return;
        pMore.open = true;
        pMore.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' });
        (reachIn.find((i) => i.checked) || reachIn[0]).focus({ preventScroll: true });
      });
      $('#p-csv').addEventListener('click', () => { if (prof.s) C.save(C.fileName(prof.s, prof.name), C.register(prof.s)); });
      $('#p-link').addEventListener('click', async (ev) => {
        const b = ev.currentTarget;
        const url = C.D.site + '#' + C.encode(prof.s, prof.name);
        try { await navigator.clipboard.writeText(url); flash(b, 'Kopiert'); } catch (_) { flash(b, url); }
      });
      $('#p-reset').addEventListener('click', () => {
        writeForm(null);
        pName.value = '';
        update();
        typeIn[0].focus();
      });
    } else {
      $('#profil').hidden = true;
    }

    // ------------------------------------------------------------ Routing
    const route = () => {
      const p = C && C.decode(location.hash);
      if (p) {
        writeForm(p.s);
        pName.value = p.name;
        if (p.name) pMore.open = true;
        update(false);
        $('#profil').scrollIntoView();
        return;
      }
      const h = decodeURIComponent(location.hash.slice(1));
      if (/^ctm-t\d{3}$/.test(h)) openT(h.toUpperCase(), false);
      else if (CH[h]) { setChain(h, true); $('#matrix').scrollIntoView(); }
    };
    window.addEventListener('hashchange', route);

    const ro = new ResizeObserver(() => draw());
    ro.observe(mx);
    if (document.fonts) document.fonts.ready.then(draw);

    apply();
    if (location.hash) route();
    if (!st.chain && !prof.s) setChain('kette-stuxnet-2010', false, true);
  }
}
