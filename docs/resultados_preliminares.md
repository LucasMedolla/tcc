# Resultados preliminares (verificação de viabilidade) — 30/11/2026

> **Uso:** material para o orientador e para o TCC II. **Não deve entrar no texto do TCC I**,
> que é uma proposta e não pode antecipar resultados. As lacunas do QUALAR são definitivas,
> pois os dados não estão disponíveis na fonte. Os números ainda podem mudar quando os
> dados de meteorologia forem incorporados.

## O que mudou em relação à versão anterior do pipeline

| Problema na versão anterior | Correção |
|---|---|
| Lia só os arquivos DBC do próprio ano, então as internações processadas com atraso eram perdidas, sobretudo as de dezembro | Lê as competências 01/2015 a 06/2019 (54 arquivos) e filtra pela data de internação. Resultado: **217.276** internações, contra 207.257 antes; dez/2018 passou de 1.993 para 3.614 |
| Não excluía AIH tipo 5 (continuação) nem duplicidades de N_AIH | Usa só IDENT = 1 e uma linha por N_AIH |
| Faixas <5 / 5–64 / ≥65, diferentes do texto do TCC | 0–14 / 15–59 / 60+, como no TCC |
| Pneumonia J15–J18; asma só J45; DPOC só J44 | Pneumonia J12–J18; asma J45–J46; DPOC J40–J44 |
| `mp2.5-pinheiros-2015` (média móvel) era lida como vazia | Usa a média móvel de 24 h às 24:00 (= média do dia). MP2,5 em 2015 passou de 114 para **278 dias** |
| Não filtrava `Válido = Sim` | Filtra |
| Média simples das estações, com viés quando a composição muda | Média centrada (a simples entra como sensibilidade) |
| Correlação e GLM sem controle de sazonalidade, tendência ou dia da semana | GLM quasi-Poisson com spline do tempo, dia da semana e feriados |
| Sem IC, sobredispersão, FDR ou sensibilidade | Todos implementados |

## Associação ajustada — exposição a priori: média móvel lag 0–1

Variação % no número diário de internações por +10 µg/m³ (IC 95%), quasi-Poisson, com p
corrigido por FDR. Período: 2015–2018 completo (1.360 dias com MP10; 1.192 com MP2,5).

| Desfecho | MP10 | MP2,5 |
|---|---|---|
| Total respiratório | **+2,5%** (1,8 a 3,2) | **+2,9%** (1,8 a 4,0) |
| Pneumonia | **+3,3%** (2,4 a 4,1) | **+4,0%** (2,6 a 5,4) |
| Asma | +0,4% (−1,5 a 2,3) | +0,1% (−2,9 a 3,1) |
| DPOC | **+3,0%** (1,4 a 4,7) | **+4,2%** (1,6 a 6,8) |
| Crianças 0–14 | **+3,2%** (2,3 a 4,2) | **+3,2%** (1,6 a 4,8) |
| Adultos 15–59 | +0,6% (−0,4 a 1,6) | +1,4% (−0,1 a 2,9) |
| Idosos 60+ | **+2,5%** (1,6 a 3,4) | **+3,7%** (2,3 a 5,1) |
| Pneumonia × crianças | **+4,3%** (3,0 a 5,5) | **+4,7%** (2,7 a 6,7) |
| Pneumonia × adultos | **+1,5%** (0,2 a 2,8) | **+2,4%** (0,4 a 4,5) |
| Pneumonia × idosos | **+2,7%** (1,6 a 3,8) | **+4,1%** (2,4 a 5,8) |
| DPOC × idosos | **+3,6%** (1,6 a 5,7) | **+5,1%** (1,9 a 8,3) |

Valores em **negrito** são significativos após FDR (q < 0,05). A tabela completa está em
`resultados/tabelas/modelo_principal_lag01.csv`.

Observações:

* **Asma × adultos** dá −5,5% (q ≈ 0,03) com MP10. É um estrato pequeno (cerca de 1
  internação/dia) e o resultado não é biologicamente plausível, por isso provavelmente é
  espúrio. Isso ilustra a necessidade da correção de múltiplas comparações e da cautela na
  interpretação.
