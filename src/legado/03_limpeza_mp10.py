"""Limpa valores inválidos da série diária de MP10 para um ano informado."""

import shutil
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd


PASTA_PROCESSADOS = Path(__file__).resolve().parents[1] / "data" / "processed"
PASTA_BACKUP = PASTA_PROCESSADOS / "backup"
VALORES_INVALIDOS = [44343.75, 44347.50, 44348.625]


def obter_ano(argumentos: list[str]) -> int:
    if len(argumentos) != 1:
        raise ValueError(
            "Uso: python src/03_limpeza_mp10.py ANO "
            "(exemplo: python src/03_limpeza_mp10.py 2022)"
        )
    try:
        ano = int(argumentos[0])
    except ValueError as erro:
        raise ValueError(
            f"Ano inválido: {argumentos[0]!r}. Informe um ano numérico."
        ) from erro
    if not 1900 <= ano <= 2100:
        raise ValueError(f"Ano fora do intervalo permitido: {ano}.")
    return ano


def caminho_backup(arquivo: Path) -> Path:
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = PASTA_BACKUP / (
        f"{arquivo.stem}_pre_limpeza_{instante}{arquivo.suffix}"
    )
    indice = 1
    while destino.exists():
        destino = PASTA_BACKUP / (
            f"{arquivo.stem}_pre_limpeza_{instante}_{indice}{arquivo.suffix}"
        )
        indice += 1
    return destino


def main() -> None:
    try:
        ano = obter_ano(sys.argv[1:])
    except ValueError as erro:
        print(erro)
        raise SystemExit(2) from erro

    arquivo = PASTA_PROCESSADOS / f"mp10_diario_sp_{ano}.csv"
    if not arquivo.is_file():
        print(f"ERRO: arquivo de entrada não encontrado: {arquivo}")
        raise SystemExit(1)

    print(f"Lendo dados diários de MP10 de {ano}: {arquivo}")
    try:
        df = pd.read_csv(arquivo, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        print(f"ERRO ao ler {arquivo}: {type(erro).__name__}: {erro}")
        raise SystemExit(1) from erro

    if "MP10_MEDIO" not in df.columns:
        print(f"ERRO: coluna MP10_MEDIO ausente em {arquivo}.")
        raise SystemExit(1)

    df["MP10_MEDIO"] = pd.to_numeric(df["MP10_MEDIO"], errors="coerce")
    mascara_invalidos = df["MP10_MEDIO"].isin(VALORES_INVALIDOS)
    quantidade_invalidos = int(mascara_invalidos.sum())
    df.loc[mascara_invalidos, "MP10_MEDIO"] = float("nan")

    PASTA_BACKUP.mkdir(parents=True, exist_ok=True)
    backup = caminho_backup(arquivo)
    try:
        shutil.copy2(arquivo, backup)
        df.to_csv(arquivo, index=False, encoding="utf-8-sig")
    except OSError as erro:
        print(f"ERRO ao salvar a limpeza de {arquivo}: {type(erro).__name__}: {erro}")
        raise SystemExit(1) from erro

    print("\n==============================================")
    print("VERIFICAÇÃO DA LIMPEZA")
    print("==============================================")
    print(f"Ano: {ano}")
    print(f"Valores inválidos removidos: {quantidade_invalidos}")
    print(f"Backup original: {backup}")
    print(f"Arquivo sobrescrito: {arquivo}")
    print(f"Shape salvo: {df.shape}")
    if "DATA" in df.columns and not df.empty:
        print(f"Range: {df['DATA'].min()} a {df['DATA'].max()}")
    print(df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()
