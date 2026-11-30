# tcc-qualar — Material particulado × internações respiratórias (São Paulo, 2015–2018)

Pipeline reprodutível do TCC de Ciência da Computação (PUC Goiás) de Lucas de Paula
Carvalho Medolla, orientado pelo Prof. Dr. André Luiz Barreto Esperidião.

O pipeline investiga a **associação estatística** (não a causalidade) entre as
concentrações diárias de MP10 e MP2,5 e as internações por doenças respiratórias
(CID-10 J00–J99) de residentes no município de São Paulo. Os dados de exposição
vêm de **cinco estações da CETESB**: Congonhas, Grajaú-Parelheiros, Itaim Paulista,
Marginal Tietê e Pinheiros.

## Estrutura

```
data/raw/parquet_2015_2018/   54 arquivos RDSPaamm.dbc do SIH-SUS, competências 01/2015–06/2019 (o nome da pasta é histórico; o conteúdo é DBC)
data/raw/qualar_2015_2018/    planilhas QUALAR <poluente>-<estacao>-<ano>.xlsx (40 esperadas)
data/interim/                 saídas intermediárias (internações individuais, exposição diária)
data/analitico/               dataset analítico diário + dicionário de dados
resultados/tabelas/           tabelas CSV de cobertura, EDA, modelos, sensibilidade e validação
resultados/graficos/          figuras
src/                          pipeline (executar em ordem)
tcc_texto/                    gerador do .docx do TCC I revisado
docs/                         relatório de resultados preliminares e instruções de obtenção dos dados
*/legado/                     escopo antigo (2021–2024, pré×pós-COVID) — não faz parte do trabalho atual
```

## Como executar

```powershell
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe src/01_processar_sih.py            # KDD 1–2: SIH-SUS
.venv\Scripts\python.exe src/02_processar_qualar.py         # KDD 1–3: QUALAR (5 estações)
.venv\Scripts\python.exe src/03_montar_dataset_analitico.py # KDD 3: dataset diário, lags, calendário
.venv\Scripts\python.exe src/04_analise_exploratoria.py     # KDD 4a: EDA
.venv\Scripts\python.exe src/05_modelagem_associacao.py     # KDD 4b–5: modelos, diagnósticos, sensibilidade
.venv\Scripts\python.exe src/06_validacao_temporal.py       # KDD 5: avaliação preditiva (treino 15–16, val 17, teste 18)
```

## Decisões metodológicas principais

| Tema | Decisão |
|---|---|
| Seleção SIH | Residentes em SP (MUNIC_RES 355030), diagnóstico principal J00–J99, só AIH tipo 1 e uma linha por N_AIH. Todos os 48 arquivos são lidos e o filtro é pela **data de internação**: internações de dezembro são processadas nos arquivos de janeiro. |
| Grupos | Pneumonia J12–J18 · Asma J45–J46 · DPOC J40–J44 |
| Faixas etárias | 0–14 · 15–59 · 60+ (Estatuto da Pessoa Idosa) |
| Validade diária | ≥ 16 médias horárias válidas por estação/dia (2/3 do dia). Sem imputação. |
| Exposição municipal | Média **centrada** das estações (corrige a mudança de composição das estações); a média simples entra como sensibilidade |
| Modelo principal | GLM quasi-Poisson: spline natural do tempo (7 gl/ano) + dia da semana + feriados; exposição média móvel lag 0–1 definida a priori; resultado em variação % por 10 µg/m³ (IC 95%) |
| Múltiplas comparações | Benjamini–Hochberg |
| Atraso de processamento | As competências 01–06/2019 são lidas para recuperar internações do fim de 2018. Sem elas, o script 03 marca dez/2018 como subnotificado e o exclui automaticamente |

## Pendências de dados (ver `docs/obtencao_dos_dados.md`)

* QUALAR: as 2 planilhas de Pinheiros de 2016 e vários períodos de outras estações não estão disponíveis na fonte (limitação definitiva; o trabalho usa as 38 planilhas existentes).
* Faltam variáveis meteorológicas (temperatura e umidade).
