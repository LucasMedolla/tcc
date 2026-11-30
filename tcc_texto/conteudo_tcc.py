"""Conteúdo textual do TCC I revisado (capítulo 1, resumo, referências).

Regras seguidas (orientações do Prof. Dr. André L. B. Esperidião):
* tratar a relação como ASSOCIAÇÃO estatística (sem "impacto", "risco" ou
  linguagem causal);
* TCC I é proposta: verbos no futuro e nenhum resultado antecipado;
* foco computacional (pipeline, processamento, modelagem);
* toda afirmação científica apoiada em referência citada (ABNT, autor-data).
"""

TITULO = (
    "ANÁLISE ESTATÍSTICA E MODELAGEM COMPUTACIONAL DA ASSOCIAÇÃO ENTRE MATERIAL "
    "PARTICULADO E INTERNAÇÕES HOSPITALARES POR DOENÇAS RESPIRATÓRIAS NO MUNICÍPIO "
    "DE SÃO PAULO (2015–2018)"
)

RESUMO = (
    "A poluição atmosférica por material particulado é reconhecida pela Organização Mundial da "
    "Saúde como um dos principais determinantes ambientais de agravos respiratórios, e estudos "
    "realizados em São Paulo documentam, há décadas, associações entre as concentrações diárias "
    "de partículas e a ocorrência de eventos respiratórios. Este projeto de pesquisa propõe o "
    "desenvolvimento e a aplicação de uma abordagem computacional, estruturada segundo o processo "
    "de Descoberta de Conhecimento em Bases de Dados (KDD), para investigar a associação entre as "
    "concentrações diárias de MP10 e MP2,5 e o número diário de internações hospitalares por "
    "doenças respiratórias de residentes no município de São Paulo, entre 2015 e 2018. Será "
    "construído, em Python, um pipeline reprodutível para extrair, tratar e integrar os dados "
    "horários de cinco estações de monitoramento da Companhia Ambiental do Estado de São Paulo "
    "(CETESB) e os registros de internação do Sistema de Informações Hospitalares do SUS "
    "(SIH-SUS). Sobre o conjunto de dados analítico serão aplicadas correlações de Pearson e "
    "Spearman, regressão linear (OLS) e modelos lineares generalizados de Poisson, com controle "
    "de tendência, sazonalidade, dia da semana e feriados, investigação de defasagens temporais "
    "de 0 a 7 dias e análises estratificadas por diagnóstico (pneumonia, asma e doença pulmonar "
    "obstrutiva crônica) e por faixa etária. A avaliação incluirá intervalos de confiança, "
    "análise de resíduos, sobredispersão, autocorrelação, multicolinearidade, critérios AIC e BIC, "
    "correção para múltiplas comparações e análises de sensibilidade. Por se tratar de um estudo "
    "observacional com dados agregados, os resultados serão interpretados como associações "
    "estatísticas, sem inferência causal."
)
PALAVRAS_CHAVE = (
    "Descoberta de Conhecimento em Bases de Dados; Séries Temporais; Regressão de Poisson; "
    "Material Particulado; Internações Hospitalares."
)
ABSTRACT = (
    "Particulate air pollution is recognized by the World Health Organization as a major "
    "environmental determinant of respiratory illness, and studies conducted in São Paulo have "
    "documented associations between daily particle concentrations and respiratory outcomes for "
    "decades. This research project proposes the development and application of a computational "
    "approach, structured according to the Knowledge Discovery in Databases (KDD) process, to "
    "investigate the association between daily concentrations of PM10 and PM2.5 and the daily "
    "number of hospital admissions for respiratory diseases among residents of the municipality "
    "of São Paulo, Brazil, from 2015 to 2018. A reproducible Python pipeline will be built to "
    "extract, clean and integrate hourly data from five monitoring stations of the São Paulo State "
    "Environmental Agency (CETESB) and admission records from the Brazilian Hospital Information "
    "System (SIH-SUS). Pearson and Spearman correlations, ordinary least squares regression and "
    "Poisson generalized linear models, controlling for trend, seasonality, day of the week and "
    "holidays, will be applied to the analytical dataset, together with an investigation of lags "
    "from 0 to 7 days and analyses stratified by diagnosis (pneumonia, asthma and chronic "
    "obstructive pulmonary disease) and age group. The evaluation will include confidence "
    "intervals, residual analysis, overdispersion, autocorrelation, multicollinearity, AIC and BIC, "
    "correction for multiple comparisons and sensitivity analyses. As an observational study based "
    "on aggregated data, results will be interpreted as statistical associations, without causal "
    "inference."
)
KEYWORDS = (
    "Knowledge Discovery in Databases; Time Series; Poisson Regression; Particulate Matter; "
    "Hospital Admissions."
)


