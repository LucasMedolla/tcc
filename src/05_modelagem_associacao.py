"""Etapa KDD 4b–5 — mineração (modelagem) e avaliação das associações.

Modelo principal (estudo de séries temporais, Bhaskaran et al., 2013):

    log E[Y_t] = a + b·PM_t,l + s(t; df/ano) + dia_da_semana_t + feriado_t

* Y_t: contagem diária de internações (total ou estrato);
* PM_t,l: exposição em lag simples (0..7) ou média móvel (0–1 .. 0–7);
* s(t): spline cúbica natural do tempo (controle de tendência/sazonalidade),
  7 graus de liberdade por ano no modelo principal;
* família quasi-Poisson (escala estimada pelo X² de Pearson), pois a
  sobredispersão é verificada; binomial negativa como comparação (AIC/BIC).

Resultado: risco relativo (RR) e variação percentual por 10 µg/m³ com IC 95%.
Para comparação, também se reportam: Pearson e Spearman brutos e parciais
(após remover calendário), OLS com o mesmo ajuste e GLM Poisson simples.

Validação: sobredispersão, autocorrelação dos resíduos (Ljung–Box),
multicolinearidade (VIF), AIC/BIC, correção de múltiplas comparações
(Benjamini–Hochberg) e análises de sensibilidade.

Uso:  .venv\\Scripts\\python.exe src/05_modelagem_associacao.py
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from patsy import dmatrix  # noqa: E402
from scipy.stats import pearsonr, spearmanr  # noqa: E402
from statsmodels.stats.diagnostic import acorr_ljungbox  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402
from statsmodels.stats.outliers_influence import variance_inflation_factor  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import PASTA_ANALITICO, PASTA_GRAFICOS, PASTA_TABELAS, salvar_csv  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", message=".*divide by zero.*")

INCREMENTO = 10.0  # µg/m³
DF_ANO = 7
EXPOSICAO_PRINCIPAL = "MM01"  # média móvel lag 0–1, definida a priori
POLUENTES = {"MP10": "MP10", "MP2,5": "MP25"}
DESFECHOS = {
    "Total respiratório": "Y_TOTAL",
    "Pneumonia": "Y_PNEUMONIA",
    "Asma": "Y_ASMA",
    "DPOC": "Y_DPOC",
    "Crianças 0-14": "Y_CRIANCAS_0_14",
    "Adultos 15-59": "Y_ADULTOS_15_59",
    "Idosos 60+": "Y_IDOSOS_60MAIS",
    "Pneumonia × Crianças 0-14": "Y_PNEUMONIA__CRIANCAS_0_14",
    "Pneumonia × Adultos 15-59": "Y_PNEUMONIA__ADULTOS_15_59",
    "Pneumonia × Idosos 60+": "Y_PNEUMONIA__IDOSOS_60MAIS",
    "Asma × Crianças 0-14": "Y_ASMA__CRIANCAS_0_14",
    "Asma × Adultos 15-59": "Y_ASMA__ADULTOS_15_59",
    "DPOC × Adultos 15-59": "Y_DPOC__ADULTOS_15_59",
    "DPOC × Idosos 60+": "Y_DPOC__IDOSOS_60MAIS",
}
EXPOSICOES = [f"LAG{k}" for k in range(8)] + [f"MM0{k}" for k in range(1, 8)]


def rotulo_exposicao(e: str) -> str:
    return f"lag {e[3:]}" if e.startswith("LAG") else f"lag 0–{e[3:]}"


def calendario(d: pd.DataFrame, df_ano: int = DF_ANO) -> pd.DataFrame:
    anos = (d["T"].max() - d["T"].min() + 1) / 365.25
    # constraints="center" remove a colinearidade da base com o intercepto
    spl = dmatrix(f"cr(T, df={int(round(df_ano * anos))}, constraints='center') - 1", d,
                  return_type="dataframe")
    spl.columns = [f"S{i}" for i in range(spl.shape[1])]
    dow = pd.get_dummies(d["DIA_SEMANA"], prefix="DOW", drop_first=True, dtype=float)
    X = pd.concat([spl, dow, d[["FERIADO"]].astype(float)], axis=1)
    return X.set_index(d.index)


def ajustar(d: pd.DataFrame, y: str, x: list[str] | str | None, df_ano: int = DF_ANO,
            familia: str = "quasi", cov: str = "nonrobust"):
    cols = [x] if isinstance(x, str) else (x or [])
    sub = d.dropna(subset=[y, *cols])
    X = calendario(sub, df_ano)
    if cols:
        X = pd.concat([sub[cols].astype(float), X], axis=1)
    X = sm.add_constant(X, has_constant="add")
    if familia == "nb":
        alpha = estimar_alpha_nb(sub[y], X)
        m = sm.GLM(sub[y], X, family=sm.families.NegativeBinomial(alpha=alpha))
        return m.fit(), sub, X
    m = sm.GLM(sub[y], X, family=sm.families.Poisson())
    if cov == "HAC":
        return m.fit(scale="X2", cov_type="HAC", cov_kwds={"maxlags": 7}), sub, X
    return m.fit(scale="X2" if familia == "quasi" else None), sub, X


def estimar_alpha_nb(y: pd.Series, X: pd.DataFrame) -> float:
    try:
        r = sm.NegativeBinomial(y, X).fit(disp=0, maxiter=300)
        return float(r.params["alpha"])
    except Exception:  # noqa: BLE001
        p = sm.GLM(y, X, family=sm.families.Poisson()).fit()
        mu = p.mu
        return float(max(1e-6, (((y - mu) ** 2 - mu) / mu**2).mean()))


def rr(res, var: str) -> dict:
    b, se = res.params[var], res.bse[var]
    ci = res.conf_int().loc[var]
    return {
        "COEF": b, "EP": se, "P_VALOR": res.pvalues[var],
        "RR_10": np.exp(INCREMENTO * b),
        "RR_10_IC_INF": np.exp(INCREMENTO * ci[0]), "RR_10_IC_SUP": np.exp(INCREMENTO * ci[1]),
        "VAR_PCT_10": 100 * (np.exp(INCREMENTO * b) - 1),
        "VAR_PCT_IC_INF": 100 * (np.exp(INCREMENTO * ci[0]) - 1),
        "VAR_PCT_IC_SUP": 100 * (np.exp(INCREMENTO * ci[1]) - 1),
    }


def correlacoes(d: pd.DataFrame, y: str, x: str) -> dict:
    sub = d.dropna(subset=[y, x])
    pr, pp = pearsonr(sub[x], sub[y])
    sr, sp = spearmanr(sub[x], sub[y])
    # parcial: resíduos após remover calendário de Y (Poisson) e de X (OLS)
    Xc = sm.add_constant(calendario(sub), has_constant="add")
    ry = sm.GLM(sub[y], Xc, family=sm.families.Poisson()).fit().resid_pearson
    rx = sm.OLS(sub[x].astype(float), Xc).fit().resid
    ppr, ppp = pearsonr(rx, ry)
    ols = sm.OLS(sub[y].astype(float), sm.add_constant(pd.concat([sub[[x]].astype(float), calendario(sub)], axis=1))).fit()
    ols_simples = sm.OLS(sub[y].astype(float), sm.add_constant(sub[[x]].astype(float))).fit()
    pois_simples = sm.GLM(sub[y], sm.add_constant(sub[[x]].astype(float)), family=sm.families.Poisson()).fit()
    ci = ols.conf_int().loc[x]
    return {
        "N_DIAS": len(sub),
        "PEARSON_R": pr, "PEARSON_P": pp,
        "SPEARMAN_RHO": sr, "SPEARMAN_P": sp,
        "PEARSON_PARCIAL_R": ppr, "PEARSON_PARCIAL_P": ppp,
        "OLS_SIMPLES_BETA_10": INCREMENTO * ols_simples.params[x], "OLS_SIMPLES_R2": ols_simples.rsquared,
        "OLS_AJUSTADO_BETA_10": INCREMENTO * ols.params[x],
        "OLS_AJUSTADO_IC_INF": INCREMENTO * ci[0], "OLS_AJUSTADO_IC_SUP": INCREMENTO * ci[1],
        "OLS_AJUSTADO_P": ols.pvalues[x], "OLS_AJUSTADO_R2": ols.rsquared,
        "POISSON_SIMPLES_RR_10": np.exp(INCREMENTO * pois_simples.params[x]),
        "POISSON_SIMPLES_DISPERSAO": pois_simples.pearson_chi2 / pois_simples.df_resid,
    }


def main() -> None:
    d0 = pd.read_csv(PASTA_ANALITICO / "dataset_analitico_2015_2018.csv",
                     encoding="utf-8-sig", parse_dates=["DATA"])
    d = d0[d0["SUBNOTIFICACAO_PROCESSAMENTO"].eq(0)].copy()  # análise principal
    print(f"Dias na análise principal: {len(d)} (exclui dez/2018 subnotificado)")

    # 1) Grade completa: desfecho × poluente × exposição (quasi-Poisson)
    linhas = []
    for nome_y, y in DESFECHOS.items():
        for nome_p, p in POLUENTES.items():
            for e in EXPOSICOES:
                x = f"{p}_{e}"
                res, sub, _ = ajustar(d, y, x)
                linhas.append({"DESFECHO": nome_y, "POLUENTE": nome_p, "EXPOSICAO": rotulo_exposicao(e),
                               "COD_EXPOSICAO": e, "N_DIAS": len(sub), "MEDIA_DIARIA_Y": sub[y].mean(),
                               "DISPERSAO": res.scale, **rr(res, x)})
        print(f"  {nome_y}: ok")
    grade = pd.DataFrame(linhas)
    # FDR dentro da família de testes da exposição principal e na grade inteira
    grade["P_FDR_GRADE"] = multipletests(grade["P_VALOR"], method="fdr_bh")[1]
    principal = grade[grade["COD_EXPOSICAO"].eq(EXPOSICAO_PRINCIPAL)].copy()
    principal["P_FDR"] = multipletests(principal["P_VALOR"], method="fdr_bh")[1]
    salvar_csv(grade.round(6), PASTA_TABELAS / "modelo_grade_lags_estratos.csv")
    salvar_csv(principal.round(6), PASTA_TABELAS / "modelo_principal_lag01.csv")

    # 2) Correlações e comparação de técnicas (exposição principal)
    comp = []
    for nome_y, y in DESFECHOS.items():
        for nome_p, p in POLUENTES.items():
            x = f"{p}_{EXPOSICAO_PRINCIPAL}"
            comp.append({"DESFECHO": nome_y, "POLUENTE": nome_p, **correlacoes(d, y, x)})
    comp = pd.DataFrame(comp)
    salvar_csv(comp.round(6), PASTA_TABELAS / "correlacoes_e_ols.csv")

    # 3) Diagnósticos do modelo principal (desfechos principais)
    diag = []
    for nome_y in ("Total respiratório", "Pneumonia", "Asma", "DPOC",
                   "Crianças 0-14", "Adultos 15-59", "Idosos 60+"):
        y = DESFECHOS[nome_y]
        for nome_p, p in POLUENTES.items():
            x = f"{p}_{EXPOSICAO_PRINCIPAL}"
            q, sub, X = ajustar(d, y, x, familia="quasi")
            po, *_ = ajustar(d, y, x, familia="poisson")
            nb, *_ = ajustar(d, y, x, familia="nb")
            lb = acorr_ljungbox(q.resid_deviance, lags=[7, 14], return_df=True)
            Xv = X.drop(columns="const")
            vif_x = variance_inflation_factor(sm.add_constant(Xv).values, 1)
            diag.append({
                "DESFECHO": nome_y, "POLUENTE": nome_p, "N_DIAS": len(sub),
                "DISPERSAO_PEARSON": q.scale,
                "AIC_POISSON": po.aic, "BIC_POISSON": po.bic_llf,
                "AIC_BINOMIAL_NEG": nb.aic, "BIC_BINOMIAL_NEG": nb.bic_llf,
                "DEVIANCE_EXPLICADA_%": 100 * (1 - q.deviance / q.null_deviance),
                "LJUNG_BOX_P_LAG7": lb["lb_pvalue"].iloc[0], "LJUNG_BOX_P_LAG14": lb["lb_pvalue"].iloc[1],
                "VIF_EXPOSICAO": vif_x,
                "RR_QUASI": np.exp(INCREMENTO * q.params[x]),
                "RR_BINOMIAL_NEG": np.exp(INCREMENTO * nb.params[x]),
            })
    diag = pd.DataFrame(diag)
    salvar_csv(diag.round(4), PASTA_TABELAS / "modelo_diagnosticos.csv")

    # Resíduos do modelo principal — total × MP10
    q, sub, _ = ajustar(d, "Y_TOTAL", f"MP10_{EXPOSICAO_PRINCIPAL}")
    fig, eixos = plt.subplots(1, 3, figsize=(15, 4))
    eixos[0].scatter(q.fittedvalues, q.resid_deviance, s=4, alpha=.5)
    eixos[0].axhline(0, color="k", lw=.8)
    eixos[0].set_xlabel("Valor ajustado")
    eixos[0].set_ylabel("Resíduo deviance")
    eixos[1].plot(sub["DATA"], q.resid_deviance, lw=.5)
    eixos[1].set_title("Resíduos no tempo")
    sm.graphics.tsa.plot_acf(q.resid_deviance, lags=30, ax=eixos[2])
    eixos[2].set_title("ACF dos resíduos")
    fig.suptitle("Diagnóstico — total respiratório × MP10 (lag 0–1), quasi-Poisson")
    fig.savefig(PASTA_GRAFICOS / "modelo_residuos_total_mp10.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # 4) Multicolinearidade: modelo com dois poluentes
    bi = []
    for nome_y in ("Total respiratório", "Pneumonia", "Idosos 60+", "Crianças 0-14"):
        y = DESFECHOS[nome_y]
        xs = [f"MP10_{EXPOSICAO_PRINCIPAL}", f"MP25_{EXPOSICAO_PRINCIPAL}"]
        res, sub, X = ajustar(d, y, xs)
        r_pol = sub[xs[0]].corr(sub[xs[1]])
        Xv = sm.add_constant(X.drop(columns="const")).values
        for i, x in enumerate(xs, start=1):
            bi.append({"DESFECHO": nome_y, "VARIAVEL": x, "N_DIAS": len(sub),
                       "CORRELACAO_MP10_MP25": r_pol, "VIF": variance_inflation_factor(Xv, i), **rr(res, x)})
    salvar_csv(pd.DataFrame(bi).round(4), PASTA_TABELAS / "modelo_dois_poluentes_vif.csv")

    # 5) Sensibilidade (total e pneumonia, exposição principal)
    sens = []
    for nome_y in ("Total respiratório", "Pneumonia", "Idosos 60+", "Crianças 0-14"):
        y = DESFECHOS[nome_y]
        for nome_p, p in POLUENTES.items():
            x = f"{p}_{EXPOSICAO_PRINCIPAL}"
            casos = {f"Principal (df={DF_ANO}/ano)": (d, x, DF_ANO, "quasi", "nonrobust", y)}
            for df_ in (4, 6, 8, 10, 12):
                casos[f"Spline df={df_}/ano"] = (d, x, df_, "quasi", "nonrobust", y)
            casos["Erros-padrão HAC (Newey–West, 7 dias)"] = (d, x, DF_ANO, "quasi", "HAC", y)
            casos["Binomial negativa"] = (d, x, DF_ANO, "nb", "nonrobust", y)
            d_simples = d.copy()
            d_simples[x] = d_simples[f"{p}_MEDIA"].rolling(2, min_periods=2).mean()
            casos["Exposição = média simples das estações"] = (d_simples, x, DF_ANO, "quasi", "nonrobust", y)
            p99 = d[x].quantile(.99)
            casos["Excluindo dias com exposição > P99"] = (d[d[x].le(p99) | d[x].isna()], x, DF_ANO, "quasi", "nonrobust", y)
            if len(d0) > len(d):
                casos["Incluindo dez/2018 (subnotificado)"] = (d0, x, DF_ANO, "quasi", "nonrobust", y)
            else:
                d_sem_dez = d[d["DATA"] < "2018-12-01"]
                casos["Excluindo dez/2018"] = (d_sem_dez, x, DF_ANO, "quasi", "nonrobust", y)
            for ano in (2015, 2016, 2017, 2018):
                casos[f"Excluindo o ano {ano}"] = (d[d["ANO"].ne(ano)], x, DF_ANO, "quasi", "nonrobust", y)
            if nome_y == "Total respiratório":
                casos["Somente internações de urgência"] = (d, x, DF_ANO, "quasi", "nonrobust", "Y_TOTAL_URGENCIA")
            for nome_caso, (dd, xx, dfa, fam, cov, yy) in casos.items():
                res, sub, _ = ajustar(dd, yy, xx, df_ano=dfa, familia=fam, cov=cov)
                sens.append({"DESFECHO": nome_y, "POLUENTE": nome_p, "CENARIO": nome_caso,
                             "N_DIAS": len(sub), **rr(res, xx)})
    salvar_csv(pd.DataFrame(sens).round(6), PASTA_TABELAS / "modelo_sensibilidade.csv")

    # 6) Gráficos: curva de lags e forest plot
    for nome_p in POLUENTES:
        fig, eixos = plt.subplots(2, 4, figsize=(16, 7), sharey=False)
        for eixo, nome_y in zip(eixos.flat, ("Total respiratório", "Pneumonia", "Asma", "DPOC",
                                             "Crianças 0-14", "Adultos 15-59", "Idosos 60+")):
            g = grade[(grade["DESFECHO"].eq(nome_y)) & grade["POLUENTE"].eq(nome_p)]
            for prefixo, cor, desl in (("LAG", "tab:blue", -.12), ("MM0", "tab:red", .12)):
                h = g[g["COD_EXPOSICAO"].str.startswith(prefixo)]
                xs = h["COD_EXPOSICAO"].str[-1].astype(int) + desl
                eixo.errorbar(xs, h["VAR_PCT_10"], yerr=[h["VAR_PCT_10"] - h["VAR_PCT_IC_INF"],
                                                         h["VAR_PCT_IC_SUP"] - h["VAR_PCT_10"]],
                              fmt="o", color=cor, ms=3, capsize=2,
                              label="lag simples" if prefixo == "LAG" else "média móvel 0–k")
            eixo.axhline(0, color="k", lw=.8)
            eixo.set_title(nome_y, fontsize=10)
            eixo.set_xticks(range(8))
        eixos.flat[-1].axis("off")
        eixos.flat[0].legend(fontsize=7)
        fig.supylabel("Variação % (IC 95%) por 10 µg/m³")
        fig.supxlabel("Defasagem (dias)")
        fig.suptitle(f"{nome_p}: associação por defasagem — quasi-Poisson ajustado")
        fig.savefig(PASTA_GRAFICOS / f"modelo_lags_{POLUENTES[nome_p]}.png", dpi=200, bbox_inches="tight")
        plt.close(fig)

    fig, eixos = plt.subplots(1, 2, figsize=(14, 7), sharey=True)
    for eixo, nome_p in zip(eixos, POLUENTES):
        g = principal[principal["POLUENTE"].eq(nome_p)].iloc[::-1]
        ys = np.arange(len(g))
        for yv, (_, linha) in zip(ys, g.iterrows()):
            cor = "tab:red" if linha["P_FDR"] < .05 else "0.5"
            eixo.errorbar(linha["VAR_PCT_10"], yv,
                          xerr=[[linha["VAR_PCT_10"] - linha["VAR_PCT_IC_INF"]],
                                [linha["VAR_PCT_IC_SUP"] - linha["VAR_PCT_10"]]],
                          fmt="o", color=cor, ms=4, capsize=2)
        eixo.axvline(0, color="k", lw=.8)
        eixo.set_yticks(ys, g["DESFECHO"])
        eixo.set_title(f"{nome_p} (lag 0–1)")
        eixo.set_xlabel("Variação % por 10 µg/m³ (IC 95%)")
    fig.suptitle("Associação ajustada por estrato — vermelho: significativo após FDR (q<0,05)")
    fig.savefig(PASTA_GRAFICOS / "modelo_forest_estratos.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    pd.set_option("display.width", 250)
    print(principal[["DESFECHO", "POLUENTE", "N_DIAS", "VAR_PCT_10", "VAR_PCT_IC_INF",
                     "VAR_PCT_IC_SUP", "P_VALOR", "P_FDR"]].round(4).to_string(index=False))
    print(diag[["DESFECHO", "POLUENTE", "DISPERSAO_PEARSON", "AIC_POISSON", "AIC_BINOMIAL_NEG",
                "LJUNG_BOX_P_LAG7", "VIF_EXPOSICAO"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
