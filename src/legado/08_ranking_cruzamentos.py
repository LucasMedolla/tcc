"""Rankeia correlações entre poluentes e cruzamentos de doença/faixa etária."""

from datetime import datetime
from pathlib import Path
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import pearsonr, spearmanr


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
PASTA_GRAFICOS = RAIZ_PROJETO / "resultados" / "graficos"
ANOS = range(2015, 2019)
ARQUIVO_RANKING = PASTA_PROCESSADOS / "ranking_cruzamentos.csv"
ARQUIVO_LAGS = PASTA_PROCESSADOS / "lags_top5.csv"
ARQUIVO_HEATMAP = PASTA_GRAFICOS / "heatmap_cruzamentos.png"

GRUPOS_DOENCA = (
    "Pneumonia",
    "Asma",
    "DPOC",
    "Insuf. Respiratória",
    "Infecção Resp. Aguda",
    "Outras",
)
FAIXAS_ETARIAS = ("Crianças <5", "Adultos 5-64", "Idosos >=65")
MAPA_DOENCAS = {
    "Pneumonia": "Pneumonia",
    "Asma": "Asma",
    "DPOC": "DPOC",
    "Insuficiência respiratória": "Insuf. Respiratória",
    "Infecção respiratória aguda": "Infecção Resp. Aguda",
    "Outras doenças respiratórias": "Outras",
    "Edema pulmonar": "Outras",
    "Derrame pleural": "Outras",
}
CONFIG_POLUENTES = {
    "MP10": ("mp10_diario_sp_completo_2015_2018.csv", "MP10_MEDIO"),
    "MP2.5": ("mp25_diario_sp_completo_2015_2018.csv", "MP25_MEDIO"),
}
COLUNAS_RANKING = [
    "DOENCA",
    "FAIXA_ETARIA",
    "POLUENTE",
    "R_PEARSON",
    "P_PEARSON",
    "N",
    "R_SPEARMAN",
    "POISSON_COEF",
    "POISSON_P",
]


def ler_csv(caminho: Path, colunas: list[str] | None = None) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig", usecols=colunas)
    except (
        OSError,
        UnicodeError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        ValueError,
    ) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {type(erro).__name__}: {erro}") from erro


def ler_internacoes_detalhadas() -> pd.DataFrame:
    partes = []
    colunas = ["DATA_INTERNACAO", "GRUPO_DOENCA", "FAIXA_ETARIA"]
    for ano in ANOS:
        caminho = PASTA_PROCESSADOS / f"internacoes_respiratorias_sp_{ano}.csv"
        try:
            dados = ler_csv(caminho, colunas)
            dados["DATA"] = pd.to_datetime(
                dados["DATA_INTERNACAO"], errors="coerce"
            ).dt.normalize()
            dados["GRUPO_DOENCA"] = (
                dados["GRUPO_DOENCA"].astype("string").str.strip()
            )
            dados["FAIXA_ETARIA"] = (
                dados["FAIXA_ETARIA"].astype("string").str.strip()
            )
            dados = dados[
                dados["DATA"].notna()
                & dados["DATA"].dt.year.eq(ano)
                & dados["GRUPO_DOENCA"].isin(MAPA_DOENCAS)
                & dados["FAIXA_ETARIA"].isin(FAIXAS_ETARIAS)
            ].copy()
            dados["DOENCA"] = dados["GRUPO_DOENCA"].map(MAPA_DOENCAS)
            partes.append(dados[["DATA", "DOENCA", "FAIXA_ETARIA"]])
            print(f"SIH {caminho.name}: {len(dados):,} registros válidos")
        except (
            OSError,
            UnicodeError,
            ValueError,
            KeyError,
            TypeError,
            pd.errors.ParserError,
        ) as erro:
            print(f"ERRO em {caminho.name}: {type(erro).__name__}: {erro}")
    if not partes:
        raise FileNotFoundError(
            "Nenhum CSV detalhado de internações 2015–2018 foi lido."
        )
    return pd.concat(partes, ignore_index=True)


def ler_exposicao(nome: str, arquivo: str, coluna: str) -> pd.DataFrame:
    caminho = PASTA_PROCESSADOS / arquivo
    dados = ler_csv(caminho, ["DATA", coluna])
    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados[coluna] = pd.to_numeric(dados[coluna], errors="coerce")
    dados = dados[
        dados["DATA"].notna()
        & dados["DATA"].dt.year.between(2015, 2018)
        & dados[coluna].notna()
    ].copy()
    dados = dados.drop_duplicates("DATA", keep="last").sort_values("DATA")
    return dados.rename(columns={coluna: "EXPOSICAO"})[["DATA", "EXPOSICAO"]]


