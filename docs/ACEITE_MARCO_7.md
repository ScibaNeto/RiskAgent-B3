# Etapa 2 do Copilot local · Marco 7

A etapa cobre a leitura das evidências já presentes no painel. O usuário escolhe PETR4 ou VALE3 e faz uma pergunta. O Qwen2.5-0.5B-Instruct, executado na CPU com llama.cpp, seleciona identificadores de fontes entre os assuntos reconhecidos. O servidor busca os registros e formata os números. O modo de consulta por regras continua disponível no HTML offline, inclusive para fechamentos em datas explícitas.

## Critérios de aceite e evidências

| Critério | Verificação |
|---|---|
| Recuperar números com origem e período | Uma consulta pelo servidor local à execução `run_20261127T190904_280437Z` recuperou a receita acumulada da Petrobras até 30/09/2026, R$ 462,57 bilhões, e a meta Selic arquivada de 25/11/2026, 13,75% ao ano. As citações apontam ao ITR da CVM e à série 432 do BCB. O texto indicou a falha de atualização da Selic. |
| Consultar notícias e risco | Com os pesos instalados, a pergunta sobre as manchetes recuperou três títulos do IBGE com seus respectivos links e datas. A pergunta sobre o risco de VALE3 recuperou o VaR diário de 99% de −6,74% para 26/11/2026, com referência ao relatório GJR-GARCH-t. |
| Manter a identidade dos dados | O HTML incorpora o SHA-256 do conteúdo do painel. Se preços, contexto ou outros resultados mudarem entre a abertura e a pergunta, o serviço pede que o usuário recarregue a página. A consulta de risco exige que execução e data do scanner coincidam com os dados de preços. |
| Explicitar lacunas | Os testes cobrem fonte ausente, ITR da Vale indisponível, consulta fora do universo e falha do modelo. O modo com IA consulta as observações arquivadas, indicando a data de cada uma. |
| Isolar conteúdo externo e perguntas | O modelo recebe a pergunta e os nomes das fontes candidatas. Manchetes e valores ficam no código de leitura. O navegador apresenta manchetes como texto e aceita links apenas das fontes previstas. O serviço de consulta exige a origem do próprio painel. As perguntas passam por arquivo temporário durante a inferência e o serviço não mantém histórico de conversa. |
| Limitar recursos | Uma inferência por vez, intervalo mínimo de dois segundos entre inícios, pergunta de até 300 caracteres, contexto de 1.024 tokens, até 48 tokens de saída e tempo limite de 45 segundos. Os testes exercitam o limite da requisição, a cadência e os parâmetros do motor. |

## Reprodução

Na raiz do projeto, instale o motor com `.\.venv\Scripts\python.exe -m src.setup_copilot` no Windows x64. Os downloads têm revisão e SHA-256 fixados. Inicie `.\.venv\Scripts\python.exe painel.py --ao-vivo`, abra **Copilot** e use **Consultar com IA**. O formulário aceita, por exemplo, “Qual foi a receita da Petrobras e a Selic?”, “Quais as manchetes do IBGE?” e “Qual o risco de VALE3?”. Em outra data de coleta, os resultados podem mudar. Cada resposta cita os dados consultados.

Execute `.\.venv\Scripts\python.exe -m unittest discover -s tests` e `node --test tests/test_copilot.cjs tests/test_portfolio_lab.cjs tests/test_price_average.cjs` para repetir as verificações automatizadas. Os testes de interface e de serviço usam dados controlados e funcionam sem baixar os pesos.

## Alcance

Esta entrega cobre indicadores estruturados da CVM e do Banco Central, títulos do IBGE, fechamento, risco e scanner do universo demonstrativo. A seleção de fontes combina regras de assunto com um modelo local pequeno. Perguntas sobre períodos, empresas ou análises fora desse recorte podem ficar sem resposta ou recuperar apenas parte da informação solicitada. Conversa com memória, pesquisa em PDFs arbitrários, síntese aberta e avaliação ampla de linguagem permanecem fora do aceite desta etapa. A inferência funciona sem chave de API ou serviço pago.
