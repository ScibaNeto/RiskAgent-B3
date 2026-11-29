function consultSnapshot(run, topic, asset) {
  const unavailable = {text:'Esta consulta está indisponível nesta execução.', source:null, page:null};
  if (!['PETR4','VALE3'].includes(asset) || !run.run) return unavailable;
  const format = n => n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
  const last = run.history?.at(-1);
  if(topic==='close' && last?.date && Number.isFinite(last[asset])) {
    return {text:'O fechamento ajustado de '+asset+' foi R$ '+format(last[asset])+'.',
      date:last.date,source:'Snapshot de preços ajustados',page:'overview'};
  }
  const scanner = run.scanner;
  if (!scanner?.date || scanner.run!==run.run) return unavailable;
  const card = scanner.cards.find(c=>c.asset===asset);
  if (!card) return unavailable;
  const coverage = scanner.date!==scanner.expected?' O último pregão esperado era '+scanner.expected+'.':'';
  if(topic==='risk' && Number.isFinite(card.realized) && Number.isFinite(card.var) && card.var<0) {
    const outcome=card.realized<card.var?'A perda ultrapassou':'O retorno ficou acima ou no nível de';
    return {text:asset+' teve retorno logarítmico de '+format(card.realized)+'%. '+outcome+
      ' um limite de risco estimado em '+format(card.var)+'% (VaR diário de 99%).'+coverage,
      date:scanner.date,source:'Backtest GJR-GARCH-t',page:'risco'};
  }
  if(topic==='screen') {
    const reasons=[...card.missing,...card.conflicts];
    if(!reasons.length && Number.isFinite(card.momentum) && Number.isFinite(card.relative))
      reasons.push('Em 20 pregões, a variação foi '+format(card.momentum)+'% e a diferença para o Ibovespa foi '+format(card.relative)+' pontos percentuais.');
    return {text:asset+' · '+card.status+'. '+reasons.join(' ')+coverage,
      date:scanner.date,source:'Ficha de triagem da execução',page:'scanner'};
  }
  return unavailable;
}

function consultQuestion(run, question, selectedAsset) {
  const explain = text => ({text,source:null,page:null});
  let text=question.trim().normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
    .replace(/[?!.,;:]+$/g,'').replace(/\s+/g,' ').trim();
  if(!text) return explain('Escreva uma pergunta sobre fechamento, risco ou scanner.');
  const assets=new Set();
  text=text.replace(/\b(petr4|petrobras|vale3|vale)\b/g, name=>{
    assets.add(name.startsWith('pet')?'PETR4':'VALE3');
    return ' ativo ';
  });
  if(assets.size>1) return explain('Escolha um ativo por pergunta: PETR4 ou VALE3.');
  const asset=assets.size ? [...assets][0] : selectedAsset;
  if(/\b[a-z]{4}\d{1,2}\b/.test(text)) return explain('Esta consulta cobre PETR4 e VALE3.');
  let date=null;
  text=text.replace(/\b(\d{2})\/(\d{2})\/(\d{4})\b$/,(_,d,m,y)=>{
    date=y+'-'+m+'-'+d;
    return '';
  });
  // Match the entire request so unsupported qualifiers cannot silently change its meaning.
  const phrase=text.replace(/\b(o|a|os|as|de|da|do|em|no|na|para|por|favor|ativo)\b/g,' ')
    .replace(/\s+/g,' ').trim();
  const intents=[
    ['close',/^(?:(?:qual|quanto) (?:foi |e |era )?|mostre |me diga )?(?:(?:ultimo )?(?:preco (?:ajustado )?)?fechamento(?: ajustado)?|fechou)|^(?:como|quanto|quanto que) fechou$/],
    ['risk',/^(?:(?:qual|quanto) (?:foi |e )?|mostre )?(?:risco(?: estimado)?|var(?: diario)?(?: 99%)?|limite (?:estimado|risco))$|^(?:perda|retorno) (?:superou|ultrapassou) (?:limite(?: estimado)?|var)$/],
    ['screen',/^(?:(?:qual|como) (?:e |foi )?|mostre )?(?:scanner|triagem|resultado (?:scanner|triagem))$|^(?:que|porque) (?:scanner (?:deu esse resultado|destacou)|(?:apareceu|entrou) (?:scanner|triagem)|sinais (?:divergem|conflitam))$/]
  ];
  const match=intents.find(([,pattern])=>phrase.match(pattern)?.[0]===phrase);
  if(!match) return explain('Consigo consultar o fechamento ajustado, o limite de risco e a ficha do scanner. Experimente “Como fechou PETR4?” ou escolha uma pergunta guiada.');
  const topic=match[0];
  if(!date) return consultSnapshot(run,topic,asset);
  if(topic!=='close') return explain('Para risco e scanner, a consulta disponível é a do último relatório salvo.');
  const row=run.history?.find(r=>r.date===date);
  if(!Number.isFinite(row?.[asset])) return explain('Sem fechamento válido para esse ativo na data informada.');
  return consultSnapshot({...run,history:[row]},topic,asset);
}

