"""Constantes e funções compartilhadas pelo pipeline 2015–2018.

Escopo: município de São Paulo, 01/01/2015 a 31/12/2018, MP10 e MP2,5 de
cinco estações automáticas da CETESB e internações do SIH-SUS (CID-10 cap. J).
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
PASTA_RAW_SIH = RAIZ / "data" / "raw" / "parquet_2015_2018"  # contém .dbc
PASTA_RAW_QUALAR = RAIZ / "data" / "raw" / "qualar_2015_2018"
PASTA_INTERMEDIARIOS = RAIZ / "data" / "interim"
PASTA_ANALITICO = RAIZ / "data" / "analitico"
PASTA_TABELAS = RAIZ / "resultados" / "tabelas"
PASTA_GRAFICOS = RAIZ / "resultados" / "graficos"

INICIO = pd.Timestamp("2015-01-01")
FIM = pd.Timestamp("2018-12-31")
ANOS = (2015, 2016, 2017, 2018)

MUNICIPIO_SP = "355030"  # código IBGE de 6 dígitos usado pelo SIH

# Somente estas cinco estações compõem o escopo do trabalho.
ESTACOES = {
    "congonhas": "Congonhas",
    "grajau": "Grajaú-Parelheiros",
    "itaimpaulista": "Itaim Paulista",
    "marginaltiete": "Marg. Tietê-Pte Remédios",
    "pinheiros": "Pinheiros",
}
POLUENTES = ("MP10", "MP2,5")

# Critério de representatividade diária: 2/3 das 24 médias horárias.
MIN_HORAS_VALIDAS = 16

# Grupos diagnósticos (CID-10, 3 primeiros caracteres do diagnóstico principal).
GRUPOS_CID = {
    "Pneumonia": [f"J{n}" for n in range(12, 19)],  # J12–J18
    "Asma": ["J45", "J46"],  # J45–J46
    "DPOC": [f"J{n}" for n in range(40, 45)],  # J40–J44
}

# Faixas etárias (anos completos), conforme a delimitação do TCC.
FAIXAS_ETARIAS = (
    ("Crianças 0-14", 0, 14),
    ("Adultos 15-59", 15, 59),
    ("Idosos 60+", 60, 200),
)


def grupo_cid(cid3: str) -> str:
    for grupo, codigos in GRUPOS_CID.items():
        if cid3 in codigos:
            return grupo
    return "Outras respiratórias"


def faixa_etaria(anos: float) -> str | None:
    if pd.isna(anos):
        return None
    for nome, minimo, maximo in FAIXAS_ETARIAS:
        if minimo <= anos <= maximo:
            return nome
    return None


def _pascoa(ano: int) -> date:
    """Algoritmo de Meeus/Jones/Butcher para o domingo de Páscoa."""
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


def feriados_sao_paulo(anos=ANOS) -> set[pd.Timestamp]:
    """Feriados nacionais, estadual (9/jul) e municipais da capital paulista."""
    dias: set[date] = set()
    for ano in anos:
        pascoa = _pascoa(ano)
        dias |= {
            date(ano, 1, 1),
            date(ano, 1, 25),  # aniversário da cidade
            date(ano, 4, 21),
            date(ano, 5, 1),
            date(ano, 7, 9),  # Revolução Constitucionalista (SP)
            date(ano, 9, 7),
            date(ano, 10, 12),
            date(ano, 11, 2),
            date(ano, 11, 15),
            date(ano, 11, 20),  # Consciência Negra (municipal em SP)
            date(ano, 12, 25),
            pascoa - timedelta(days=48),  # segunda de Carnaval
            pascoa - timedelta(days=47),  # terça de Carnaval
            pascoa - timedelta(days=2),  # Sexta-feira Santa
            pascoa + timedelta(days=60),  # Corpus Christi
        }
    return {pd.Timestamp(d) for d in dias}


def salvar_csv(quadro: pd.DataFrame, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    quadro.to_csv(destino, index=False, encoding="utf-8-sig")
    print(f"  salvo: {destino.relative_to(RAIZ)}  shape={quadro.shape}")
    return destino