def corpo(e) -> None:  # noqa: PLR0915 — texto sequencial
    e.titulo(1, "1 PROPOSTA DE PESQUISA")

    # ------------------------------------------------------------ 1.1
    e.titulo(2, "1.1 INTRODUÇÃO")
    e.paragrafo(
        "A poluição atmosférica é considerada pela Organização Mundial da Saúde um dos principais "
        "determinantes ambientais de agravos à saúde. Em 2021, a organização revisou suas "
        "diretrizes de qualidade do ar e reduziu os valores recomendados para o material "
        "particulado inalável (MP10) e fino (MP2,5), com base em evidências acumuladas de "
        "associação entre essas partículas e desfechos respiratórios e cardiovasculares (WHO, "
        "2021). As partículas finas, por seu pequeno diâmetro, alcançam as porções mais distais "
        "do trato respiratório, o que fundamenta a plausibilidade biológica de efeitos sobre as "
        "vias aéreas (ARBEX et al., 2012).")
    e.paragrafo(
        "O município de São Paulo ocupa posição de destaque nessa literatura. Estudos de séries "
        "temporais realizados na cidade desde a década de 1990 relataram associações entre as "
        "concentrações diárias de poluentes e a mortalidade de idosos (SALDIVA et al., 1995), as "
        "internações e os atendimentos respiratórios de crianças (GOUVEIA; FLETCHER, 2000; BRAGA "
        "et al., 2001). Em escala internacional, metanálises e estudos multicêntricos confirmaram "
        "associações de curto prazo entre o material particulado e internações hospitalares e "
        "óbitos (DOMINICI et al., 2006; ATKINSON et al., 2014; LIU et al., 2019). O monitoramento "
        "da qualidade do ar no estado é realizado pela Companhia Ambiental do Estado de São Paulo "
        "(CETESB), que mantém uma rede de estações automáticas com medições horárias (CETESB, "
        "2019).")
    e.paragrafo(
        "No Brasil, as internações custeadas pelo Sistema Único de Saúde (SUS) são registradas no "
        "Sistema de Informações Hospitalares (SIH-SUS), base administrativa de abrangência "
        "nacional, disponibilizada publicamente pelo Departamento de Informática do SUS (DATASUS) "
        "e amplamente utilizada em pesquisas de saúde coletiva (BITTENCOURT; CAMACHO; LEAL, 2006). "
        "Tanto a rede de monitoramento quanto o SIH-SUS produzem grandes volumes de dados em "
        "formatos heterogêneos, cuja integração exige procedimentos computacionais de extração, "
        "limpeza, transformação e modelagem. Esse conjunto de atividades corresponde ao processo "
        "de Descoberta de Conhecimento em Bases de Dados (Knowledge Discovery in Databases – KDD), "
        "definido como o processo não trivial de identificar padrões válidos, novos, "
        "potencialmente úteis e compreensíveis em dados (FAYYAD; PIATETSKY-SHAPIRO; SMYTH, 1996).")
    e.paragrafo(
        "A literatura também indica que as associações entre poluição e desfechos respiratórios "
        "não são homogêneas: a sua magnitude pode variar entre diagnósticos e entre grupos etários, "
        "o que motiva análises estratificadas (BRAGA et al., 2001; ARBEX et al., 2012). Diante "
        "disso, este trabalho propõe a construção de um pipeline computacional reprodutível que "
        "integre as duas bases e aplique técnicas estatísticas adequadas a séries temporais de "
        "contagem, com o objetivo de investigar essas associações no município de São Paulo, no "
        "período de 2015 a 2018, e de verificar se elas diferem entre diagnósticos e faixas "
        "etárias.")

    # ------------------------------------------------------------ 1.2
    e.titulo(2, "1.2 O TEMA")
    e.paragrafo(
        "O tema desta pesquisa é a aplicação de técnicas de processamento de dados e de modelagem "
        "estatística, organizadas segundo o processo KDD, para investigar a associação entre a "
        "poluição atmosférica por material particulado e as internações hospitalares por doenças "
        "respiratórias.")
    e.paragrafo(
        "O trabalho insere-se na Ciência da Computação aplicada à saúde, tendo a saúde pública "
        "como domínio de aplicação. A contribuição computacional central consiste no "
        "desenvolvimento de um pipeline de dados para integrar bases heterogêneas (planilhas "
        "horárias da CETESB e arquivos compactados DBC do DATASUS), na construção de um conjunto "
        "de dados analítico documentado e na implementação, validação e comparação de modelos "
        "estatísticos para séries temporais de contagem. O foco do trabalho é inferencial, isto "
        "é, estimar e avaliar associações; a capacidade preditiva será examinada apenas de forma "
        "complementar, com validação temporal, conforme descrito na seção 1.8.")

    # ------------------------------------------------------------ 1.3
    e.titulo(2, "1.3 DELIMITAÇÃO DO TEMA")
    e.paragrafo("Para garantir a viabilidade e o foco, a pesquisa delimita-se pelos seguintes aspectos:")
    e.alineas([
        "**localidade:** município de São Paulo (código IBGE 355030), considerando as internações "
        "de residentes no município;",
        "**período:** 1º de janeiro de 2015 a 31 de dezembro de 2018. O recorte é anterior à "
        "pandemia de COVID-19, que alterou de forma acentuada tanto a dinâmica das internações "
        "respiratórias quanto a emissão de poluentes, o que dificultaria a interpretação das "
        "séries;",
        "**poluentes:** material particulado MP10 e MP2,5, medidos em cinco estações automáticas "
        "da CETESB localizadas no município: Congonhas, Grajaú-Parelheiros, Itaim Paulista, "
        "Marginal Tietê-Ponte dos Remédios e Pinheiros;",
        "**desfechos:** internações cujo diagnóstico principal pertence ao capítulo X da "
        "Classificação Internacional de Doenças, 10ª revisão – CID-10 (J00–J99), com análise "
        "estratificada para pneumonia (J12–J18), asma (J45–J46) e doença pulmonar obstrutiva "
        "crônica – DPOC (J40–J44);",
        "**faixas etárias:** crianças (0 a 14 anos), adultos (15 a 59 anos) e idosos (60 anos ou "
        "mais), limite adotado pelo Estatuto da Pessoa Idosa (BRASIL, 2003);",
        "**granularidade:** dados diários, obtidos pela agregação das medições horárias e das "
        "internações por data de internação;",
        "**defasagem temporal:** exposição no mesmo dia da internação (lag 0) até sete dias antes "
        "(lag 7), em defasagens isoladas e em médias móveis;",
        "**alcance das conclusões:** o estudo não realizará diagnósticos clínicos, não "
        "estabelecerá causalidade e não estimará probabilidades individuais de adoecimento, "
        "limitando-se a associações estatísticas em nível populacional.",
    ])

    # ------------------------------------------------------------ 1.4
    e.titulo(2, "1.4 PROBLEMAS")
    e.paragrafo(
        "Embora a literatura documente associações entre material particulado e desfechos "
        "respiratórios, sua magnitude depende do período, da composição das partículas, da "
        "população e dos métodos empregados (ATKINSON et al., 2014; BHASKARAN et al., 2013). "
        "Faltam, portanto, análises atualizadas e reprodutíveis para São Paulo que integrem as "
        "bases públicas disponíveis e examinem, de forma sistemática, diferentes diagnósticos, "
        "faixas etárias e defasagens. O problema que orienta esta pesquisa é:")
    e.destaque(
        "Qual é a associação entre as concentrações diárias de material particulado (MP10 e "
        "MP2,5) e o número diário de internações hospitalares por doenças respiratórias de "
        "residentes no município de São Paulo, entre 2015 e 2018, e em que medida essa "
        "associação difere entre diagnósticos (pneumonia, asma e DPOC) e faixas etárias?")
    e.paragrafo("Desse problema decorrem as seguintes questões de pesquisa:")
    e.alineas([
        "as concentrações diárias de MP10 e MP2,5 estão associadas ao número diário de "
        "internações respiratórias após o controle de tendência, sazonalidade, dia da semana e "
        "feriados?",
        "em quais defasagens temporais, entre 0 e 7 dias, a associação é mais evidente?",
        "a magnitude da associação difere entre diagnósticos e entre faixas etárias, "
        "considerando as incertezas das estimativas e a correção para múltiplas comparações?",
        "as estimativas permanecem estáveis diante de mudanças razoáveis nas escolhas "
        "metodológicas?",
    ])

    # ------------------------------------------------------------ 1.5
    e.titulo(2, "1.5 OBJETIVOS")
    e.titulo(3, "1.5.1 Objetivo geral")
    e.paragrafo(
        "Desenvolver e aplicar uma abordagem computacional de integração, análise de dados e "
        "modelagem estatística para investigar a associação entre as concentrações diárias de "
        "material particulado (MP10 e MP2,5) e as internações hospitalares por doenças "
        "respiratórias no município de São Paulo, no período de 2015 a 2018, verificando "
        "diferenças entre diagnósticos e faixas etárias.")
    e.titulo(3, "1.5.2 Objetivos específicos")
    e.numerada([
        "Construir um pipeline computacional reprodutível para extrair, tratar e integrar as "
        "séries horárias de qualidade do ar da CETESB e os registros de internação do SIH-SUS, "
        "gerando um conjunto de dados analítico diário documentado.",
        "Realizar a análise exploratória das séries temporais, caracterizando tendência, "
        "sazonalidade, efeito do dia da semana, autocorrelação e cobertura dos dados.",
        "Aplicar correlações de Pearson e Spearman, regressão linear (OLS) e modelos lineares "
        "generalizados de Poisson para estimar as associações entre os poluentes e as "
        "internações.",
        "Investigar a associação em defasagens temporais de 0 a 7 dias.",
        "Realizar análises estratificadas por diagnóstico e por faixa etária.",
        "Investigar a influência de variáveis temporais (tendência, sazonalidade, dia da semana "
        "e feriados) e meteorológicas (temperatura e umidade relativa do ar) como possíveis "
        "variáveis de confusão.",
        "Avaliar a adequação estatística dos modelos e a estabilidade dos resultados, discutindo "
        "as limitações do conhecimento obtido.",
    ])

    # ------------------------------------------------------------ 1.6
    e.titulo(2, "1.6 MOTIVAÇÕES")
    e.paragrafo("A motivação para este trabalho parte de quatro frentes complementares:")
    e.alineas([
        "**pessoal:** o interesse em compreender a relação entre a qualidade do ar e a saúde das "
        "populações urbanas, despertado pela observação dos episódios de poluição nas grandes "
        "cidades;",
        "**acadêmica e profissional:** a oportunidade de aplicar conteúdos centrais da Ciência "
        "da Computação, como engenharia de dados, processamento de séries temporais e modelagem "
        "estatística, a um problema real e socialmente relevante;",
        "**social:** a poluição do ar é apontada pela Organização Mundial da Saúde como um dos "
        "principais problemas ambientais de saúde pública (WHO, 2021), e evidências locais e "
        "atualizadas podem apoiar a compreensão do problema;",
        "**metodológica:** a possibilidade de trabalhar com dados públicos e de grande volume "
        "(SIH-SUS e CETESB), empregando técnicas adequadas a dados de contagem e práticas de "
        "reprodutibilidade computacional.",
    ])

    # ------------------------------------------------------------ 1.7
    e.titulo(2, "1.7 JUSTIFICATIVA")
    e.paragrafo(
        "Do ponto de vista computacional, a integração das bases de qualidade do ar e de "
        "internações não é imediata. Os dados da CETESB são obtidos por consultas manuais ao "
        "sistema QUALAR, em planilhas horárias por estação, com lacunas e critérios de validade "
        "próprios; os dados do SIH-SUS são distribuídos em arquivos mensais compactados no formato "
        "DBC, nos quais uma internação pode ser processada em competências posteriores à sua "
        "ocorrência. Um pipeline documentado e versionado que trate essas particularidades tem "
        "valor por si só, pois permite que a análise seja auditada, reproduzida e estendida a "
        "outros períodos e municípios (SANDVE et al., 2013).")
    e.paragrafo(
        "Do ponto de vista metodológico, a análise de séries temporais de contagem exige modelos "
        "que considerem a natureza discreta do desfecho, a sobredispersão, a sazonalidade e a "
        "autocorrelação (BHASKARAN et al., 2013; PENG; DOMINICI, 2008). Correlações simples entre "
        "poluição e internações, sem controle desses fatores, podem refletir apenas padrões "
        "sazonais comuns às duas séries. A comparação sistemática entre técnicas mais simples "
        "(correlação e OLS) e modelos adequados (GLM de Poisson com controle temporal) constitui, "
        "portanto, uma contribuição didática e metodológica do trabalho.")
    e.paragrafo(
        "Do ponto de vista prático, a quantificação das associações por diagnóstico e faixa "
        "etária, acompanhada de suas incertezas, poderá subsidiar a compreensão do problema por "
        "gestores e pesquisadores e servir de base para estudos futuros, sem a pretensão de "
        "estabelecer relações de causa e efeito.")

    # ------------------------------------------------------------ 1.8
    e.titulo(2, "1.8 METODOLOGIA")
    e.titulo(3, "1.8.1 Classificação da pesquisa")
    e.paragrafo(
        "Quanto à natureza, a pesquisa é aplicada, pois busca gerar conhecimento voltado a um "
        "problema concreto. Quanto à abordagem, é quantitativa, baseada na análise estatística de "
        "dados numéricos. Quanto aos objetivos, é descritiva e correlacional, pois pretende "
        "caracterizar as séries e estimar associações entre variáveis sem manipulá-las. Quanto aos "
        "procedimentos técnicos, trata-se de um estudo observacional ecológico de séries "
        "temporais, baseado em dados secundários de acesso público (GIL, 2002; WAZLAWICK, 2014). "
        "No delineamento ecológico de séries temporais, a unidade de análise é o dia, e compara-se "
        "a variação diária da exposição com a variação diária do número de eventos em uma mesma "
        "população, o que reduz a influência de características individuais estáveis no tempo, "
        "mas não permite conclusões em nível individual (MORGENSTERN, 1995; BHASKARAN et al., "
        "2013).")

    e.titulo(3, "1.8.2 Processo KDD")
    e.paragrafo(
        "O percurso metodológico será organizado segundo o processo KDD proposto por Fayyad, "
        "Piatetsky-Shapiro e Smyth (1996), composto pelas etapas de seleção, pré-processamento, "
        "transformação, mineração de dados e interpretação/avaliação. O KDD foi escolhido por ser "
        "um modelo de referência consolidado na Ciência da Computação para projetos orientados a "
        "dados, por explicitar a sequência de transformações aplicadas aos dados brutos e por "
        "favorecer a definição de entregáveis intermediários e a rastreabilidade de cada etapa "
        "(HAN; KAMBER; PEI, 2011). O processo é iterativo: problemas identificados nas etapas "
        "finais, como inconsistências nos dados, podem exigir o retorno a etapas anteriores. O "
        "Quadro 1 relaciona as etapas às atividades e aos entregáveis previstos.")
    e.quadro("Etapas do processo KDD, atividades e entregáveis previstos",
             ["Etapa KDD", "Atividades", "Entregável"],
             [
                 ["Seleção", "Obtenção dos arquivos RDSP do SIH-SUS e das planilhas do QUALAR; "
                  "definição de variáveis, códigos CID-10, faixas etárias, estações e período",
                  "Bases brutas e procedimento documentado de obtenção"],
                 ["Pré-processamento", "Leitura dos arquivos DBC e XLSX; filtros de município, "
                  "capítulo J, tipo de AIH e datas; remoção de duplicidades; critério de validade "
                  "diária; tratamento de ausentes e valores extremos",
                  "Scripts de tratamento e relatório de qualidade dos dados"],
                 ["Transformação", "Agregação diária; construção do indicador municipal de "
                  "exposição; estratificação; variáveis de defasagem, médias móveis e calendário",
                  "Dataset analítico consolidado e dicionário de dados"],
                 ["Mineração de dados", "Correlações, OLS, GLM de Poisson/quasi-Poisson e "
                  "binomial negativa; análise de lags e estratos",
                  "Notebooks/scripts de modelagem e parâmetros dos modelos"],
                 ["Interpretação e avaliação", "Diagnóstico dos modelos, correção de múltiplas "
                  "comparações, sensibilidade, validação temporal e discussão das limitações",
                  "Tabelas, gráficos e relatório de resultados"],
             ],
             "elaborado pelo autor com base em Fayyad, Piatetsky-Shapiro e Smyth (1996).",
             [3.2, 8.3, 4.5])

    e.titulo(3, "1.8.3 Caracterização das bases de dados")
    e.paragrafo(
        "Serão utilizadas duas bases públicas, caracterizadas no Quadro 2. A disponibilidade e a "
        "granularidade de ambas foram verificadas durante a elaboração desta proposta, conforme "
        "documentado no Apêndice A.")
    e.quadro("Caracterização das bases de dados",
             ["Característica", "SIH-SUS (DATASUS)", "QUALAR (CETESB)"],
             [
                 ["Conteúdo", "Autorizações de Internação Hospitalar (AIH) reduzidas, arquivos "
                  "RDSPaamm", "Concentrações de poluentes medidas na rede automática"],
                 ["Acesso", "Público, por transferência de arquivos do DATASUS", "Público, mediante "
                  "cadastro e consulta no sistema QUALAR"],
                 ["Formato", "DBC (DBF compactado), um arquivo por mês de competência",
                  "XLSX exportado por poluente, estação e ano"],
                 ["Granularidade", "Uma linha por internação, com data de internação",
                  "Média horária por estação"],
                 ["Variáveis utilizadas", "N_AIH, IDENT, MUNIC_RES, DIAG_PRINC, DT_INTER, "
                  "COD_IDADE, IDADE, SEXO, CAR_INT", "Data, hora, estação, parâmetro, média "
                  "horária, indicador de validade"],
                 ["Volume (2015–2018)", "54 arquivos mensais (competências 01/2015 a 06/2019), "
                  "cerca de 200 mil AIH por mês no estado de São Paulo", "38 planilhas disponíveis das 40 previstas (2 poluentes × 5 estações × 4 anos)"],
                 ["Anonimização", "Sem identificação nominal dos pacientes", "Não contém dados "
                  "pessoais"],
             ],
             "elaborado pelo autor com base em Bittencourt, Camacho e Leal (2006) e CETESB (2019).",
             [3.5, 6.2, 6.3])

    e.titulo(3, "1.8.4 Seleção dos dados")
    e.paragrafo(
        "Serão selecionadas as internações com diagnóstico principal no capítulo J da CID-10 de "
        "pacientes residentes no município de São Paulo, com data de internação entre 01/01/2015 "
        "e 31/12/2018. A seleção pela residência, e não pelo local do hospital, aproxima a "
        "população internada da população exposta às concentrações medidas no município. Os "
        "grupos diagnósticos e as faixas etárias estão definidos no Quadro 3.")
    e.quadro("Grupos diagnósticos e faixas etárias",
             ["Variável", "Categoria", "Definição"],
             [
                 ["Diagnóstico", "Total respiratório", "CID-10 J00–J99"],
                 ["Diagnóstico", "Pneumonia", "CID-10 J12–J18"],
                 ["Diagnóstico", "Asma", "CID-10 J45–J46"],
                 ["Diagnóstico", "DPOC", "CID-10 J40–J44 (analisada em adultos e idosos)"],
                 ["Faixa etária", "Crianças", "0 a 14 anos"],
                 ["Faixa etária", "Adultos", "15 a 59 anos"],
                 ["Faixa etária", "Idosos", "60 anos ou mais (BRASIL, 2003)"],
             ],
             "elaborado pelo autor.", [3.5, 4.0, 8.5])
    e.paragrafo(
        "Para a exposição, serão utilizadas as medições horárias de MP10 e MP2,5 das cinco "
        "estações automáticas listadas na seção 1.3, organizadas em planilhas por poluente, "
        "estação e ano; dos 40 conjuntos previstos, 38 estão disponíveis, e alguns cobrem apenas "
        "parte do ano (Apêndice A). Também será "
        "avaliada a obtenção de temperatura e umidade relativa do ar no mesmo período, a partir "
        "das estações meteorológicas da CETESB ou do Instituto Nacional de Meteorologia (INMET), "
        "para uso como variáveis de controle.")

    e.titulo(3, "1.8.5 Pré-processamento")
    e.paragrafo("O pré-processamento seguirá critérios definidos antes da modelagem:")
    e.alineas([
        "**SIH-SUS:** todos os arquivos mensais serão lidos e o recorte temporal será feito pela "
        "data de internação, pois internações de um mês podem ser processadas em competências "
        "seguintes; por isso, além das competências de 2015 a 2018, serão lidas as competências "
        "de janeiro a junho de 2019, que contêm internações do fim de 2018 processadas com "
        "atraso; serão mantidas apenas AIH do tipo 1 (normal), descartando-se as do tipo 5 "
        "(longa permanência), para que a mesma internação não seja contada duas vezes; registros "
        "duplicados pelo número da AIH serão removidos; a idade será convertida para anos a "
        "partir dos campos COD_IDADE e IDADE;",
        "**QUALAR:** serão mantidos apenas registros marcados como válidos; uma média diária por "
        "estação será considerada válida quando houver pelo menos 16 médias horárias no dia "
        "(dois terços das horas), e dias abaixo desse limite serão tratados como ausentes, sem "
        "imputação no modelo principal;",
        "**valores extremos:** concentrações elevadas não serão removidas, pois os episódios de "
        "poluição são justamente o fenômeno de interesse; apenas valores fisicamente impossíveis "
        "(negativos ou códigos de erro) serão descartados. A influência dos dias mais extremos "
        "será examinada em análise de sensibilidade, excluindo-se os dias acima do percentil 99;",
        "**qualidade:** serão produzidos relatórios de cobertura por estação e ano, de dias "
        "ausentes e de registros descartados em cada filtro, permitindo auditar o efeito de cada "
        "decisão.",
    ])

    e.titulo(3, "1.8.6 Transformação")
    e.paragrafo(
        "As internações serão agregadas em contagens diárias para o total e para cada estrato "
        "de diagnóstico, faixa etária e combinação entre ambos. Para a exposição, será construído "
        "um indicador municipal diário a partir das estações disponíveis em cada dia. Como o "
        "conjunto de estações com dados válidos varia ao longo do tempo, será adotada a média "
        "centrada: calcula-se o desvio de cada estação em relação à sua própria média no período, "
        "obtém-se a média desses desvios no dia e soma-se a média geral. Esse procedimento reduz "
        "o viés decorrente da entrada e saída de estações com níveis médios distintos; a média "
        "simples será usada como análise de sensibilidade.")
    e.paragrafo(
        "Serão criadas variáveis de defasagem simples (lag 0 a lag 7), médias móveis acumuladas "
        "(lag 0–1 a lag 0–7) e variáveis de calendário: tempo decorrido, dia da semana, "
        "indicador de feriado (nacional, estadual e municipal) e ano. O resultado será um conjunto "
        "de dados analítico com uma linha por dia (1.461 dias) e um dicionário de dados.")

    e.titulo(3, "1.8.7 Técnicas estatísticas")
    e.paragrafo(
        "Serão aplicadas técnicas de complexidade crescente, de modo a comparar o que cada uma "
        "permite concluir. As correlações de Pearson (associação linear) e de Spearman "
        "(associação monotônica, baseada em postos e menos sensível a valores extremos) serão "
        "calculadas entre a exposição e as contagens diárias, tanto nas séries originais quanto "
        "nos resíduos após a remoção dos componentes de calendário (correlação parcial). A "
        "regressão linear por mínimos quadrados ordinários (OLS) será ajustada como referência, "
        "embora não seja a mais adequada para contagens, que são discretas, não negativas e "
        "heterocedásticas (CAMERON; TRIVEDI, 2013).")
    e.paragrafo(
        "O modelo principal será um modelo linear generalizado (GLM) com distribuição de Poisson "
        "e função de ligação logarítmica (NELDER; WEDDERBURN, 1972), especificado conforme a "
        "abordagem padrão de séries temporais em epidemiologia ambiental (BHASKARAN et al., 2013; "
        "PENG; DOMINICI, 2008):")
    e.equacao("log E[Yₜ] = α + β·MPₜ₋ₗ + s(t) + DSₜ + Fₜ")
    e.paragrafo(
        "em que Yₜ é o número de internações no dia t; MPₜ₋ₗ é a concentração do poluente na "
        "defasagem l; s(t) é uma spline cúbica natural do tempo, com 7 graus de liberdade por "
        "ano, que controla tendência e sazonalidade; DSₜ são indicadores do dia da semana; e Fₜ "
        "indica feriados. Quando os dados meteorológicos estiverem disponíveis, temperatura e "
        "umidade serão incluídas como funções suaves. O coeficiente β será expresso como razão "
        "de taxas por incremento de 10 µg/m³, RR = exp(10β), e como variação percentual, "
        "100·(RR − 1), acompanhadas de intervalos de confiança de 95%. Havendo sobredispersão, "
        "o modelo será ajustado como quasi-Poisson, com parâmetro de escala estimado, e comparado "
        "à regressão binomial negativa (HILBE, 2011).")

    e.titulo(3, "1.8.8 Correlação, causalidade e capacidade preditiva")
    e.paragrafo(
        "Os resultados serão interpretados considerando a distinção entre três conceitos, "
        "apresentada no Quadro 4. Este trabalho responde prioritariamente à primeira pergunta.")
    e.quadro("Distinção entre correlação, causalidade e predição",
             ["Conceito", "Pergunta respondida", "Tratamento neste trabalho"],
             [
                 ["Correlação/associação", "Existe uma associação entre as variáveis?",
                  "Objetivo principal, com controle de fatores temporais"],
                 ["Causalidade", "A alteração de uma variável provoca alteração na outra?",
                  "Fora do escopo: estudo observacional com dados agregados"],
                 ["Predição", "É possível estimar observações futuras com desempenho "
                  "satisfatório?", "Análise complementar, com validação temporal"],
             ],
             "adaptado das orientações do professor orientador.", [3.5, 6.0, 6.5])
    e.paragrafo(
        "Coeficientes de correlação de baixa magnitude são esperados em séries diárias de "
        "contagem, pois a variabilidade das internações depende de muitos fatores além da "
        "poluição. Por isso, a magnitude de um coeficiente não será interpretada isoladamente "
        "como indicador de relevância, e a significância estatística não será tomada como prova "
        "de relevância prática, de capacidade preditiva ou de causalidade (WASSERSTEIN; LAZAR, "
        "2016). Diferenças entre estratos só serão destacadas quando sustentadas pelos intervalos "
        "de confiança e pela correção para múltiplas comparações.")

    e.titulo(3, "1.8.9 Análise de defasagem temporal")
    e.paragrafo(
        "Serão examinadas defasagens de 0 a 7 dias, intervalo usual em estudos de efeitos de "
        "curto prazo da poluição sobre internações, nos quais as associações tendem a se "
        "concentrar nos primeiros dias após a exposição (BRAGA et al., 2001; BHASKARAN et al., "
        "2013). Cada defasagem será avaliada em modelos separados, e as médias móveis acumuladas "
        "(lag 0–1 a lag 0–7) representarão a exposição de vários dias consecutivos. Para evitar a "
        "escolha da defasagem a posteriori, a média móvel de lag 0–1 será definida a priori como "
        "exposição principal, e as demais serão apresentadas como análise complementar. Modelos "
        "de defasagem distribuída (GASPARRINI; ARMSTRONG; KENWARD, 2010) poderão ser explorados "
        "como extensão.")
    e.paragrafo(
        "Uma associação em lag 0 não significa que a exposição tenha provocado a internação no "
        "mesmo dia: a doença pode ter se desenvolvido antes, e a data de internação registrada no "
        "SIH-SUS não corresponde necessariamente à data de início dos sintomas. As defasagens "
        "serão interpretadas, portanto, como padrões temporais de associação.")

    e.titulo(3, "1.8.10 Variáveis de confusão")
    e.paragrafo(
        "Em séries temporais, variáveis de confusão são fatores que variam no tempo e se "
        "relacionam tanto com a poluição quanto com as internações (ROTHMAN; GREENLAND; LASH, "
        "2008). Em São Paulo, as concentrações de partículas são mais altas no inverno seco, "
        "enquanto as internações respiratórias apresentam sazonalidade própria, influenciada pela "
        "circulação de vírus respiratórios e pelo calendário escolar. Sem controle, essas "
        "variações sazonais poderiam produzir associações espúrias. Por isso, serão controladas "
        "tendência e sazonalidade (spline do tempo), dia da semana e feriados, que afetam tanto o "
        "tráfego quanto a oferta de atendimento. Temperatura e umidade serão incluídas se os "
        "dados forem obtidos; caso contrário, sua ausência será registrada como limitação.")

    e.titulo(3, "1.8.11 Validação estatística")
    e.paragrafo(
        "A adequação e a robustez dos modelos serão avaliadas pelos critérios do Quadro 5.")
    e.quadro("Critérios de validação estatística",
             ["Critério", "Finalidade", "Procedimento previsto"],
             [
                 ["Significância estatística", "Avaliar evidências contra a hipótese nula",
                  "Testes de Wald dos coeficientes"],
                 ["Intervalos de confiança", "Avaliar a precisão das estimativas",
                  "IC 95% para a razão de taxas e a variação percentual"],
                 ["Análise de resíduos", "Identificar inadequações", "Resíduos de deviance e de "
                  "Pearson contra valores ajustados e contra o tempo"],
                 ["Autocorrelação", "Identificar dependência temporal", "ACF/PACF dos resíduos e "
                  "teste de Ljung–Box (LJUNG; BOX, 1978); erros-padrão de Newey–West"],
                 ["Sobredispersão", "Avaliar a adequação da distribuição de Poisson",
                  "Razão entre a estatística X² de Pearson e os graus de liberdade"],
                 ["Multicolinearidade", "Identificar dependências entre explicativas",
                  "Fator de inflação da variância (VIF), em especial no modelo com MP10 e MP2,5"],
                 ["AIC e BIC", "Comparar modelos compatíveis", "Poisson × binomial negativa; "
                  "especificações de defasagem"],
                 ["Múltiplas comparações", "Controlar falsos positivos", "Correção de "
                  "Benjamini–Hochberg (BENJAMINI; HOCHBERG, 1995)"],
                 ["Análise de sensibilidade", "Avaliar a estabilidade dos resultados",
                  "Variação dos graus de liberdade da spline (4 a 12 por ano), média simples × "
                  "centrada, exclusão de extremos, exclusão de cada ano, só internações de "
                  "urgência"],
             ],
             "elaborado pelo autor com base nas orientações do professor orientador.",
             [3.6, 4.4, 8.0])
    e.paragrafo(
        "A correção para múltiplas comparações é necessária porque serão estimados muitos "
        "coeficientes: 2 poluentes × 14 desfechos e estratos × 15 especificações de exposição. "
        "A taxa de falsas descobertas será controlada pelo procedimento de Benjamini e Hochberg "
        "(1995), aplicado à família de testes da exposição principal e à grade completa.")

    e.titulo(3, "1.8.12 Avaliação preditiva complementar")
    e.paragrafo(
        "Embora o foco seja inferencial, será verificado se a informação de material particulado "
        "melhora a previsão do número diário de internações. Como os dados possuem estrutura "
        "cronológica, não será feita divisão aleatória entre treino e teste, que permitiria ao "
        "modelo aprender com observações posteriores às previstas (CERQUEIRA; TORGO; MOZETIČ, "
        "2020; HYNDMAN; ATHANASOPOULOS, 2021). Será adotada a divisão temporal do Quadro 6.")
    e.quadro("Divisão temporal para avaliação preditiva",
             ["2015", "2016", "2017", "2018"],
             [["Treinamento", "Treinamento", "Validação", "Teste"]],
             "orientações do professor orientador, condicionada à cobertura dos dados.",
             [4.0, 4.0, 4.0, 4.0])
    e.paragrafo(
        "O horizonte de previsão será de um dia. Para prever o dia t, serão utilizadas apenas "
        "informações disponíveis até esse dia: variáveis de calendário, contagens observadas até "
        "t−1 e a exposição medida em t e t−1, o que evita vazamento de dados (KAUFMAN et al., "
        "2012). Os modelos serão comparados com referências (baselines): previsão ingênua sazonal "
        "(valor do mesmo dia da semana anterior), modelo apenas com calendário e modelo com "
        "calendário e nível recente das internações. As métricas serão o erro absoluto médio "
        "(MAE), a raiz do erro quadrático médio (RMSE), o coeficiente de determinação (R²) e o "
        "desvio de Poisson. O conjunto de validação será usado para escolhas de modelo, e o de "
        "teste será utilizado uma única vez, ao final.")

    e.titulo(3, "1.8.13 Ferramentas e reprodutibilidade")
    e.paragrafo(
        "O desenvolvimento será realizado em Python, com as bibliotecas pandas e NumPy para "
        "manipulação de dados (MCKINNEY, 2010), statsmodels e SciPy para a modelagem estatística "
        "(SEABOLD; PERKTOLD, 2010), patsy para as bases de splines, matplotlib para os gráficos e "
        "pyreaddbc para a leitura dos arquivos DBC do DATASUS. O código será versionado em "
        "repositório Git, seguindo recomendações de pesquisa computacional reprodutível (SANDVE "
        "et al., 2013). Serão entregáveis computacionais do TCC II:")
    e.alineas([
        "procedimentos documentados para obtenção das bases originais;",
        "dicionário de dados do conjunto analítico;",
        "scripts de coleta, tratamento e integração, executáveis em sequência;",
        "conjunto de dados analítico consolidado;",
        "scripts ou notebooks Python dos experimentos;",
        "arquivo de dependências com as versões das bibliotecas;",
        "parâmetros dos modelos e resultados experimentais em formato tabular;",
        "gráficos e tabelas de avaliação;",
        "documentação das etapas do processo KDD.",
    ])

    e.titulo(3, "1.8.14 Aspectos éticos")
    e.paragrafo(
        "A pesquisa utilizará exclusivamente dados secundários de acesso público. Os arquivos do "
        "SIH-SUS disponibilizados pelo DATASUS não contêm nome, documento ou endereço dos "
        "pacientes, e os dados da CETESB não envolvem informações pessoais. Além disso, as "
        "análises serão realizadas sobre contagens diárias agregadas, sem possibilidade de "
        "identificação individual. Nessas condições, a Resolução nº 510/2016 do Conselho Nacional "
        "de Saúde dispensa o registro e a avaliação pelo sistema CEP/Conep para pesquisas que "
        "utilizem informações de acesso público e bancos de dados com informações agregadas "
        "(BRASIL, 2016). Ainda assim, serão observados os princípios da Lei Geral de Proteção de "
        "Dados Pessoais (BRASIL, 2018): os microdados serão usados apenas para gerar contagens, "
        "nenhum registro individual será publicado, e serão respeitados os termos de uso das "
        "fontes. A confirmação da dispensa junto à instância institucional competente será "
        "realizada antes da execução do TCC II.")

    e.titulo(3, "1.8.15 Limitações da pesquisa")
    e.paragrafo(
        "O reconhecimento prévio das limitações orienta o alcance das conclusões. As principais "
        "estão sintetizadas no Quadro 7.")
    e.quadro("Limitações previstas e suas consequências",
             ["Limitação", "Consequência"],
             [
                 ["Dados hospitalares do SIH-SUS", "Abrangem apenas internações financiadas pelo "
                  "SUS; não representam todas as internações da população, e a codificação do "
                  "diagnóstico pode conter erros"],
                 ["Atraso de processamento das AIH", "Internações processadas mais de seis meses "
                  "após a ocorrência não serão captadas no fim de 2018 (parcela residual)"],
                 ["Concentração média das estações", "Não representa a exposição individual de "
                  "cada paciente (erro de medida da exposição)"],
                 ["Lacunas nas séries das estações", "Parte das séries horárias não está "
                  "disponível no QUALAR (incluindo Pinheiros em 2016), o que reduz o número de "
                  "dias analisáveis, especialmente para MP2,5, e faz variar o conjunto de "
                  "estações que compõe a média diária; o efeito será avaliado com a média "
                  "centrada e com análise restrita aos dias com mais estações"],
                 ["Ausência de variáveis clínicas", "Limita a investigação de fatores "
                  "individuais"],
                 ["Recorte geográfico e temporal", "Limita a generalização para outros "
                  "municípios e períodos"],
                 ["Dados observacionais", "Restringem conclusões de natureza causal"],
                 ["Dados agregados", "Possibilidade de falácia ecológica (ROBINSON, 1950)"],
                 ["Variáveis de confusão não observadas", "Podem interferir nas associações "
                  "estimadas (por exemplo, epidemias virais e outros poluentes)"],
             ],
             "elaborado pelo autor com base nas orientações do professor orientador.", [5.5, 10.5])

    e.titulo(3, "1.8.16 Cronograma do TCC II")
    e.quadro("Cronograma previsto para o TCC II",
             ["Atividade", "Mês 1", "Mês 2", "Mês 3", "Mês 4", "Mês 5"],
             [
                 ["Obtenção dos dados meteorológicos", "X", "", "", "", ""],
                 ["Pré-processamento e transformação (revisão do pipeline)", "X", "X", "", "", ""],
                 ["Análise exploratória", "", "X", "", "", ""],
                 ["Modelagem e análise de defasagens e estratos", "", "X", "X", "", ""],
                 ["Validação, sensibilidade e avaliação preditiva", "", "", "X", "X", ""],
                 ["Redação dos resultados e discussão", "", "", "", "X", "X"],
                 ["Revisão final e defesa", "", "", "", "", "X"],
             ],
             "elaborado pelo autor.", [7.5, 1.7, 1.7, 1.7, 1.7, 1.7])


