// Histograma em log10 com a normal ajustada
dash.draw('hist', (el) => {
  if (!EA.guard(el, ['histograma_log'])) return;
  const r = EA.rows('histograma_log').sort((a, b) => a.x0 - b.x0);
  const W = el.clientWidth; if (!W || !r.length) return;
  const H = 280;
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Histograma do log10 das quantidades declaradas, com a curva normal ajustada');
  const maxY = d3.max(r, (d) => Math.max(d.registros, d.esperado_normal)) || 1;
  const y = d3.scaleLinear([0, maxY * 1.05]).nice();
  const ticks = y.ticks(5);
  const m = {t: 10, r: 14, b: 24, l: Math.ceil(EA.measure(svg, ticks.map(EA.fmt.n))) + 10};
  const iw = Math.max(40, W - m.l - m.r), ih = H - m.t - m.b;
  y.range([ih, 0]);
  const x = d3.scaleLinear([d3.min(r, (d) => d.x0), d3.max(r, (d) => d.x1)], [0, iw]);
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  EA.yAxis(g, y, ticks, EA.fmt.n, iw);
  const xt = d3.range(Math.ceil(x.domain()[0]), Math.floor(x.domain()[1]) + 1).map((k) => ({v: k, label: EA.fmt.t(Math.pow(10, k))}));
  EA.xLabels(g, xt, x, ih, 44);
  g.append('g').selectAll('rect').data(r).join('rect').attr('x', (d) => x(d.x0) + 0.5).attr('width', (d) => Math.max(0.5, x(d.x1) - x(d.x0) - 1)).attr('y', (d) => y(d.registros)).attr('height', (d) => ih - y(d.registros)).style('fill', dash.colors[0]);
  g.append('path').datum(r).attr('d', d3.line().x((d) => x((d.x0 + d.x1) / 2)).y((d) => y(d.esperado_normal))).style('fill', 'none').style('stroke', dash.colors[1]).style('stroke-width', 2);
  const tt = EA.tip(el);
  g.append('g').selectAll('rect').data(r).join('rect').attr('x', (d) => x(d.x0)).attr('width', (d) => x(d.x1) - x(d.x0)).attr('height', ih).style('fill', 'transparent')
    .on('pointermove', (ev, d) => tt.show(ev, [EA.fmt.t(Math.pow(10, d.x0)) + ' a ' + EA.fmt.t(Math.pow(10, d.x1)) + ' t/ano', 'Registros: ' + EA.fmt.n(d.registros), 'Esperado pela normal: ' + EA.fmt.n(d.esperado_normal)]))
    .on('pointerleave', () => tt.hide());
});

// Q-Q normal
dash.draw('qq', (el) => {
  if (!EA.guard(el, ['qq'])) return;
  const r = EA.rows('qq').sort((a, b) => a.prob - b.prob);
  const W = el.clientWidth; if (!W || !r.length) return;
  const H = 280;
  const lo = Math.min(d3.min(r, (d) => d.z_teorico), d3.min(r, (d) => d.z_amostral));
  const hi = Math.max(d3.max(r, (d) => d.z_teorico), d3.max(r, (d) => d.z_amostral));
  const dom = [Math.floor(lo), Math.ceil(hi)];
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Gráfico Q-Q dos percentis padronizados do log10 contra a normal');
  const m = {t: 10, r: 14, b: 38, l: 44};
  const iw = Math.max(40, W - m.l - m.r), ih = H - m.t - m.b;
  const x = d3.scaleLinear(dom, [0, iw]), y = d3.scaleLinear(dom, [ih, 0]);
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  const ticks = d3.range(dom[0], dom[1] + 1);
  EA.yAxis(g, y, ticks, (d) => String(d).replace('-', '−'), iw);
  EA.xLabels(g, ticks.map((v) => ({v, label: String(v).replace('-', '−')})), x, ih, 24);
  g.append('text').attr('class', 'ea-ax').attr('x', iw / 2).attr('y', ih + 32).attr('text-anchor', 'middle').text('Quantil teórico da normal (z)');
  g.append('line').attr('x1', x(dom[0])).attr('y1', y(dom[0])).attr('x2', x(dom[1])).attr('y2', y(dom[1])).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '4 3');
  g.append('g').selectAll('circle').data(r).join('circle').attr('cx', (d) => x(d.z_teorico)).attr('cy', (d) => y(d.z_amostral)).attr('r', 3).style('fill', dash.colors[0]);
  const tt = EA.tip(el);
  const del = d3.Delaunay.from(r, (d) => x(d.z_teorico), (d) => y(d.z_amostral));
  g.append('rect').attr('width', iw).attr('height', ih).style('fill', 'transparent')
    .on('pointermove', (ev) => { const [mx, my] = d3.pointer(ev); const d = r[del.find(mx, my)]; tt.show(ev, ['Percentil ' + EA.fmt.d1(d.prob * 100), 'Valor: ' + EA.fmt.t(Math.pow(10, d.log10_t)) + ' t/ano', 'z observado: ' + EA.fmt.d2(d.z_amostral) + ' · z teórico: ' + EA.fmt.d2(d.z_teorico)]); })
    .on('pointerleave', () => tt.hide());
});

