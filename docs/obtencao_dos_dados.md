# Obtenção e complementação dos dados

## 1. QUALAR (CETESB) — planilhas horárias

Acesso: https://qualar.cetesb.sp.gov.br/qualar/ (exige cadastro; a exportação é manual).

1. Abra **Exportar Dados → Dados Horários** (ou *Consultas → Dados Horários por Parâmetro*).
2. Em **Tipo de dado**, escolha **Dados Primários**. Não use "Média Móvel": esse foi o
   problema de `mp2.5-pinheiros-2015.xlsx`.
3. Selecione o parâmetro (MP10 ou MP2.5), **uma estação** e o período de 01/01 a 31/12 do ano.
4. Confira se a planilha exportada chega a dezembro. Várias exportações atuais param no
   meio do ano. Se isso acontecer, exporte em dois semestres e junte as linhas na mesma
   planilha, ou salve como `mp10-congonhas-2016-a.xlsx`/`-b.xlsx` e ajuste o padrão de nome
   no script.
5. Salve em `data/raw/qualar_2015_2018/` com o nome `<mp10|mp2.5>-<estacao>-<ano>.xlsx`,
   usando para a estação um destes nomes: `congonhas`, `grajau`, `itaimpaulista`,
   `marginal_tiete`, `pinheiros`.

> **Situação em 30/11/2026:** o autor verificou no QUALAR que os períodos faltantes abaixo
> **não estão disponíveis**, ou seja, são lacunas da própria fonte. O trabalho segue com as 38
> planilhas existentes, e essas lacunas são tratadas como limitação. A lista fica registrada
> para fins de documentação.

### Lacunas conhecidas (diagnóstico de 30/11/2026)

| Arquivo | Situação |
|---|---|
| mp10-pinheiros-2016, mp2.5-pinheiros-2016 | ausentes |
| mp2.5-pinheiros-2015 | exportada como média móvel; obter os dados primários |
| mp10-congonhas-2016 (até 24/02), mp10-congonhas-2017 (até 23/01) | truncadas |
| mp10-grajau-2016 (até 01/02), 2017 (até 07/04), 2018 (até 17/05) | truncadas |
| mp10-marginal_tiete-2015 (até 15/03), 2016 (até 20/04), 2017 (até 15/06), 2018 (até 31/10) | truncadas |
| mp10-pinheiros-2015 (até 10/10), 2017 (até 06/09) | truncadas |
| mp2.5-congonhas-2015 (até 26/03), 2016 (até 26/02), 2017 (até 12/04), 2018 (até 21/07) | truncadas |
| mp2.5-grajau-2015 (até 22/01), 2016 (até 29/02), 2017 (até 15/02), 2018 (até 01/08) | truncadas |
| mp2.5-itaimpaulista-2015, 2016, 2018 | truncadas ou com poucos meses |
| mp2.5-marginal_tiete-2015 (até 29/01), 2016 (até 17/09), 2017 (até 27/07) | truncadas |
| mp2.5-pinheiros-2017 (até 06/06), 2018 (até 12/02) | truncadas |

Parte dessas lacunas pode ser falha real da estação. A única forma de distinguir é exportar
de novo e verificar o resultado. Depois de substituir os arquivos, rode o pipeline a partir de
`src/02_processar_qualar.py`.

## 2. SIH-SUS (DATASUS) — arquivos RDSP

Fonte pública: ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/ (arquivos
`RDSPaamm.dbc`). Também é possível baixá-los pelo site do DATASUS (Transferência de Arquivos →
SIHSUS → RD → SP).

A pasta `data/raw/parquet_2015_2018/` deve conter **RDSP1501.dbc a RDSP1906.dbc** (54
arquivos). As competências de 01 a 06/2019 (baixadas em 30/11/2026) trazem as internações do fim
de 2018 que foram processadas com atraso. O script 01 lê todos os `.dbc` da pasta e filtra pela
data de internação. O script 03 verifica automaticamente se há competências até 03/2019 ou
depois; se não houver, exclui dez/2018 da análise principal.

## 3. Meteorologia (variáveis de confusão)

Há duas opções:

* **CETESB/QUALAR:** parâmetros de temperatura e umidade relativa, nas estações da rede
  que os medem. Consulte a lista de parâmetros por estação no próprio QUALAR.
* **INMET – dados históricos** (https://portal.inmet.gov.br/dadoshistoricos): arquivos anuais
  por estação. A estação A701 (São Paulo – Mirante de Santana) cobre 2015–2018.

Com os dados obtidos, inclua a média diária de temperatura e de umidade como splines no
modelo (`calendario()` em `src/05_modelagem_associacao.py`).