* Os intervalos de confiança dos estratos se sobrepõem bastante. Portanto, **não** dá para
  afirmar que um grupo é "o mais associado" sem um teste formal de diferença entre estratos.
* As magnitudes são compatíveis com a literatura internacional (Atkinson et al., 2014).

## Defasagens (total respiratório × MP10)

| Lag | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| % por 10 µg/m³ | 2,1 | 2,0 | 1,5 | 1,1 | 0,8 | 0,6 | 0,4 | 0,1 |

As médias móveis acumuladas crescem até lag 0–5 (+3,2%) e depois se estabilizam. O padrão
é de associação de curto prazo, concentrada nos 2–3 primeiros dias. Os gráficos estão em
`resultados/graficos/modelo_lags_MP10.png` e `modelo_lags_MP25.png`.

## Diagnósticos

* **Sobredispersão:** X²/gl de 1,1 (DPOC) a 3,5 (crianças). Isso justifica o quasi-Poisson;
  a binomial negativa tem AIC menor que a Poisson (ex.: 12.153 × 13.384 no total) e dá
  estimativas praticamente iguais.
* **Autocorrelação residual:** o teste de Ljung–Box rejeita a independência. Com erros HAC
  (Newey–West), os intervalos ficam um pouco mais largos (1,6–3,4) e as conclusões se mantêm.
* **Multicolinearidade:** MP10 e MP2,5 (lag 0–1) têm r = 0,95 e VIF ≈ 12 no modelo com os
  dois poluentes. Eles **não devem ser interpretados juntos**: o modelo principal usa um
  poluente por vez.
* **Deviance explicada:** 79% (total) a 17% (DPOC). Ela vem quase toda do calendário; o
  poluente explica uma parcela pequena.

## Sensibilidade (total × MP10, variação % por 10 µg/m³)

| Cenário | Estimativa (IC 95%) |
|---|---|
| Principal | 2,5 (1,8–3,2) |
| Spline com 4 a 12 gl/ano | 2,0 a 2,2 |
| Erros HAC | 2,5 (1,6–3,4) |
| Binomial negativa | 2,5 (1,8–3,2) |
| Média simples das estações | 2,5 (1,8–3,2) |
| Sem dias > P99 | 2,7 (2,0–3,5) |
| Excluindo dez/2018 | 2,3 (1,6–3,0) |
| Excluindo cada ano | 1,5 a 2,9, todos com IC acima de 0 |
| Só urgência | 2,8 (2,1–3,6) |

A associação é estável. Para MP2,5, ela diminui com splines mais flexíveis (1,8% com 12
gl/ano), mas o IC continua acima de zero.

## Correlação simples × modelo ajustado

O **r de Pearson bruto** com o total é 0,19 (MP10) e 0,11 (MP2,5). Nos idosos é 0,28 para MP10.
Esses coeficientes são baixos, como o orientador já havia comentado, e isso é esperado: a
variação diária das internações é dominada pela sazonalidade viral e pelo dia da semana. Ter
um r maior **não** é objetivo metodológico. A evidência relevante é a estimativa ajustada,
com IC e controle de confundidores, e ela é robusta.

## Avaliação preditiva (teste = 2018 completo)

| Total respiratório (teste) | MAE | RMSE | R² |
|---|---|---|---|
| B0 ingênuo (t−7) | 24,8 | 32,2 | 0,45 |
| B1 calendário | 19,8 | 25,9 | 0,64 |
| B2 calendário + nível recente | **17,0** | **22,5** | **0,73** |
| M1 B2 + MP10 | 17,7 | 23,3 | 0,71 |

Incluir o material particulado melhora levemente a validação (2017), mas **não melhora a
previsão no teste**. Isso confirma a distinção pedida pelo orientador: a **associação é
estatisticamente consistente, porém tem baixo valor preditivo** para o número diário de
internações.