function citationUrl(raw) {
  if(['#overview','#risco','#scanner'].includes(raw)) return raw;
  try {
    const url = new URL(raw);
    if(url.protocol === 'https:' && ['dados.cvm.gov.br','api.bcb.gov.br','agenciadenoticias.ibge.gov.br'].includes(url.hostname)
       && !url.username && !url.password && !url.port) return url.href;
  } catch {}
  return null;
}

function setupCopilot(run) {
  const get=id=>document.getElementById(id);
  let generation = 0;
  const live = location.protocol === 'http:' && location.hostname === '127.0.0.1';
  get('copilot-model').disabled = !live;
  get('copilot-help').textContent = live
    ? 'A IA consulta o relatório salvo. Experimente “Qual foi a receita da Petrobras?” ou “Qual é a meta Selic?”.'
    : 'Para consultar documentos com IA, inicie o painel com painel.py --ao-vivo. As consultas do painel funcionam aqui.';
  function display(result){
    generation++;
    get('copilot-evidence').replaceChildren();
    get('copilot-answer').textContent=result.text;
    get('copilot-source').textContent=result.source?result.source+' · '+result.date.split('-').reverse().join('/')+' · '+run.run:'';
    const link=get('copilot-link');
    link.hidden=!result.page;
    if(result.page) link.href='#'+result.page;
  }
  function guided(){
    get('copilot-input').value='';
    display(consultSnapshot(run,get('copilot-topic').value,get('copilot-asset').value));
  }
  get('copilot-form').onsubmit=event=>{
    event.preventDefault();
    const question = get('copilot-input').value;
    const asset = get('copilot-asset').value;
    if(event.submitter?.id === 'copilot-model' && live) {
      queryModel(question, asset);
    } else {
      display(consultQuestion(run,question,asset));
    }
  };
  async function queryModel(question, asset) {
    display({text:'Consultando as fontes do relatório…'});
    const request = generation;
    try {
      const response = await fetch('/api/copilot', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({snapshot:run.snapshot,question,asset})
      });
      const result = await response.json();
      if(request !== generation) return;
      if(!response.ok) throw new Error(result.error || 'Consulta indisponível.');
      if(result.snapshot !== run.snapshot || result.run !== run.run) throw new Error('Atualize a página para consultar este relatório.');
      display({text:result.items.length ? 'Dados encontrados no relatório' : 'Sem evidência para responder a essa pergunta no relatório.'});
      const container = get('copilot-evidence');
      for(const item of result.items) {
        const paragraph = document.createElement('p');
        paragraph.append(item.text + ' ');
        const url = citationUrl(item.url);
        const citation = document.createElement(url ? 'a' : 'span');
        if(url) citation.href = url;
        citation.textContent = item.source + ' · ' + item.date.split('-').reverse().join('/');
        paragraph.append(citation);
        if(item.known) paragraph.append(' · Coleta: ' + item.known);
        container.append(paragraph);
      }
      if(result.missing.length) {
        const limitation = document.createElement('p');
        limitation.textContent = 'Sem evidência recuperada para: ' + result.missing.join(', ') + '.';
        container.append(limitation);
      }
      get('copilot-source').textContent = [result.model, result.run].filter(Boolean).join(' · ');
    } catch(error) {
      if(request === generation) display({text:error.message || 'Serviço local indisponível.'});
    }
  }
  get('copilot-asset').onchange=guided;
  get('copilot-topic').onchange=guided;
  guided();
}
if(typeof module!=='undefined' && module.exports) module.exports={consultSnapshot,consultQuestion,citationUrl};