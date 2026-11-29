function setupRunReports(panel) {
  const get = id => document.getElementById('report-' + id);
  const select = get('run');
  const reports = panel.reports || {};
  const day = iso => iso ? iso.split('-').reverse().join('/') : 'indisponível';
  for (const report of Object.values(reports)) {
    const option = document.createElement('option');
    option.value = report.run;
    option.textContent = new Date(report.created).toLocaleString('pt-BR', {timeZone:'America/Sao_Paulo'});
    select.append(option);
  }
  if (reports[panel.run]) select.value = panel.run;
  function render() {
    const report = reports[select.value];
    const asset = get('asset').value;
    const sheet = report?.assets[asset];
    const metrics = get('metrics'), notes = get('notes'), link = get('api');
    metrics.replaceChildren();
    notes.replaceChildren();
    link.hidden = true;
    get('origin').textContent = '';
    if (!sheet) {
      get('status').textContent = 'Ficha indisponível nesta execução.';
      return;
    }
    const coverage = {complete:'completa', partial:'parcial'}[report.coverage] || 'desconhecida';
    get('status').textContent = asset + ' · Pregão ' + day(sheet.date) + ' · Cobertura da execução: ' + coverage;
    for (const note of sheet.notes) {
      const li = document.createElement('li');
      li.textContent = note;
      notes.append(li);
    }
    for (const metric of sheet.metrics) {
      const row = document.createElement('p');
      const value = document.createElement('strong');
      const amount = Number.isFinite(metric.value)
        ? metric.value.toLocaleString('pt-BR', {minimumFractionDigits:2, maximumFractionDigits:2}) : null;
      value.textContent = amount === null ? 'Indisponível' : metric.unit === 'R$' ? 'R$ ' + amount : amount + metric.unit;
      row.append(metric.label + ' · ', value);
      const source = document.createElement('small');
      source.textContent = metric.kind + ' · ' + metric.source;
      row.append(document.createElement('br'), source);
      metrics.append(row);
    }
    get('origin').textContent = 'Execução ' + report.run + ' · Horário de Brasília no seletor';
    if (location.protocol === 'http:' && location.hostname === '127.0.0.1') {
      link.href = '/api/v1/runs/' + encodeURIComponent(report.run) + '/assets/' + encodeURIComponent(asset) + '?snapshot=' + encodeURIComponent(panel.snapshot);
      link.hidden = false;
    }
  }
  select.onchange = render;
  get('asset').onchange = render;
  render();
}

if (typeof module !== 'undefined') module.exports = {setupRunReports};
