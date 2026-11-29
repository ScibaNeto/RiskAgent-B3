const assert = require('node:assert/strict');
const {test} = require('node:test');
const {setupRunReports} = require('../src/report_view.js');

test('escolher uma execução troca o valor, o estado e o endereço da API', () => {
  const elements = new Map();
  function element() {
    return {children:[], append(...nodes){this.children.push(...nodes)}, replaceChildren(){this.children=[]}};
  }
  global.document = {
    createElement:element,
    getElementById(id){
      if (!elements.has(id)) elements.set(id, element());
      return elements.get(id);
    }
  };
  global.location = {protocol:'http:', hostname:'127.0.0.1'};
  const get = key => document.getElementById('report-' + key);
  const report = (run, value) => ({
    created:'2026-11-27T12:00:00Z', run, coverage:'partial',
    assets:{PETR4:{date:'2026-11-26', notes:['Histórico incompleto.'], metrics:[
      {label:'Fechamento ajustado', value, unit:'R$', kind:'Observado', source:'Arquivo do pregão'}
    ]}}
  });
  get('asset').value = 'PETR4';
  setupRunReports({run:'dia2', snapshot:'snap', reports:{dia2:report('dia2', 41), dia1:report('dia1', null)}});
  const amount = () => get('metrics').children[0].children[1].textContent;
  assert.equal(amount(), 'R$ 41,00');
  assert.match(get('status').textContent, /26\/11\/2026.*parcial/);
  assert.match(get('api').href, /dia2\/assets\/PETR4\?snapshot=snap$/);
  get('run').value = 'dia1';
  get('run').onchange();
  assert.equal(amount(), 'Indisponível');
  assert.match(get('origin').textContent, /dia1/);
  assert.match(get('api').href, /dia1\/assets/);
  global.location.protocol = 'file:';
  get('asset').onchange();
  assert.equal(get('api').hidden, true);
});
