"""Analisa a relação diária entre MP10 e internações respiratórias."""

from pathlib import Path
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
import statsmodels.api as sm


ROOT = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = ROOT / "data" / "processed"
PASTA_GRAFICOS = ROOT / "resultados" / "graficos"
ARQUIVO_MP10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo.csv"
ARQUIVO_INTERNACOES = PASTA_PROCESSADOS / "internacoes_diarias_sp_completo.csv"
ARQUIVO_RESULTADOS = PASTA_PROCESSADOS / "resultados_correlacao.csv"
COLUNAS_RESULTADO = ["POLUENTE", "ANO", "METRICA", "VALOR", "P_VALOR", "N_DIAS"]


def ler_csv(caminho: Path) -> pd.DataFrame | None:
    if not caminho.exists():
        print(f"Aviso: arquivo ausente: {caminho}")
        return None
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        print(f"ERRO ao ler {caminho}: {type(erro).__name__}: {erro}")
        return None


def escolher_coluna_internacoes(quadro: pd.DataFrame) -> str | None:
    preferidas = (
        "INTERNACOES",
        "TOTAL_INTERNACOES",
        "TOTAL",
        "CASOS",
        "CONTAGEM",
        "N",
    )
    normalizadas = {
        "".join(caractere for caractere in str(coluna).upper() if caractere.isalnum()): coluna
        for coluna in quadro.columns
    }
    for nome in preferidas:
        chave = "".join(caractere for caractere in nome if caractere.isalnum())
        if chave in normalizadas:
            return normalizadas[chave]
    candidatas = [
        coluna
        for coluna in quadro.columns
        if coluna != "DATA"
        and pd.api.types.is_numeric_dtype(quadro[coluna])
        and any(
            token in str(coluna).upper()
            for token in ("INTERN", "TOTAL", "CASO", "RESP", "CONT")
        )
    ]
    if len(candidatas) == 1:
        return candidatas[0]
    restantes = [
        coluna
        for coluna in quadro.columns
        if coluna != "DATA" and pd.api.types.is_numeric_dtype(quadro[coluna])
    ]
    if len(restantes) == 1:
        return restantes[0]
    return None


def preparar_pares() -> pd.DataFrame | None:
    mp10 = ler_csv(ARQUIVO_MP10)
    internacoes = ler_csv(ARQUIVO_INTERNACOES)
    if mp10 is None or internacoes is None:
        return None
    if "DATA" not in mp10 or "DATA" not in internacoes:
        print("Aviso: uma das tabelas não possui coluna DATA.")
        return None
    valor_mp10 = next(
        (coluna for coluna in ("MP10_MEDIO", "MP10") if coluna in mp10.columns),
        None,
    )
    valor_internacoes = escolher_coluna_internacoes(internacoes)
    if valor_mp10 is None or valor_internacoes is None:
        print(
            "Aviso: não foi possível identificar as colunas numéricas "
            f"(MP10={valor_mp10}, internações={valor_internacoes})."
        )
        return None
    mp10["DATA"] = pd.to_datetime(mp10["DATA"], errors="coerce")
    internacoes["DATA"] = pd.to_datetime(internacoes["DATA"], errors="coerce")
    mp10["MP10"] = pd.to_numeric(mp10[valor_mp10], errors="coerce")
    internacoes["INTERNACOES"] = pd.to_numeric(
        internacoes[valor_internacoes], errors="coerce"
    )
    mp10 = mp10[["DATA", "MP10"]].dropna().drop_duplicates("DATA", keep="last")
    internacoes = (
        internacoes[["DATA", "INTERNACOES"]]
        .dropna()
        .drop_duplicates("DATA", keep="last")
    )
    pares = mp10.merge(internacoes, on="DATA", how="inner").sort_values("DATA")
    print(
        f"Colunas usadas: MP10={valor_mp10}, internações={valor_internacoes}; "
        f"dias pareados={len(pares)}."
    )
    return pares


def linha(
    ano: str,
    metrica: str,
    valor: float | None,
    p_valor: float | None,
    n: int | float,
) -> dict[str, object]:
    return {
        "POLUENTE": "MP10",
        "ANO": ano,
        "METRICA": metrica,
        "VALOR": valor,
        "P_VALOR": p_valor,
        "N_DIAS": n,
    }


