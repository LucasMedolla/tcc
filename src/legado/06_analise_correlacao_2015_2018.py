"""Calcula associações entre partículas e internações no período 2015–2018."""

from pathlib import Path
import shutil
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import pearsonr, spearmanr
from statsmodels.tools.sm_exceptions import PerfectSeparationError


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
ARQUIVO_MP10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo_2015_2018.csv"
ARQUIVO_MP25 = PASTA_PROCESSADOS / "mp25_diario_sp_completo_2015_2018.csv"
ARQUIVO_INTERNACOES = (
    PASTA_PROCESSADOS / "internacoes_diarias_sp_completo_2015_2018.csv"
)
ARQUIVO_RESULTADOS = PASTA_PROCESSADOS / "resultados_2015_2018.csv"
ARQUIVO_RESULTADOS_DOENCA = (
    PASTA_PROCESSADOS / "resultados_doenca_2015_2018.csv"
)
ARQUIVO_RESULTADOS_IDADE = (
    PASTA_PROCESSADOS / "resultados_idade_2015_2018.csv"
)
PASTA_GRAFICOS = RAIZ_PROJETO / "resultados" / "graficos"
ANOS = (2015, 2016, 2017, 2018)
GRUPOS_DOENCA = (
    "Pneumonia",
    "Asma",
    "DPOC",
    "Insuficiência respiratória",
)
FAIXAS_ETARIAS = ("Crianças <5", "Adultos 5-64", "Idosos >=65")
METRICAS_BASE = ("PEARSON_R", "SPEARMAN_RHO", "OLS_SLOPE", "GLM_POISSON_COEF")
COLUNAS_RESULTADO = [
    "POLUENTE",
    "ANO",
    "SEGMENTACAO",
    "CATEGORIA",
    "METRICA",
    "VALOR",
    "P_VALOR",
    "N_DIAS",
]
CONFIG_POLUENTES = {
    "MP10": (ARQUIVO_MP10, "MP10_MEDIO"),
    "MP2.5": (ARQUIVO_MP25, "MP25_MEDIO"),
}