def construir_diarios(detalhes: pd.DataFrame) -> dict[tuple[str, str], pd.DataFrame]:
    calendario = pd.date_range("2015-01-01", "2018-12-31", freq="D", name="DATA")
    diarios = {}
    for doenca in GRUPOS_DOENCA:
        for faixa in FAIXAS_ETARIAS:
            subconjunto = detalhes[
                detalhes["DOENCA"].eq(doenca)
                & detalhes["FAIXA_ETARIA"].eq(faixa)
            ]
            diario = subconjunto.groupby("DATA").size().reindex(
                calendario, fill_value=0
            )
            diarios[(doenca, faixa)] = (
                diario.rename("INTERNACOES")
                .rename_axis("DATA")
                .reset_index()
            )
    return diarios


def calcular_metricas(pares: pd.DataFrame) -> dict[str, float | int]:
    n = len(pares)
    saida: dict[str, float | int] = {
        "R_PEARSON": np.nan,
        "P_PEARSON": np.nan,
        "N": n,
        "R_SPEARMAN": np.nan,
        "POISSON_COEF": np.nan,
        "POISSON_P": np.nan,
    }
    if n < 3:
        return saida
    x = pd.to_numeric(pares["EXPOSICAO"], errors="coerce")
    y = pd.to_numeric(pares["INTERNACOES"], errors="coerce")
    validos = x.notna() & y.notna()
    x, y = x[validos].astype(float), y[validos].astype(float)
    saida["N"] = len(x)
    if len(x) < 3 or x.nunique() < 2 or y.nunique() < 2:
        return saida
    correlacao = pearsonr(x, y)
    rank = spearmanr(x, y)
    saida["R_PEARSON"] = float(correlacao.statistic)
    saida["P_PEARSON"] = float(correlacao.pvalue)
    saida["R_SPEARMAN"] = float(rank.statistic)
    try:
        modelo = sm.GLM(
            y,
            sm.add_constant(x),
            family=sm.families.Poisson(),
        ).fit()
        saida["POISSON_COEF"] = float(modelo.params.iloc[-1])
        saida["POISSON_P"] = float(modelo.pvalues.iloc[-1])
    except (
        ValueError,
        np.linalg.LinAlgError,
        FloatingPointError,
        OverflowError,
    ) as erro:
        print(f"Aviso: Poisson não estimado: {type(erro).__name__}: {erro}")
    return saida


def criar_backup(caminho: Path) -> None:
    if not caminho.is_file():
        return
    pasta_backup = caminho.parent / "backup"
    pasta_backup.mkdir(parents=True, exist_ok=True)
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = pasta_backup / f"{caminho.stem}_{instante}{caminho.suffix}"
    numero = 1
    while backup.exists():
        backup = pasta_backup / (
            f"{caminho.stem}_{instante}_{numero}{caminho.suffix}"
        )
        numero += 1
    try:
        shutil.copy2(caminho, backup)
    except OSError as erro:
        raise OSError(
            f"Backup falhou; não sobrescrevi {caminho}: {erro}"
        ) from erro
    print(f"Backup criado: {backup}")


