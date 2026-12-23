/* The front page's chart and the filters of the long tables. Without this script every page still shows all its numbers. */
(() => {
  const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];

  // On phones the page links stand in one row that can be pushed sideways: bring the current one into view.
  const here = $('.top [aria-current]'), bar = here?.closest('nav');
  if (bar) bar.scrollLeft = here.offsetLeft - 40;

  // On phones the numbers under the chart are closed at first.
  if (innerWidth <= 760) $$('.lab-bench .nums').forEach(d => { d.open = false; });

  // ---------------------------------------------------------------- the 90-day chart
  const src = $('#chart-data');
  if (src) {
    const D = JSON.parse(src.textContent), W = Object.keys(D.days), CITY = { w: 'Wuhan', c: 'Chongqing' };
    const bench = $('.lab-bench'), msel = $('#msel'), q = new URLSearchParams(location.search);
    const state = { m: D.measure[q.get('measure')] ? q.get('measure') : msel.value, h: D.heat[q.get('heat')] ? q.get('heat') : 'anyhw3' };
    const get = (h, m, c, w) => D.est[`${h} ${m} ${c} ${w}`];

    const box = (r, w, text) => {
      const el = document.createElement(text ? 'div' : 'i');
      el.className = `est ${w}${r[3] ? ' sig' : ''} ${r[0] < 0 ? 'dn' : 'up'}`;
      return place(el, r, w, text);
    };
    // A label stands below its box when the estimate is negative, above when it is positive. If it would then cross the zero line,
    // leave the plot or touch something, it is broken differently, moved past the zero line or put on the other side. On phones the labels stand above the plot.
    const tidy = () => {
      if (innerWidth <= 760) { $$('.days .one').forEach(el => el.classList.toggle('one', false)); return; }
      const [lo, hi] = D.heat[state.h].scale, over = (a, b) => a.l < b.r && a.r > b.l && a.t < b.u && a.u > b.t;
      for (const plot of $$('.days .plot')) {
        const H = plot.clientHeight, X = plot.clientWidth, whole = plot.classList.contains('whole'), y = v => (hi - v) / (hi - lo) * H, zero = y(0), labels = [];
        const all = $$('.est', plot).map(el => {
          const g = n => +el.style.getPropertyValue('--' + n), l = whole ? X * .22 : (90 - g('d1')) / 90 * X;
          return { el, l, r: l + (whole ? X * .56 : (g('d1') - g('d0')) / 90 * X), t: y(g('hi')), u: y(g('lo')), dn: g('b') < 0 };
        });
        for (const o of all) {
          const c = o.el.classList, lab = o.el.lastChild, narrow = whole || c.contains('w0_9'), others = [...all.filter(k => k !== o), ...labels];
          const set = (dn, one, gap) => { c.toggle('dn', dn); c.toggle('up', !dn); c.toggle('one', one); lab.style.setProperty('--gap', gap + 'px'); };
          let best;
          for (const dn of [o.dn, !o.dn]) for (const one of [!narrow, narrow]) {
            set(dn, one, 0);
            const h = lab.offsetHeight, w = lab.offsetWidth, r = c.contains('w0_9') ? o.r : (o.l + o.r + w) / 2;
            const at = gap => {
              const t = dn ? o.u + gap : o.t - gap - h, me = { l: r - w, r, t, u: t + h }, cut = zero > me.t + 3 && zero < me.u - 3;
              const bad = 2 * (Math.max(0, -me.t) + Math.max(0, me.u - H) + Math.max(0, -6 - me.l) + Math.max(0, me.r - X - 6)) + (cut ? 25 : 0) + (gap ? 5 + gap / 4 : 0) + 40 * others.filter(k => over(me, k)).length;
              if (!best || bad < best.bad - 3) best = { bad, dn, one, gap, me };
              if (cut && !gap) at(dn ? zero - o.u : o.t - zero);   // just past the zero line
            };
            at(0);
          }
          set(best.dn, best.one, best.gap); labels.push(best.me);
        }
      }
    };
    const place = (el, r, w, text) => {
      const s = el.style; s.setProperty('--d0', D.days[w][1]); s.setProperty('--d1', D.days[w][2]);
      s.setProperty('--b', r[0]); s.setProperty('--lo', r[1]); s.setProperty('--hi', r[2]);
      if (!el.firstChild) { const b = document.createElement('i'); b.className = 'b'; el.append(b); if (text) { const l = document.createElement('span'); l.className = 'lab'; el.append(l); } }
      if (text) { const i = r[4].indexOf(' '), l = el.lastChild; l.textContent = r[4].slice(0, i); const u = document.createElement('small'); u.innerHTML = r[4].slice(i).replace('/', '/<wbr>'); l.append(u); }
      return el;
    };
    // Boxes that stay are moved, so that the eye can follow the change.
    const fill = (plot, list, text) => {
      const old = Object.fromEntries($$('.est', plot).map(el => [W.find(w => el.classList.contains(w)), el]));
      for (const [w, r] of list) {
        if (!r) { old[w]?.remove(); continue; }
        const fresh = box(r, w, text);
        if (old[w]) { old[w].className = fresh.className; place(old[w], r, w, text); } else plot.append(fresh);
      }
    };

    const draw = (first) => {
      const { m, h } = state;
      bench.dataset.heat = h; $('#days').classList.toggle('no-w', !get(h, m, 'Wuhan', 'w0_90'));
      for (const k in CITY) {
        const rows = W.map(w => [w, get(h, m, CITY[k], w)]);
        $(`.days .yax.${k}`).innerHTML = D.heat[h].ticks; $$(`.days .plot.${k} .hl`).forEach(el => { el.innerHTML = D.heat[h].lines; });
        fill($(`.days .plot.${k}:not(.whole)`), rows.slice(0, 3), true);
        fill($(`.days .plot.whole.${k}`), rows.slice(3), true);
        const r = rows[3][1]; $(`.cname.${k} .who`).textContent = r ? `${r[10]} samples, ${r[11]} donors` : 'no estimate for this measure';
        const body = $(`#numbers tbody[data-c="${CITY[k]}"]`);
        $$('tr:not(.g)', body).forEach(t => t.remove());
        for (const [w, v] of rows) {
          if (!v) continue;
          const tr = body.insertRow(), th = document.createElement('th'); th.scope = 'row'; th.textContent = D.days[w][0]; tr.append(th); if (v[3]) tr.className = 'sig';
          v.slice(5).forEach((x, i) => { const td = tr.insertCell(); td.className = 'num n' + (i + 1); td.textContent = x; });
        }
        if (!r) { const tr = body.insertRow(), td = tr.insertCell(); tr.className = 'no'; td.colSpan = 8; td.textContent = 'No estimate for this measure.'; }
      }
      $$('#pick button').forEach(b => {
        b.setAttribute('aria-pressed', b.dataset.m === m);
        for (const k in CITY) { const el = $(`.mini.${k}`, b); if (el.classList.contains('none')) continue; const rows = W.map(w => [w, get(h, b.dataset.m, CITY[k], w)]); fill($('.plot:not(.whole)', el), rows.slice(0, 3)); fill($('.whole', el), rows.slice(3)); }
      });
      $('#chart-title').textContent = D.measure[m].name; $('#chart-sub').textContent = D.heat[h].what + ', in standard deviations (SD).'; $('#sd-note').textContent = D.measure[m].sd;
      msel.value = m; $(`#heat input[value="${h}"]`).checked = true;
      tidy();
      if (!first) {
        $('#say').textContent = `${D.measure[m].name}. ${D.heat[h].name}.`;
        const u = new URL(location); u.searchParams.set('measure', m); u.searchParams.set('heat', h); history.replaceState(null, '', u);
      }
    };
    $('#pick').addEventListener('click', ev => { const b = ev.target.closest('button'); if (b) { state.m = b.dataset.m; draw(); if (innerWidth <= 1120) $('#chart-title').scrollIntoView({ block: 'start' }); } });
    msel.addEventListener('change', () => { state.m = msel.value; draw(); });
    $('#heat').addEventListener('change', ev => { state.h = ev.target.value; draw(); });
    draw(true); document.fonts?.ready.then(tidy); addEventListener('resize', tidy);
  }

  // ---------------------------------------------------------------- filters: every select or checkbox in .filters names a data-attribute of the rows
  for (const form of $$('.filters')) {
    const rows = $$(`#${form.dataset.for} tbody tr`), out = $('output', form), q = new URLSearchParams(location.search);
    const fields = $$('select, input', form), all = rows.reduce((a, r) => a + +(r.dataset.n || 1), 0);
    if (innerWidth <= 1000 && form.dataset.short && !fields.some(f => q.has(f.name))) q.set('measure', form.dataset.short); // narrow screens start with one measure of the long table
    fields.forEach(f => { const v = q.get(f.name); if (v === null) return; if (f.type === 'checkbox') f.checked = v === '1'; else if ([...f.options].some(o => o.value === v)) f.value = v; });
    const run = (ev) => {
      let n = 0;
      for (const r of rows) { const ok = fields.every(f => f.type === 'checkbox' ? !f.checked || r.dataset[f.name] === '1' : !f.value || r.dataset[f.name] === f.value); r.hidden = !ok; if (ok) n += +(r.dataset.n || 1); }
      out.textContent = `${n} of ${all} estimates`;
      $$(`#${form.dataset.for} details`).forEach(d => {
        const sum = list => list.reduce((a, r) => a + +r.dataset.n, 0), mine = $$('tbody tr', d), left = sum(mine.filter(r => !r.hidden)), of = sum(mine);
        $('summary span', d).textContent = left === of ? `${of} estimates` : `${left} of ${of} estimates`; d.classList.toggle('empty', !left);
      });
      if (ev) { const u = new URL(location); fields.forEach(f => { const v = f.type === 'checkbox' ? (f.checked ? '1' : '') : f.value; v ? u.searchParams.set(f.name, v) : u.searchParams.delete(f.name); }); history.replaceState(null, '', u); }
    };
    form.addEventListener('change', run); form.addEventListener('submit', ev => ev.preventDefault()); run();
  }
})();