// Boxplots horizontais em escala log
dash.draw('box', (el) => {
  if (!EA.guard(el, ['boxplot'])) return;
  const dim = EA.dim();
  let r = EA.rows('boxplot').filter((d) => d.dim === dim);
  if (dim === 'ano') r.sort((a, b) => +a.grupo - +b.grupo); else r.sort((a, b) => b.mediana - a.mediana);
  const W = el.clientWidth; if (!W || !r.length) return;
  const above = dim === 'categoria', rowH = above ? 44 : 26;
  const svg = d3.select(el).append('svg').attr('width', W).attr('role', 'img').attr('aria-label', 'Boxplots das quantidades declaradas por ' + EA.dimNome[dim].toLowerCase() + ', em escala logarítmica');
  const lw = above ? 0 : EA.measure(svg, r.map((d) => d.grupo), 'ea-lab') + 10;
  const cw = EA.measure(svg, r.map((d) => '▲ ' + EA.fmt.n(d.out_alto)), 'ea-val') + 10;
  const m = {t: 4, b: 24};
  const iw = Math.max(60, W - lw - cw), H = r.length * rowH + m.t + m.b;
  svg.attr('height', H);
  const x = d3.scaleLog([d3.min(r, (d) => d.w_lo) * 0.8, d3.max(r, (d) => d.w_hi) * 1.25], [lw, lw + iw]);
  const ticks = d3.range(Math.ceil(Math.log10(x.domain()[0])), Math.floor(Math.log10(x.domain()[1])) + 1);
  const g = svg.append('g').attr('transform', `translate(0,${m.t})`);
  const ih = r.length * rowH;
  g.append('g').selectAll('line').data(ticks).join('line').attr('x1', (k) => x(Math.pow(10, k))).attr('x2', (k) => x(Math.pow(10, k))).attr('y1', 0).attr('y2', ih).style('stroke', 'var(--cds-chart-grid)');
  EA.xLabels(g, ticks.map((k) => ({v: Math.pow(10, k), label: EA.fmt.t(Math.pow(10, k))})), x, ih, 44);
  const row = g.selectAll('g.b').data(r).join('g').attr('class', 'b').attr('transform', (d, i) => `translate(0,${i * rowH})`);
  const by = above ? 22 : 5, bh = above ? 16 : rowH - 10, cy = by + bh / 2;
  if (above) row.append('text').attr('class', 'ea-lab').attr('x', 0).attr('y', 13).text((d) => d.grupo + ' (n = ' + EA.fmt.n(d.n) + ')').each(function () { EA.fit(this, W - 4); });
  else row.append('text').attr('class', 'ea-lab').attr('x', lw - 10).attr('y', cy).attr('dy', '0.32em').attr('text-anchor', 'end').text((d) => d.grupo);
  row.append('line').attr('x1', (d) => x(d.w_lo)).attr('x2', (d) => x(d.w_hi)).attr('y1', cy).attr('y2', cy).style('stroke', 'var(--cds-chart-axis)');
  row.append('line').attr('x1', (d) => x(d.w_lo)).attr('x2', (d) => x(d.w_lo)).attr('y1', by + 3).attr('y2', by + bh - 3).style('stroke', 'var(--cds-chart-axis)');
  row.append('line').attr('x1', (d) => x(d.w_hi)).attr('x2', (d) => x(d.w_hi)).attr('y1', by + 3).attr('y2', by + bh - 3).style('stroke', 'var(--cds-chart-axis)');
  row.append('rect').attr('x', (d) => x(d.q1)).attr('width', (d) => Math.max(1, x(d.q3) - x(d.q1))).attr('y', by).attr('height', bh).attr('rx', 2).style('fill', dash.colors[0]).style('fill-opacity', 0.35).style('stroke', dash.colors[0]);
  row.append('line').attr('x1', (d) => x(d.mediana)).attr('x2', (d) => x(d.mediana)).attr('y1', by).attr('y2', by + bh).style('stroke', 'var(--color-fg)').style('stroke-width', 2);
  row.append('text').attr('class', 'ea-val').attr('x', lw + iw + 6).attr('y', cy).attr('dy', '0.32em').style('fill', (d) => (d.out_alto > 0 ? 'var(--cds-chart-status-critical)' : 'var(--cds-text-secondary)')).text((d) => (d.out_alto > 0 ? '▲ ' + EA.fmt.n(d.out_alto) : '–'));
  const tt = EA.tip(el);
  row.append('rect').attr('width', W).attr('height', rowH).style('fill', 'transparent')
    .on('pointermove', (ev, d) => tt.show(ev, [d.grupo, 'n = ' + EA.fmt.n(d.n), 'Q1 ' + EA.fmt.t(d.q1) + ' · mediana ' + EA.fmt.t(d.mediana) + ' · Q3 ' + EA.fmt.t(d.q3) + ' t', 'Bigodes: ' + EA.fmt.t(d.w_lo) + ' a ' + EA.fmt.t(d.w_hi) + ' t', 'Cerca superior: ' + EA.fmt.t(d.ls15) + ' t (externa: ' + EA.fmt.t(d.ls3) + ' t)', 'Acima da cerca: ' + EA.fmt.n(d.out_alto) + ' (' + EA.fmt.p(d.pct_out_alto) + ') · acima da externa: ' + EA.fmt.n(d.ext_alto)]))
    .on('pointerleave', () => tt.hide());
});