def salvar_csv(dados: pd.DataFrame, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    criar_backup(caminho)
    try:
        dados.to_csv(caminho, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {caminho}: {erro}") from erro
    print(f"CSV salvo: {caminho} | shape={dados.shape}")


def salvar_heatmap(ranking: pd.DataFrame) -> None:
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    tabela = ranking[ranking["POLUENTE"].eq("MP10")].pivot(
        index="DOENCA", columns="FAIXA_ETARIA", values="R_PEARSON"
    )
    tabela = tabela.reindex(index=GRUPOS_DOENCA, columns=FAIXAS_ETARIAS)
    figura, eixo = plt.subplots(figsize=(9, 6))
    imagem = eixo.imshow(
        tabela.to_numpy(dtype=float),
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
        aspect="auto",
    )
    eixo.set_xticks(range(len(FAIXAS_ETARIAS)), FAIXAS_ETARIAS)
    eixo.set_yticks(range(len(GRUPOS_DOENCA)), GRUPOS_DOENCA)
    eixo.set_xlabel("Faixa etária")
    eixo.set_ylabel("Grupo de doença")
    eixo.set_title("Pearson r: MP10 × doença/faixa etária (2015–2018)")
    matriz = tabela.to_numpy(dtype=float)
    for linha in range(matriz.shape[0]):
        for coluna in range(matriz.shape[1]):
            valor = matriz[linha, coluna]
            texto = f"{valor:.3f}" if np.isfinite(valor) else "N/D"
            eixo.text(coluna, linha, texto, ha="center", va="center", color="black")
    figura.colorbar(imagem, ax=eixo, label="Pearson r")
    figura.tight_layout()
    criar_backup(ARQUIVO_HEATMAP)
    try:
        figura.savefig(ARQUIVO_HEATMAP, dpi=160, bbox_inches="tight")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {ARQUIVO_HEATMAP}: {erro}") from erro
    finally:
        plt.close(figura)
    print(f"Heatmap salvo: {ARQUIVO_HEATMAP}")


def calcular_lags(
    top5: pd.DataFrame,
    exposicoes: dict[str, pd.DataFrame],
    diarios: dict[tuple[str, str], pd.DataFrame],
) -> pd.DataFrame:
    linhas = []
    for registro in top5.itertuples(index=False):
        chave = (registro.DOENCA, registro.FAIXA_ETARIA)
        diario = diarios[chave]
        for poluente, exposicao in exposicoes.items():
            for lag in range(8):
                dados_exposicao = exposicao.copy()
                dados_exposicao["DATA_PAREAMENTO"] = (
                    dados_exposicao["DATA"] + pd.to_timedelta(lag, unit="D")
                )
                desfecho = diario.rename(
                    columns={"DATA": "DATA_PAREAMENTO"}
                )
                pares = dados_exposicao.merge(
                    desfecho, on="DATA_PAREAMENTO", how="inner"
                )
                if (
                    len(pares) >= 3
                    and pares["EXPOSICAO"].nunique() > 1
                    and pares["INTERNACOES"].nunique() > 1
                ):
                    coef = pearsonr(pares["EXPOSICAO"], pares["INTERNACOES"])
                    r, p_valor = float(coef.statistic), float(coef.pvalue)
                else:
                    r, p_valor = np.nan, np.nan
                linhas.append(
                    {
                        "DOENCA": registro.DOENCA,
                        "FAIXA_ETARIA": registro.FAIXA_ETARIA,
                        "POLUENTE": poluente,
                        "LAG_DIAS": lag,
                        "R_PEARSON": r,
                        "P_PEARSON": p_valor,
                        "N": len(pares),
                    }
                )
    resultado = pd.DataFrame(linhas)
    resultado["MELHOR_LAG"] = False
    for _, indices in resultado.groupby(
        ["DOENCA", "FAIXA_ETARIA", "POLUENTE"], sort=False
    ).groups.items():
        validos = resultado.loc[indices, "R_PEARSON"].dropna()
        if not validos.empty:
            melhor_indice = validos.abs().idxmax()
            resultado.loc[melhor_indice, "MELHOR_LAG"] = True
    return resultado


def main() -> None:
    detalhes = ler_internacoes_detalhadas()
    diarios = construir_diarios(detalhes)
    exposicoes = {
        poluente: ler_exposicao(poluente, arquivo, coluna)
        for poluente, (arquivo, coluna) in CONFIG_POLUENTES.items()
    }
    linhas = []
    for doenca in GRUPOS_DOENCA:
        for faixa in FAIXAS_ETARIAS:
            diario = diarios[(doenca, faixa)]
            for poluente, exposicao in exposicoes.items():
                pares = exposicao.merge(diario, on="DATA", how="inner")
                metricas = calcular_metricas(pares)
                linhas.append(
                    {
                        "DOENCA": doenca,
                        "FAIXA_ETARIA": faixa,
                        "POLUENTE": poluente,
                        **metricas,
                    }
                )
    ranking = pd.DataFrame(linhas, columns=COLUNAS_RANKING)
    ranking = ranking.sort_values(
        "R_PEARSON", ascending=False, na_position="last"
    ).reset_index(drop=True)
    salvar_csv(ranking, ARQUIVO_RANKING)
    salvar_heatmap(ranking)

    top_mp10 = (
        ranking[ranking["POLUENTE"].eq("MP10")]
        .sort_values("R_PEARSON", ascending=False, na_position="last")
        .head(5)
    )
    lags = calcular_lags(top_mp10, exposicoes, diarios)
    salvar_csv(lags, ARQUIVO_LAGS)

    print("\nTOP 5 cruzamentos por Pearson (MP10):")
    print(
        top_mp10[
            ["DOENCA", "FAIXA_ETARIA", "R_PEARSON", "P_PEARSON", "N"]
        ].to_string(index=False, float_format=lambda valor: f"{valor:.6f}")
    )
    bottom = (
        ranking[ranking["POLUENTE"].eq("MP10")]
        .sort_values("R_PEARSON", ascending=True, na_position="first")
        .head(3)
    )
    print("\nBOTTOM 3 cruzamentos por Pearson (MP10):")
    print(
        bottom[
            ["DOENCA", "FAIXA_ETARIA", "R_PEARSON", "P_PEARSON", "N"]
        ].to_string(index=False, float_format=lambda valor: f"{valor:.6f}")
    )
    validos = ranking[
        ranking["POLUENTE"].eq("MP10") & ranking["R_PEARSON"].notna()
    ]
    if not validos.empty:
        positivo = int(validos["R_PEARSON"].gt(0).sum())
        print(
            f"\nInsight: {positivo}/{len(validos)} cruzamentos MP10 têm "
            "correlação positiva; ranking ordenado por r, sem inferência causal."
        )
    melhores_lags = lags[lags["MELHOR_LAG"]].sort_values(
        ["POLUENTE", "R_PEARSON"], ascending=[True, False]
    )
    print("\nMelhor lag por cruzamento (maior |r| entre 0–7):")
    print(melhores_lags.to_string(index=False, float_format=lambda valor: f"{valor:.6f}"))


if __name__ == "__main__":
    main()