def ler_csv(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def adicionar_linha(
    poluente: str,
    ano: str,
    segmentacao: str,
    categoria: str,
    metrica: str,
    valor: float | None,
    p_valor: float | None,
    n: int,
) -> dict[str, object]:
    return {
        "POLUENTE": poluente,
        "ANO": ano,
        "SEGMENTACAO": segmentacao,
        "CATEGORIA": categoria,
        "METRICA": metrica,
        "VALOR": valor,
        "P_VALOR": p_valor,
        "N_DIAS": n,
    }


def ler_poluente(caminho: Path, coluna_valor: str) -> pd.DataFrame:
    quadro = ler_csv(caminho)
    ausentes = {"DATA", coluna_valor} - set(quadro.columns)
    if ausentes:
        raise ValueError(f"{caminho.name}: colunas obrigatórias ausentes {ausentes}")
    quadro["DATA"] = pd.to_datetime(quadro["DATA"], errors="coerce").dt.normalize()
    quadro[coluna_valor] = pd.to_numeric(quadro[coluna_valor], errors="coerce")
    quadro = quadro[quadro["DATA"].notna() & quadro[coluna_valor].notna()].copy()
    quadro = quadro.drop_duplicates("DATA", keep="last").sort_values("DATA")
    return quadro[["DATA", coluna_valor]].rename(columns={coluna_valor: "EXPOSICAO"})


def ler_detalhes_sih() -> pd.DataFrame:
    partes = []
    for ano in ANOS:
        caminho = PASTA_PROCESSADOS / f"internacoes_respiratorias_sp_{ano}.csv"
        if not caminho.is_file():
            print(f"Aviso: detalhe SIH ausente: {caminho.name}")
            continue
        try:
            quadro = ler_csv(caminho)
            obrigatorias = {"DATA_INTERNACAO", "GRUPO_DOENCA", "FAIXA_ETARIA"}
            ausentes = sorted(obrigatorias - set(quadro.columns))
            if ausentes:
                raise ValueError(
                    f"{caminho.name}: colunas obrigatórias ausentes {ausentes}"
                )
            quadro["DATA_INTERNACAO"] = pd.to_datetime(
                quadro["DATA_INTERNACAO"], errors="coerce"
            ).dt.normalize()
            quadro = quadro[
                quadro["DATA_INTERNACAO"].dt.year.eq(ano)
                & quadro["DATA_INTERNACAO"].notna()
            ].copy()
            partes.append(quadro)
            print(f"SIH detalhado {caminho.name}: shape={quadro.shape}")
        except (
            OSError,
            UnicodeError,
            ValueError,
            KeyError,
            TypeError,
            pd.errors.ParserError,
        ) as erro:
            print(f"ERRO ao ler detalhe {caminho.name}: {type(erro).__name__}: {erro}")
    if not partes:
        raise FileNotFoundError(
            "Nenhum detalhe anual de internações 2015–2018 foi lido."
        )
    return pd.concat(partes, ignore_index=True, sort=False)


def gerar_desfecho_diario(
    ano: int,
    inicio: pd.Timestamp,
    fim: pd.Timestamp,
    segmentacao: str,
    categoria: str,
    detalhes: pd.DataFrame,
    diario_geral: pd.DataFrame,
) -> pd.DataFrame:
    calendario = pd.date_range(inicio, fim, freq="D", name="DATA")
    if segmentacao == "GERAL":
        fonte = diario_geral.copy()
        fonte["DATA"] = pd.to_datetime(fonte["DATA"], errors="coerce").dt.normalize()
        fonte["INTERNACOES"] = pd.to_numeric(
            fonte["INTERNACOES"], errors="coerce"
        )
        fonte = fonte[
            fonte["DATA"].dt.year.eq(ano) & fonte["DATA"].notna()
        ].drop_duplicates("DATA", keep="last")
    else:
        coluna = "GRUPO_DOENCA" if segmentacao == "GRUPO_DOENCA" else "FAIXA_ETARIA"
        fonte = detalhes[
            detalhes["DATA_INTERNACAO"].dt.year.eq(ano)
            & detalhes[coluna].astype("string").eq(categoria)
        ]
        fonte = (
            fonte.groupby("DATA_INTERNACAO")
            .size()
            .rename("INTERNACOES")
            .rename_axis("DATA")
            .reset_index()
        )
    serie = fonte.set_index("DATA")["INTERNACOES"].reindex(calendario, fill_value=0)
    serie = pd.to_numeric(serie, errors="coerce").fillna(0)
    return serie.rename("INTERNACOES").rename_axis("DATA").reset_index()


def construir_pares(
    poluente: pd.DataFrame,
    outcome: pd.DataFrame,
    ano: str,
) -> pd.DataFrame:
    pares = poluente.merge(outcome, on="DATA", how="inner")
    pares = pares.dropna(subset=["EXPOSICAO", "INTERNACOES"])
    pares = pares.sort_values("DATA").reset_index(drop=True)
    print(f"  {ano}: {len(pares)} dias pareados.")
    return pares


def estimar(
    poluente: str,
    ano: str,
    segmentacao: str,
    categoria: str,
    pares: pd.DataFrame,
    exposicao_diaria: pd.DataFrame,
    desfecho_diario: pd.DataFrame,
) -> list[dict[str, object]]:
    n = len(pares)
    resultados: list[dict[str, object]] = []
    if n < 3:
        for metrica in (*METRICAS_BASE, *(f"PEARSON_LAG_{lag}" for lag in range(8))):
            resultados.append(
                adicionar_linha(
                    poluente, ano, segmentacao, categoria, metrica, None, None, n
                )
            )
        return resultados

    x = pares["EXPOSICAO"].astype(float)
    y = pares["INTERNACOES"].astype(float)
    if x.nunique() > 1 and y.nunique() > 1:
        pearson = pearsonr(x, y)
        spearman = spearmanr(x, y)
        resultados.extend(
            [
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "PEARSON_R", float(pearson.statistic), float(pearson.pvalue), n
                ),
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "SPEARMAN_RHO", float(spearman.statistic), float(spearman.pvalue), n
                ),
            ]
        )
    else:
        resultados.extend(
            [
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "PEARSON_R", None, None, n
                ),
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "SPEARMAN_RHO", None, None, n
                ),
            ]
        )

    if x.nunique() <= 1:
        resultados.extend(
            [
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "OLS_SLOPE", None, None, n
                ),
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "GLM_POISSON_COEF", None, None, n
                ),
            ]
        )
    else:
        matriz = sm.add_constant(x)
        try:
            ols = sm.OLS(y, matriz).fit()
            resultados.append(
                adicionar_linha(
                    poluente, ano, segmentacao, categoria, "OLS_SLOPE",
                    float(ols.params.iloc[-1]), float(ols.pvalues.iloc[-1]), n
                )
            )
        except (ValueError, np.linalg.LinAlgError, FloatingPointError) as erro:
            print(f"  Aviso: OLS indisponível ({poluente}, {ano}, {categoria}): {erro}")
            resultados.append(
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "OLS_SLOPE", None, None, n
                )
            )
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                glm = sm.GLM(y, matriz, family=sm.families.Poisson()).fit()
            resultados.append(
                adicionar_linha(
                    poluente, ano, segmentacao, categoria, "GLM_POISSON_COEF",
                    float(glm.params.iloc[-1]), float(glm.pvalues.iloc[-1]), n
                )
            )
        except (
            ValueError,
            np.linalg.LinAlgError,
            FloatingPointError,
            PerfectSeparationError,
        ) as erro:
            print(
                f"  Aviso: GLM Poisson indisponível "
                f"({poluente}, {ano}, {categoria}): {erro}"
            )
            resultados.append(
                adicionar_linha(
                    poluente, ano, segmentacao, categoria,
                    "GLM_POISSON_COEF", None, None, n
                )
            )

    for lag in range(8):
        amostra_exposicao = exposicao_diaria[["DATA", "EXPOSICAO"]].copy()
        amostra_exposicao["DATA_PAREAMENTO"] = (
            amostra_exposicao["DATA"] + pd.to_timedelta(lag, unit="D")
        )
        desfecho = desfecho_diario[["DATA", "INTERNACOES"]].rename(
            columns={"DATA": "DATA_PAREAMENTO"}
        )
        alinhados = amostra_exposicao.merge(
            desfecho, on="DATA_PAREAMENTO", how="inner"
        )
        if len(alinhados) >= 3 and alinhados["EXPOSICAO"].nunique() > 1 and alinhados[
            "INTERNACOES"
        ].nunique() > 1:
            correlacao = pearsonr(alinhados["EXPOSICAO"], alinhados["INTERNACOES"])
            valor, p_valor = float(correlacao.statistic), float(correlacao.pvalue)
        else:
            valor, p_valor = None, None
        resultados.append(
            adicionar_linha(
                poluente,
                ano,
                segmentacao,
                categoria,
                f"PEARSON_LAG_{lag}",
                valor,
                p_valor,
                len(alinhados),
            )
        )
    return resultados