REFERENCIAS = [
    "ARBEX, M. A. et al. A poluição do ar e o sistema respiratório. **Jornal Brasileiro de "
    "Pneumologia**, São Paulo, v. 38, n. 5, p. 643-655, 2012.",
    "ATKINSON, R. W. et al. Epidemiological time series studies of PM2.5 and daily mortality and "
    "hospital admissions: a systematic review and meta-analysis. **Thorax**, London, v. 69, n. 7, "
    "p. 660-665, 2014.",
    "BENJAMINI, Y.; HOCHBERG, Y. Controlling the false discovery rate: a practical and powerful "
    "approach to multiple testing. **Journal of the Royal Statistical Society: Series B "
    "(Methodological)**, London, v. 57, n. 1, p. 289-300, 1995.",
    "BHASKARAN, K. et al. Time series regression studies in environmental epidemiology. "
    "**International Journal of Epidemiology**, Oxford, v. 42, n. 4, p. 1187-1195, 2013.",
    "BITTENCOURT, S. A.; CAMACHO, L. A. B.; LEAL, M. C. O Sistema de Informação Hospitalar e sua "
    "aplicação na saúde coletiva. **Cadernos de Saúde Pública**, Rio de Janeiro, v. 22, n. 1, "
    "p. 19-30, 2006.",
    "BRAGA, A. L. F. et al. Health effects of air pollution exposure on children and adolescents "
    "in São Paulo, Brazil. **Pediatric Pulmonology**, New York, v. 31, n. 2, p. 106-113, 2001.",
    "BRASIL. Lei nº 10.741, de 1º de outubro de 2003. Dispõe sobre o Estatuto da Pessoa Idosa e "
    "dá outras providências. **Diário Oficial da União**, Brasília, DF, 3 out. 2003.",
    "BRASIL. Conselho Nacional de Saúde. Resolução nº 510, de 7 de abril de 2016. Dispõe sobre as "
    "normas aplicáveis a pesquisas em Ciências Humanas e Sociais. **Diário Oficial da União**, "
    "Brasília, DF, 24 maio 2016.",
    "BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais "
    "(LGPD). **Diário Oficial da União**, Brasília, DF, 15 ago. 2018.",
    "CAMERON, A. C.; TRIVEDI, P. K. **Regression analysis of count data**. 2. ed. Cambridge: "
    "Cambridge University Press, 2013.",
    "CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. Evaluating time series forecasting models: an "
    "empirical study on performance estimation methods. **Machine Learning**, v. 109, "
    "p. 1997-2028, 2020.",
    "COMPANHIA AMBIENTAL DO ESTADO DE SÃO PAULO (CETESB). **Qualidade do ar no estado de São "
    "Paulo 2018**. São Paulo: CETESB, 2019. (Série Relatórios).",
    "DOMINICI, F. et al. Fine particulate air pollution and hospital admission for cardiovascular "
    "and respiratory diseases. **JAMA**, Chicago, v. 295, n. 10, p. 1127-1134, 2006.",
    "FAYYAD, U.; PIATETSKY-SHAPIRO, G.; SMYTH, P. From data mining to knowledge discovery in "
    "databases. **AI Magazine**, v. 17, n. 3, p. 37-54, 1996.",
    "GASPARRINI, A.; ARMSTRONG, B.; KENWARD, M. G. Distributed lag non-linear models. "
    "**Statistics in Medicine**, v. 29, n. 21, p. 2224-2234, 2010.",
    "GIL, A. C. **Como elaborar projetos de pesquisa**. 4. ed. São Paulo: Atlas, 2002.",
    "GOUVEIA, N.; FLETCHER, T. Respiratory diseases in children and outdoor air pollution in São "
    "Paulo, Brazil: a time series analysis. **Occupational and Environmental Medicine**, London, "
    "v. 57, n. 7, p. 477-483, 2000.",
    "HAN, J.; KAMBER, M.; PEI, J. **Data mining**: concepts and techniques. 3. ed. Waltham: "
    "Morgan Kaufmann, 2011.",
    "HILBE, J. M. **Negative binomial regression**. 2. ed. Cambridge: Cambridge University "
    "Press, 2011.",
    "HYNDMAN, R. J.; ATHANASOPOULOS, G. **Forecasting**: principles and practice. 3. ed. "
    "Melbourne: OTexts, 2021.",
    "KAUFMAN, S. et al. Leakage in data mining: formulation, detection, and avoidance. **ACM "
    "Transactions on Knowledge Discovery from Data**, v. 6, n. 4, p. 1-21, 2012.",
    "LIU, C. et al. Ambient particulate air pollution and daily mortality in 652 cities. **New "
    "England Journal of Medicine**, Boston, v. 381, n. 8, p. 705-715, 2019.",
    "LJUNG, G. M.; BOX, G. E. P. On a measure of lack of fit in time series models. "
    "**Biometrika**, London, v. 65, n. 2, p. 297-303, 1978.",
    "MCKINNEY, W. Data structures for statistical computing in Python. In: PYTHON IN SCIENCE "
    "CONFERENCE, 9., 2010, Austin. **Proceedings** [...]. Austin: SciPy, 2010. p. 56-61.",
    "MORGENSTERN, H. Ecologic studies in epidemiology: concepts, principles, and methods. "
    "**Annual Review of Public Health**, Palo Alto, v. 16, p. 61-81, 1995.",
    "NELDER, J. A.; WEDDERBURN, R. W. M. Generalized linear models. **Journal of the Royal "
    "Statistical Society: Series A (General)**, London, v. 135, n. 3, p. 370-384, 1972.",
    "PENG, R. D.; DOMINICI, F. **Statistical methods for environmental epidemiology with R**: a "
    "case study in air pollution and health. New York: Springer, 2008.",
    "ROBINSON, W. S. Ecological correlations and the behavior of individuals. **American "
    "Sociological Review**, v. 15, n. 3, p. 351-357, 1950.",
    "ROTHMAN, K. J.; GREENLAND, S.; LASH, T. L. **Modern epidemiology**. 3. ed. Philadelphia: "
    "Lippincott Williams & Wilkins, 2008.",
    "SALDIVA, P. H. N. et al. Air pollution and mortality in elderly people: a time-series study "
    "in São Paulo, Brazil. **Archives of Environmental Health**, Washington, v. 50, n. 2, "
    "p. 159-163, 1995.",
    "SANDVE, G. K. et al. Ten simple rules for reproducible computational research. **PLoS "
    "Computational Biology**, v. 9, n. 10, e1003285, 2013.",
    "SEABOLD, S.; PERKTOLD, J. Statsmodels: econometric and statistical modeling with Python. "
    "In: PYTHON IN SCIENCE CONFERENCE, 9., 2010, Austin. **Proceedings** [...]. Austin: SciPy, "
    "2010. p. 92-96.",
    "WASSERSTEIN, R. L.; LAZAR, N. A. The ASA statement on p-values: context, process, and "
    "purpose. **The American Statistician**, v. 70, n. 2, p. 129-133, 2016.",
    "WAZLAWICK, R. S. **Metodologia de pesquisa para ciência da computação**. 2. ed. Rio de "
    "Janeiro: Elsevier, 2014.",
    "WORLD HEALTH ORGANIZATION (WHO). **WHO global air quality guidelines**: particulate matter "
    "(PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. Geneva: "
    "WHO, 2021.",
]
