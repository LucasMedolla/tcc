from pathlib import Path

import pandas as pd


PASTA_PROCESSADOS = Path(__file__).resolve().parents[1] / "data" / "processed"
MUNICIPIO_ANALISE = "São Paulo"


arquivos = sorted(PASTA_PROCESSADOS.glob("internacoes_respiratorias_sp_*.csv"))
for arquivo_entrada in arquivos:
    nome_ano = arquivo_entrada.stem.rsplit("_", 1)[-1]
    if not nome_ano.isdigit():
        continue

    ano = int(nome_ano)
    print(f"\nProcessando internações de {ano}: {arquivo_entrada.name}")
    df = pd.read_csv(arquivo_entrada, encoding="utf-8-sig")
    df["DATA_INTERNACAO"] = pd.to_datetime(df["DATA_INTERNACAO"], errors="coerce")
    df = df[
        (df["DATA_INTERNACAO"].dt.year == ano)
        & (df["MUNICIPIO_RESIDENCIA"] == MUNICIPIO_ANALISE)
    ].copy()

    diario = (
        df.assign(DATA=df["DATA_INTERNACAO"].dt.strftime("%Y-%m-%d"))
        .groupby("DATA")
        .size()
        .reset_index(name="INTERNACOES")
        .sort_values("DATA")
    )
    arquivo_saida = PASTA_PROCESSADOS / f"internacoes_diarias_sp_{ano}.csv"
    diario.to_csv(arquivo_saida, index=False, encoding="utf-8-sig")
    print(f"Total de internações: {len(df)}")
    print(f"Range: {diario['DATA'].min()} a {diario['DATA'].max()}")
    print(f"Arquivo salvo: {arquivo_saida}")
    print(f"Shape do DataFrame salvo: {diario.shape}")