// Tabelas
dash.draw('t-norm', (el) => {
  if (!EA.tableState(el, 'normalidade', 10)) return;
  const f = EA.fmt;
  el.replaceChildren(...EA.rows('normalidade').map((d) => {
    const tr = document.createElement('tr'); tr.dataset.key = d.id;
    const med = d.transformacao.startsWith('Bruto') ? f.t(d.mediana) + ' t' : f.d2(d.mediana);
    [[d.transformacao], [f.n(d.n), 'n'], [med, 'n'], [f.d2(d.assimetria), 'n'], [f.d2(d.curtose), 'n'], [f.d3(d.shapiro_w), 'n'], [f.pv(d.shapiro_p), 'n'], [f.s(d.dagostino_k2), 'n'], [f.s(d.anderson_a2), 'n'], [f.d3(d.ks_d), 'n']].forEach(([v, c]) => EA.cell(tr, v, c));
    return tr;
  }));
});
dash.draw('t-kw', (el) => {
  if (!EA.tableState(el, 'kruskal', 6)) return;
  const f = EA.fmt;
  el.replaceChildren(...EA.rows('kruskal').sort((a, b) => b.epsilon2 - a.epsilon2).map((d) => {
    const tr = document.createElement('tr'); tr.dataset.key = d.id;
    [[EA.dimNome[d.dim] || d.dim], [f.n(d.grupos), 'n'], [f.n(d.n), 'n'], [f.s(d.h), 'n'], [f.pv(d.p), 'n'], [f.d3(d.epsilon2), 'n']].forEach(([v, c]) => EA.cell(tr, v, c));
    return tr;
  }));
});
dash.draw('t-pares', (el) => {
  if (!EA.tableState(el, 'metodologia_pares', 6)) return;
  const f = EA.fmt;
  el.replaceChildren(...EA.rows('metodologia_pares').map((d) => {
    const tr = document.createElement('tr'); tr.dataset.key = d.id;
    [[d.comparacao], [f.t(d.mediana1_t), 'n'], [f.t(d.mediana2_t), 'n'], [f.d1(d.razao_medianas) + '×', 'n'], [f.pv(d.p_bonferroni), 'n'], [f.d2(d.delta_cliff), 'n']].forEach(([v, c]) => EA.cell(tr, v, c));
    return tr;
  }));
});
dash.draw('t-benford', (el) => {
  if (!EA.tableState(el, 'benford_resumo', 5)) return;
  const f = EA.fmt;
  el.replaceChildren(...EA.rows('benford_resumo').map((d) => {
    const tr = document.createElement('tr'); tr.dataset.key = d.id;
    [[d.versao], [f.n(d.n), 'n'], [f.s(d.chi2), 'n'], [f.d3(d.mad), 'n'], [d.classe]].forEach(([v, c]) => EA.cell(tr, v, c));
    return tr;
  }));
});

