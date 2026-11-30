"""Etapa KDD 1–3 — qualidade do ar (CETESB/QUALAR), somente cinco estações.

Entrada: 40 planilhas esperadas em data/raw/qualar_2015_2018 no padrão
``<poluente>-<estacao>-<ano>.xlsx`` (poluente mp10 | mp2.5; estações congonhas,
grajau, itaimpaulista, marginal_tiete, pinheiros; anos 2015–2018).

Regras de pré-processamento
* Apenas registros com ``Válido = Sim``.
* Dados primários: média horária (coluna "Média Horária").
* Planilha exportada como "Média Móvel" (caso de mp2.5-pinheiros-2015): usa-se
  a média móvel de 24 h registrada às 24:00, que corresponde à média diária.
* Dia-estação válido: >= 16 médias horárias (2/3 do dia) — critério de
  representatividade; dias abaixo disso ficam ausentes (não são imputados).
* Valores negativos são descartados; valores altos são mantidos (episódios
  de poluição são o fenômeno de interesse), mas sinalizados no relatório.

Exposição diária do município (duas versões):
* ``<POL>_MEDIA``: média simples das estações válidas no dia (sensibilidade).
* ``<POL>``: média "centrada" — média dos desvios de cada estação em relação
  à sua própria média do período, somada à média geral. Reduz o viés de
  composição quando o conjunto de estações disponíveis muda de um dia para
  outro (abordagem usada em estudos multiestação de séries temporais).

Uso:  .venv\\Scripts\\python.exe src/02_processar_qualar.py
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import (  # noqa: E402
    ANOS,
    ESTACOES,
    FIM,
    INICIO,
    MIN_HORAS_VALIDAS,
    PASTA_INTERMEDIARIOS,
    PASTA_RAW_QUALAR,
    PASTA_TABELAS,
    salvar_csv,
)

PADRAO = re.compile(r"^(mp10|mp2[.,_]?5)-([a-z_]+)-(\d{4})$", re.I)


def norm(txt: object) -> str:
    t = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", t.lower())


def coluna(df: pd.DataFrame, nome: str) -> str:
    alvo = norm(nome)
    for c in df.columns:
        if norm(c) == alvo:
            return c
    # cabeçalhos com acentuação corrompida: compara só os caracteres ASCII
    for c in df.columns:
        if norm(c).startswith(alvo[:4]) and len(norm(c)) >= len(alvo) - 3:
            if alvo[-4:] in norm(c) or norm(c)[-4:] in alvo:
                return c
    raise KeyError(f"coluna '{nome}' não encontrada em {list(df.columns)}")


def ler_planilha(arq: Path) -> tuple[pd.DataFrame, dict]:
    m = PADRAO.match(arq.stem)
    if not m:
        raise ValueError(f"nome fora do padrão: {arq.name}")
    pol = "MP10" if m.group(1).lower() == "mp10" else "MP2,5"
    chave_est = norm(m.group(2))
    if chave_est not in ESTACOES:
        raise ValueError(f"estação fora do escopo: {arq.name}")
    ano = int(m.group(3))
    x = pd.read_excel(arq)
    c_data, c_hora = coluna(x, "Data"), coluna(x, "Hora")
    c_tipo, c_valido = coluna(x, "Tipo"), coluna(x, "Válido")
    c_mh, c_mm = coluna(x, "Média Horária"), coluna(x, "Média Móvel")
    tipo = x[c_tipo].astype(str).map(norm)
    x = x[x[c_valido].astype(str).map(norm).eq("sim")].copy()
    tipo = tipo.loc[x.index]
    hora = pd.to_numeric(x[c_hora].astype(str).str.extract(r"(\d{1,2}):")[0], errors="coerce")
    data = pd.to_datetime(x[c_data], errors="coerce").dt.normalize()
    eh_movel = tipo.str.contains("movel").mean() > 0.5
    if eh_movel:
        valor = pd.to_numeric(x[c_mm].astype(str).str.replace(",", "."), errors="coerce")
    else:
        valor = pd.to_numeric(x[c_mh], errors="coerce")
    df = pd.DataFrame({"DATA": data, "HORA": hora, "VALOR": valor})
    df = df[df["DATA"].dt.year.eq(ano) & df["HORA"].between(1, 24) & df["VALOR"].ge(0)]
    df = df.drop_duplicates(["DATA", "HORA"], keep="last")
    df["POLUENTE"], df["ESTACAO"], df["ANO"] = pol, ESTACOES[chave_est], ano
    meses = sorted(df["DATA"].dt.month.unique().tolist())
    info = {
        "ARQUIVO": arq.name, "POLUENTE": pol, "ESTACAO": ESTACOES[chave_est], "ANO": ano,
        "TIPO_EXPORTACAO": "Média Móvel 24h" if eh_movel else "Dados Primários (horários)",
        "REGISTROS_VALIDOS": len(df), "DIAS_COM_DADO": df["DATA"].nunique(),
        "PRIMEIRA_DATA": df["DATA"].min().date() if len(df) else None,
        "ULTIMA_DATA": df["DATA"].max().date() if len(df) else None,
        "MESES_PRESENTES": ",".join(map(str, meses)),
    }
    return df, info


def main() -> None:
    esperados = [
        f"{p}-{e}-{a}.xlsx"
        for p in ("mp10", "mp2.5")
        for e in ("congonhas", "grajau", "itaimpaulista", "marginal_tiete", "pinheiros")
        for a in ANOS
    ]
    presentes = {p.name.lower() for p in PASTA_RAW_QUALAR.glob("*.xlsx")}
    ausentes = [f for f in esperados if f not in presentes]
    print(f"Planilhas esperadas: {len(esperados)} | encontradas: {len(esperados) - len(ausentes)}")
    for f in ausentes:
        print(f"  AUSENTE: {f}")

    horarios, infos, est_dia = [], [], []
    for arq in sorted(PASTA_RAW_QUALAR.glob("*.xlsx")):
        if arq.name.startswith("~$"):
            continue
        df, info = ler_planilha(arq)
        infos.append(info)
        if info["TIPO_EXPORTACAO"].startswith("Média Móvel"):
            # média móvel de 24 h às 24:00 = média do dia (horas 1..24)
            ult = df[df["HORA"].eq(24)][["POLUENTE", "ESTACAO", "DATA", "VALOR"]]
            ult = ult.rename(columns={"VALOR": "MEDIA"}).assign(HORAS=24)
            est_dia.append(ult)
        else:
            horarios.append(df)
            g = df.groupby(["POLUENTE", "ESTACAO", "DATA"]).agg(
                MEDIA=("VALOR", "mean"), HORAS=("HORA", "nunique")).reset_index()
            est_dia.append(g)
        print(f"  {arq.name:34s} {info['TIPO_EXPORTACAO']:27s} dias={info['DIAS_COM_DADO']:3d} "
              f"meses={info['MESES_PRESENTES']}")

    cobertura = pd.DataFrame(infos)
    cobertura["COMPLETA"] = cobertura["DIAS_COM_DADO"].ge(330)
    cobertura["OBS"] = np.where(
        cobertura["ULTIMA_DATA"].astype(str).str[5:7].astype(int) < 12,
        "Exportação termina antes de dezembro (possível arquivo truncado)", "")
    for f in ausentes:
        p, e, a = f[:-5].split("-")
        cobertura.loc[len(cobertura)] = {"ARQUIVO": f, "POLUENTE": "MP10" if p == "mp10" else "MP2,5",
                                         "ESTACAO": ESTACOES[norm(e)], "ANO": int(a),
                                         "TIPO_EXPORTACAO": "AUSENTE", "REGISTROS_VALIDOS": 0,
                                         "DIAS_COM_DADO": 0, "COMPLETA": False,
                                         "OBS": "Arquivo não encontrado"}
    salvar_csv(cobertura.sort_values(["POLUENTE", "ESTACAO", "ANO"]),
               PASTA_TABELAS / "qualar_cobertura_planilhas.csv")

    ed = pd.concat(est_dia, ignore_index=True)
    ed["VALIDO"] = ed["HORAS"].ge(MIN_HORAS_VALIDAS)
    salvar_csv(ed.assign(DATA=ed["DATA"].dt.strftime("%Y-%m-%d")),
               PASTA_INTERMEDIARIOS / "qualar_diario_por_estacao.csv")
    ed = ed[ed["VALIDO"]]

    calendario = pd.DataFrame({"DATA": pd.date_range(INICIO, FIM, freq="D")})
    saida = calendario.copy()
    for pol in ("MP10", "MP2,5"):
        sub = ed[ed["POLUENTE"].eq(pol)].copy()
        media_est = sub.groupby("ESTACAO")["MEDIA"].transform("mean")
        media_geral = sub["MEDIA"].mean()
        sub["DESVIO"] = sub["MEDIA"] - media_est
        agg = sub.groupby("DATA").agg(
            SIMPLES=("MEDIA", "mean"), DESVIO=("DESVIO", "mean"), N_EST=("ESTACAO", "nunique"))
        agg[pol] = agg["DESVIO"] + media_geral
        agg = agg.rename(columns={"SIMPLES": f"{pol}_MEDIA", "N_EST": f"{pol}_N_ESTACOES"})
        saida = saida.merge(agg[[pol, f"{pol}_MEDIA", f"{pol}_N_ESTACOES"]].reset_index(),
                            on="DATA", how="left")
        saida[f"{pol}_N_ESTACOES"] = saida[f"{pol}_N_ESTACOES"].fillna(0).astype(int)
        pivot = sub.pivot_table(index="DATA", columns="ESTACAO", values="MEDIA")
        corr = pivot.corr(min_periods=60)
        salvar_csv(corr.round(3).reset_index(), PASTA_TABELAS / f"qualar_correlacao_entre_estacoes_{pol.replace(',', '')}.csv")

    resumo = []
    for pol in ("MP10", "MP2,5"):
        for ano in ANOS:
            s = saida[saida["DATA"].dt.year.eq(ano)]
            v = s[pol].dropna()
            resumo.append({"POLUENTE": pol, "ANO": ano, "DIAS_COM_EXPOSICAO": len(v),
                           "COBERTURA_%": round(100 * len(v) / len(s), 1),
                           "MEDIA_ESTACOES_POR_DIA": round(s.loc[s[pol].notna(), f"{pol}_N_ESTACOES"].mean(), 2),
                           "MEDIA_ug_m3": round(v.mean(), 1), "MEDIANA": round(v.median(), 1),
                           "P95": round(v.quantile(.95), 1), "MAXIMO": round(v.max(), 1)})
    resumo = pd.DataFrame(resumo)
    print(resumo.to_string(index=False))
    salvar_csv(resumo, PASTA_TABELAS / "qualar_cobertura_diaria.csv")
    saida["DATA"] = saida["DATA"].dt.strftime("%Y-%m-%d")
    salvar_csv(saida, PASTA_INTERMEDIARIOS / "exposicao_diaria_sp_2015_2018.csv")


if __name__ == "__main__":
    main()
