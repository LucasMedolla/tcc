# Relatório final — qualidade do ar e internações respiratórias

## Escopo e disponibilidade

Esta versão acrescenta a análise pré-pandemia de 2015–2018 e a compara descritivamente com os resultados disponíveis de 2021–2023. Os arquivos-fonte e consolidados de 2021–2024 são mantidos separados dos arquivos com sufixo `2015_2018`.

## Resumo da cobertura

| Série | Ano | Dias com dados | Total de internações (SIH) |
| --- | --- | --- | --- |
| MP10 | 2015 | 365 | — |
| MP10 | 2016 | 337 | — |
| MP10 | 2017 | 309 | — |
| MP10 | 2018 | 365 | — |
| MP2.5 | 2015 | 114 | — |
| MP2.5 | 2016 | 253 | — |
| MP2.5 | 2017 | 311 | — |
| MP2.5 | 2018 | 362 | — |
| Internações | 2015 | 365 | 49955 |
| Internações | 2016 | 366 | 54026 |
| Internações | 2017 | 365 | 51597 |
| Internações | 2018 | 365 | 51679 |

As séries de poluição incluem somente dias que satisfizeram o critério de pelo menos 18 horas válidas em ao menos uma estação. O número de dias ambientais disponíveis, portanto, varia por ano e poluente.

## Correlações de Pearson: anos e consolidado

| Período | Poluente | Ano | Pearson r | p-valor | N (dias) |
| --- | --- | --- | --- | --- | --- |
| 2015–2018 | MP10 | 2015 | 0.2308 | 0.000008 | 365 |
| 2015–2018 | MP10 | 2016 | 0.3654 | 0.000000 | 337 |
| 2015–2018 | MP10 | 2017 | 0.1679 | 0.003066 | 309 |
| 2015–2018 | MP10 | 2018 | 0.1982 | 0.000138 | 365 |
| 2015–2018 | MP10 | CONSOLIDADO | 0.2252 | 0.000000 | 1376 |
| 2015–2018 | MP2.5 | 2015 | -0.0472 | 0.617871 | 114 |
| 2015–2018 | MP2.5 | 2016 | 0.2701 | 0.000013 | 253 |
| 2015–2018 | MP2.5 | 2017 | 0.0499 | 0.380229 | 311 |
| 2015–2018 | MP2.5 | 2018 | 0.1644 | 0.001703 | 362 |
| 2015–2018 | MP2.5 | CONSOLIDADO | 0.1547 | 0.000001 | 1040 |
| 2021–2023 | MP10 | 2021 | 0.0768 | 0.158128 | 339 |
| 2021–2023 | MP10 | 2022 | 0.2006 | 0.000114 | 365 |
| 2021–2023 | MP10 | 2023 | 0.2888 | 0.000000 | 350 |
| 2021–2023 | MP10 | CONSOLIDADO | 0.2375 | 0.000000 | 1054 |

Os demais resultados (Spearman, OLS, GLM Poisson e lags 0–7) estão em `data/processed/resultados_2015_2018.csv`. As segmentações ficam em `resultados_doenca_2015_2018.csv` e `resultados_idade_2015_2018.csv`.

### Melhores lags exploratórios no período pré-pandemia

| Poluente | Período | Melhor lag (dias) | Pearson r |
| --- | --- | --- | --- |
| MP10 | 2015 | 0 | 0.2308 |
| MP10 | 2016 | 0 | 0.3654 |
| MP10 | 2017 | 0 | 0.1679 |
| MP10 | 2018 | 0 | 0.1982 |
| MP10 | CONSOLIDADO | 0 | 0.2252 |
| MP2.5 | 2015 | 1 | -0.0713 |
| MP2.5 | 2016 | 0 | 0.2701 |
| MP2.5 | 2017 | 3 | -0.1102 |
| MP2.5 | 2018 | 0 | 0.1644 |
| MP2.5 | CONSOLIDADO | 0 | 0.1547 |

O melhor lag é selecionado pelo maior valor absoluto de Pearson entre os oito lags examinados; essa seleção é exploratória e não corrige comparações múltiplas.

