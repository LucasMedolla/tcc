"""Agrega medições horárias QUALAR por estação e depois por dia em São Paulo."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
ARQUIVO_ENTRADA = ROOT / "data" / "processed" / "qualar_mp10_bruto_2021_2024.csv"
ARQUIVO_SAIDA = ROOT / "data" / "processed" / "mp10_diario_sp_2021_2024.csv"
HORAS_MINIMAS = 18
HORAS_PARCIAIS_MIN = 13


def ler_bruto() -> pd.DataFrame:
    try:
        return pd.read_csv(ARQUIVO_ENTRADA, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {ARQUIVO_ENTRADA}: {erro}") from erro


def salvar_resultado(novos: pd.DataFrame) -> pd.DataFrame:
    resultado = novos.copy()
    resultado["DATA"] = pd.to_datetime(resultado["DATA"], errors="coerce")
    resultado = resultado[resultado["DATA"].notna()]
    resultado = resultado.drop_duplicates(subset=["DATA"], keep="last")
    resultado = resultado.sort_values("DATA").reset_index(drop=True)
    resultado["DATA"] = resultado["DATA"].dt.strftime("%Y-%m-%d")
    try:
        ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        resultado.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {ARQUIVO_SAIDA}: {erro}") from erro
    return resultado


def agregar(dados: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    obrigatorias = {"DATA_HORA", "ESTACAO", "VALOR"}
    ausentes = obrigatorias - set(dados.columns)
    if ausentes:
        raise ValueError(f"Colunas ausentes no CSV bruto: {sorted(ausentes)}")

    dados["DATA_HORA"] = pd.to_datetime(dados["DATA_HORA"], errors="coerce")
    if "DATA" in dados.columns:
        dados["DATA_DIA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    else:
        dados["DATA_DIA"] = dados["DATA_HORA"].dt.normalize()
    dados["VALOR"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    dados = dados[
        dados["DATA_DIA"].dt.year.between(2021, 2024)
        & dados["ESTACAO"].notna()
    ].copy()
    dados = dados.drop_duplicates(
        subset=["DATA_HORA", "ESTACAO"], keep="last"
    )

    por_estacao = (
        dados.groupby(["DATA_DIA", "ESTACAO"], as_index=False)
        .agg(
            HORAS_VALIDAS=("VALOR", "count"),
            MP10_ESTACAO=("VALOR", "mean"),
        )
    )
    por_estacao["STATUS_DIA"] = "EXCLUIDO"
    por_estacao.loc[
        por_estacao["HORAS_VALIDAS"].between(HORAS_PARCIAIS_MIN, HORAS_MINIMAS - 1),
        "STATUS_DIA",
    ] = "PARCIAL"
    por_estacao.loc[
        por_estacao["HORAS_VALIDAS"] >= HORAS_MINIMAS, "STATUS_DIA"
    ] = "VALIDO"

    validos = por_estacao[por_estacao["STATUS_DIA"] == "VALIDO"]
    diario = (
        validos.groupby("DATA_DIA", as_index=False)
        .agg(
            MP10_MEDIO=("MP10_ESTACAO", "mean"),
            HORAS_VALIDAS=("HORAS_VALIDAS", "mean"),
            ESTACOES_DISPONIVEIS=("ESTACAO", "nunique"),
        )
        .rename(columns={"DATA_DIA": "DATA"})
    )
    diario["HORAS_VALIDAS"] = diario["HORAS_VALIDAS"].round(1)
    return diario, por_estacao


def main() -> None:
    dados = ler_bruto()
    diario, por_estacao = agregar(dados)
    resultado = salvar_resultado(diario)

    anos_presentes = sorted(set(dados["DATA_HORA"].dt.year.dropna().astype(int)))
    print(f"Registros horários lidos: {len(dados)}")
    print(f"CSV diário salvo: {ARQUIVO_SAIDA} | shape={resultado.shape}")
    print(f"Range de datas diárias: {resultado['DATA'].min() if not resultado.empty else 'sem dias válidos'} a {resultado['DATA'].max() if not resultado.empty else 'sem dias válidos'}")
    print(f"Estações que contribuíram: {', '.join(sorted(por_estacao.loc[por_estacao['STATUS_DIA'] == 'VALIDO', 'ESTACAO'].unique())) or 'nenhuma'}")

    print("Dias válidos por ano:")
    if resultado.empty:
        print("  nenhum")
    else:
        datas = pd.to_datetime(resultado["DATA"])
        print(datas.dt.year.value_counts().sort_index().to_string())
    print(
        "Relatorio por ano (valido=estacao/dia >=18h; "
        "parcial=13-17h; excluido=<18h):"
    )
    por_estacao["ANO"] = por_estacao["DATA_DIA"].dt.year
    for ano in (2021, 2022, 2023, 2024):
        ano_estacoes = por_estacao[por_estacao["ANO"] == ano]
        ano_diario = resultado[
            pd.to_datetime(resultado["DATA"], errors="coerce").dt.year == ano
        ]
        datas_com_observacoes = ano_estacoes.groupby("DATA_DIA")["STATUS_DIA"].apply(
            lambda status: (status == "VALIDO").any()
        )
        dias_sem_estacao_valida = int((~datas_com_observacoes).sum())
        print(
            f"  {ano}: dias válidos={len(ano_diario)}, "
            f"dias sem estação válida (<18h)="
            f"{dias_sem_estacao_valida}, "
            f"estações/dias excluídos (<18h)="
            f"{(ano_estacoes['STATUS_DIA'] == 'EXCLUIDO').sum()}, "
            f"parciais (13–17h)="
            f"{(ano_estacoes['STATUS_DIA'] == 'PARCIAL').sum()}"
        )
    if not resultado.empty:
        print(
            f"Média de estações por dia: "
            f"{resultado['ESTACOES_DISPONIVEIS'].mean():.2f}"
        )
        print(f"Média diária de MP10: {resultado['MP10_MEDIO'].mean():.3f}")
    dias_2021 = (
        pd.to_datetime(resultado["DATA"], errors="coerce").dt.year.eq(2021).sum()
        if not resultado.empty
        else 0
    )
    if dias_2021 < 350:
        print(
            f"AVISO: QUALAR 2021 gerou {dias_2021} dias válidos; "
            "a referência esperada era de aproximadamente 350 dias."
        )
    print(f"Anos encontrados no bruto: {anos_presentes}")


if __name__ == "__main__":
    main()
