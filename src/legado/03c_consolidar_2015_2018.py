"""Consolida séries diárias de qualidade do ar e SIH para 2015–2018."""

from datetime import datetime
from pathlib import Path
import shutil

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
ANOS = range(2015, 2019)
ENTRADAS = {
    "mp10": [
        PASTA_PROCESSADOS / "mp10_diario_sp_2015_2018.csv",
    ],
    "mp25": [
        PASTA_PROCESSADOS / "mp25_diario_sp_2015_2018.csv",
    ],
    "internacoes": [
        PASTA_PROCESSADOS / f"internacoes_diarias_sp_{ano}.csv"
        for ano in ANOS
    ],
}
SAIDAS = {
    "mp10": PASTA_PROCESSADOS / "mp10_diario_sp_completo_2015_2018.csv",
    "mp25": PASTA_PROCESSADOS / "mp25_diario_sp_completo_2015_2018.csv",
    "internacoes": PASTA_PROCESSADOS
    / "internacoes_diarias_sp_completo_2015_2018.csv",
}


def ler_csv(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def carregar_entradas(chave: str) -> pd.DataFrame:
    partes = []
    for caminho in ENTRADAS[chave]:
        if not caminho.is_file():
            print(f"Aviso: entrada ausente, pulando: {caminho}")
            continue
        try:
            parte = ler_csv(caminho)
            if "DATA" not in parte.columns:
                raise ValueError(f"Coluna DATA ausente em {caminho.name}.")
            parte["DATA"] = pd.to_datetime(parte["DATA"], errors="coerce")
            parte = parte[parte["DATA"].notna()].copy()
            if chave == "internacoes":
                obrigatorias = {"INTERNACOES"}
            elif chave == "mp10":
                obrigatorias = {"MP10_MEDIO"}
            else:
                obrigatorias = {"MP25_MEDIO"}
            ausentes = sorted(obrigatorias - set(parte.columns))
            if ausentes:
                raise ValueError(
                    f"Colunas obrigatórias ausentes em {caminho.name}: {ausentes}"
                )
            partes.append(parte)
            print(f"Entrada {caminho.name}: shape={parte.shape}")
        except (
            OSError,
            UnicodeError,
            ValueError,
            KeyError,
            TypeError,
            pd.errors.ParserError,
        ) as erro:
            print(f"ERRO, entrada ignorada {caminho.name}: {type(erro).__name__}: {erro}")

    if not partes:
        raise FileNotFoundError(f"Nenhuma entrada válida para {chave}.")
    resultado = pd.concat(partes, ignore_index=True, sort=False)
    resultado["DATA"] = resultado["DATA"].dt.normalize()
    resultado = resultado.drop_duplicates("DATA", keep="first")
    return resultado.sort_values("DATA").reset_index(drop=True)


def fazer_backup(arquivo: Path) -> Path | None:
    if not arquivo.exists():
        return None
    pasta = PASTA_PROCESSADOS / "backup"
    pasta.mkdir(parents=True, exist_ok=True)
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = pasta / f"{arquivo.stem}_{instante}{arquivo.suffix}"
    indice = 1
    while destino.exists():
        destino = pasta / f"{arquivo.stem}_{instante}_{indice}{arquivo.suffix}"
        indice += 1
    try:
        shutil.copy2(arquivo, destino)
    except OSError as erro:
        raise OSError(
            f"Backup obrigatório falhou; não sobrescrevi {arquivo}: {erro}"
        ) from erro
    print(f"Backup criado: {destino}")
    return destino


def salvar(chave: str, quadro: pd.DataFrame) -> None:
    destino = SAIDAS[chave]
    fazer_backup(destino)
    saida = quadro.copy()
    saida["DATA"] = pd.to_datetime(saida["DATA"]).dt.strftime("%Y-%m-%d")
    try:
        saida.to_csv(destino, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {destino}: {erro}") from erro

    datas = pd.to_datetime(saida["DATA"], errors="coerce")
    anos = datas.dt.year.value_counts().sort_index().to_dict()
    print(
        f"Consolidado salvo: {destino} | shape={saida.shape} | "
        f"range={datas.min()} a {datas.max()} | dias por ano={anos}"
    )


def main() -> None:
    resultados = {}
    for chave in ("mp10", "mp25", "internacoes"):
        print(f"\nConsolidando {chave}:")
        resultados[chave] = carregar_entradas(chave)
    for chave, quadro in resultados.items():
        salvar(chave, quadro)


if __name__ == "__main__":
    main()
