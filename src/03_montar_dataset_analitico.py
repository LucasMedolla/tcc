"""Etapa KDD 3 (Transformação) — dataset analítico diário 2015–2018.

Uma linha por dia (1.461 dias) com:
* contagens de internações: total, por grupo diagnóstico, por faixa etária,
  por grupo × faixa e somente de caráter de urgência;
* exposição diária (MP10, MP2,5), defasagens simples (lag 0..7) e médias
  móveis acumuladas (lag 0–1 … 0–7);
* variáveis de calendário (tendência, dia da semana, feriado, mês) e
  indicador de período com subnotificação por atraso de processamento.

Uso:  .venv\\Scripts\\python.exe src/03_montar_dataset_analitico.py
"""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import (  # noqa: E402
    FAIXAS_ETARIAS,
    FIM,
    GRUPOS_CID,
    INICIO,
    PASTA_ANALITICO,
    PASTA_INTERMEDIARIOS,
    feriados_sao_paulo,
    salvar_csv,
)

MAX_LAG = 7


def rotulo(txt: str) -> str:
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    return t.upper().replace(" ", "_").replace("-", "_").replace("+", "MAIS")


def main() -> None:
    sih = pd.read_csv(PASTA_INTERMEDIARIOS / "sih_internacoes_respiratorias_sp_2015_2018.csv",
                      encoding="utf-8-sig", parse_dates=["DATA_INTERNACAO"])
    exp = pd.read_csv(PASTA_INTERMEDIARIOS / "exposicao_diaria_sp_2015_2018.csv",
                      encoding="utf-8-sig", parse_dates=["DATA"])
    cal = pd.DataFrame({"DATA": pd.date_range(INICIO, FIM, freq="D")})

    def contar(mask: pd.Series, nome: str) -> None:
        serie = sih[mask].groupby("DATA_INTERNACAO").size()
        cal[nome] = cal["DATA"].map(serie).fillna(0).astype(int)

    contar(sih["N_AIH"].notna(), "Y_TOTAL")
    contar(sih["CARATER"].eq("Urgência"), "Y_TOTAL_URGENCIA")
    for g in GRUPOS_CID:
        contar(sih["GRUPO_DIAGNOSTICO"].eq(g), f"Y_{rotulo(g)}")
    for f, *_ in FAIXAS_ETARIAS:
        contar(sih["FAIXA_ETARIA"].eq(f), f"Y_{rotulo(f)}")
    for g in GRUPOS_CID:
        for f, *_ in FAIXAS_ETARIAS:
            contar(sih["GRUPO_DIAGNOSTICO"].eq(g) & sih["FAIXA_ETARIA"].eq(f),
                   f"Y_{rotulo(g)}__{rotulo(f)}")

    cal = cal.merge(exp, on="DATA", how="left")
    for pol, base in (("MP10", "MP10"), ("MP2,5", "MP25")):
        cal = cal.rename(columns={pol: base, f"{pol}_MEDIA": f"{base}_MEDIA",
                                  f"{pol}_N_ESTACOES": f"{base}_N_ESTACOES"})
        for k in range(MAX_LAG + 1):
            cal[f"{base}_LAG{k}"] = cal[base].shift(k)
        for k in range(1, MAX_LAG + 1):
            # média móvel exige todos os dias da janela observados
            cal[f"{base}_MM0{k}"] = cal[base].rolling(k + 1, min_periods=k + 1).mean()

    feriados = feriados_sao_paulo()
    cal["T"] = (cal["DATA"] - INICIO).dt.days
    cal["ANO"] = cal["DATA"].dt.year
    cal["MES"] = cal["DATA"].dt.month
    cal["DIA_SEMANA"] = cal["DATA"].dt.day_of_week  # 0 = segunda
    cal["FERIADO"] = cal["DATA"].isin(feriados).astype(int)
    cal["DOY"] = cal["DATA"].dt.day_of_year
    # Internações chegam ao SIH com atraso de 1–3 competências. Se não houver
    # arquivos até pelo menos 3 meses após o fim do período (RDSP1903), o último
    # mês fica subnotificado e é marcado para exclusão da análise principal.
    ultima_cmpt = str(sih["CMPT"].max())
    completo = ultima_cmpt >= "201903"
    print(f"Última competência lida: {ultima_cmpt} → dez/2018 "
          f"{'completo' if completo else 'SUBNOTIFICADO (excluído da análise principal)'}")
    cal["SUBNOTIFICACAO_PROCESSAMENTO"] = (
        (cal["DATA"] >= "2018-12-01") & (not completo)).astype(int)

    cal["DATA"] = cal["DATA"].dt.strftime("%Y-%m-%d")
    salvar_csv(cal, PASTA_ANALITICO / "dataset_analitico_2015_2018.csv")

    dic = []
    for c in cal.columns:
        if c.startswith("Y_"):
            d = "Nº diário de internações (SIH-SUS, residentes em SP) — " + c[2:].replace("__", " × ")
        elif c.endswith("_MEDIA"):
            d = "Média simples diária das estações válidas (µg/m³)"
        elif c.endswith("_N_ESTACOES"):
            d = "Nº de estações com dia válido (>=16 h)"
        elif "_LAG" in c:
            d = f"Exposição defasada em {c.split('LAG')[1]} dia(s) (µg/m³)"
        elif "_MM0" in c:
            d = f"Média móvel da exposição dos dias t-0 a t-{c.split('MM0')[1]} (µg/m³)"
        elif c in ("MP10", "MP25"):
            d = "Exposição diária municipal, média centrada das estações (µg/m³)"
        else:
            d = {"DATA": "Data (AAAA-MM-DD)", "T": "Dias desde 01/01/2015 (tendência)",
                 "ANO": "Ano", "MES": "Mês", "DIA_SEMANA": "Dia da semana (0=segunda)",
                 "FERIADO": "1 se feriado nacional, estadual ou municipal (SP)",
                 "DOY": "Dia do ano",
                 "SUBNOTIFICACAO_PROCESSAMENTO": "1 para dez/2018 (internações processadas em 2019 ausentes)",
                 }.get(c, "")
        dic.append({"VARIAVEL": c, "DESCRICAO": d})
    salvar_csv(pd.DataFrame(dic), PASTA_ANALITICO / "dicionario_dataset_analitico.csv")


if __name__ == "__main__":
    main()
