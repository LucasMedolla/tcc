"""Etapa KDD 5 — avaliação preditiva com validação temporal (secundária).

Pergunta: a informação de material particulado melhora a previsão do número
diário de internações em relação a modelos de referência mais simples?

Divisão cronológica (sem embaralhar): treino 2015–2016, validação 2017,
teste 2018 (dias marcados como subnotificados, se houver, são excluídos).

Horizonte: 1 dia. Para prever o dia t usam-se somente informações disponíveis
até o fim do dia t: calendário (conhecido), contagens até t-1 e exposição
observada nos dias t e t-1. Não há vazamento de dados: médias de contagem
são deslocadas em 1 dia, e nenhum parâmetro é ajustado com validação/teste.

Modelos
* B0  — ingênuo sazonal: valor do mesmo dia da semana anterior (t-7).
* B1  — Poisson com calendário (3 harmônicos anuais, dia da semana,
        feriado).
* B2  — B1 + nível recente (log da média das contagens de t-1 a t-7).
* M1  — B2 + MP10 (lag 0–1).
* M2  — B2 + MP2,5 (lag 0–1).
Métricas: MAE, RMSE, R² e desvio de Poisson médio. A validação (2017)
seleciona o modelo; o teste (2018) é usado uma única vez para relatar.

Uso:  .venv\\Scripts\\python.exe src/06_validacao_temporal.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import PASTA_ANALITICO, PASTA_GRAFICOS, PASTA_TABELAS, salvar_csv  # noqa: E402

DESFECHOS = {"Total respiratório": "Y_TOTAL", "Pneumonia": "Y_PNEUMONIA",
             "Idosos 60+": "Y_IDOSOS_60MAIS", "Crianças 0-14": "Y_CRIANCAS_0_14"}


def desenho(d: pd.DataFrame, y: str, extra: list[str]) -> pd.DataFrame:
    # Sem tendência linear: extrapolá-la para anos futuros degrada a previsão;
    # o nível recente (média de t-1..t-7) acompanha mudanças lentas.
    X = pd.DataFrame(index=d.index)
    for k in (1, 2, 3):
        X[f"SEN{k}"] = np.sin(2 * np.pi * k * d["DOY"] / 365.25)
        X[f"COS{k}"] = np.cos(2 * np.pi * k * d["DOY"] / 365.25)
    X = pd.concat([X, pd.get_dummies(d["DIA_SEMANA"], prefix="DOW", drop_first=True, dtype=float)], axis=1)
    X["FERIADO"] = d["FERIADO"].astype(float)
    if "NIVEL" in extra:
        X["NIVEL"] = np.log1p(d[y].shift(1).rolling(7).mean())
    for e in extra:
        if e != "NIVEL":
            X[e] = d[e]
    return sm.add_constant(X)


def metricas(obs: np.ndarray, pred: np.ndarray) -> dict:
    obs, pred = np.asarray(obs, float), np.clip(np.asarray(pred, float), 1e-6, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        termo = np.where(obs > 0, obs * np.log(obs / pred), 0.0)
    dev = 2 * np.mean(termo - (obs - pred))
    return {"MAE": np.mean(np.abs(obs - pred)), "RMSE": np.sqrt(np.mean((obs - pred) ** 2)),
            "R2": 1 - np.sum((obs - pred) ** 2) / np.sum((obs - obs.mean()) ** 2),
            "DESVIO_POISSON_MEDIO": dev}


def main() -> None:
    d = pd.read_csv(PASTA_ANALITICO / "dataset_analitico_2015_2018.csv",
                    encoding="utf-8-sig", parse_dates=["DATA"])
    d = d[d["SUBNOTIFICACAO_PROCESSAMENTO"].eq(0)].reset_index(drop=True)
    particao = np.select([d["ANO"].le(2016), d["ANO"].eq(2017)], ["treino", "validacao"], "teste")
    modelos = {"B1 calendário": [], "B2 calendário + nível recente": ["NIVEL"],
               "M1 B2 + MP10 (lag 0–1)": ["NIVEL", "MP10_MM01"],
               "M2 B2 + MP2,5 (lag 0–1)": ["NIVEL", "MP25_MM01"]}
    linhas, previsoes = [], {}
    for nome_y, y in DESFECHOS.items():
        # amostra comum: dias com todas as variáveis (comparação justa)
        completo = desenho(d, y, ["NIVEL", "MP10_MM01", "MP25_MM01"]).notna().all(axis=1) & d[y].shift(7).notna()
        for nome_m, extra in [("B0 ingênuo sazonal (t-7)", None), *modelos.items()]:
            if extra is None:
                pred_all = d[y].shift(7)
            else:
                X = desenho(d, y, extra)
                treino = completo & (particao == "treino")
                fit = sm.GLM(d.loc[treino, y], X[treino], family=sm.families.Poisson()).fit()
                pred_all = pd.Series(np.nan, index=d.index)
                pred_all[completo] = fit.predict(X[completo])
            for part in ("treino", "validacao", "teste"):
                m = completo & (particao == part)
                linhas.append({"DESFECHO": nome_y, "MODELO": nome_m, "PARTICAO": part,
                               "N_DIAS": int(m.sum()), **metricas(d.loc[m, y], pred_all[m])})
            previsoes[(nome_y, nome_m)] = pred_all
    res = pd.DataFrame(linhas)
    salvar_csv(res.round(4), PASTA_TABELAS / "validacao_temporal_metricas.csv")

    teste = (d["ANO"].eq(2018))
    fig, eixo = plt.subplots(figsize=(12, 4))
    eixo.plot(d.loc[teste, "DATA"], d.loc[teste, "Y_TOTAL"], color="k", lw=.8, label="Observado")
    for nome_m, cor in (("B1 calendário", "tab:gray"), ("B2 calendário + nível recente", "tab:blue"),
                        ("M1 B2 + MP10 (lag 0–1)", "tab:red")):
        eixo.plot(d.loc[teste, "DATA"], previsoes[("Total respiratório", nome_m)][teste], lw=.9,
                  color=cor, label=nome_m)
    eixo.set_title("Conjunto de teste (2018) — internações respiratórias totais")
    eixo.legend(fontsize=8)
    fig.savefig(PASTA_GRAFICOS / "validacao_teste_2018.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    pd.set_option("display.width", 220)
    print(res[res["PARTICAO"].ne("treino")].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
