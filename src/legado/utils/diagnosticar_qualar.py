"""Inspeciona os arquivos XLSX exportados do QUALAR sem transformá-los."""

from datetime import time
from pathlib import Path
import re
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PASTA_ENTRADA = ROOT / "data" / "raw" / "qualar"
ARQUIVO_DIAGNOSTICO = PASTA_ENTRADA / "diagnostico.txt"
PADRAO_HORA = re.compile(r"^(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
TERMOS_IDENTIFICADORES = {
    "data": {"data", "date", "datahora", "datetime"},
    "hora": {"hora", "horario", "time", "hour"},
    "estacao": {"estacao", "nomeestacao", "station"},
    "parametro": {"parametro", "nomeparametro", "poluente", "parameter"},
    "medida": {"media", "mediahoraria", "concentracao", "valor"},
    "unidade": {"unidade", "unidadedemedida", "unit"},
}


def texto_normalizado(valor: object) -> str:
    if pd.isna(valor):
        return ""
    texto = unicodedata.normalize("NFKD", str(valor).strip().lower())
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return re.sub(r"[^a-z0-9]", "", texto)


def eh_coluna_hora(valor: object) -> bool:
    if isinstance(valor, time):
        return valor.minute == 0 and valor.second == 0
    texto = str(valor).strip()
    return bool(PADRAO_HORA.fullmatch(texto))


def formatar_valor(valor: object) -> str:
    if pd.isna(valor):
        return "NaN"
    return repr(valor)


def detectar_cabecalho(
    quadro: pd.DataFrame,
) -> tuple[int | None, int, int, set[str]]:
    melhor_indice = None
    melhor_pontuacao = 0
    melhor_horas = 0
    melhores_identificadores: set[str] = set()
    for indice, linha in quadro.iterrows():
        horas = sum(eh_coluna_hora(valor) for valor in linha)
        identificadores = set()
        for valor in linha:
            nome = texto_normalizado(valor)
            for categoria, aliases in TERMOS_IDENTIFICADORES.items():
                if nome in aliases or any(alias in nome for alias in aliases):
                    identificadores.add(categoria)
        pontuacao = horas * 2 + len(identificadores)
        if (pontuacao, horas) > (melhor_pontuacao, melhor_horas):
            melhor_indice = int(indice)
            melhor_pontuacao = pontuacao
            melhor_horas = horas
            melhores_identificadores = identificadores
    return melhor_indice, melhor_horas, melhor_pontuacao, melhores_identificadores


def diagnosticar_arquivo(arquivo: Path) -> list[str]:
    linhas = [f"ARQUIVO: {arquivo.name}"]
    try:
        primeiras_linhas = pd.read_excel(arquivo, header=None, nrows=20)
        quadro = pd.read_excel(arquivo, header=None)
    except Exception as erro:
        linhas.append(f"ERRO ao ler arquivo: {type(erro).__name__}: {erro}")
        return linhas + [""]

    linhas.append(f"Dimensões da planilha lida: {quadro.shape[0]} linhas x {quadro.shape[1]} colunas")
    linhas.append("Primeiras 20 linhas (índice e conteúdo):")
    if primeiras_linhas.empty:
        linhas.append("  Planilha vazia.")
    else:
        for indice, linha in primeiras_linhas.iterrows():
            conteudo = " | ".join(formatar_valor(valor) for valor in linha)
            linhas.append(f"  [{indice}] {conteudo}")

    indice, quantidade_horas, pontuacao, identificadores = detectar_cabecalho(
        primeiras_linhas
    )
    if indice is None:
        linhas.append(
            "Cabeçalho real: não detectado automaticamente "
            f"(maior quantidade de colunas-hora encontrada: {quantidade_horas}; "
            f"identificadores reconhecidos: {sorted(identificadores)})."
        )
    else:
        if quantidade_horas >= 2:
            formato = "wide (colunas de hora)"
        elif {"data", "hora", "estacao", "medida"} <= identificadores:
            formato = "tabular/long (data, hora, estação e medida em colunas próprias)"
        else:
            formato = "tabular (colunas identificadoras reconhecidas)"
        linhas.append(f"Cabeçalho real: linha de índice {indice} ({formato}).")
        linhas.append(
            f"Campos reconhecidos: {', '.join(sorted(identificadores))}; "
            f"colunas-hora identificadas: {quantidade_horas}; pontuação={pontuacao}."
        )
        linhas.append(
            "Rótulos da linha: "
            + " | ".join(formatar_valor(valor) for valor in quadro.iloc[indice])
        )
    linhas.append("")
    return linhas


def main() -> None:
    if not PASTA_ENTRADA.is_dir():
        raise FileNotFoundError(f"Pasta não encontrada: {PASTA_ENTRADA}")

    arquivos = sorted(
        arquivo
        for arquivo in PASTA_ENTRADA.iterdir()
        if arquivo.is_file() and arquivo.suffix.lower() in {".xlsx", ".xls"}
        and arquivo.name.lower() != ARQUIVO_DIAGNOSTICO.name.lower()
    )
    relatorio = [
        "DIAGNÓSTICO DOS ARQUIVOS QUALAR",
        f"Pasta: {PASTA_ENTRADA}",
        f"Arquivos Excel encontrados: {len(arquivos)}",
        "",
    ]
    if not arquivos:
        relatorio.append("Nenhum arquivo .xlsx ou .xls encontrado.")

    for numero, arquivo in enumerate(arquivos, start=1):
        print(f"Inspecionando arquivo {numero}/{len(arquivos)}: {arquivo.name}")
        try:
            relatorio.extend(diagnosticar_arquivo(arquivo))
        except Exception as erro:
            relatorio.extend(
                [
                    f"ARQUIVO: {arquivo.name}",
                    f"ERRO inesperado no diagnóstico: {type(erro).__name__}: {erro}",
                    "",
                ]
            )

    texto = "\n".join(relatorio)
    try:
        ARQUIVO_DIAGNOSTICO.write_text(texto, encoding="utf-8")
    except OSError as erro:
        raise OSError(
            f"Não foi possível salvar o diagnóstico em "
            f"{ARQUIVO_DIAGNOSTICO}: {erro}"
        ) from erro
    print(texto)
    print(f"Relatório salvo em: {ARQUIVO_DIAGNOSTICO}")


if __name__ == "__main__":
    main()
