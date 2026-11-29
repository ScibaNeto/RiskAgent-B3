# RiskAgent B3 — Relatorio da Fase 2.1

Projeto educacional. Este relatorio nao e recomendacao de investimento.

Execucao UTC: 2026-11-29 03:28:34
Nivel de cauda: 1.0% | VaR: 99% | Janela: 1000 pregoes

## Dados utilizados

- PETR4: 4191 precos disponiveis
- VALE3: 4191 precos disponiveis
- IBOV: 4190 precos disponiveis

## Carteira demonstrativa

- PETR4: 50%
- VALE3: 50%
- Ibovespa: benchmark separado; nao e uma posicao da carteira.
- A serie de carteira usa pesos constantes aplicados diariamente (rebalanceamento diario implicito).

## Como interpretar os testes

- Kupiec (UC): avalia se a frequencia de violacoes e compativel com o nivel de cauda de 1%.
- Christoffersen (IND): avalia se as violacoes sao independentes ao longo do tempo.
- Cobertura condicional (CC): combina frequencia e independencia.
- p-valor >= 0,05 significa que o teste nao rejeitou a hipotese nula; nao prova que o modelo seja perfeito.
- Um teste de VaR aprovado nao garante que o ES esteja correto; o ES tambem exige avaliacao propria.
- `fz0_score_mean` e uma pontuacao conjunta VaR/ES: menor e melhor. Nao e p-valor nem teste de rejeicao.
- As comparacoes por periodo usam janelas fixas; resultados dependem da amostra disponivel.

## Correcao para multiplas comparacoes

- Confirmatorio: nos resultados fora da amostra completos, cada familia agrega todos os ativos/modelos para um mesmo teste (Kupiec UC, Christoffersen IND ou cobertura condicional CC); p-valores originais sao mantidos e Holm controla o erro familiar.
- Exploratorio: nos resultados por periodo, cada familia agrega periodos, ativos e modelos para um mesmo teste (UC, IND ou CC); Benjamini-Hochberg controla a taxa de falsas descobertas sob independencia ou dependencia positiva apropriada.
- Sob dependencia arbitraria entre testes, o controle FDR do Benjamini-Hochberg nao e garantido.
- Scores FZ0 nao sao p-valores e nao recebem ajuste.

## Resultados por ativo/modelo

```text
          asset               model  n_obs  violations  violation_rate_pct  avg_var_pct  avg_es_pct  kupiec_p_value  kupiec_p_value_holm  christoffersen_p_value  christoffersen_p_value_holm  conditional_coverage_p_value  conditional_coverage_p_value_holm
           IBOV         EWMA normal   3186          50              1.5694      -3.1152     -3.5690          0.0029               0.0286                  0.2065                       1.0000                        0.0052                             0.0365
           IBOV         GJR-GARCH t   3186          35              1.0986      -3.2672     -3.9543          0.5821               1.0000                  0.3777                       1.0000                        0.5813                             0.5813
           IBOV Simulacao historica   3186          35              1.0986      -3.7470     -5.7628          0.5821               1.0000                  0.0005                       0.0050                        0.0018                             0.0166
          PETR4         EWMA normal   3188          60              1.8821      -6.0580     -6.9404          0.0000               0.0001                  0.0057                       0.0509                        0.0000                             0.0000
          PETR4         GJR-GARCH t   3188          39              1.2233      -6.9103     -8.9410          0.2207               0.8830                  0.0938                       0.5629                        0.1155                             0.3797
          PETR4 Simulacao historica   3188          48              1.5056      -8.1898    -12.2587          0.0076               0.0683                  0.0001                       0.0007                        0.0000                             0.0001
PORTFOLIO_50_50         EWMA normal   3188          52              1.6311      -4.7433     -5.4342          0.0010               0.0113                  0.2776                       1.0000                        0.0025                             0.0201
PORTFOLIO_50_50         GJR-GARCH t   3188          40              1.2547      -5.1444     -6.3604          0.1644               0.8222                  0.0139                       0.1110                        0.0183                             0.1101
PORTFOLIO_50_50 Simulacao historica   3188          44              1.3802      -5.8450     -8.6054          0.0414               0.2895                  0.0029                       0.0295                        0.0015                             0.0149
          VALE3         EWMA normal   3188          48              1.5056      -5.3975     -6.1837          0.0076               0.0683                  0.7544                       1.0000                        0.0267                             0.1335
          VALE3         GJR-GARCH t   3188          30              0.9410      -5.9394     -7.4141          0.7354               1.0000                  0.0320                       0.2241                        0.0949                             0.3797
          VALE3 Simulacao historica   3188          41              1.2861      -6.2926     -9.0629          0.1200               0.7201                  0.5569                       1.0000                        0.2499                             0.4997
```