def analisar_coorte(pares: pd.DataFrame, ano: str) -> list[dict[str, object]]:
    n = len(pares)
    resultados = []
    if n < 3:
        print(f"Aviso: {ano}: apenas {n} dias pareados; correlações não estimadas.")
        return [
            linha(ano, metrica, None, None, n)
            for metrica in ("PEARSON_R", "SPEARMAN_RHO", "OLS_SLOPE", "GLM_POISSON_COEF")
        ] + [linha(ano, f"PEARSON_LAG_{lag}", None, None, n) for lag in range(8)]

    x = pares["MP10"].astype(float)
    y = pares["INTERNACOES"].astype(float)
    pearson = pearsonr(x, y)
    spearman = spearmanr(x, y)
    resultados.extend(
        [
            linha(ano, "PEARSON_R", float(pearson.statistic), float(pearson.pvalue), n),
            linha(ano, "SPEARMAN_RHO", float(spearman.statistic), float(spearman.pvalue), n),
        ]
    )

    if x.nunique() > 1:
        ols = sm.OLS(y, sm.add_constant(x)).fit()
        resultados.append(
            linha(
                ano,
                "OLS_SLOPE",
                float(ols.params.iloc[-1]),
                float(ols.pvalues.iloc[-1]),
                n,
            )
        )
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                poisson = sm.GLM(
                    y, sm.add_constant(x), family=sm.families.Poisson()
                ).fit()
            resultados.append(
                linha(
                    ano,
                    "GLM_POISSON_COEF",
                    float(poisson.params.iloc[-1]),
                    float(poisson.pvalues.iloc[-1]),
                    n,
                )
            )
        except (ValueError, np.linalg.LinAlgError) as erro:
            print(f"Aviso: GLM Poisson indisponível em {ano}: {erro}")
            resultados.append(linha(ano, "GLM_POISSON_COEF", None, None, n))
    else:
        print(f"Aviso: MP10 não varia em {ano}; OLS e GLM não estimados.")
        resultados.extend(
            [
                linha(ano, "OLS_SLOPE", None, None, n),
                linha(ano, "GLM_POISSON_COEF", None, None, n),
            ]
        )

    for lag in range(8):
        atrasados = pares[["DATA", "MP10"]].copy()
        atrasados["DATA_PAREAMENTO"] = atrasados["DATA"] + pd.to_timedelta(lag, unit="D")
        desfechos = pares[["DATA", "INTERNACOES"]].rename(
            columns={"DATA": "DATA_PAREAMENTO"}
        )
        alinhados = atrasados.merge(desfechos, on="DATA_PAREAMENTO", how="inner")
        if len(alinhados) >= 3 and alinhados["MP10"].nunique() > 1:
            corr = pearsonr(alinhados["MP10"], alinhados["INTERNACOES"])
            resultados.append(
                linha(
                    ano,
                    f"PEARSON_LAG_{lag}",
                    float(corr.statistic),
                    float(corr.pvalue),
                    len(alinhados),
                )
            )
        else:
            resultados.append(
                linha(ano, f"PEARSON_LAG_{lag}", None, None, len(alinhados))
            )
    return resultados


def salvar_resultados(novos: pd.DataFrame) -> pd.DataFrame:
    partes = []
    if ARQUIVO_RESULTADOS.exists():
        anterior = ler_csv(ARQUIVO_RESULTADOS)
        if anterior is not None and not anterior.empty:
            partes.append(anterior)
    partes.append(novos)
    saida = pd.concat(partes, ignore_index=True)
    saida = saida.drop_duplicates(["POLUENTE", "ANO", "METRICA"], keep="last")
    pearson_2021_calculado = (
        (saida["ANO"].astype(str) == "2021")
        & (saida["METRICA"] == "PEARSON_R")
        & pd.to_numeric(saida["VALOR"], errors="coerce").notna()
    ).any()
    if pearson_2021_calculado:
        saida = saida[
            ~(
                (saida["ANO"].astype(str) == "2021")
                & (saida["METRICA"] == "PEARSON_R_REFERENCIA_USUARIO")
            )
        ]
    saida = saida[COLUNAS_RESULTADO]
    ARQUIVO_RESULTADOS.parent.mkdir(parents=True, exist_ok=True)
    saida.to_csv(ARQUIVO_RESULTADOS, index=False, encoding="utf-8-sig")
    print(f"Resultados salvos: {ARQUIVO_RESULTADOS} | shape={saida.shape}")
    return saida