## Estratificação por doença e faixa etária

Rankings ordenados pela magnitude absoluta de Pearson no consolidado (2015–2018); o sinal do coeficiente também é apresentado.

### Grupos de doença

| Poluente | Grupo | Pearson r | p-valor | N (dias) |
| --- | --- | --- | --- | --- |
| MP10 | Pneumonia | 0.2364 | 0.000000 | 1376 |
| MP10 | DPOC | 0.1710 | 0.000000 | 1376 |
| MP10 | Insuficiência respiratória | 0.1530 | 0.000000 | 1376 |
| MP10 | Asma | 0.0786 | 0.003536 | 1376 |
| MP2.5 | Pneumonia | 0.1902 | 0.000000 | 1040 |
| MP2.5 | DPOC | 0.1600 | 0.000000 | 1040 |
| MP2.5 | Insuficiência respiratória | 0.1082 | 0.000474 | 1040 |
| MP2.5 | Asma | 0.0115 | 0.711931 | 1040 |

### Faixas etárias

| Poluente | Faixa etária | Pearson r | p-valor | N (dias) |
| --- | --- | --- | --- | --- |
| MP10 | Idosos >=65 | 0.3062 | 0.000000 | 1376 |
| MP10 | Adultos 5-64 | 0.2022 | 0.000000 | 1376 |
| MP10 | Crianças <5 | 0.1535 | 0.000000 | 1376 |
| MP2.5 | Idosos >=65 | 0.3059 | 0.000000 | 1040 |
| MP2.5 | Adultos 5-64 | 0.1292 | 0.000029 | 1040 |
| MP2.5 | Crianças <5 | 0.0847 | 0.006276 | 1040 |

## Comparação pré e pós-pandemia

| Poluente | r pré (2015–2018) | r 2021–2023 | Diferença | Período com |r| maior | Observação |
| --- | --- | --- | --- | --- | --- |
| MP10 | 0.2252 | 0.2375 | 0.0123 | 2021–2023 | Comparação descritiva; períodos e cobertura de dados diferem. |
| MP2.5 | 0.1547 | N/D | N/D | Não comparável: falta resultado para um período | 2021–2023 não tem resultado pós-COVID disponível para MP2.5. |

A comparação é descritiva e não estima efeito causal da pandemia. A série pós inclui 2021, que ainda foi um ano de pandemia, e se estende até 2023 por causa da disponibilidade de internações. Se o resultado pós para MP2.5 estiver ausente, não se deve interpretar essa lacuna como correlação nula.

## Interpretação

Um coeficiente positivo indica que, na amostra pareada e sem ajuste para confundidores, concentrações diárias maiores tendem a ocorrer junto com maior número diário de internações. O sinal e a magnitude devem ser interpretados junto com o p-valor, o tamanho amostral, a cobertura das estações e a consistência entre anos e métodos. Significância estatística não demonstra causalidade.

## Limitações

- O diagnóstico local encontrou 38 dos 40 XLSX QUALAR esperados; faltam os dois arquivos de Pinheiros para 2016 (MP10 e MP2.5).
- A disponibilidade das estações e a proporção de horas válidas mudam entre poluentes e anos; a média urbana não tem composição idêntica em todos os dias.
- Dias-estação com menos de 18 horas válidas ficam fora da série principal; isso pode alterar a cobertura sazonal.
- A faixa etária é derivada dos campos SIH `COD_IDADE` e `IDADE`; registros sem idade interpretável não entram nas segmentações etárias.
- As correlações diárias simples não controlam sazonalidade, tendência, autocorrelação, meteorologia, mobilidade, mudanças de acesso ao SUS ou outros fatores de confusão.
- Os lags 0–7 e as análises segmentadas aumentam o número de testes; os p-valores devem ser tratados como exploratórios.
- 2021–2023 não é um contrafactual equivalente a 2015–2018: inclui mudanças de emissão, composição das estações, políticas e efeitos diretos/indiretos da pandemia.
- A comparação pós para MP2.5 depende de haver uma série e resultados desse poluente no pipeline 2021–2024; se indisponíveis, a comparação não pode ser feita.
