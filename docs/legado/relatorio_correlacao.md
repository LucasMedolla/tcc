# Relatório de correlação entre MP10 e internações respiratórias

## Resumo dos dados

### Medições horárias QUALAR (MP10)
- Linhas: 77486
- Dias únicos: 1379
- Período: 2021-01-01 a 2024-11-05
- Registros por ano:
  - 2021: 11714
  - 2022: 29212
  - 2023: 16784
  - 2024: 19776
- Estações no bruto: Congonhas, Marg.Tietê-Pte Remédios, Parque D.Pedro II, Pinheiros, Santo Amaro.

### MP10 diário consolidado
- Linhas: 1364
- Dias únicos: 1364
- Período: 2021-01-01 a 2024-11-05
- Dias por ano:
  - 2021: 339
  - 2022: 365
  - 2023: 350
  - 2024: 310

### Internações diárias
- Linhas: 1095
- Dias únicos: 1095
- Período: 2021-01-01 a 2023-12-31
- Dias por ano:
  - 2021: 365
  - 2022: 365
  - 2023: 365
- Total de internações: 144,358
- Média diária: 131.83

## Tabela de correlações

| Ano | Métrica | Valor | p-valor | Dias |
|---|---|---:|---:|---:|
| 2021 | PEARSON_R | 0.0768268731096748 | 0.1581282345887564 | 339 |
| 2021 | SPEARMAN_RHO | 0.0392819490288603 | 0.4709930402576431 | 339 |
| 2021 | OLS_SLOPE | 0.1439975521388555 | 0.1581282345887565 | 339 |
| 2021 | GLM_POISSON_COEF | 0.0012560831337471 | 0.0004637093972615 | 339 |
| 2021 | PEARSON_LAG_0 | 0.0768268731096748 | 0.1581282345887564 | 339 |
| 2021 | PEARSON_LAG_1 | 0.0895508195690576 | 0.1023115046133973 | 334 |
| 2021 | PEARSON_LAG_2 | 0.0492903659239056 | 0.3713697126469867 | 331 |
| 2021 | PEARSON_LAG_3 | -0.0283997592453436 | 0.6077639158402889 | 329 |
| 2021 | PEARSON_LAG_4 | -0.0919597445363585 | 0.0963868693513086 | 328 |
| 2021 | PEARSON_LAG_5 | -0.0837566975439518 | 0.1306760851581188 | 327 |
| 2021 | PEARSON_LAG_6 | -0.0050491297234518 | 0.9276397385574966 | 326 |
| 2021 | PEARSON_LAG_7 | 0.046822025439835 | 0.4001769248041925 | 325 |
| 2022 | PEARSON_R | 0.2006207517754002 | 0.0001138462919579 | 365 |
| 2022 | SPEARMAN_RHO | 0.2400765358495643 | 3.501973795536069e-06 | 365 |
| 2022 | OLS_SLOPE | 0.5538039060477408 | 0.0001138462919579 | 365 |
| 2022 | GLM_POISSON_COEF | 0.0038911187476441 | 1.9223398745426987e-37 | 365 |
| 2022 | PEARSON_LAG_0 | 0.2006207517754002 | 0.0001138462919579 | 365 |
| 2022 | PEARSON_LAG_1 | 0.1305602478784681 | 0.0126653486447613 | 364 |
| 2022 | PEARSON_LAG_2 | 0.0658800079862876 | 0.210491766034651 | 363 |
| 2022 | PEARSON_LAG_3 | 0.0642417609049686 | 0.2227245107223222 | 362 |
| 2022 | PEARSON_LAG_4 | 0.12639197460429 | 0.0162717603181884 | 361 |
| 2022 | PEARSON_LAG_5 | 0.1059551031370834 | 0.0445346301662093 | 360 |
| 2022 | PEARSON_LAG_6 | 0.1250617581706545 | 0.0177576809893525 | 359 |
| 2022 | PEARSON_LAG_7 | 0.169399883459008 | 0.0012941698712559 | 358 |
| 2023 | PEARSON_R | 0.2888004024910113 | 3.7701600006221974e-08 | 350 |
| 2023 | SPEARMAN_RHO | 0.3384163329082414 | 7.959664923459226e-11 | 350 |
| 2023 | OLS_SLOPE | 0.8597293141887132 | 3.770160000622376e-08 | 350 |
| 2023 | GLM_POISSON_COEF | 0.0054838633577963 | 1.1973714451801213e-83 | 350 |
| 2023 | PEARSON_LAG_0 | 0.2888004024910113 | 3.7701600006221974e-08 | 350 |
| 2023 | PEARSON_LAG_1 | 0.2646190644337053 | 6.387273568014386e-07 | 344 |
| 2023 | PEARSON_LAG_2 | 0.1983908469223147 | 0.0002320188582083 | 340 |
| 2023 | PEARSON_LAG_3 | 0.1629420377445576 | 0.002658773612828 | 338 |
| 2023 | PEARSON_LAG_4 | 0.1430161712566044 | 0.0085585595408739 | 337 |
| 2023 | PEARSON_LAG_5 | 0.1697212854790674 | 0.0018242565178318 | 335 |
| 2023 | PEARSON_LAG_6 | 0.1770813595365703 | 0.0011950892865999 | 332 |
| 2023 | PEARSON_LAG_7 | 0.2425584300844371 | 8.338720461763736e-06 | 330 |
| CONSOLIDADO | PEARSON_R | 0.2375288443867011 | 5.522009698798037e-15 | 1054 |
| CONSOLIDADO | SPEARMAN_RHO | 0.2726966536885378 | 1.9854544623718369e-19 | 1054 |
| CONSOLIDADO | OLS_SLOPE | 0.6607304027532956 | 5.52200969879844e-15 | 1054 |
| CONSOLIDADO | GLM_POISSON_COEF | 0.0047114040614747 | 1.0227834526744887e-158 | 1054 |
| CONSOLIDADO | PEARSON_LAG_0 | 0.2375288443867011 | 5.522009698798037e-15 | 1054 |
| CONSOLIDADO | PEARSON_LAG_1 | 0.2085315278651044 | 1.035613857783244e-11 | 1043 |
| CONSOLIDADO | PEARSON_LAG_2 | 0.1549099470340862 | 5.433568215204663e-07 | 1036 |
| CONSOLIDADO | PEARSON_LAG_3 | 0.1250744743871578 | 5.602695315712348e-05 | 1032 |
| CONSOLIDADO | PEARSON_LAG_4 | 0.1246969006834377 | 6.000624929521152e-05 | 1030 |
| CONSOLIDADO | PEARSON_LAG_5 | 0.1290944425967251 | 3.3334075717927604e-05 | 1027 |
| CONSOLIDADO | PEARSON_LAG_6 | 0.1540396646594986 | 7.405627151475628e-07 | 1023 |
| CONSOLIDADO | PEARSON_LAG_7 | 0.2050589141697237 | 3.8068916966343e-11 | 1020 |

