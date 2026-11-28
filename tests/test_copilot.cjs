const assert=require('node:assert/strict');
const {consultSnapshot:ask}=require('../src/copilot.js');
const run={run:'a',history:[{date:'2026-11-26',PETR4:43.19}],scanner:{
  run:'a',date:'2026-11-26',expected:'2026-11-26',cards:[
    {asset:'PETR4',var:-3,realized:-4,status:'Sinais conflitantes',missing:[],conflicts:['Perda excedente.']}
  ]}};
assert.match(ask(run,'close','PETR4').text,/43,19/);
assert.match(ask(run,'risk','PETR4').text,/perda ultrapassou/i);
assert.match(ask(run,'screen','PETR4').text,/Perda excedente/);
assert.equal(ask(run,'risk','VALE3').source,null);
assert.equal(ask(run,'close','VALE3').source,null);
run.scanner.run='outro';
assert.equal(ask(run,'screen','PETR4').source,null);

const {consultQuestion}=require('../src/copilot.js');
run.scanner.run='a';
run.history.unshift({date:'2026-11-24',PETR4:40.55});
const question=(q,asset='VALE3')=>consultQuestion(run,q,asset);
assert.match(question('Como fechou PETR4 em 24/11/2026?').text,/40,55/);
assert.equal(question('Qual foi o fechamento ajustado da Petrobras?').date,'2026-11-26');
assert.match(question('A perda de PETR4 ultrapassou o limite estimado?').text,/perda ultrapassou/i);
assert.match(question('Por que PETR4 apareceu no scanner?').text,/Perda excedente/);
for(const q of ['Como fechou PETR4 amanhã?', 'Qual o fechamento de ITUB4?', 'Como fechou VALE3 em 24/11/2026?', 'Como fechou PETR4 em 31/02/2026?', 'Compare PETR4 e VALE3', 'Como fechou a Apple?', '<script>alert(1)</script>']){
  assert.equal(question(q).source,null,q);
}