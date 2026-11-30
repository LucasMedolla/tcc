"""Compara scripts do projeto atual com cópias de um projeto antigo."""

import difflib
import sys
from datetime import datetime
from pathlib import Path


RAIZ_ATUAL = Path(__file__).resolve().parents[2]
RAIZ_ANTIGA_PADRAO = RAIZ_ATUAL.parent / "TCC"
NOMES_SCRIPTS = (
    "01_coleta_cetesb.py",
    "02_coleta_sih.py",
    "02b_agregar_sih_diario.py",
    "03_limpeza_mp10.py",
    "03b_consolidar_dados.py",
)


def ler_texto(caminho: Path) -> str:
    """Lê um script tentando primeiro UTF-8 e depois Latin-1."""
    try:
        return caminho.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return caminho.read_text(encoding="latin1")


def data_modificacao(caminho: Path) -> str:
    try:
        return datetime.fromtimestamp(caminho.stat().st_mtime).isoformat(
            sep=" ", timespec="seconds"
        )
    except OSError as erro:
        return f"indisponível ({erro})"


def comparar(raiz_antiga: Path) -> None:
    pasta_atual = RAIZ_ATUAL / "src"
    pasta_antiga = raiz_antiga / "src"
    print(f"Projeto atual: {RAIZ_ATUAL}")
    print(f"Projeto antigo: {raiz_antiga}")
    print("Datas de modificação são metadados do sistema de arquivos,")
    print("não uma garantia isolada de que o código está funcionalmente atualizado.")

    for nome in NOMES_SCRIPTS:
        atual = pasta_atual / nome
        antigo = pasta_antiga / nome
        print(f"\n{'=' * 88}\nARQUIVO: {nome}")

        existe_atual = atual.is_file()
        existe_antigo = antigo.is_file()
        print(f"Atual:  {'encontrado' if existe_atual else 'ausente'} - {atual}")
        print(f"Antigo: {'encontrado' if existe_antigo else 'ausente'} - {antigo}")

        if existe_atual:
            print(f"Modificado (atual):  {data_modificacao(atual)}")
        if existe_antigo:
            print(f"Modificado (antigo): {data_modificacao(antigo)}")

        if not existe_atual and not existe_antigo:
            print("Recomendação: localizar os arquivos antes de decidir qual manter.")
            continue
        if not existe_atual:
            print("Recomendação: manter a cópia antiga como referência;")
            print("o script ainda precisa ser integrado ao projeto atual.")
            continue
        if not existe_antigo:
            print("Recomendação: manter a versão atual; nenhuma cópia antiga encontrada.")
            continue

        try:
            texto_atual = ler_texto(atual)
            texto_antigo = ler_texto(antigo)
        except (OSError, UnicodeError) as erro:
            print(f"ERRO ao ler o par de arquivos: {type(erro).__name__}: {erro}")
            print("Recomendação: revisar manualmente; diff não foi gerado.")
            continue

        if texto_atual == texto_antigo:
            print("Diff: arquivos idênticos.")
        else:
            print("Diff textual (versão antiga -> versão atual):")
            diff = difflib.unified_diff(
                texto_antigo.splitlines(),
                texto_atual.splitlines(),
                fromfile=str(antigo),
                tofile=str(atual),
                lineterm="",
            )
            print("\n".join(diff))

        try:
            diferenca_tempo = atual.stat().st_mtime - antigo.stat().st_mtime
        except OSError as erro:
            print(f"Recomendação: comparação temporal indisponível ({erro}).")
            continue

        if diferenca_tempo > 0:
            mais_recente = "atual"
            recomendar = "manter a versão atual como principal"
        elif diferenca_tempo < 0:
            mais_recente = "antiga"
            recomendar = (
                "revisar as mudanças da versão antiga antes de manter; "
                "não sobrescrever automaticamente"
            )
        else:
            mais_recente = "empate (mesmo horário)"
            recomendar = "manter a versão do projeto atual como principal"
        print(f"Versão mais recente pelo horário do arquivo: {mais_recente}.")
        print(f"Recomendação: {recomendar}.")


def main() -> None:
    raiz_antiga = (
        Path(sys.argv[1]).expanduser().resolve()
        if len(sys.argv) > 1
        else RAIZ_ANTIGA_PADRAO
    )
    if len(sys.argv) > 2:
        print("Uso: python src/utils/comparar_scripts.py [PASTA_PROJETO_ANTIGO]")
        raise SystemExit(2)
    if not raiz_antiga.is_dir():
        print(f"ERRO: pasta do projeto antigo não encontrada: {raiz_antiga}")
        raise SystemExit(1)
    comparar(raiz_antiga)


if __name__ == "__main__":
    main()
