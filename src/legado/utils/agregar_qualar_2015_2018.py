"""Agrega os arquivos horários QUALAR de 2015–2018 em séries diárias."""

from datetime import datetime
from pathlib import Path
import shutil

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
ENTRADAS = {
    "MP10": PASTA_PROCESSADOS / "qualar_mp10_bruto_2015_2018.csv",
    "MP2.5": PASTA_PROCESSADOS / "qualar_mp25_bruto_2015_2018.csv",
}
SAIDAS = {
    "MP10": PASTA_PROCESSADOS / "mp10_diario_sp_2015_2018.csv",
    "MP2.5": PASTA_PROCESSADOS / "mp25_diario_sp_2015_2018.csv",
}
LIMIAR_HORAS = 18
LIMIAR_PARCIAL = 12


def ler_arquivo(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def agregar(
    quadro: pd.DataFrame, poluente: str
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    obrigatorias = {"DATA", "DATA_HORA", "ESTACAO", "VALOR"}
    ausentes = sorted(obrigatorias - set(quadro.columns))
    if ausentes:
        raise ValueError(f"Colunas obrigatórias ausentes para {poluente}: {ausentes}")

    dados = quadro.copy()
    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados["DATA_HORA"] = pd.to_datetime(dados["DATA_HORA"], errors="coerce")
    dados["VALOR"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    dados["ESTACAO"] = dados["ESTACAO"].astype("string").str.strip()
    dados = dados[
        dados["DATA"].dt.year.between(2015, 2018)
        & dados["DATA_HORA"].notna()
        & dados["ESTACAO"].notna()
        & dados["VALOR"].notna()
    ].copy()

    dados = dados.drop_duplicates(
        subset=["DATA_HORA", "ESTACAO"], keep="last"
    )
    por_estacao = (
        dados.groupby(["DATA", "ESTACAO"], as_index=False)
        .agg(
            MEDIA_ESTACAO=("VALOR", "mean"),
            HORAS_ESTACAO=("DATA_HORA", "nunique"),
        )
    )
    parciais = por_estacao[
        por_estacao["HORAS_ESTACAO"].between(
            LIMIAR_PARCIAL + 1, LIMIAR_HORAS - 1
        )
    ].copy()
    excluidas = int((por_estacao["HORAS_ESTACAO"] < LIMIAR_HORAS).sum())
    validos = por_estacao[por_estacao["HORAS_ESTACAO"] >= LIMIAR_HORAS].copy()
    if validos.empty:
        diario = pd.DataFrame(
            columns=[
                "DATA",
                f"{poluente.replace('.', '')}_MEDIO",
                "HORAS_VALIDAS",
                "ESTACOES_DISPONIVEIS",
            ]
        )
    else:
        diario = (
            validos.groupby("DATA", as_index=False)
            .agg(
                MEDIA=("MEDIA_ESTACAO", "mean"),
                HORAS_VALIDAS=("HORAS_ESTACAO", "mean"),
                ESTACOES_DISPONIVEIS=("ESTACAO", "nunique"),
            )
            .rename(columns={"MEDIA": f"{poluente.replace('.', '')}_MEDIO"})
            .sort_values("DATA")
            .reset_index(drop=True)
        )
        diario["HORAS_VALIDAS"] = diario["HORAS_VALIDAS"].round(2)
    return diario, parciais, excluidas


def fazer_backup(caminho: Path) -> Path:
    pasta_backup = PASTA_PROCESSADOS / "backup"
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
    print(f"Backup da saída anterior: {backup}")
    return backup


def salvar(quadro: pd.DataFrame, destino: Path) -> None:
    PASTA_PROCESSADOS.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        fazer_backup(destino)
    saida = quadro.copy()
    if not saida.empty:
        saida["DATA"] = pd.to_datetime(saida["DATA"]).dt.strftime("%Y-%m-%d")
    try:
        saida.to_csv(destino, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {destino}: {erro}") from erro
    datas = pd.to_datetime(saida["DATA"], errors="coerce")
    print(
        f"Salvo: {destino} | shape={saida.shape} | "
        f"range={datas.min()} a {datas.max()}"
    )


def main() -> None:
    for poluente, entrada in ENTRADAS.items():
        print(f"\nAgregando {poluente}: {entrada}")
        if not entrada.is_file():
            print(f"ERRO: arquivo ausente, pulando {poluente}: {entrada}")
            continue
        try:
            bruto = ler_arquivo(entrada)
            diario, parciais, excluidas = agregar(bruto, poluente)
            destino = SAIDAS[poluente]
            salvar(diario, destino)
        except (
            OSError,
            UnicodeError,
            ValueError,
            KeyError,
            TypeError,
            pd.errors.ParserError,
        ) as erro:
            print(f"ERRO em {poluente}: {type(erro).__name__}: {erro}")
            continue

        anos = (
            pd.to_datetime(diario["DATA"], errors="coerce")
            .dt.year.value_counts()
            .sort_index()
            .to_dict()
        )
        print(f"Dias válidos por ano: {anos}")
        print(f"Estações que contribuíram: {sorted(bruto.ESTACAO.dropna().unique())}")
        media_estacoes = (
            diario["ESTACOES_DISPONIVEIS"].mean()
            if not diario.empty
            else float("nan")
        )
        print(f"Média de estações por dia: {media_estacoes:.2f}")
        print(
            f"Station-days parciais (13–17 horas, excluídos): {len(parciais)}"
        )
        print(
            "Station-days excluídos por menos de 18 horas: "
            f"{excluidas}"
        )


if __name__ == "__main__":
    main()
