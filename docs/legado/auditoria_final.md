# Auditoria final de consistência dos dados

Este relatório foi gerado por leitura dos CSVs consolidados. Os arquivos de dados não são alterados.

## MP10 consolidado

- Shape: `(1364, 4)`
- Colunas: `DATA, MP10_MEDIO, HORAS_VALIDAS, ESTACOES_DISPONIVEIS`
- Range de datas: **2021-01-01 a 2024-11-05**

| Ano | Dias únicos | Referência |
| --- | --- | --- |
| 2021 | 339 | 339 |
| 2022 | 365 | 365 |
| 2023 | 350 | 350 |
| 2024 | 310 | até 2024-11-05 |

- Datas duplicadas (linhas excedentes): **0**
- Datas inválidas: **0**

### Intervalos com mais de 7 dias sem medição

| Data anterior | Data seguinte | Dias sem dado |
| --- | --- | --- |
| 2021-12-12 | 2022-01-01 | 19 |
| 2023-10-25 | 2023-11-04 | 9 |

### Estatísticas de MP10_MEDIO

| Métrica | Valor |
| --- | --- |
| Mínimo | 3.333 |
| Máximo | 153.875 |
| Média | 28.014 |
| Mediana | 22.840 |
| Valores não numéricos/ausentes | 0 |

- Valores acima de 500 µg/m³: **0**

## Internações consolidadas

- Shape: `(1095, 2)`
- Colunas: `DATA, INTERNACOES`
- Range de datas: **2021-01-01 a 2023-12-31**

| Ano | Dias únicos |
| --- | --- |
| 2021 | 365 |
| 2022 | 365 |
| 2023 | 365 |

- Datas duplicadas (linhas excedentes): **0**
- Datas inválidas: **0**
- Total de internações: **144358**
- Média diária: **131.834**
- Valores ausentes/não numéricos: **0**
- Valores negativos: **0**
- Valores iguais a zero: **0**

## Merge MP10 × internações

| Ano | Dias pareados | Referência MP10 |
| --- | --- | --- |
| 2021 | 339 | 339 |
| 2022 | 365 | 365 |
| 2023 | 350 | 350 |

- Total de datas pareadas únicas: **1054** (referência aproximada: 1054)
- Range do merge: **2021-01-01 a 2023-12-31**
- Verificação da soma anual de referência: 339 + 365 + 350 = **1054** (correto)

## Status e recomendações

**Status geral: OK**

### Recomendações

- Nenhuma das condições críticas configuradas foi detectada. Preserve os arquivos-fonte e documente a cobertura temporal no TCC.
