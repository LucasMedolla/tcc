"""Gera o relatório consolidado da comparação pré e pós-pandemia."""

from datetime import datetime
from pathlib import Path
import shutil

import numpy as np
import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
PASTA_DOCS = RAIZ_PROJETO / "docs"
ARQUIVO_MP10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo_2015_2018.csv"
ARQUIVO_MP25 = PASTA_PROCESSADOS / "mp25_diario_sp_completo_2015_2018.csv"
ARQUIVO_INTERNACOES = (
    PASTA_PROCESSADOS / "internacoes_diarias_sp_completo_2015_2018.csv"
)
ARQUIVO_RESULTADOS_PRE = PASTA_PROCESSADOS / "resultados_2015_2018.csv"
ARQUIVO_RESULTADOS_DOENCA = (
    PASTA_PROCESSADOS / "resultados_doenca_2015_2018.csv"
)
ARQUIVO_RESULTADOS_IDADE = (
    PASTA_PROCESSADOS / "resultados_idade_2015_2018.csv"
)
ARQUIVO_RESULTADOS_POS = PASTA_PROCESSADOS / "resultados_correlacao.csv"
ARQUIVO_COMPARACAO = PASTA_PROCESSADOS / "comparacao_pre_pos_covid.csv"
ARQUIVO_RELATORIO = PASTA_DOCS / "relatorio_final_2015_2018.md"


def ler_csv(caminho: Path) -> pd.DataFrame | None:
    if not caminho.is_file():
        print(f"Aviso: arquivo ainda não disponível: {caminho}")
        return None
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        print(f"ERRO ao ler {caminho}: {type(erro).__name__}: {erro}")
        return None


def tabela(cabecalhos: list[str], linhas: list[list[object]]) -> str:
    resultado = [
        "| " + " | ".join(cabecalhos) + " |",
        "| " + " | ".join("---" for _ in cabecalhos) + " |",
    ]
    resultado.extend(
        "| " + " | ".join(str(valor).replace("|", "\\|") for valor in linha) + " |"
        for linha in linhas
    )
    return "\n".join(resultado)


def formato_numero(valor: object, casas: int = 4) -> str:
    if pd.isna(valor):
        return "N/D"
    return f"{float(valor):.{casas}f}"


def resumo_serie(
    quadro: pd.DataFrame | None, nome: str, valor: str
) -> list[list[object]]:
    if quadro is None or "DATA" not in quadro.columns:
        return [[nome, "N/D", "N/D", "N/D"]]
    datas = pd.to_datetime(quadro["DATA"], errors="coerce")
    anos = datas.dt.year.value_counts().sort_index()
    linhas = []
    for ano, dias in anos.items():
        amostra = quadro.loc[datas.dt.year.eq(ano)]
        total = "—"
        if nome == "Internações" and valor in amostra.columns:
            total = formato_numero(
                pd.to_numeric(amostra[valor], errors="coerce").sum(), 0
            )
        linhas.append([nome, ano, int(dias), total])
    return linhas


def linhas_correlacao(
    pre: pd.DataFrame | None,
    pos: pd.DataFrame | None,
) -> list[list[object]]:
    linhas = []
    for quadro, periodo in ((pre, "2015–2018"), (pos, "2021–2023")):
        if quadro is None:
            continue
        dados = quadro[
            (quadro["METRICA"].astype("string").str.upper() == "PEARSON_R")
            & quadro["ANO"].astype("string").str.match(r"^(201[5-8]|202[1-3]|CONSOLIDADO)$")
        ]
        if {"SEGMENTACAO", "CATEGORIA"}.issubset(dados.columns):
            dados = dados[
                (dados["SEGMENTACAO"] == "GERAL")
                & (dados["CATEGORIA"] == "TODAS")
            ]
        for registro in dados.itertuples(index=False):
            linhas.append(
                [
                    periodo,
                    registro.POLUENTE,
                    registro.ANO,
                    formato_numero(registro.VALOR),
                    formato_numero(registro.P_VALOR, 6),
                    formato_numero(registro.N_DIAS, 0),
                ]
            )
    return linhas


