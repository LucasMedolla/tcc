import sys
import time
from pathlib import Path

import pandas as pd
import requests


URL_CETESB = (
    "https://servicos.cetesb.sp.gov.br/arcgis/rest/services/"
    "QA_Hist/QA_Hist/MapServer/7/query"
)
HEADERS = {"User-Agent": "Mozilla/5.0"}
ESTACOES_SP = [
    "Congonhas",
    "Interlagos",
    "Itaim Paulista",
    "Marg.Tietê-Pte Remédios",
    "Parque D.Pedro II",
    "Pinheiros",
    "Santo Amaro"
]
TAMANHO_PAGINA = 1000
VALORES_INVALIDOS = [44343.75, 44347.50, 44348.625]


def buscar_dados_estacao(estacao, ano):
    registros = []
    offset = 0

    while True:
        parametros = {
            "where": (
                f"Nome='{estacao}' AND "
                f"DataHora >= DATE '{ano}-01-01' AND "
                f"DataHora < DATE '{ano + 1}-01-01'"
            ),
            "outFields": "Nome,DataHora,MP10",
            "returnGeometry": "false",
            "orderByFields": "DataHora ASC",
            "resultOffset": offset,
            "resultRecordCount": TAMANHO_PAGINA,
            "f": "json"
        }

        try:
            resposta = requests.get(
                URL_CETESB,
                params=parametros,
                headers=HEADERS,
                timeout=60
            )
            resposta.raise_for_status()
        except requests.exceptions.Timeout:
            print(f"Erro de timeout: {estacao}")
            break
        except requests.exceptions.RequestException as erro:
            print(f"Erro HTTP em {estacao}: {erro}")
            break

        dados = resposta.json()
        if "error" in dados:
            print(f"Erro da API em {estacao}: {dados['error']}")
            break

        features = dados.get("features", [])
        if not features:
            break

        registros.extend(item["attributes"] for item in features)
        print(f"{estacao}: {len(registros)} registros carregados")

        if len(features) < TAMANHO_PAGINA:
            break

        offset += TAMANHO_PAGINA
        time.sleep(0.3)

    return pd.DataFrame(registros)


def preparar_estacao(df, estacao, ano):
    if df.empty:
        return pd.DataFrame()

    df["DATA_HORA"] = pd.to_datetime(
        df["DataHora"], unit="ms", errors="coerce"
    )
    df["MP10"] = pd.to_numeric(df["MP10"], errors="coerce")

    # Estes valores são timestamps Excel disfarçados de concentração de MP10.
    df.loc[df["MP10"].isin(VALORES_INVALIDOS), "MP10"] = float("nan")

    df = df[
        (df["DATA_HORA"].dt.year == ano)
        & df["MP10"].notna()
    ].copy()
    if df.empty:
        return pd.DataFrame()

    df["DATA"] = df["DATA_HORA"].dt.date
    diario = (
        df.groupby("DATA")
        .agg(HORAS_VALIDAS=("MP10", "count"), MP10_MEDIO=("MP10", "mean"))
        .reset_index()
    )
    diario = diario[diario["HORAS_VALIDAS"] >= 18].copy()
    diario["ESTACAO"] = estacao
    return diario


if len(sys.argv) > 1:
    try:
        ANO_ANALISE = int(sys.argv[1])
    except ValueError:
        print("Ano inválido. Use, por exemplo: python src/01_coleta_cetesb.py 2022")
        sys.exit(1)
else:
    ANO_ANALISE = 2021

ARQUIVO_SAIDA = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "processed"
    / f"mp10_diario_sp_{ANO_ANALISE}.csv"
)

print(f"Buscando dados de MP10 das estações de São Paulo em {ANO_ANALISE}...")
resultados = []

for estacao in ESTACOES_SP:
    print(f"\nConsultando: {estacao}")
    diario = preparar_estacao(
        buscar_dados_estacao(estacao, ANO_ANALISE),
        estacao,
        ANO_ANALISE
    )
    resultados.append(diario)
    print(f"Dias válidos: {len(diario)}")

diario_estacoes = pd.concat(resultados, ignore_index=True)
diario_cidade = (
    diario_estacoes.groupby("DATA")
    .agg(
        HORAS_VALIDAS=("HORAS_VALIDAS", "sum"),
        MP10_MEDIO=("MP10_MEDIO", "mean"),
        ESTACOES_DISPONIVEIS=("ESTACAO", "nunique")
    )
    .reset_index()
)
diario_cidade["ESTACAO"] = "São Paulo"

resultado = pd.concat(
    [diario_estacoes, diario_cidade], ignore_index=True, sort=False
)[["DATA", "ESTACAO", "HORAS_VALIDAS", "MP10_MEDIO", "ESTACOES_DISPONIVEIS"]]
resultado["DATA"] = pd.to_datetime(resultado["DATA"]).dt.strftime("%Y-%m-%d")

ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
resultado.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")

print("\n==============================================")
print("MP10 DIÁRIO SALVO")
print("==============================================")
print(f"Arquivo: {ARQUIVO_SAIDA}")
print(f"Dias da cidade: {len(diario_cidade)}")
print(f"Shape do DataFrame salvo: {resultado.shape}")
print(resultado.head(20).to_string(index=False))