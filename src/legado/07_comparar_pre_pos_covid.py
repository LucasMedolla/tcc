"""Compara correlações MP–internações entre 2015–2018 e 2021–2023."""

from datetime import datetime
from pathlib import Path
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
PASTA_GRAFICOS = RAIZ_PROJETO / "resultados" / "graficos"
ARQUIVO_PRE = PASTA_PROCESSADOS / "resultados_2015_2018.csv"
ARQUIVO_POS = PASTA_PROCESSADOS / "resultados_correlacao.csv"
ARQUIVO_SAIDA = PASTA_PROCESSADOS / "comparacao_pre_pos_covid.csv"
ARQUIVO_GRAFICO = PASTA_GRAFICOS / "comparacao_pre_pos_covid.png"
POLUENTES = ("MP10", "MP2.5")


def ler_csv(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def registro_pearson(quadro: pd.DataFrame, poluente: str) -> pd.Series | None:
    dados = quadro[
        (quadro["POLUENTE"].astype("string").str.upper() == poluente)
        & (quadro["ANO"].astype("string").str.upper() == "CONSOLIDADO")
        & (quadro["METRICA"].astype("string").str.upper() == "PEARSON_R")
    ]
    if {"SEGMENTACAO", "CATEGORIA"}.issubset(dados.columns):
        dados = dados[
            (dados["SEGMENTACAO"] == "GERAL")
            & (dados["CATEGORIA"] == "TODAS")
        ]
    if dados.empty:
        return None
    return dados.iloc[-1]


def fazer_backup(caminho: Path) -> None:
    if not caminho.exists():
        return
    pasta_backup = PASTA_PROCESSADOS / "backup"
    if caminho.suffix.lower() == ".png":
        pasta_backup = PASTA_GRAFICOS / "backup"
    pasta_backup.mkdir(parents=True, exist_ok=True)
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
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


def construir_comparacao(pre: pd.DataFrame, pos: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for poluente in POLUENTES:
        registro_pre = registro_pearson(pre, poluente)
        registro_pos = registro_pearson(pos, poluente)
        r_pre = (
            pd.to_numeric(pd.Series([registro_pre.get("VALOR")]), errors="coerce").iloc[0]
            if registro_pre is not None
            else np.nan
        )
        p_pre = (
            pd.to_numeric(
                pd.Series([registro_pre.get("P_VALOR")]), errors="coerce"
            ).iloc[0]
            if registro_pre is not None
            else np.nan
        )
        n_pre = (
            pd.to_numeric(pd.Series([registro_pre.get("N_DIAS")]), errors="coerce").iloc[0]
            if registro_pre is not None
            else np.nan
        )
        r_pos = (
            pd.to_numeric(pd.Series([registro_pos.get("VALOR")]), errors="coerce").iloc[0]
            if registro_pos is not None
            else np.nan
        )
        p_pos = (
            pd.to_numeric(
                pd.Series([registro_pos.get("P_VALOR")]), errors="coerce"
            ).iloc[0]
            if registro_pos is not None
            else np.nan
        )
        n_pos = (
            pd.to_numeric(pd.Series([registro_pos.get("N_DIAS")]), errors="coerce").iloc[0]
            if registro_pos is not None
            else np.nan
        )
        if pd.isna(r_pre) or pd.isna(r_pos):
            mais_forte = "Não comparável: falta resultado para um período"
        elif abs(r_pre) > abs(r_pos):
            mais_forte = "2015–2018"
        elif abs(r_pos) > abs(r_pre):
            mais_forte = "2021–2023"
        else:
            mais_forte = "Igual magnitude"
        observacao = (
            "2021–2023 não tem resultado pós-COVID disponível para MP2.5."
            if poluente == "MP2.5" and pd.isna(r_pos)
            else "Comparação descritiva; períodos e cobertura de dados diferem."
        )
        linhas.append(
            {
                "POLUENTE": poluente,
                "PERIODO_PRE": "2015–2018",
                "R_PRE": r_pre,
                "P_PRE": p_pre,
                "N_PRE": n_pre,
                "PERIODO_POS": "2021–2023",
                "R_POS": r_pos,
                "P_POS": p_pos,
                "N_POS": n_pos,
                "DIFERENCA_R": r_pos - r_pre
                if pd.notna(r_pos) and pd.notna(r_pre)
                else np.nan,
                "PERIODO_MAIS_FORTE": mais_forte,
                "OBSERVACAO": observacao,
            }
        )
    return pd.DataFrame(linhas)


def salvar_resultados(quadro: pd.DataFrame) -> None:
    fazer_backup(ARQUIVO_SAIDA)
    PASTA_PROCESSADOS.mkdir(parents=True, exist_ok=True)
    try:
        quadro.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {ARQUIVO_SAIDA}: {erro}") from erro
    print(f"Comparação salva: {ARQUIVO_SAIDA} | shape={quadro.shape}")


def gerar_grafico(quadro: pd.DataFrame) -> None:
    fazer_backup(ARQUIVO_GRAFICO)
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    figura, eixo = plt.subplots(figsize=(8, 5))
    locais = np.arange(len(POLUENTES))
    largura = 0.35
    for deslocamento, periodo, coluna, cor in (
        (-largura / 2, "2015–2018", "R_PRE", "tab:blue"),
        (largura / 2, "2021–2023", "R_POS", "tab:orange"),
    ):
        amostra = quadro.set_index("POLUENTE").reindex(POLUENTES)
        valores = pd.to_numeric(amostra[coluna], errors="coerce").to_numpy()
        barras = eixo.bar(
            locais + deslocamento,
            np.nan_to_num(valores, nan=0.0),
            largura,
            label=periodo,
            color=cor,
        )
        for barra, valor in zip(barras, valores):
            texto = f"{valor:.3f}" if np.isfinite(valor) else "N/D"
            eixo.text(
                barra.get_x() + barra.get_width() / 2,
                barra.get_height() + 0.015,
                texto,
                ha="center",
                va="bottom",
                fontsize=9,
            )
    eixo.axhline(0, color="black", linewidth=0.8)
    eixo.set_xticks(locais, POLUENTES)
    eixo.set_ylabel("Correlação de Pearson (r)")
    eixo.set_title("MP × internações: comparação descritiva entre períodos")
    eixo.legend()
    eixo.text(
        0.01,
        -0.20,
        "Pós-pandemia usa 2021–2023; 2021 ainda foi ano de pandemia. "
        "MP2.5 pós indisponível.",
        transform=eixo.transAxes,
        fontsize=8,
    )
    figura.tight_layout()
    try:
        figura.savefig(ARQUIVO_GRAFICO, dpi=160, bbox_inches="tight")
    except OSError as erro:
        raise OSError(f"Falha ao salvar gráfico {ARQUIVO_GRAFICO}: {erro}") from erro
    finally:
        plt.close(figura)
    print(f"Gráfico salvo: {ARQUIVO_GRAFICO}")


def main() -> None:
    pre = ler_csv(ARQUIVO_PRE)
    pos = ler_csv(ARQUIVO_POS)
    obrigatorias = {"POLUENTE", "ANO", "METRICA", "VALOR", "P_VALOR", "N_DIAS"}
    for nome, quadro in (("pré", pre), ("pós", pos)):
        ausentes = sorted(obrigatorias - set(quadro.columns))
        if ausentes:
            raise ValueError(
                f"Resultados do período {nome} sem as colunas necessárias: {ausentes}"
            )
    comparacao = construir_comparacao(pre, pos)
    salvar_resultados(comparacao)
    gerar_grafico(comparacao)
    print(comparacao.to_string(index=False))


if __name__ == "__main__":
    main()
