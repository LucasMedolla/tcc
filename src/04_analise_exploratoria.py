"""Etapa KDD 4a — análise exploratória das séries temporais.

Gera estatísticas descritivas, gráficos de série temporal, sazonalidade
mensal, efeito do dia da semana e autocorrelação (ACF).

Uso:  .venv\\Scripts\\python.exe src/04_analise_exploratoria.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from statsmodels.graphics.tsaplots import plot_acf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import PASTA_ANALITICO, PASTA_GRAFICOS, PASTA_TABELAS, salvar_csv  # noqa: E402

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def salvar(fig: plt.Figure, nome: str) -> None:
    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    fig.savefig(PASTA_GRAFICOS / nome, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  gráfico: resultados/graficos/{nome}")


def main() -> None:
    d = pd.read_csv(PASTA_ANALITICO / "dataset_analitico_2015_2018.csv",
                    encoding="utf-8-sig", parse_dates=["DATA"])
    vars_ = ["Y_TOTAL", "Y_PNEUMONIA", "Y_ASMA", "Y_DPOC", "Y_CRIANCAS_0_14",
             "Y_ADULTOS_15_59", "Y_IDOSOS_60MAIS", "MP10", "MP25"]
    desc = d[vars_].describe(percentiles=[.25, .5, .75, .95]).T
    desc["variancia"] = d[vars_].var()
    desc["razao_var_media"] = desc["variancia"] / desc["mean"]
    desc["dias_ausentes"] = d[vars_].isna().sum()
    salvar_csv(desc.round(2).reset_index(names="VARIAVEL"), PASTA_TABELAS / "eda_estatisticas_descritivas.csv")

    # Série temporal com médias móveis de 7 dias
    fig, eixos = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
    eixos[0].plot(d["DATA"], d["Y_TOTAL"], color="0.75", lw=.6, label="diário")
    eixos[0].plot(d["DATA"], d["Y_TOTAL"].rolling(7, center=True).mean(), color="tab:red", label="média 7 dias")
    eixos[0].axvspan(pd.Timestamp("2018-12-01"), pd.Timestamp("2018-12-31"), color="k", alpha=.08)
    eixos[0].set_ylabel("Internações/dia")
    eixos[0].legend(loc="upper left", fontsize=8)
    for eixo, col, cor, rot in ((eixos[1], "MP10", "tab:blue", "MP10 (µg/m³)"),
                                (eixos[2], "MP25", "tab:orange", "MP2,5 (µg/m³)")):
        eixo.plot(d["DATA"], d[col], color=cor, lw=.5, alpha=.5)
        eixo.plot(d["DATA"], d[col].rolling(7, center=True, min_periods=4).mean(), color=cor)
        eixo.set_ylabel(rot)
    eixos[0].set_title("Internações respiratórias (SIH-SUS) e material particulado — São Paulo, 2015–2018")
    salvar(fig, "eda_series_temporais.png")

    # Sazonalidade mensal
    fig, eixos = plt.subplots(1, 3, figsize=(14, 4))
    for eixo, col, rot in zip(eixos, ["Y_TOTAL", "MP10", "MP25"],
                              ["Internações/dia", "MP10 (µg/m³)", "MP2,5 (µg/m³)"]):
        dados = [d.loc[d["MES"].eq(m), col].dropna() for m in range(1, 13)]
        eixo.boxplot(dados, showfliers=False)
        eixo.set_xticks(range(1, 13), MESES, fontsize=8)
        eixo.set_title(rot)
    fig.suptitle("Distribuição mensal (2015–2018)")
    salvar(fig, "eda_sazonalidade_mensal.png")
    mensal = d.groupby("MES")[["Y_TOTAL", "Y_PNEUMONIA", "Y_ASMA", "Y_DPOC", "MP10", "MP25"]].mean().round(2)
    salvar_csv(mensal.reset_index(), PASTA_TABELAS / "eda_medias_mensais.csv")

    # Dia da semana
    sem = d[d["SUBNOTIFICACAO_PROCESSAMENTO"].eq(0)].groupby("DIA_SEMANA")[["Y_TOTAL", "MP10", "MP25"]].mean()
    fig, eixo = plt.subplots(figsize=(6, 3.5))
    eixo.bar(DIAS, sem["Y_TOTAL"], color="tab:red")
    eixo.set_ylabel("Média de internações/dia")
    eixo.set_title("Internações por dia da semana")
    salvar(fig, "eda_dia_semana.png")
    salvar_csv(sem.round(2).reset_index(), PASTA_TABELAS / "eda_medias_dia_semana.csv")

    # ACF
    fig, eixos = plt.subplots(1, 2, figsize=(12, 3.5))
    plot_acf(d.loc[d["SUBNOTIFICACAO_PROCESSAMENTO"].eq(0), "Y_TOTAL"], lags=60, ax=eixos[0])
    eixos[0].set_title("ACF — internações totais")
    plot_acf(d["MP10"].interpolate(limit=3).dropna(), lags=60, ax=eixos[1])
    eixos[1].set_title("ACF — MP10")
    salvar(fig, "eda_autocorrelacao.png")

    corr = d[["MP10", "MP25", "MP10_MEDIA", "MP25_MEDIA"]].corr().round(3)
    salvar_csv(corr.reset_index(names="VARIAVEL"), PASTA_TABELAS / "eda_correlacao_exposicoes.csv")
    print(desc[["mean", "50%", "variancia", "razao_var_media", "dias_ausentes"]].round(2))


if __name__ == "__main__":
    main()
