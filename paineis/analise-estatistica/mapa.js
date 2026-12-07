(function () {
  const metNome = {carga_robusta_t: 'Carga robusta', cnpjs: 'CNPJs declarantes', acima_cerca: 'Registros acima da cerca'};
  const metFmt = (k) => (k === 'carga_robusta_t' ? (v) => EA.fmt.t(v) + ' t' : EA.fmt.n);

  dash.draw('mapa', (el) => {
    if (!EA.guard(el, ['municipios_base', 'mapa_municipios', 'mapa_uf'])) return;
    const W = el.clientWidth; if (!W) return;
    const H = Math.max(320, Math.min(640, Math.round(W * 0.95)));
    const base = dash.data('municipios_base').data;
    const k = EA.mapmet(), nivel = EA.nivel(), fmt = metFmt(k);
    const pts = (nivel === 'uf' ? EA.rows('mapa_uf') : EA.rows('mapa_municipios')).filter((d) => d[k] > 0).sort((a, b) => b[k] - a[k]);
    const proj = d3.geoMercator().fitExtent([[8, 8], [W - 8, H - 8]], {type: 'MultiPoint', coordinates: base.map((d) => [d.lon, d.lat])});
    const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img')
      .attr('aria-label', metNome[k] + ' de ' + EA.pol() + ' em 2024 por ' + (nivel === 'uf' ? 'UF' : 'município') + ', em círculos proporcionais sobre as sedes municipais do Brasil');
    svg.append('g').selectAll('circle').data(base).join('circle')
      .attr('cx', (d) => proj([d.lon, d.lat])[0]).attr('cy', (d) => proj([d.lon, d.lat])[1]).attr('r', 0.9).style('fill', 'var(--cds-chart-muted)');
    const maxV = d3.max(pts, (d) => d[k]) || 1;
    const rMax = nivel === 'uf' ? Math.max(14, W / 16) : Math.max(10, W / 28);
    const rs = d3.scaleSqrt([0, maxV], [0, rMax]);
    const xy = pts.map((d) => proj([d.lon, d.lat]));
    const crit = (d) => d.acima_cerca > 0 && k !== 'acima_cerca';
    svg.append('g').selectAll('circle').data(pts).join('circle')
      .attr('cx', (d, i) => xy[i][0]).attr('cy', (d, i) => xy[i][1]).attr('r', (d) => Math.max(1.5, rs(d[k])))
      .style('fill', (d) => (k === 'acima_cerca' || crit(d) ? 'var(--cds-chart-status-critical)' : dash.colors[0]))
      .style('fill-opacity', 0.55).style('stroke', 'var(--color-bg)').style('stroke-width', 0.5);
    if (nivel === 'uf') {
      svg.append('g').selectAll('text').data(pts).join('text').attr('class', 'ea-lab').attr('x', (d, i) => xy[i][0]).attr('y', (d, i) => xy[i][1]).attr('dy', '0.32em').attr('text-anchor', 'middle').text((d) => d.uf);
    }
    // legenda de tamanho
    const lg = svg.append('g').attr('transform', `translate(12,${H - 12})`);
    [maxV, maxV / 4].forEach((v, i) => {
      const rr = rs(v);
      lg.append('circle').attr('cx', rMax).attr('cy', -rr).attr('r', rr).style('fill', 'none').style('stroke', 'var(--cds-chart-axis)');
      lg.append('text').attr('class', 'ea-val').attr('x', rMax * 2 + 6).attr('y', -rr * 2 - (i ? -2 : 0)).attr('dy', '0.32em').text(fmt(v));
    });
    const tt = EA.tip(el);
    if (!pts.length) return;
    const del = d3.Delaunay.from(xy);
    svg.append('rect').attr('width', W).attr('height', H).style('fill', 'transparent')
      .on('pointermove', (ev) => {
        const [mx, my] = d3.pointer(ev);
        const i = del.find(mx, my);
        const d = pts[i];
        if (Math.hypot(xy[i][0] - mx, xy[i][1] - my) > Math.max(12, rs(d[k]) + 6)) { tt.hide(); return; }
        const head = nivel === 'uf' ? d.uf : d.municipio + ' (' + d.uf + ')';
        tt.show(ev, [head, 'CNPJs: ' + EA.fmt.n(d.cnpjs), 'Carga robusta: ' + EA.fmt.t(d.carga_robusta_t) + ' t', 'Carga bruta: ' + EA.fmt.t(d.carga_bruta_t) + ' t', 'Mediana por registro: ' + EA.fmt.t(d.mediana_t) + ' t', 'Registros acima da cerca: ' + EA.fmt.n(d.acima_cerca)]);
      })
      .on('pointerleave', () => tt.hide());
  });

  dash.draw('ufrank', (el) => {
    if (!EA.guard(el, ['mapa_uf'])) return;
    const k = EA.mapmet(), fmt = metFmt(k);
    const r = EA.rows('mapa_uf').sort((a, b) => b[k] - a[k]);
    EA.hbars(el, r, {label: (d) => d.uf, value: (d) => d[k], fmt: fmt,
      color: (d) => (k === 'acima_cerca' ? 'var(--cds-chart-status-critical)' : dash.colors[0]),
      aria: metNome[k] + ' por UF em 2024',
      tip: (d) => [d.uf, 'CNPJs: ' + EA.fmt.n(d.cnpjs), 'Carga robusta: ' + EA.fmt.t(d.carga_robusta_t) + ' t (' + EA.fmt.p(d.pct_carga_robusta) + ' do país)', 'Carga bruta: ' + EA.fmt.t(d.carga_bruta_t) + ' t', 'Mediana: ' + EA.fmt.t(d.mediana_t) + ' t', '% por medição: ' + EA.fmt.p(d.pct_medicao), 'Registros acima da cerca: ' + EA.fmt.n(d.acima_cerca)]});
  });

  dash.draw('t-mun', (el) => {
    if (!EA.tableState(el, 'mapa_municipios', 7)) return;
    const f = EA.fmt;
    const r = EA.rows('mapa_municipios').sort((a, b) => b.carga_robusta_t - a.carga_robusta_t).slice(0, 20);
    el.replaceChildren(...r.map((d) => {
      const tr = document.createElement('tr'); tr.dataset.key = d.id;
      [[d.municipio], [d.uf], [f.n(d.cnpjs), 'n'], [f.t(d.carga_robusta_t), 'n'], [f.t(d.carga_bruta_t), 'n'], [f.t(d.mediana_t), 'n'], [f.n(d.acima_cerca), 'n']].forEach(([v, c]) => EA.cell(tr, v, c));
      return tr;
    }));
  });
})();
