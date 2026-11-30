"""Gera um resumo Markdown dos dados e das análises disponíveis."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = ROOT / "data" / "processed"
ARQUIVO_RELATORIO = ROOT / "docs" / "relatorio_correlacao.md"


def ler_csv(caminho: Path) -> pd.DataFrame | None:
    if not caminho.exists():
        print(f"Aviso: arquivo não encontrado: {caminho}")
        return None
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        print(f"ERRO ao ler {caminho}: {type(erro).__name__}: {erro}")
        return None


def resumo_serie(nome: str, quadro: pd.DataFrame | None) -> list[str]:
    linhas = [f"### {nome}"]
    if quadro is None or quadro.empty or "DATA" not in quadro.columns:
        linhas.append("Dados indisponíveis neste workspace.")
        return linhas
    datas = pd.to_datetime(quadro["DATA"], errors="coerce").dropna()
    if datas.empty:
        linhas.append("Não há datas válidas.")
        return linhas
    linhas.extend(
        [
            f"- Linhas: {len(quadro)}",
            f"- Dias únicos: {datas.dt.normalize().nunique()}",
            f"- Período: {datas.min().date()} a {datas.max().date()}",
        ]
    )
    if "ANO" in quadro.columns:
        anos = pd.to_numeric(quadro["ANO"], errors="coerce")
        linhas.append("- Registros por ano:")
        linhas.extend(
            f"  - {int(ano)}: {quantidade}"
            for ano, quantidade in anos.dropna().value_counts().sort_index().items()
        )
    else:
        linhas.append("- Dias por ano:")
        linhas.extend(
            f"  - {ano}: {quantidade}"
            for ano, quantidade in datas.dt.year.value_counts().sort_index().items()
        )
    if nome.lower().startswith("internações"):
        coluna_total = next(
            (
                coluna
                for coluna in quadro.columns
                if "".join(
                    caractere
                    for caractere in str(coluna).upper()
                    if caractere.isalnum()
                )
                in {"INTERNACOES", "TOTALINTERNACOES", "TOTAL", "CASOS"}
            ),
            None,
        )
        if coluna_total is not None:
            valores = pd.to_numeric(quadro[coluna_total], errors="coerce")
            linhas.append(f"- Total de internações: {valores.sum():,.0f}")
            linhas.append(f"- Média diária: {valores.mean():.2f}")
    return linhas


def tabela_correlacoes(quadro: pd.DataFrame | None) -> list[str]:
    cabecalho = "| Ano | Métrica | Valor | p-valor | Dias |"
    separador = "|---|---|---:|---:|---:|"
    if quadro is None or quadro.empty:
        return [cabecalho, separador, "| — | Sem resultados calculados | — | — | — |"]
    colunas = {"ANO", "METRICA", "VALOR", "P_VALOR", "N_DIAS"}
    if not colunas.issubset(quadro.columns):
        return [cabecalho, separador, "| — | Arquivo de resultados sem o esquema esperado | — | — | — |"]
    linhas = [cabecalho, separador]
    for item in quadro.itertuples(index=False):
        valor = "—" if pd.isna(item.VALOR) else f"{item.VALOR}"
        p_valor = "—" if pd.isna(item.P_VALOR) else f"{item.P_VALOR}"
        n_dias = "—" if pd.isna(item.N_DIAS) else f"{int(item.N_DIAS)}"
        linhas.append(
            f"| {item.ANO} | {item.METRICA} | {valor} | "
            f"{p_valor} | {n_dias} |"
        )
    return linhas


def melhores_lags(quadro: pd.DataFrame | None) -> list[str]:
    linhas = ["### Melhor lag por ano"]
    if quadro is None or quadro.empty or "METRICA" not in quadro.columns:
        return linhas + ["Sem resultados de lag calculados."]
    lags = quadro[
        quadro["METRICA"].astype(str).str.startswith("PEARSON_LAG_")
    ].copy()
    lags["VALOR"] = pd.to_numeric(lags["VALOR"], errors="coerce")
    lags = lags.dropna(subset=["VALOR"])
    if lags.empty:
        return linhas + ["Sem dias pareados suficientes para estimar os lags."]
    lags["MAGNITUDE"] = lags["VALOR"].abs()
    for ano, grupo in lags.groupby("ANO"):
        melhor = grupo.sort_values("MAGNITUDE", ascending=False).iloc[0]
        linhas.append(
            f"- {ano}: {melhor['METRICA']} (r={melhor['VALOR']:.4f}, "
            f"p={melhor['P_VALOR']}, n={melhor['N_DIAS']})."
        )
    return linhas


def interpretar_resultados(quadro: pd.DataFrame | None) -> list[str]:
    linhas = ["### Interpretação dos coeficientes disponíveis"]
    if quadro is None or quadro.empty:
        return linhas + ["Não há correlações calculadas."]
    pearson = quadro[quadro["METRICA"] == "PEARSON_R"].copy()
    pearson["VALOR"] = pd.to_numeric(pearson["VALOR"], errors="coerce")
    pearson = pearson.dropna(subset=["VALOR"])
    if pearson.empty:
        return linhas + [
            "Não há coeficientes Pearson calculados; verifique a disponibilidade "
            "de MP10 e internações pareadas."
        ]
    for item in pearson.itertuples(index=False):
        p_valor = (
            "indisponível"
            if pd.isna(item.P_VALOR)
            else f"{item.P_VALOR:.3g}"
        )
        intensidade = (
            "positiva"
            if item.VALOR > 0
            else "negativa"
            if item.VALOR < 0
            else "nula"
        )
        significativa = (
            "estatisticamente significativa a 5%"
            if pd.notna(item.P_VALOR) and item.P_VALOR < 0.05
            else "não significativa a 5%"
        )
        linhas.append(
            f"- {item.ANO}: associação linear {intensidade} "
            f"(r={item.VALOR:.3f}; p={p_valor}; n={int(item.N_DIAS)}), "
            f"{significativa}."
        )
    linhas.append(
        "- A significância estatística não demonstra causalidade. O consolidado "
        "combina anos e coberturas distintas, portanto não substitui a leitura "
        "dos resultados anuais."
    )
    return linhas


def ler_comparacao_fontes() -> list[str]:
    caminho = ROOT / "docs" / "comparacao_2021_fontes.md"
    if not caminho.exists():
        return ["Comparação de fontes de 2021 ainda não foi gerada."]
    try:
        linhas = caminho.read_text(encoding="utf-8").splitlines()
        return linhas[2:] if linhas and linhas[0].startswith("# ") else linhas
    except OSError as erro:
        print(f"ERRO ao ler {caminho}: {erro}")
        return [f"Não foi possível ler o relatório de comparação: {erro}"]


def main() -> None:
    bruto = ler_csv(PASTA_PROCESSADOS / "qualar_mp10_bruto_2021_2024.csv")
    mp10 = ler_csv(PASTA_PROCESSADOS / "mp10_diario_sp_completo.csv")
    internacoes = ler_csv(
        PASTA_PROCESSADOS / "internacoes_diarias_sp_completo.csv"
    )
    correlacoes = ler_csv(PASTA_PROCESSADOS / "resultados_correlacao.csv")

    linhas = [
        "# Relatório de correlação entre MP10 e internações respiratórias",
        "",
        "## Resumo dos dados",
        "",
    ]
    linhas.extend(resumo_serie("Medições horárias QUALAR (MP10)", bruto))
    if bruto is not None and "ESTACAO" in bruto:
        linhas.append(
            f"- Estações no bruto: {', '.join(sorted(bruto['ESTACAO'].dropna().unique()))}."
        )
    linhas.append("")
    linhas.extend(resumo_serie("MP10 diário consolidado", mp10))
    linhas.append("")
    linhas.extend(resumo_serie("Internações diárias", internacoes))
    if internacoes is not None and internacoes.empty:
        linhas.append("- Não há dias de internação pareáveis para calcular correlações.")

    linhas.extend(["", "## Tabela de correlações", ""])
    linhas.extend(tabela_correlacoes(correlacoes))

    linhas.extend(["", "## Lags", ""])
    linhas.extend(melhores_lags(correlacoes))
    linhas.extend(["", "## Comparação entre fontes de 2021", ""])
    linhas.extend(ler_comparacao_fontes())

    linhas.extend(
        [
            "",
            "## Interpretação",
            "",
        ]
    )
    linhas.extend(interpretar_resultados(correlacoes))
    linhas.extend(
        [
            "",
            "## Comparação pré e pós-COVID",
            "",
            "O comparativo planejado usa 2021 como referência e 2022–2024 como "
            "período posterior. 2021 ainda foi um ano de pandemia, portanto não "
            "deve ser interpretado como período pré-COVID estrito. A análise "
            "MP10–internações tem dias pareados até 2023, pois a série de "
            "internações disponível termina em 2023.",
            "",
            "## Comparação com a análise anterior",
            "",
            "A análise anterior baseada nos 67 dias MP10 QA_Hist de 2021 teve "
            "r=0,0925; o resultado atual usa 339 dias MP10 QUALAR. No "
            "consolidado anterior, r=0,2585 com n=782; o consolidado atual "
            "abrange n=1.054 dias pareados. Os coeficientes não são diretamente "
            "comparáveis sem considerar a mudança de fonte/cobertura em 2021.",
            "",
            "## Limitações",
            "",
            "- A cobertura de estações e de medições varia por ano e estação.",
            "- Dias-estação com menos de 18 medições válidas foram excluídos; "
            "os dias com 13–17 horas foram classificados como parciais e não "
            "entram na média principal.",
            "- A série QUALAR de 2021 contém 339 dias válidos, abaixo da "
            "referência aproximada de 350; a cobertura diária não é completa.",
            "- A pasta de entrada continha 17 dos 18 XLSX esperados, resultando "
            "em cobertura menor que a planejada para 2021.",
            "- Não há internações de 2024 neste conjunto; o consolidado das "
            "correlações abrange 1.054 dias pareados de 2021–2023 "
            "(339, 365 e 350 dias, respectivamente).",
            "- Santo Amaro não possui arquivo de 2024.",
            "- Marginal Tietê não retornou dados QUALAR em 2021. Além disso, "
            "faltou `pq_dpedro_2021.xlsx` na pasta de entrada; apesar das quatro "
            "estações planejadas, os arquivos presentes em 2021 cobrem somente "
            "Congonhas, Pinheiros e Santo Amaro.",
            "- Em 2021, os dados antigos da API QA_Hist foram preservados para "
            "comparação, mas a série consolidada foi substituída pela série "
            "QUALAR.",
            "- O processamento seleciona MP10; MP2.5 não foi incluído nesta "
            "etapa do fluxo.",
            "- A análise de internações depende da disponibilidade e do formato "
            "dos CSVs diários SIH-SUS. Resultados ausentes não significam "
            "correlação nula.",
            "- Autocorrelação temporal, sazonalidade, tendências e fatores de "
            "confusão podem afetar as estimativas; os testes simples não "
            "ajustam esses fatores.",
            "- Foram examinados oito lags; o maior coeficiente observado não "
            "foi ajustado por comparações múltiplas e deve ser tratado como "
            "exploratório.",
            "- Os arquivos por estação podem não cobrir todos os dias do ano; "
            "datas efetivamente presentes são reportadas acima.",
            "",
        ]
    )
    try:
        ARQUIVO_RELATORIO.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_RELATORIO.write_text("\n".join(linhas), encoding="utf-8")
    except OSError as erro:
        raise OSError(f"Falha ao gravar {ARQUIVO_RELATORIO}: {erro}") from erro
    print(f"Relatório salvo: {ARQUIVO_RELATORIO}")
    print(f"Linhas no relatório: {len(linhas)}")


if __name__ == "__main__":
    main()