def salvar_resultados(quadro: pd.DataFrame) -> None:
    saidas = {
        ARQUIVO_RESULTADOS: quadro[
            (quadro["SEGMENTACAO"] == "GERAL")
            & (quadro["CATEGORIA"] == "TODAS")
        ].copy(),
        ARQUIVO_RESULTADOS_DOENCA: quadro[
            quadro["SEGMENTACAO"] == "GRUPO_DOENCA"
        ].copy(),
        ARQUIVO_RESULTADOS_IDADE: quadro[
            quadro["SEGMENTACAO"] == "FAIXA_ETARIA"
        ].copy(),
    }
    for destino, dados in saidas.items():
        if destino == ARQUIVO_RESULTADOS_DOENCA:
            dados = dados[
                dados["METRICA"].isin({"PEARSON_R", "GLM_POISSON_COEF"})
            ].copy()
        elif destino == ARQUIVO_RESULTADOS_IDADE:
            dados = dados[dados["METRICA"] == "PEARSON_R"].copy()
        fazer_backup(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            dados.to_csv(destino, index=False, encoding="utf-8-sig")
        except OSError as erro:
            raise OSError(f"Não foi possível salvar {destino}: {erro}") from erro
        print(f"Resultados salvos: {destino} | shape={dados.shape}")


def fazer_backup(caminho: Path) -> None:
    if not caminho.exists():
        return
    pasta_backup = PASTA_PROCESSADOS / "backup"
    pasta_backup.mkdir(parents=True, exist_ok=True)
    instante = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    backup = pasta_backup / f"{caminho.stem}_{instante}{caminho.suffix}"
    indice = 1
    while backup.exists():
        backup = pasta_backup / (
            f"{caminho.stem}_{instante}_{indice}{caminho.suffix}"
        )
        indice += 1
    try:
        shutil.copy2(caminho, backup)
    except OSError as erro:
        raise OSError(
            f"Backup obrigatório falhou; não sobrescrevi {caminho}: {erro}"
        ) from erro
    print(f"Backup criado: {backup}")


def salvar_grafico(figura: plt.Figure, destino: Path) -> None:
    try:
        figura.savefig(destino, dpi=160, bbox_inches="tight")
    except OSError as erro:
        print(f"ERRO ao salvar gráfico {destino}: {type(erro).__name__}: {erro}")
    finally:
        plt.close(figura)


def gerar_graficos(
    resultados: pd.DataFrame,
    pares_mp10: pd.DataFrame,
) -> None:
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    geral = resultados[
        (resultados["SEGMENTACAO"] == "GERAL")
        & (resultados["CATEGORIA"] == "TODAS")
        & (resultados["METRICA"] == "PEARSON_R")
        & resultados["ANO"].astype(str).isin(map(str, ANOS))
    ].copy()
    geral["VALOR"] = pd.to_numeric(geral["VALOR"], errors="coerce")
    figura, eixo = plt.subplots(figsize=(9, 5))
    locais = np.arange(len(ANOS))
    largura = 0.36
    for deslocamento, poluente, cor in (
        (-largura / 2, "MP10", "tab:blue"),
        (largura / 2, "MP2.5", "tab:orange"),
    ):
        parte = geral[geral["POLUENTE"] == poluente].set_index("ANO")
        valores = np.array(
            [
                parte["VALOR"].get(str(ano), np.nan)
                for ano in ANOS
            ],
            dtype=float,
        )
        barras = eixo.bar(
            locais + deslocamento,
            np.nan_to_num(valores, nan=0.0),
            largura,
            color=cor,
            label=poluente,
        )
        for barra, valor in zip(barras, valores):
            eixo.text(
                barra.get_x() + barra.get_width() / 2,
                barra.get_height() + 0.01,
                f"{valor:.2f}" if np.isfinite(valor) else "N/D",
                ha="center",
                va="bottom",
                fontsize=8,
            )
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set_xticks(locais, [str(ano) for ano in ANOS])
    eixo.set_ylabel("Pearson r")
    eixo.set_title("MP10/MP2.5 × internações por ano (2015–2018)")
    eixo.legend()
    figura.tight_layout()
    salvar_grafico(figura, PASTA_GRAFICOS / "correlacao_2015_2018_por_ano.png")

    doenca = resultados[
        (resultados["SEGMENTACAO"] == "GRUPO_DOENCA")
        & (resultados["ANO"] == "CONSOLIDADO")
        & (resultados["METRICA"] == "PEARSON_R")
    ].copy()
    doenca["VALOR"] = pd.to_numeric(doenca["VALOR"], errors="coerce")
    figura, eixo = plt.subplots(figsize=(10, 6))
    for poluente, marcador in (("MP10", "o"), ("MP2.5", "s")):
        parte = doenca[doenca["POLUENTE"] == poluente].set_index("CATEGORIA")
        valores = [parte["VALOR"].get(grupo, np.nan) for grupo in GRUPOS_DOENCA]
        eixo.plot(
            GRUPOS_DOENCA,
            valores,
            marker=marcador,
            linewidth=2,
            label=poluente,
        )
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set_ylabel("Pearson r consolidado")
    eixo.set_title("Correlação por grupo de doença (2015–2018)")
    eixo.tick_params(axis="x", rotation=20)
    eixo.legend()
    figura.tight_layout()
    salvar_grafico(figura, PASTA_GRAFICOS / "correlacao_doencas_2015_2018.png")

    idade = resultados[
        (resultados["SEGMENTACAO"] == "FAIXA_ETARIA")
        & (resultados["ANO"] == "CONSOLIDADO")
        & (resultados["METRICA"] == "PEARSON_R")
    ].copy()
    idade["VALOR"] = pd.to_numeric(idade["VALOR"], errors="coerce")
    figura, eixo = plt.subplots(figsize=(9, 5))
    locais = np.arange(len(FAIXAS_ETARIAS))
    largura = 0.36
    for deslocamento, poluente, cor in (
        (-largura / 2, "MP10", "tab:blue"),
        (largura / 2, "MP2.5", "tab:orange"),
    ):
        parte = idade[idade["POLUENTE"] == poluente].set_index("CATEGORIA")
        valores = [parte["VALOR"].get(faixa, np.nan) for faixa in FAIXAS_ETARIAS]
        eixo.bar(
            locais + deslocamento,
            np.nan_to_num(valores, nan=0.0),
            largura,
            color=cor,
            label=poluente,
        )
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set_xticks(locais, FAIXAS_ETARIAS)
    eixo.set_ylabel("Pearson r consolidado")
    eixo.set_title("Correlação por faixa etária (2015–2018)")
    eixo.legend()
    figura.tight_layout()
    salvar_grafico(figura, PASTA_GRAFICOS / "correlacao_idade_2015_2018.png")

    figura, eixo = plt.subplots(figsize=(11, 5))
    if pares_mp10.empty:
        eixo.text(0.5, 0.5, "Sem dias MP10–internações pareados", ha="center")
    else:
        eixo.plot(pares_mp10["DATA"], pares_mp10["EXPOSICAO"], color="tab:blue")
        eixo.set_ylabel("MP10 médio diário (µg/m³)", color="tab:blue")
        eixo.tick_params(axis="y", labelcolor="tab:blue")
        eixo2 = eixo.twinx()
        eixo2.plot(
            pares_mp10["DATA"],
            pares_mp10["INTERNACOES"],
            color="tab:red",
            alpha=0.7,
        )
        eixo2.set_ylabel("Internações respiratórias diárias", color="tab:red")
        eixo2.tick_params(axis="y", labelcolor="tab:red")
    eixo.set_title("MP10 e internações pareadas — 2015–2018")
    figura.tight_layout()
    salvar_grafico(figura, PASTA_GRAFICOS / "serie_temporal_2015_2018.png")


def main() -> None:
    diario_geral = ler_csv(ARQUIVO_INTERNACOES)
    if not {"DATA", "INTERNACOES"}.issubset(diario_geral.columns):
        raise ValueError("Consolidado de internações sem DATA/INTERNACOES.")
    diario_geral["DATA"] = pd.to_datetime(
        diario_geral["DATA"], errors="coerce"
    ).dt.normalize()
    detalhes = ler_detalhes_sih()
    categorias = [
        ("GERAL", "TODAS"),
        *(("GRUPO_DOENCA", grupo) for grupo in GRUPOS_DOENCA),
        *(("FAIXA_ETARIA", faixa) for faixa in FAIXAS_ETARIAS),
    ]
    resultados = []
    for nome_poluente, (caminho, coluna) in CONFIG_POLUENTES.items():
        if not caminho.is_file():
            print(f"Aviso: série {nome_poluente} ausente; será pulada: {caminho}")
            continue
        serie_poluente = ler_poluente(caminho, coluna)
        for segmentacao, categoria in categorias:
            print(f"\n{nome_poluente} / {segmentacao} / {categoria}")
            pares_consolidados = []
            desfechos_consolidados = []
            for ano in ANOS:
                inicio = pd.Timestamp(year=ano, month=1, day=1)
                fim = pd.Timestamp(year=ano, month=12, day=31)
                desfecho = gerar_desfecho_diario(
                    ano, inicio, fim, segmentacao, categoria, detalhes, diario_geral
                )
                amostra = serie_poluente[
                    serie_poluente["DATA"].between(inicio, fim)
                ]
                pares = construir_pares(amostra, desfecho, str(ano))
                resultados.extend(
                    estimar(
                        nome_poluente,
                        str(ano),
                        segmentacao,
                        categoria,
                        pares,
                        amostra,
                        desfecho,
                    )
                )
                desfechos_consolidados.append(desfecho)
                if not pares.empty:
                    pares_consolidados.append(pares)
            if pares_consolidados:
                combinado = pd.concat(pares_consolidados, ignore_index=True)
            else:
                combinado = pd.DataFrame(columns=["DATA", "EXPOSICAO", "INTERNACOES"])
            combinado_exposicao = serie_poluente[
                serie_poluente["DATA"].between(
                    pd.Timestamp("2015-01-01"), pd.Timestamp("2018-12-31")
                )
            ].copy()
            combinado_desfecho = pd.concat(
                desfechos_consolidados, ignore_index=True
            )
            resultados.extend(
                estimar(
                    nome_poluente,
                    "CONSOLIDADO",
                    segmentacao,
                    categoria,
                    combinado,
                    combinado_exposicao,
                    combinado_desfecho,
                )
            )

    saida = pd.DataFrame(resultados, columns=COLUNAS_RESULTADO)
    if saida.empty:
        raise RuntimeError("Nenhuma métrica foi calculada.")
    salvar_resultados(saida)
    if "MP10" in CONFIG_POLUENTES and CONFIG_POLUENTES["MP10"][0].is_file():
        serie_mp10 = ler_poluente(*CONFIG_POLUENTES["MP10"])
        desfecho_geral = diario_geral[
            diario_geral["DATA"].between(
                pd.Timestamp("2015-01-01"), pd.Timestamp("2018-12-31")
            )
        ].copy()
        pares_mp10 = construir_pares(
            serie_mp10[
                serie_mp10["DATA"].between(
                    pd.Timestamp("2015-01-01"), pd.Timestamp("2018-12-31")
                )
            ],
            desfecho_geral,
            "CONSOLIDADO",
        )
        try:
            gerar_graficos(saida, pares_mp10)
            print(f"Gráficos salvos em: {PASTA_GRAFICOS}")
        except Exception as erro:
            print(f"ERRO ao gerar gráficos: {type(erro).__name__}: {erro}")
    print("\nPearson consolidado — associação geral:")
    resumo = saida[
        (saida["ANO"] == "CONSOLIDADO")
        & (saida["SEGMENTACAO"] == "GERAL")
        & (saida["METRICA"] == "PEARSON_R")
    ]
    if resumo.empty:
        print("  Não estimado.")
    else:
        print(resumo[["POLUENTE", "VALOR", "P_VALOR", "N_DIAS"]].to_string(index=False))


if __name__ == "__main__":
    main()
