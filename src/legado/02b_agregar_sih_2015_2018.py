"""Agrega por dia as internações respiratórias de 2015–2018."""

from datetime import datetime
from pathlib import Path
import shutil

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
ANOS = range(2015, 2019)
MUNICIPIO_ANALISE = "São Paulo"


def ler_arquivo(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def salvar_com_backup(quadro: pd.DataFrame, destino: Path) -> None:
    PASTA_PROCESSADOS.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        pasta_backup = PASTA_PROCESSADOS / "backup"
        pasta_backup.mkdir(parents=True, exist_ok=True)
        instante = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = pasta_backup / f"{destino.stem}_{instante}{destino.suffix}"
        indice = 1
        while backup.exists():
            backup = pasta_backup / (
                f"{destino.stem}_{instante}_{indice}{destino.suffix}"
            )
            indice += 1
        try:
            shutil.copy2(destino, backup)
        except OSError as erro:
            raise OSError(
                f"Backup obrigatório falhou; não sobrescrevi {destino}: {erro}"
            ) from erro
        print(f"Backup da saída anterior: {backup}")
    try:
        quadro.to_csv(destino, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {destino}: {erro}") from erro
    datas = pd.to_datetime(quadro["DATA"], errors="coerce")
    print(
        f"Salvo: {destino} | shape={quadro.shape} | "
        f"range={datas.min()} a {datas.max()}"
    )


def processar_ano(ano: int) -> None:
    entrada = PASTA_PROCESSADOS / f"internacoes_respiratorias_sp_{ano}.csv"
    destino = PASTA_PROCESSADOS / f"internacoes_diarias_sp_{ano}.csv"
    if not entrada.is_file():
        print(f"Aviso: entrada ausente para {ano}; pulando: {entrada}")
        return
    print(f"\nAgregando {ano}: {entrada.name}")
    try:
        dados = ler_arquivo(entrada)
        obrigatorias = {"DATA_INTERNACAO", "MUNICIPIO_RESIDENCIA"}
        ausentes = sorted(obrigatorias - set(dados.columns))
        if ausentes:
            raise ValueError(f"Colunas obrigatórias ausentes: {ausentes}")
        dados["DATA_INTERNACAO"] = pd.to_datetime(
            dados["DATA_INTERNACAO"], errors="coerce"
        )
        dados = dados[
            dados["DATA_INTERNACAO"].dt.year.eq(ano)
            & dados["MUNICIPIO_RESIDENCIA"].astype("string").str.strip().eq(
                MUNICIPIO_ANALISE
            )
        ].copy()
        contagens = dados.groupby(dados["DATA_INTERNACAO"].dt.normalize()).size()
        calendario = pd.date_range(
            start=f"{ano}-01-01", end=f"{ano}-12-31", freq="D"
        )
        diario = (
            contagens.reindex(calendario, fill_value=0)
            .rename("INTERNACOES")
            .rename_axis("DATA")
            .reset_index()
        )
        diario["DATA"] = diario["DATA"].dt.strftime("%Y-%m-%d")
        salvar_com_backup(diario, destino)
        print(f"Total de internações: {int(diario['INTERNACOES'].sum())}")
        print(f"Média diária incluindo dias sem casos: {diario['INTERNACOES'].mean():.3f}")
        print(f"Dias com zero internações: {int(diario['INTERNACOES'].eq(0).sum())}")
    except (
        OSError,
        UnicodeError,
        ValueError,
        KeyError,
        TypeError,
        pd.errors.ParserError,
    ) as erro:
        print(f"ERRO em {entrada.name}: {type(erro).__name__}: {erro}")


def main() -> None:
    for ano in ANOS:
        processar_ano(ano)


if __name__ == "__main__":
    main()