def gerar_graficos(pares: pd.DataFrame | None, resultados: pd.DataFrame) -> None:
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    anos = [2021, 2022, 2023]
    pearson_ano = resultados[
        (resultados["METRICA"] == "PEARSON_R")
        & resultados["ANO"].astype(str).isin(map(str, anos))
    ].copy()
    valores = {
        int(registro.ANO): registro.VALOR
        for registro in pearson_ano.itertuples()
        if pd.notna(registro.VALOR)
    }
    fig, eixo = plt.subplots(figsize=(8, 5))
    eixo.bar([str(ano) for ano in anos], [valores.get(ano, np.nan) for ano in anos])
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set(title="Correlação Pearson entre MP10 e internações", xlabel="Ano", ylabel="r")
    if not any(ano in valores for ano in (2022, 2023)):
        eixo.text(0.5, 0.92, "Sem dados pareados de internações para 2022–2023", transform=eixo.transAxes, ha="center")
    fig.tight_layout()
    fig.savefig(PASTA_GRAFICOS / "correlacao_por_ano.png", dpi=150)
    fig.savefig(PASTA_GRAFICOS / "correlacao_mp10_por_ano.png", dpi=150)
    plt.close(fig)

    for ano in anos:
        fig, eixo = plt.subplots(figsize=(7, 5))
        amostra = (
            pares[pares["DATA"].dt.year == ano]
            if pares is not None
            else pd.DataFrame()
        )
        if amostra.empty:
            eixo.text(0.5, 0.5, "Sem dias pareados disponíveis", ha="center", va="center")
        else:
            eixo.scatter(amostra["MP10"], amostra["INTERNACOES"], alpha=0.6)
        eixo.set(
            title=f"MP10 × internações — {ano}",
            xlabel="MP10 médio diário",
            ylabel="Internações diárias",
        )
        fig.tight_layout()
        fig.savefig(PASTA_GRAFICOS / f"correlacao_dispersao_{ano}.png", dpi=150)
        plt.close(fig)

    fig, eixo = plt.subplots(figsize=(7, 5))
    if pares is None or pares.empty:
        eixo.text(0.5, 0.5, "Séries pareadas indisponíveis", ha="center", va="center")
    else:
        eixo.scatter(pares["MP10"], pares["INTERNACOES"], alpha=0.55)
    eixo.set(
        title="MP10 × internações — dias pareados consolidados",
        xlabel="MP10 médio diário",
        ylabel="Internações diárias",
    )
    fig.tight_layout()
    fig.savefig(PASTA_GRAFICOS / "correlacao_dispersao_consolidado.png", dpi=150)
    plt.close(fig)

    fig, eixo = plt.subplots(figsize=(8, 5))
    lags = resultados[
        resultados["METRICA"].astype(str).str.match(r"PEARSON_LAG_[0-7]$")
    ].copy()
    if lags.empty:
        eixo.text(0.5, 0.5, "Estimativas de lag indisponíveis", ha="center", va="center")
    else:
        lags["LAG"] = lags["METRICA"].str.extract(r"_(\d+)$").astype(int)
        for ano in ("2021", "2022", "2023", "CONSOLIDADO"):
            amostra = lags[lags["ANO"].astype(str) == ano].sort_values("LAG")
            if not amostra.empty:
                eixo.plot(
                    amostra["LAG"],
                    pd.to_numeric(amostra["VALOR"], errors="coerce"),
                    marker="o",
                    label=ano,
                )
        eixo.legend(title="Período")
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set(
        title="Correlação MP10–internações por defasagem",
        xlabel="Lag (dias)",
        ylabel="Correlação de Pearson",
        xticks=range(8),
    )
    fig.tight_layout()
    fig.savefig(PASTA_GRAFICOS / "correlacao_lag.png", dpi=150)
    plt.close(fig)

    fig, eixo = plt.subplots(figsize=(11, 5))
    if pares is None or pares.empty:
        eixo.text(0.5, 0.5, "Séries diárias pareadas indisponíveis", ha="center", va="center")
    else:
        eixo.plot(pares["DATA"], pares["MP10"], label="MP10", color="tab:blue")
        eixo.set_ylabel("MP10 médio diário")
        eixo2 = eixo.twinx()
        eixo2.plot(
            pares["DATA"],
            pares["INTERNACOES"],
            label="Internações",
            color="tab:red",
            alpha=0.7,
        )
        eixo2.set_ylabel("Internações diárias")
        eixo.legend(loc="upper left")
        eixo2.legend(loc="upper right")
    eixo.set_title("Série temporal diária pareada")
    fig.tight_layout()
    fig.savefig(PASTA_GRAFICOS / "serie_temporal_completa.png", dpi=150)
    plt.close(fig)


def main() -> None:
    pares = preparar_pares()
    resultados = []
    if pares is not None:
        for ano in (2021, 2022, 2023):
            amostra = pares[pares["DATA"].dt.year == ano]
            if amostra.empty:
                print(f"Aviso: não há dias pareados para {ano}.")
            resultados.extend(analisar_coorte(amostra, str(ano)))
        resultados.extend(analisar_coorte(pares, "CONSOLIDADO"))
    else:
        print("Análise inferencial suspensa: faltam séries pareáveis.")
        resultados.extend(
            linha(str(ano), metrica, None, None, 0)
            for ano in (2021, 2022, 2023)
            for metrica in (
                "PEARSON_R",
                "SPEARMAN_RHO",
                "OLS_SLOPE",
                "GLM_POISSON_COEF",
                *(f"PEARSON_LAG_{lag}" for lag in range(8)),
            )
        )
        resultados.extend(
            linha(
                "CONSOLIDADO",
                metrica,
                None,
                None,
                0,
            )
            for metrica in (
                "PEARSON_R",
                "SPEARMAN_RHO",
                "OLS_SLOPE",
                "GLM_POISSON_COEF",
                *(f"PEARSON_LAG_{lag}" for lag in range(8)),
            )
        )
    tem_2021_pareado = (
        pares is not None and pares["DATA"].dt.year.eq(2021).any()
    )
    if not tem_2021_pareado:
        resultados.append(
            linha(
                "2021",
                "PEARSON_R_REFERENCIA_USUARIO",
                0.09,
                0.46,
                float("nan"),
            )
        )
    tabela = salvar_resultados(pd.DataFrame(resultados, columns=COLUNAS_RESULTADO))
    gerar_graficos(pares, tabela)
    print("Gráficos salvos em:", PASTA_GRAFICOS)


if __name__ == "__main__":
    main()
