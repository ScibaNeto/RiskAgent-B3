# Marco 10 · Reprodução da demonstração local

O caso de referência é o pregão de 27/11/2026. A execução de risco é `run_20261129T032625_989969Z`. A divulgação, as previsões emitidas e os resultados conhecidos foram fixados para a demonstração de 29/11. A validação foi feita em 04/12/2026, em clone Git independente e ambiente Python novo no Windows x64.

## Como conferir

Execute os comandos da seção **Reproduzir a demonstração do Marco 10** do README. Abra a aba **Execuções** do painel gerado e escolha PETR4. A ficha deve mostrar fechamento ajustado de R$ 42,14, retorno logarítmico realizado de −2,46% e VaR diário de 99% de −6,30%. A data da ficha é 27/11 e a cobertura é parcial, pois o histórico tem pregões faltantes.

## Critérios de aceite

| Verificação | Evidência |
|---|---|
| Instalação limpa | Python 3.14.5 e ambiente virtual independente. As 43 dependências foram fixadas. A checagem de compatibilidade do pip passou. |
| Entradas | Os três CSVs totalizam 327.525 bytes. A leitura verifica o SHA-256 antes do cálculo, confere a quantidade de preços e aplica as exclusões do manifesto. Uma cópia alterada de PETR4 foi recusada. |
| Risco e carteira | O replay chama o mesmo cálculo usado no pós-pregão, com configuração conferida e referência da Fase 1 fixada. Confere as colunas, linhas e valores lidos das 13 tabelas com as da execução arquivada. Isso inclui 50.250 linhas de previsões de risco e 640 diagnósticos de ajustes GJR-GARCH. |
| Painel e aprendizado de máquina | Nove comparações de conteúdo com a publicação arquivada abrangem histórico, quatro horizontes de previsão, técnica, regime, contexto, livro prospectivo, avaliação do modelo, scanner e ficha da execução. A comparação do scanner preserva o pregão esperado e os sinais e exclui apenas o instante de geração. |
| Recuperação e isolamento | Cada tentativa grava em uma pasta nova. Falhas de integridade ou divergências encerram a execução. O arquivo de verificação só é emitido após as comparações. Os caches diários, as previsões emitidas e os resultados originais ficam fora do destino de escrita. |
| Regressões | Passaram 100 testes Python e os quatro arquivos de testes JavaScript. Eles cobrem, entre outros casos, datas de conhecimento, revisão de preços, limites de inferência, origem das requisições ao Copilot, recuperação após falhas e seleção de execução. |

## Custo, desempenho e limites

A reprodução usa CPU local. A instalação inicial baixa bibliotecas e precisa de acesso à rede. O replay usa as entradas do Git e dispensa chamadas pagas, coleta de cotações e instalação do modelo de linguagem. No clone de verificação, o cálculo e a publicação levaram 221,4 segundos e produziram 12.976.253 bytes, incluindo as cópias das entradas. O Edge exibiu o fechamento de R$ 42,14 e a cobertura parcial na ficha de PETR4. O tempo medido aparece em `verificacao.json` e depende da máquina e da carga. O arquivo HTML funciona offline com o Copilot por regras. A inferência de linguagem continua disponível pelo serviço local conforme o Marco 7.

O modelo de direção de um pregão teve Brier histórico de 0,24997, frente a 0,24984 da referência. Nessa comparação, a referência teve menor erro. O replay verifica a execução e os valores publicados. Aprovação do modelo exige a avaliação prospectiva descrita no Marco 9.

O caso cobre PETR4, VALE3, Ibovespa e a carteira simulada. As entradas e o leitor de API foram preparados para uso local. Hospedagem multiusuário, licenças de redistribuição, operação contínua e recuperação de toda a base de produção exigem avaliação própria. O histórico completo de outras execuções e os pesos opcionais do Copilot permanecem fora do pacote de demonstração.
