(function () {
  const L = d3.formatLocale({decimal: ',', thousands: '.', grouping: [3], currency: ['R$', '']});
  const fInt = L.format(',d'), f1 = L.format(',.1f'), f2 = L.format(',.2f'), f3 = L.format(',.3f'), f2s = L.format(',.2~f'), f3r = L.format(',.3~r');
  function t(v) {
    if (v == null || isNaN(v)) return '—';
    const a = Math.abs(v);
    if (a >= 1e12) return f3r(v / 1e12) + ' tri';
    if (a >= 1e9) return f3r(v / 1e9) + ' bi';
    if (a >= 1e6) return f3r(v / 1e6) + ' mi';
    if (a >= 1e4) return fInt(Math.round(v));
    if (a > 0 && a < 0.01) return L.format('.1~e')(v).replace('e', '×10^');
    return f2s(v);
  }
  const EA = window.EA = {};
  const nul = (fn) => (v) => (v == null || (typeof v === 'number' && isNaN(v)) ? '—' : fn(v));
  EA.fmt = {
    t: t,
    n: nul((v) => fInt(Math.round(v))),
    p: nul((v) => f1(v) + '%'),
    d1: nul((v) => (Math.abs(v) >= 1e4 ? fInt(Math.round(v)) : f1(v))),
    d2: nul((v) => (Math.abs(v) >= 1e4 ? fInt(Math.round(v)) : f2(v))),
    d3: nul((v) => (Math.abs(v) >= 1e4 ? fInt(Math.round(v)) : f3(v))),
    s: nul((v) => (Math.abs(v) >= 100 ? fInt(Math.round(v)) : f2(v))),
    pv: nul((v) => (v < 0.001 ? '< 0,001' : f3(v))),
    txt: nul((v) => String(v))
  };
  EA.polNome = {MP: 'material particulado (MP)', CO: 'monóxido de carbono (CO)', NOx: 'óxidos de nitrogênio (NOx)', SOx: 'óxidos de enxofre (SOx)'};
  EA.dimNome = {metodologia: 'Metodologia', categoria: 'Categoria de atividade', ano: 'Ano-base', uf: 'UF'};
  const pick = (name, ok, def) => { const v = dash.params()[name]; return ok.includes(v) ? v : def; };
  EA.pol = () => pick('pol', ['MP', 'CO', 'NOx', 'SOx'], 'MP');
  EA.dim = () => pick('dim', ['metodologia', 'categoria', 'ano', 'uf'], 'metodologia');
  EA.mapmet = () => pick('mapmet', ['carga_robusta_t', 'cnpjs', 'acima_cerca'], 'carga_robusta_t');
  EA.nivel = () => pick('nivel', ['mun', 'uf'], 'mun');
  EA.rows = (id) => dash.data(id).data.filter((r) => r.pol === EA.pol());
  EA.guard = (el, ids) => {
    for (const id of ids) {
      const s = dash.data(id).status;
      if (s === 'loading') { el.replaceChildren(); el.classList.add('dash-skeleton'); return false; }
      if (s !== 'ok') {
        el.classList.remove('dash-skeleton');
        const p = document.createElement('p');
        p.className = 'ea-err';
        p.textContent = (s === 'error' || s === 'missing') ? 'Não foi possível carregar estes dados.' : '—';
        el.replaceChildren(p);
        return false;
      }
    }
    el.classList.remove('dash-skeleton');
    el.replaceChildren();
    return true;
  };
  EA.tip = (el) => {
    const tp = document.createElement('div');
    tp.className = 'ea-tip';
    el.appendChild(tp);
    return {
      show(ev, lines) {
        tp.replaceChildren(...lines.map((l, i) => { const d = document.createElement('div'); if (i === 0) d.className = 'ea-tip-h'; d.textContent = l; return d; }));
        tp.style.opacity = 1;
        const r = el.getBoundingClientRect();
        let x = ev.clientX - r.left + 12, y = ev.clientY - r.top + 12;
        const w = tp.offsetWidth, h = tp.offsetHeight;
        if (x + w > el.clientWidth) x = Math.max(0, ev.clientX - r.left - w - 12);
        if (y + h > el.clientHeight) y = Math.max(0, ev.clientY - r.top - h - 12);
        tp.style.left = x + 'px'; tp.style.top = y + 'px';
      },
      hide() { tp.style.opacity = 0; }
    };
  };
  EA.fit = (node, maxW) => {
    let s = node.textContent;
    if (node.getComputedTextLength() <= maxW) return;
    while (s.length > 4 && node.getComputedTextLength() > maxW) { s = s.slice(0, -2); node.textContent = s + '…'; }
  };
  EA.measure = (svg, texts, cls) => {
    const g = svg.append('g');
    let w = 0;
    texts.forEach((s) => { const tx = g.append('text').attr('class', cls || 'ea-ax').text(s); w = Math.max(w, tx.node().getComputedTextLength()); });
    g.remove();
    return w;
  };
  // eixo y com linhas de grade
  EA.yAxis = (g, y, ticks, fmt, iw) => {
    g.append('g').selectAll('line').data(ticks).join('line').attr('x1', 0).attr('x2', iw).attr('y1', (d) => y(d)).attr('y2', (d) => y(d)).style('stroke', 'var(--cds-chart-grid)');
    g.append('g').attr('class', 'ea-ax').selectAll('text').data(ticks).join('text').attr('x', -6).attr('y', (d) => y(d)).attr('dy', '0.32em').attr('text-anchor', 'end').text(fmt);
  };
  EA.xLabels = (g, items, xpos, ih, minGap) => {
    const out = [];
    let last = -Infinity;
    items.forEach((d) => { const x = xpos(d.v); if (x - last >= (minGap || 40)) { out.push(d); last = x; } });
    g.append('g').attr('class', 'ea-ax').selectAll('text').data(out).join('text').attr('x', (d) => xpos(d.v)).attr('y', ih + 16).attr('text-anchor', 'middle').text((d) => d.label);
  };
  // barras horizontais com rótulo à esquerda
  EA.hbars = (el, data, o) => {
    const W = el.clientWidth; if (!W || !data.length) return;
    const rowH = 22;
    const svg = d3.select(el).append('svg').attr('width', W).attr('height', data.length * rowH).attr('role', 'img').attr('aria-label', o.aria);
    const vw = EA.measure(svg, data.map((d) => o.fmt(o.value(d))), 'ea-val');
    const lw = EA.measure(svg, data.map(o.label), 'ea-lab') + 8;
    const bw = Math.max(20, W - lw - vw - 10);
    const x = d3.scaleLinear([0, d3.max(data, o.value) || 1], [0, bw]);
    const g = svg.selectAll('g.r').data(data).join('g').attr('class', 'r').attr('transform', (d, i) => `translate(0,${i * rowH})`);
    g.append('text').attr('class', 'ea-lab').attr('x', lw - 8).attr('y', rowH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').text(o.label);
    g.append('rect').attr('x', lw).attr('y', 4).attr('height', rowH - 8).attr('rx', 2).attr('width', (d) => Math.max(o.value(d) > 0 ? 1 : 0, x(o.value(d) || 0))).style('fill', (d) => o.color(d));
    g.append('text').attr('class', 'ea-val').attr('x', (d) => lw + x(o.value(d) || 0) + 6).attr('y', rowH / 2).attr('dy', '0.32em').text((d) => o.fmt(o.value(d)));
    const tt = EA.tip(el);
    g.append('rect').attr('width', W).attr('height', rowH).style('fill', 'transparent')
      .on('pointermove', (ev, d) => tt.show(ev, o.tip(d))).on('pointerleave', () => tt.hide());
  };
  EA.cell = (tr, text, cls) => { const td = document.createElement('td'); if (cls) td.className = cls; td.textContent = text; tr.appendChild(td); };
  EA.tableState = (el, id, cols) => {
    const s = dash.data(id).status;
    if (s === 'ok') return true;
    const tr = document.createElement('tr'); const td = document.createElement('td');
    td.colSpan = cols;
    td.textContent = s === 'loading' ? 'Carregando…' : (s === 'error' || s === 'missing') ? 'Não foi possível carregar estes dados.' : '—';
    tr.appendChild(td); el.replaceChildren(tr);
    return false;
  };

  document.querySelectorAll('.ea-sw[data-c]').forEach((s) => { s.style.background = dash.colors[+s.dataset.c]; });
  const bind = (sel, name, get) => {
    document.querySelectorAll(sel).forEach((s) => { s.value = get(); s.addEventListener('change', () => dash.setParams({[name]: s.value})); });
  };
  bind('#f-pol', 'pol', EA.pol);
  bind('#f-dim', 'dim', EA.dim);
  bind('#f-mapmet', 'mapmet', EA.mapmet);
  bind('#f-nivel', 'nivel', EA.nivel);
  dash.onData(() => {
    [['#f-pol', EA.pol], ['#f-dim', EA.dim], ['#f-mapmet', EA.mapmet], ['#f-nivel', EA.nivel]].forEach(([sel, get]) => {
      document.querySelectorAll(sel).forEach((s) => { if (document.activeElement !== s) s.value = get(); });
    });
  });
})();

dash.draw('polnome', (el) => { el.textContent = EA.polNome[EA.pol()]; });

// número de uma linha (por poluente) de um conjunto de dados, com marcação de origem
dash.draw('v', (el) => {
  const src = el.dataset.s, d = dash.data(src);
  if (d.status !== 'ok') { el.textContent = '—'; el.classList.toggle('dash-skeleton', d.status === 'loading'); return; }
  el.classList.remove('dash-skeleton');
  const p = EA.pol(), k = el.dataset.k, f = el.dataset.f || 'n';
  const row = d.data.find((r) => r.pol === p);
  const s = document.createElement('span');
  s.dataset.source = src; s.dataset.field = k; s.dataset.where = 'pol=' + encodeURIComponent(p);
  s.textContent = row ? EA.fmt[f](row[k]) : '—';
  el.replaceChildren(s);
});