## Resultados exploratorios por periodo (p-valores originais e BH)

```text
             period           asset               model  n_obs  kupiec_p_value  kupiec_p_value_bh  christoffersen_p_value  christoffersen_p_value_bh  conditional_coverage_p_value  conditional_coverage_p_value_bh
pre_covid_2015_2019            IBOV         EWMA normal   1234          0.1296             0.3111                  0.4652                     0.7153                        0.2417                           0.3774
pre_covid_2015_2019            IBOV         GJR-GARCH t   1234          0.4888             0.5859                  0.6859                     0.7717                        0.7265                           0.7693
pre_covid_2015_2019            IBOV Simulacao historica   1234          0.4888             0.5859                  0.6859                     0.7717                        0.7265                           0.7693
pre_covid_2015_2019           PETR4         EWMA normal   1234          0.2073             0.3244                  0.2298                     0.5516                        0.2187                           0.3579
pre_covid_2015_2019           PETR4         GJR-GARCH t   1234          0.4888             0.5859                  0.6859                     0.7717                        0.7265                           0.7693
pre_covid_2015_2019           PETR4 Simulacao historica   1234          0.2073             0.3244                  0.0173                     0.1245                        0.0355                           0.1163
pre_covid_2015_2019 PORTFOLIO_50_50         EWMA normal   1234          0.2073             0.3244                  0.4905                     0.7153                        0.3546                           0.4560
pre_covid_2015_2019 PORTFOLIO_50_50         GJR-GARCH t   1234          0.3166             0.4365                  0.5166                     0.7153                        0.4893                           0.5872
pre_covid_2015_2019 PORTFOLIO_50_50 Simulacao historica   1234          0.0003             0.0104                  0.1271                     0.3521                        0.0009                           0.0113
pre_covid_2015_2019           VALE3         EWMA normal   1234          0.3166             0.4365                  0.5166                     0.7153                        0.4893                           0.5872
pre_covid_2015_2019           VALE3         GJR-GARCH t   1234          0.6961             0.7353                  0.6563                     0.7717                        0.8401                           0.8475
pre_covid_2015_2019           VALE3 Simulacao historica   1234          0.0128             0.0658                  0.3713                     0.7035                        0.0300                           0.1080
    covid_2020_2021            IBOV         EWMA normal    472          0.0048             0.0347                  0.4278                     0.7153                        0.0133                           0.0598
    covid_2020_2021            IBOV         GJR-GARCH t    472          0.0336             0.1344                  0.5096                     0.7153                        0.0823                           0.1974
    covid_2020_2021            IBOV Simulacao historica    472          0.0048             0.0347                  0.0019                     0.0423                        0.0001                           0.0052
    covid_2020_2021           PETR4         EWMA normal    472          0.0048             0.0347                  0.0312                     0.1875                        0.0018                           0.0161
    covid_2020_2021           PETR4         GJR-GARCH t    472          0.5699             0.6217                  0.0579                     0.2604                        0.1400                           0.2653
    covid_2020_2021           PETR4 Simulacao historica    472          0.1675             0.3174                  0.0047                     0.0423                        0.0070                           0.0360
    covid_2020_2021 PORTFOLIO_50_50         EWMA normal    472          0.0336             0.1344                  0.1987                     0.5108                        0.0448                           0.1343
    covid_2020_2021 PORTFOLIO_50_50         GJR-GARCH t    472          0.1675             0.3174                  0.0047                     0.0423                        0.0070                           0.0360
    covid_2020_2021 PORTFOLIO_50_50 Simulacao historica    472          0.1675             0.3174                  0.0047                     0.0423                        0.0070                           0.0360
    covid_2020_2021           VALE3         EWMA normal    472          0.1675             0.3174                  0.5986                     0.7717                        0.3311                           0.4558
    covid_2020_2021           VALE3         GJR-GARCH t    472          0.5699             0.6217                  0.0579                     0.2604                        0.1400                           0.2653
    covid_2020_2021           VALE3 Simulacao historica    472          0.3250             0.4365                  0.0845                     0.3043                        0.1378                           0.2653
 recent_2022_onward            IBOV         EWMA normal   1225          0.1976             0.3244                  0.4889                     0.7153                        0.3419                           0.4558
 recent_2022_onward            IBOV         GJR-GARCH t   1225          0.7149             0.7353                  0.6551                     0.7717                        0.8475                           0.8475
 recent_2022_onward            IBOV Simulacao historica   1225          0.0464             0.1392                  0.8079                     0.8310                        0.1343                           0.2653
 recent_2022_onward           PETR4         EWMA normal   1225          0.0006             0.0107                  0.1197                     0.3521                        0.0008                           0.0113
 recent_2022_onward           PETR4         GJR-GARCH t   1225          0.1228             0.3111                  0.2636                     0.5930                        0.1619                           0.2776
 recent_2022_onward           PETR4 Simulacao historica   1225          0.1011             0.2800                  0.7766                     0.8223                        0.2516                           0.3774
 recent_2022_onward PORTFOLIO_50_50         EWMA normal   1225          0.0414             0.1356                  0.3329                     0.6659                        0.0778                           0.1974
 recent_2022_onward PORTFOLIO_50_50         GJR-GARCH t   1225          0.9426             0.9426                  0.1035                     0.3388                        0.2651                           0.3817
 recent_2022_onward PORTFOLIO_50_50 Simulacao historica   1225          0.0058             0.0350                  0.8713                     0.8713                        0.0222                           0.0888
 recent_2022_onward           VALE3         EWMA normal   1225          0.0414             0.1356                  0.3329                     0.6659                        0.0778                           0.1974
 recent_2022_onward           VALE3         GJR-GARCH t   1225          0.5045             0.5859                  0.0672                     0.2690                        0.1503                           0.2705
 recent_2022_onward           VALE3 Simulacao historica   1225          0.3274             0.4365                  0.7150                     0.7800                        0.5806                           0.6743
```text

## Diagnostico das estimacoes GJR-GARCH-t

```text
status            ok
asset               
IBOV             160
PETR4            160
PORTFOLIO_50_50  160
VALE3            160
```

## Arquivos

- `phase2_metrics.csv`: metricas, backtests de VaR e score FZ0 de VaR/ES.
- `phase2_es_scoring.csv`: resumo do score conjunto VaR/ES (FZ0; menor e melhor).
- `phase2_period_metrics.csv`: backtests separados por periodo de mercado.
- `phase2_phase1_comparison.csv`: comparacao com a Fase 1, quando o CSV antigo existe.
- `phase2_forecasts.csv`: previsoes diarias de VaR e ES.
- `phase2_garch_diagnostics.csv`: convergencia das estimacoes GJR-GARCH.
- `manifest.json`: proveniencia, verificacoes basicas, hash do cache e versoes das bibliotecas.
- `phase2_portfolio_weights.csv`: pesos usados na carteira demonstrativa.
- `phase2_portfolio_var.png`, `phase2_portfolio_es.png` e `phase2_backtest_exceptions.png`: graficos.