## Lags

### Melhor lag por ano
- 2021: PEARSON_LAG_4 (r=-0.0920, p=0.0963868693513086, n=328.0).
- 2022: PEARSON_LAG_0 (r=0.2006, p=0.0001138462919579, n=365.0).
- 2023: PEARSON_LAG_0 (r=0.2888, p=3.7701600006221974e-08, n=350.0).
- CONSOLIDADO: PEARSON_LAG_0 (r=0.2375, p=5.522009698798037e-15, n=1054.0).

## Comparação entre fontes de 2021

A série antiga é da API QA_Hist; a série nova é a média diária QUALAR. A comparação usa apenas as datas presentes em ambas as fontes.

## Cobertura

- Dias na série antiga: 67
- Dias na série QUALAR: 339
- Dias em comum: 64
- Dias apenas na série antiga: 3
- Dias apenas na série QUALAR: 275
- Dias com valores iguais (tolerância 1e-9): 0/64

## Estatísticas por fonte

- API QA_Hist antiga: média=18.280; mediana=17.104; mínimo=5.715; máximo=47.694.
- QUALAR 2021: média=22.133; mediana=18.708; mínimo=3.333; máximo=101.625.

## Diferença nos dias em comum

- Diferença percentual absoluta média: 22.34%
- Diferença percentual assinada média (QUALAR em relação à API): -1.12%
- Divergência média superior a 10%: SIM

## Interpretação

### Interpretação dos coeficientes disponíveis
- 2021: associação linear positiva (r=0.077; p=0.158; n=339), não significativa a 5%.
- 2022: associação linear positiva (r=0.201; p=0.000114; n=365), estatisticamente significativa a 5%.
- 2023: associação linear positiva (r=0.289; p=3.77e-08; n=350), estatisticamente significativa a 5%.
- CONSOLIDADO: associação linear positiva (r=0.238; p=5.52e-15; n=1054), estatisticamente significativa a 5%.
- A significância estatística não demonstra causalidade. O consolidado combina anos e coberturas distintas, portanto não substitui a leitura dos resultados anuais.

## Comparação pré e pós-COVID

O comparativo planejado usa 2021 como referência e 2022–2024 como período posterior. 2021 ainda foi um ano de pandemia, portanto não deve ser interpretado como período pré-COVID estrito. A análise MP10–internações tem dias pareados até 2023, pois a série de internações disponível termina em 2023.

## Comparação com a análise anterior

A análise anterior baseada nos 67 dias MP10 QA_Hist de 2021 teve r=0,0925; o resultado atual usa 339 dias MP10 QUALAR. No consolidado anterior, r=0,2585 com n=782; o consolidado atual abrange n=1.054 dias pareados. Os coeficientes não são diretamente comparáveis sem considerar a mudança de fonte/cobertura em 2021.

## Limitações

- A cobertura de estações e de medições varia por ano e estação.
- Dias-estação com menos de 18 medições válidas foram excluídos; os dias com 13–17 horas foram classificados como parciais e não entram na média principal.
- A série QUALAR de 2021 contém 339 dias válidos, abaixo da referência aproximada de 350; a cobertura diária não é completa.
- A pasta de entrada continha 17 dos 18 XLSX esperados, resultando em cobertura menor que a planejada para 2021.
- Não há internações de 2024 neste conjunto; o consolidado das correlações abrange 1.054 dias pareados de 2021–2023 (339, 365 e 350 dias, respectivamente).
- Santo Amaro não possui arquivo de 2024.
- Marginal Tietê não retornou dados QUALAR em 2021. Além disso, faltou `pq_dpedro_2021.xlsx` na pasta de entrada; apesar das quatro estações planejadas, os arquivos presentes em 2021 cobrem somente Congonhas, Pinheiros e Santo Amaro.
- Em 2021, os dados antigos da API QA_Hist foram preservados para comparação, mas a série consolidada foi substituída pela série QUALAR.
- O processamento seleciona MP10; MP2.5 não foi incluído nesta etapa do fluxo.
- A análise de internações depende da disponibilidade e do formato dos CSVs diários SIH-SUS. Resultados ausentes não significam correlação nula.
- Autocorrelação temporal, sazonalidade, tendências e fatores de confusão podem afetar as estimativas; os testes simples não ajustam esses fatores.
- Foram examinados oito lags; o maior coeficiente observado não foi ajustado por comparações múltiplas e deve ser tratado como exploratório.
- Os arquivos por estação podem não cobrir todos os dias do ano; datas efetivamente presentes são reportadas acima.