// Benford
dash.draw('benford', (el) => {
  if (!EA.guard(el, ['benford'])) return;
  const all = EA.rows('benford');
  const a = all.filter((d) => d.versao.startsWith('Todos')).sort((p, q) => p.digito - q.digito);
  const s = all.filter((d) => !d.versao.startsWith('Todos')).sort((p, q) => p.digito - q.digito);
  const W = el.clientWidth; if (!W || !a.length) return;
  const H = 240, m = {t: 10, r: 10, b: 24, l: 40};
  const iw = Math.max(40, W - m.l - m.r), ih = H - m.t - m.b;
  const x = d3.scaleBand(d3.range(1, 10), [0, iw]).padding(0.25);
  const y = d3.scaleLinear([0, d3.max(all, (d) => Math.max(d.obs_pct, d.esp_pct)) * 1.1], [ih, 0]).nice();
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Distribuição do primeiro dígito comparada à Lei de Benford');
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  EA.yAxis(g, y, y.ticks(5), (d) => d + '%', iw);
  EA.xLabels(g, d3.range(1, 10).map((v) => ({v, label: String(v)})), (v) => x(v) + x.bandwidth() / 2, ih, 12);
  g.append('g').selectAll('rect').data(a).join('rect').attr('x', (d) => x(d.digito)).attr('width', x.bandwidth()).attr('y', (d) => y(d.obs_pct)).attr('height', (d) => ih - y(d.obs_pct)).attr('rx', 2).style('fill', dash.colors[0]);
  g.append('path').datum(a).attr('d', d3.line().x((d) => x(d.digito) + x.bandwidth() / 2).y((d) => y(d.esp_pct))).style('fill', 'none').style('stroke', 'var(--color-fg)').style('stroke-width', 1.5).style('stroke-dasharray', '4 3');
  g.append('g').selectAll('circle').data(s).join('circle').attr('cx', (d) => x(d.digito) + x.bandwidth() / 2).attr('cy', (d) => y(d.obs_pct)).attr('r', 4).style('fill', dash.colors[1]);
  const tt = EA.tip(el);
  g.append('g').selectAll('rect').data(a).join('rect').attr('x', (d) => x(d.digito)).attr('width', x.bandwidth()).attr('height', ih).style('fill', 'transparent')
    .on('pointermove', (ev, d) => { const z = s.find((q) => q.digito === d.digito); tt.show(ev, ['Dígito ' + d.digito, 'Todos > 0: ' + EA.fmt.p(d.obs_pct), 'Sem o piso: ' + EA.fmt.p(z ? z.obs_pct : null), 'Benford: ' + EA.fmt.p(d.esp_pct)]); })
    .on('pointerleave', () => tt.hide());
});

