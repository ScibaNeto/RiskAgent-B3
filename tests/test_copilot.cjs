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
const {citationUrl}=require('../src/copilot.js');
assert.equal(citationUrl('#risco'),'#risco');
assert.equal(citationUrl('https://api.bcb.gov.br/dados/'),'https://api.bcb.gov.br/dados/');
for(const link of ['javascript:alert(1)','https://api.bcb.gov.br.example.org','http://api.bcb.gov.br','https://user@api.bcb.gov.br']) {
  assert.equal(citationUrl(link),null);
}

const {test}=require('node:test');
const vm=require('node:vm');
const fs=require('node:fs');
const path=require('node:path');

test('o botão de IA apresenta o trecho como texto e vincula a fonte ao snapshot', async () => {
  const elements=new Map();
  function element() {
    return {children:[],append(...nodes){this.children.push(...nodes)},replaceChildren(){this.children=[]}};
  }
  const document={
    createElement:element,
    getElementById(id){
      if(!elements.has(id)) elements.set(id,element());
      return elements.get(id);
    }
  };
  const get=id=>document.getElementById('copilot-'+id);
  get('asset').value='PETR4';
  get('topic').value='close';
  let payload;
  const context={
    document,URL,location:{protocol:'http:',hostname:'127.0.0.1'},
    fetch:async (url,options)=>{
      assert.equal(url,'/api/copilot');
      payload=JSON.parse(options.body);
      return {ok:true,json:async()=>({run:'a',snapshot:'abc',items:[{
        text:'<b>Manchete do arquivo</b>',date:'2026-11-26',source:'IBGE',url:'javascript:alert(1)'
      }],missing:[],model:'Modelo local'})};
    }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../src/copilot.js'),'utf8'),context);
  context.setupCopilot({...run,snapshot:'abc'});
  get('input').value='Quais as manchetes?';
  get('form').onsubmit({preventDefault(){},submitter:{id:'copilot-model'}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(payload,{snapshot:'abc',question:'Quais as manchetes?',asset:'PETR4'});
  const [text,citation]=get('evidence').children[0].children;
  assert.equal(text,'<b>Manchete do arquivo</b> ');
  assert.equal(citation.href,undefined);
  assert.match(citation.textContent,/IBGE.*26.11.2026/);
  assert.match(get('source').textContent,/Modelo local/);
});
