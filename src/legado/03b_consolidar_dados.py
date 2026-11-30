"""Consolida as entradas prioritárias de MP10 e internações anuais."""

from datetime import datetime
from pathlib import Path
import shutil

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PASTA_PROCESSADOS = ROOT / "data" / "processed"
ARQUIVO_MP10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo.csv"
ARQUIVO_INTERNACOES = PASTA_PROCESSADOS / "internacoes_diarias_sp_completo.csv"
ARQUIVO_MP10_NOVO = PASTA_PROCESSADOS / "mp10_diario_sp_2021_2024.csv"
PASTA_BACKUP = PASTA_PROCESSADOS / "backup"


def ler_arquivo(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def reunir_arquivos_mp10() -> list[Path]:
    if ARQUIVO_MP10_NOVO.is_file():
        print(
            "Prioridade 1: será usado somente mp10_diario_sp_2021_2024.csv. "
            "A série 2022-2024 e o consolidado existente não serão lidos."
        )
        return [ARQUIVO_MP10_NOVO]

    arquivos = [
        PASTA_PROCESSADOS / f"mp10_diario_sp_{ano}.csv"
        for ano in range(2021, 2025)
    ]
    encontrados = [arquivo for arquivo in arquivos if arquivo.is_file()]
    if encontrados:
        print(
            "Prioridade 2: série QUALAR consolidada ausente; usando somente "
            "os arquivos anuais encontrados."
        )
        for arquivo in arquivos:
            if not arquivo.is_file():
                print(f"Aviso: {arquivo.name} ausente; será pulado.")
        return encontrados
    raise FileNotFoundError(
        "Nenhuma entrada MP10 encontrada: nem mp10_diario_sp_2021_2024.csv "
        "nem os arquivos anuais de 2021 a 2024."
    )


def reunir_arquivos_internacoes() -> list[Path]:
    arquivos = []
    for ano in range(2021, 2024):
        caminho = PASTA_PROCESSADOS / f"internacoes_diarias_sp_{ano}.csv"
        if caminho.exists():
            arquivos.append(caminho)
        else:
            print(f"Aviso: {caminho.name} não existe; será pulado.")
    return arquivos


def consolidar(
    arquivos: list[Path],
    destino: Path,
    nome_data: str = "DATA",
) -> pd.DataFrame | None:
    partes = []
    for numero, caminho in enumerate(arquivos, start=1):
        print(f"Lendo {numero}/{len(arquivos)}: {caminho.name}")
        try:
            parte = ler_arquivo(caminho)
            if nome_data not in parte.columns:
                raise ValueError(f"Coluna {nome_data} não encontrada.")
            parte[nome_data] = pd.to_datetime(parte[nome_data], errors="coerce")
            parte = parte[parte[nome_data].notna()].copy()
            if "ESTACAO" in parte.columns:
                parte = parte[
                    parte["ESTACAO"].astype("string").str.casefold().isin(
                        {"são paulo", "sao paulo"}
                    )
                ].copy()
            partes.append(parte)
            print(f"  OK: {len(parte)} linhas.")
        except (
            OSError,
            UnicodeError,
            pd.errors.ParserError,
            ValueError,
            KeyError,
            TypeError,
        ) as erro:
            print(f"  ERRO, arquivo ignorado: {type(erro).__name__}: {erro}")

    if not partes:
        print(f"Aviso: nenhuma entrada válida para {destino.name}; arquivo não alterado.")
        return None
    resultado = pd.concat(partes, ignore_index=True, sort=False)
    if resultado.empty:
        print(f"Aviso: entradas vazias para {destino.name}; arquivo não alterado.")
        return None
    resultado[nome_data] = resultado[nome_data].dt.normalize()
    resultado = resultado.drop_duplicates(subset=[nome_data], keep="first")
    resultado = resultado.sort_values(nome_data).reset_index(drop=True)
    resultado[nome_data] = resultado[nome_data].dt.strftime("%Y-%m-%d")
    print(
        f"Range: {resultado[nome_data].min()} a {resultado[nome_data].max()} | "
        f"dias únicos: {resultado[nome_data].nunique()}"
    )
    return resultado


def fazer_backup(arquivo: Path) -> Path | None:
    if not arquivo.exists():
        print(f"Saída anterior ausente; backup não necessário: {arquivo.name}")
        return None
    PASTA_BACKUP.mkdir(parents=True, exist_ok=True)
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = PASTA_BACKUP / f"{arquivo.stem}_{instante}{arquivo.suffix}"
    indice = 1
    while destino.exists():
        destino = PASTA_BACKUP / (
            f"{arquivo.stem}_{instante}_{indice}{arquivo.suffix}"
        )
        indice += 1
    try:
        shutil.copy2(arquivo, destino)
    except OSError as erro:
        raise OSError(
            f"Backup obrigatório não pôde ser criado; {arquivo.name} "
            f"não será sobrescrito: {erro}"
        ) from erro
    print(f"Backup criado: {destino}")
    return destino


def main() -> None:
    arquivos_mp10 = reunir_arquivos_mp10()
    arquivos_internacoes = reunir_arquivos_internacoes()
    print(f"MP10 encontrados ({len(arquivos_mp10)}): {[p.name for p in arquivos_mp10]}")
    print(
        f"Internações encontradas ({len(arquivos_internacoes)}): "
        f"{[p.name for p in arquivos_internacoes]}"
    )
    resultado_mp10 = consolidar(arquivos_mp10, ARQUIVO_MP10)
    if resultado_mp10 is None:
        raise RuntimeError("Consolidação MP10 não gerou dados; saída não foi alterada.")
    resultado_internacoes = consolidar(
        arquivos_internacoes, ARQUIVO_INTERNACOES
    )
    if resultado_internacoes is None:
        raise RuntimeError(
            "Consolidação das internações não gerou dados; saída não foi alterada."
        )

    fazer_backup(ARQUIVO_MP10)
    fazer_backup(ARQUIVO_INTERNACOES)
    ARQUIVO_MP10.parent.mkdir(parents=True, exist_ok=True)
    resultado_mp10.to_csv(ARQUIVO_MP10, index=False, encoding="utf-8-sig")
    ARQUIVO_INTERNACOES.parent.mkdir(parents=True, exist_ok=True)
    resultado_internacoes.to_csv(
        ARQUIVO_INTERNACOES, index=False, encoding="utf-8-sig"
    )

    datas_mp10 = pd.to_datetime(resultado_mp10["DATA"], errors="coerce")
    anos_mp10 = datas_mp10.dt.year
    if not set(range(2021, 2025)).issubset(set(anos_mp10.dropna().unique())):
        print(f"Aviso: anos MP10 encontrados: {sorted(anos_mp10.dropna().unique())}.")
    print(
        f"Salvo: {ARQUIVO_MP10} | shape={resultado_mp10.shape} | "
        f"range={resultado_mp10['DATA'].min()} a {resultado_mp10['DATA'].max()}"
    )
    anos_mp10 = datas_mp10.dt.year
    print(f"Dias MP10 por ano: {anos_mp10.value_counts().sort_index().to_dict()}")
    print(f"Total MP10: {len(resultado_mp10)} dias (referência aproximada: 1.364).")

    print(
        f"Salvo: {ARQUIVO_INTERNACOES} | shape={resultado_internacoes.shape} | "
        f"range={resultado_internacoes['DATA'].min()} a "
        f"{resultado_internacoes['DATA'].max()}"
    )


if __name__ == "__main__":
    main()