def melhores_lags(pre: pd.DataFrame | None) -> list[list[object]]:
    if pre is None:
        return []
    dados = pre[
        (pre["SEGMENTACAO"] == "GERAL")
        & (pre["CATEGORIA"] == "TODAS")
        & pre["METRICA"].astype("string").str.match(r"^PEARSON_LAG_[0-7]$")
    ].copy()
    dados["VALOR_NUM"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    linhas = []
    for (poluente, ano), grupo in dados.groupby(["POLUENTE", "ANO"], dropna=False):
        grupo = grupo.dropna(subset=["VALOR_NUM"])
        if grupo.empty:
            linhas.append([poluente, ano, "N/D", "N/D"])
            continue
        melhor = grupo.loc[grupo["VALOR_NUM"].abs().idxmax()]
        linhas.append(
            [
                poluente,
                ano,
                str(melhor["METRICA"]).rsplit("_", 1)[-1],
                formato_numero(melhor["VALOR_NUM"]),
            ]
        )
    return linhas


def ranking_segmentado(
    quadro: pd.DataFrame | None,
    segmentacao: str,
) -> list[list[object]]:
    obrigatorias = {
        "SEGMENTACAO",
        "ANO",
        "METRICA",
        "POLUENTE",
        "CATEGORIA",
        "VALOR",
    }
    if quadro is None or not obrigatorias.issubset(quadro.columns):
        return []
    dados = quadro[
        (quadro["SEGMENTACAO"] == segmentacao)
        & (quadro["ANO"].astype("string").str.upper() == "CONSOLIDADO")
        & (quadro["METRICA"].astype("string").str.upper() == "PEARSON_R")
    ].copy()
    dados["VALOR_NUM"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    linhas = []
    for poluente, grupo in dados.groupby("POLUENTE"):
        grupo = grupo.dropna(subset=["VALOR_NUM"]).assign(
            ABS_R=lambda parte: parte["VALOR_NUM"].abs()
        )
        for registro in grupo.sort_values("ABS_R", ascending=False).itertuples():
            linhas.append(
                [
                    poluente,
                    registro.CATEGORIA,
                    formato_numero(registro.VALOR_NUM),
                    formato_numero(getattr(registro, "P_VALOR", np.nan), 6),
                    formato_numero(getattr(registro, "N_DIAS", np.nan), 0),
                ]
            )
    return linhas


def construir_relatorio() -> str:
    mp10 = ler_csv(ARQUIVO_MP10)
    mp25 = ler_csv(ARQUIVO_MP25)
    internacoes = ler_csv(ARQUIVO_INTERNACOES)
    resultados_pre = ler_csv(ARQUIVO_RESULTADOS_PRE)
    resultados_doenca = ler_csv(ARQUIVO_RESULTADOS_DOENCA)
    resultados_idade = ler_csv(ARQUIVO_RESULTADOS_IDADE)
    resultados_pos = ler_csv(ARQUIVO_RESULTADOS_POS)
    comparacao = ler_csv(ARQUIVO_COMPARACAO)

    linhas_resumo = []
    linhas_resumo.extend(resumo_serie(mp10, "MP10", "MP10_MEDIO"))
    linhas_resumo.extend(resumo_serie(mp25, "MP2.5", "MP25_MEDIO"))
    linhas_resumo.extend(resumo_serie(internacoes, "Internações", "INTERNACOES"))

    linhas_correlacoes = linhas_correlacao(resultados_pre, resultados_pos)
    texto_correlacoes = (
        tabela(
            ["Período", "Poluente", "Ano", "Pearson r", "p-valor", "N (dias)"],
            linhas_correlacoes,
        )
        if linhas_correlacoes
        else "Resultados de correlação ainda indisponíveis."
    )

    texto_comparacao = (
        tabela(
            [
                "Poluente",
                "r pré (2015–2018)",
                "r 2021–2023",
                "Diferença",
                "Período com |r| maior",
                "Observação",
            ],
            [
                [
                    linha.POLUENTE,
                    formato_numero(linha.R_PRE),
                    formato_numero(linha.R_POS),
                    formato_numero(linha.DIFERENCA_R),
                    linha.PERIODO_MAIS_FORTE,
                    linha.OBSERVACAO,
                ]
                for linha in comparacao.itertuples(index=False)
            ],
        )
        if comparacao is not None and not comparacao.empty
        else "Comparação pré/pós ainda indisponível."
    )
    texto_lags = (
        tabela(
            ["Poluente", "Período", "Melhor lag (dias)", "Pearson r"],
            melhores_lags(resultados_pre),
        )
        if resultados_pre is not None
        else "Resultados de lag ainda indisponíveis."
    )
    linhas_doencas = ranking_segmentado(resultados_doenca, "GRUPO_DOENCA")
    linhas_idades = ranking_segmentado(resultados_idade, "FAIXA_ETARIA")

    linhas = [
        "# Relatório final — qualidade do ar e internações respiratórias",
        "",
        "## Escopo e disponibilidade",
        "",
        "Esta versão acrescenta a análise pré-pandemia de 2015–2018 e a compara "
        "descritivamente com os resultados disponíveis de 2021–2023. "
        "Os arquivos-fonte e consolidados de 2021–2024 são mantidos separados "
        "dos arquivos com sufixo `2015_2018`.",
        "",
        "## Resumo da cobertura",
        "",
        tabela(
            ["Série", "Ano", "Dias com dados", "Total de internações (SIH)"],
            linhas_resumo,
        ),
        "",
        "As séries de poluição incluem somente dias que satisfizeram o critério "
        "de pelo menos 18 horas válidas em ao menos uma estação. O número de "
        "dias ambientais disponíveis, portanto, varia por ano e poluente.",
        "",
        "## Correlações de Pearson: anos e consolidado",
        "",
        texto_correlacoes,
        "",
        "Os demais resultados (Spearman, OLS, GLM Poisson e lags 0–7) estão "
        "em `data/processed/resultados_2015_2018.csv`. As segmentações ficam "
        "em `resultados_doenca_2015_2018.csv` e "
        "`resultados_idade_2015_2018.csv`.",
        "",
        "### Melhores lags exploratórios no período pré-pandemia",
        "",
        texto_lags,
        "",
        "O melhor lag é selecionado pelo maior valor absoluto de Pearson entre "
        "os oito lags examinados; essa seleção é exploratória e não corrige "
        "comparações múltiplas.",
        "",
        "## Estratificação por doença e faixa etária",
        "",
        "Rankings ordenados pela magnitude absoluta de Pearson no consolidado "
        "(2015–2018); o sinal do coeficiente também é apresentado.",
        "",
        "### Grupos de doença",
        "",
        tabela(
            ["Poluente", "Grupo", "Pearson r", "p-valor", "N (dias)"],
            linhas_doencas,
        )
        if linhas_doencas
        else "Resultados por doença ainda indisponíveis.",
        "",
        "### Faixas etárias",
        "",
        tabela(
            ["Poluente", "Faixa etária", "Pearson r", "p-valor", "N (dias)"],
            linhas_idades,
        )
        if linhas_idades
        else "Resultados por faixa etária ainda indisponíveis.",
        "",
        "## Comparação pré e pós-pandemia",
        "",
        texto_comparacao,
        "",
        "A comparação é descritiva e não estima efeito causal da pandemia. "
        "A série pós inclui 2021, que ainda foi um ano de pandemia, e se estende "
        "até 2023 por causa da disponibilidade de internações. Se o resultado "
        "pós para MP2.5 estiver ausente, não se deve interpretar essa lacuna "
        "como correlação nula.",
        "",
        "## Interpretação",
        "",
        "Um coeficiente positivo indica que, na amostra pareada e sem ajuste "
        "para confundidores, concentrações diárias maiores tendem a ocorrer "
        "junto com maior número diário de internações. O sinal e a magnitude "
        "devem ser interpretados junto com o p-valor, o tamanho amostral, a "
        "cobertura das estações e a consistência entre anos e métodos. "
        "Significância estatística não demonstra causalidade.",
        "",
        "## Limitações",
        "",
        "- O diagnóstico local encontrou 38 dos 40 XLSX QUALAR esperados; "
        "faltam os dois arquivos de Pinheiros para 2016 (MP10 e MP2.5).",
        "- A disponibilidade das estações e a proporção de horas válidas "
        "mudam entre poluentes e anos; a média urbana não tem composição "
        "idêntica em todos os dias.",
        "- Dias-estação com menos de 18 horas válidas ficam fora da série "
        "principal; isso pode alterar a cobertura sazonal.",
        "- A faixa etária é derivada dos campos SIH `COD_IDADE` e `IDADE`; "
        "registros sem idade interpretável não entram nas segmentações etárias.",
        "- As correlações diárias simples não controlam sazonalidade, tendência, "
        "autocorrelação, meteorologia, mobilidade, mudanças de acesso ao SUS ou "
        "outros fatores de confusão.",
        "- Os lags 0–7 e as análises segmentadas aumentam o número de testes; "
        "os p-valores devem ser tratados como exploratórios.",
        "- 2021–2023 não é um contrafactual equivalente a 2015–2018: inclui "
        "mudanças de emissão, composição das estações, políticas e efeitos "
        "diretos/indiretos da pandemia.",
        "- A comparação pós para MP2.5 depende de haver uma série e resultados "
        "desse poluente no pipeline 2021–2024; se indisponíveis, a comparação "
        "não pode ser feita.",
        "",
    ]
    return "\n".join(linhas)


def main() -> None:
    texto = construir_relatorio()
    PASTA_DOCS.mkdir(parents=True, exist_ok=True)
    if ARQUIVO_RELATORIO.exists():
        pasta_backup = PASTA_DOCS / "backup"
        pasta_backup.mkdir(parents=True, exist_ok=True)
        instante = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = pasta_backup / f"{ARQUIVO_RELATORIO.stem}_{instante}.md"
        indice = 1
        while backup.exists():
            backup = pasta_backup / (
                f"{ARQUIVO_RELATORIO.stem}_{instante}_{indice}.md"
            )
            indice += 1
        try:
            shutil.copy2(ARQUIVO_RELATORIO, backup)
        except OSError as erro:
            raise OSError(
                f"Backup obrigatório falhou; não sobrescrevi "
                f"{ARQUIVO_RELATORIO}: {erro}"
            ) from erro
        print(f"Backup do relatório anterior: {backup}")
    try:
        ARQUIVO_RELATORIO.write_text(texto, encoding="utf-8")
    except OSError as erro:
        raise OSError(
            f"Não foi possível salvar {ARQUIVO_RELATORIO}: {erro}"
        ) from erro
    print(f"Relatório salvo: {ARQUIVO_RELATORIO}")
    print(f"Linhas: {len(texto.splitlines())}")


if __name__ == "__main__":
    main()