// Variação ano a ano (Δlog10)
dash.draw('var', (el) => {
  if (!EA.guard(el, ['variacao_anual'])) return;
  const r = EA.rows('variacao_anual').sort((a, b) => a.centro - b.centro);
  const W = el.clientWidth; if (!W || !r.length) return;
  const H = 260;
  const maxY = d3.max(r, (d) => d.pares) || 1;
  const y = d3.scaleSymlog().constant(1).domain([0, maxY * 1.3]);
  const ticks = [0].concat(d3.range(0, Math.ceil(Math.log10(maxY * 1.3)) + 1).map((k) => Math.pow(10, k)));
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Distribuição da variação em log10 entre anos seguidos da mesma série, com picos em zero e em mais ou menos três');
  const m = {t: 10, r: 14, b: 24, l: Math.ceil(EA.measure(svg, ticks.map(EA.fmt.n))) + 10};
  const iw = Math.max(40, W - m.l - m.r), ih = H - m.t - m.b;
  y.range([ih, 0]);
  const x = d3.scaleLinear([-6.05, 6.05], [0, iw]);
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  EA.yAxis(g, y, ticks, EA.fmt.n, iw);
  const lab = {'-6': '÷1 mi', '-3': '÷1.000', '-2': '÷100', '-1': '÷10', 0: 'igual', 1: '×10', 2: '×100', 3: '×1.000', 6: '×1 mi'};
  const order = [0, 3, -3, 6, -6, 1, -1, 2, -2];
  const chosen = [];
  order.forEach((v) => { if (chosen.every((c) => Math.abs(x(c) - x(v)) >= 50)) chosen.push(v); });
  g.append('g').attr('class', 'ea-ax').selectAll('text').data(chosen).join('text').attr('x', (v) => x(v)).attr('y', ih + 16).attr('text-anchor', 'middle').text((v) => lab[v]);
  const bw = Math.max(1, x(0.1) - x(0) - 0.5);
  const col = (d) => (Math.abs(Math.abs(d.centro) - 3) < 0.06 ? 'var(--cds-chart-status-critical)' : Math.abs(d.centro) < 0.06 ? 'var(--color-fg-muted)' : dash.colors[0]);
  g.append('g').selectAll('rect').data(r).join('rect').attr('x', (d) => x(d.centro) - bw / 2).attr('width', bw).attr('y', (d) => y(d.pares)).attr('height', (d) => ih - y(d.pares)).style('fill', col);
  const tt = EA.tip(el);
  g.append('rect').attr('width', iw).attr('height', ih).style('fill', 'transparent')
    .on('pointermove', (ev) => {
      const [mx] = d3.pointer(ev);
      const d = r[d3.minIndex(r, (q) => Math.abs(x(q.centro) - mx))];
      const fator = Math.pow(10, d.centro);
      tt.show(ev, ['Δlog10 = ' + EA.fmt.d2(d.centro).replace('-', '−'), (d.centro >= 0 ? 'Valor do ano seguinte ≈ ' + EA.fmt.d1(fator) + '× o anterior' : 'Valor do ano seguinte ≈ ' + EA.fmt.d1(1 / fator) + ' vezes menor'), 'Pares: ' + EA.fmt.n(d.pares)]);
    })
    .on('pointerleave', () => tt.hide());
});

// Curva de Lorenz
dash.draw('lorenz', (el) => {
  if (!EA.guard(el, ['lorenz'])) return;
  const all = EA.rows('lorenz');
  const vs = [all.filter((d) => d.versao === 'Bruta'), all.filter((d) => d.versao !== 'Bruta')].map((a) => a.sort((p, q) => p.pct_cnpjs - q.pct_cnpjs));
  const W = el.clientWidth; if (!W || !vs[0].length) return;
  const H = 260, m = {t: 10, r: 14, b: 38, l: 44};
  const iw = Math.max(40, W - m.l - m.r), ih = H - m.t - m.b;
  const x = d3.scaleLinear([0, 100], [0, iw]), y = d3.scaleLinear([0, 100], [ih, 0]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Curva de Lorenz da carga declarada por CNPJ em 2024, bruta e sem valores acima da cerca de Tukey');
  const g = svg.append('g').attr('transform', `translate(${m.l},${m.t})`);
  EA.yAxis(g, y, [0, 25, 50, 75, 100], (d) => d + '%', iw);
  EA.xLabels(g, [0, 25, 50, 75, 100].map((v) => ({v, label: v + '%'})), x, ih, 30);
  g.append('text').attr('class', 'ea-ax').attr('x', iw / 2).attr('y', ih + 32).attr('text-anchor', 'middle').text('CNPJs, do menor para o maior');
  g.append('line').attr('x1', 0).attr('y1', ih).attr('x2', iw).attr('y2', 0).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '4 3');
  vs.forEach((v, i) => g.append('path').datum(v).attr('d', d3.line().x((d) => x(d.pct_cnpjs)).y((d) => y(d.pct_carga))).style('fill', 'none').style('stroke', dash.colors[i]).style('stroke-width', 2));
  const tt = EA.tip(el);
  g.append('rect').attr('width', iw).attr('height', ih).style('fill', 'transparent')
    .on('pointermove', (ev) => {
      const [mx] = d3.pointer(ev);
      const i = d3.minIndex(vs[0], (q) => Math.abs(x(q.pct_cnpjs) - mx));
      const a = vs[0][i], b = vs[1][i];
      tt.show(ev, [EA.fmt.d1(a.pct_cnpjs) + '% dos CNPJs com menor carga', 'Somam ' + EA.fmt.p(a.pct_carga) + ' da carga bruta', 'e ' + EA.fmt.p(b ? b.pct_carga : null) + ' da carga sem valores acima da cerca']);
    })
    .on('pointerleave', () => tt.hide());
});
