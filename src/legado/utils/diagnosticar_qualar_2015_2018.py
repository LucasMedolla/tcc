"""Diagnostica os XLSX QUALAR baixados para o escopo de 2015 a 2018."""

import re
import unicodedata
from pathlib import Path

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_ENTRADA = RAIZ_PROJETO / "data" / "raw" / "qualar_2015_2018"
ESTACOES = {
    "congonhas": "Congonhas",
    "grajau": "Grajaú",
    "pinheiros": "Pinheiros",
    "itaimpaulista": "Itaim Paulista",
    "marginaltiete": "Marginal Tietê",
}
POLUENTES = {
    "mp10": "MP10",
    "mp25": "MP2.5",
}
ARQUIVOS_ESPERADOS = 5 * 4 * 2
ARQUIVOS_FALTANTES_CONHECIDOS = (
    ("pinheiros_mp10_2016.xlsx", ("MP10", "Pinheiros", 2016)),
    ("pinheiros_mp2.5_2016.xlsx", ("MP2.5", "Pinheiros", 2016)),
)
COLUNAS_QUALAR_ESPERADAS = {
    "tipoderede",
    "tipodemonitoramento",
    "tipo",
    "data",
    "hora",
    "codigoestacao",
    "nomeestacao",
    "nomeparametro",
    "unidadedemedida",
    "mediahoraria",
    "mediamovel",
    "valido",
    "dtamostragem",
    "dtinstalacao",
    "dtretirada",
    "concentracao",
    "taxa",
}


def normalizar(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor)).lower()
    texto = "".join(
        caractere for caractere in texto if not unicodedata.combining(caractere)
    )
    return re.sub(r"[^a-z0-9]", "", texto)


def identificar_nome(arquivo: Path) -> dict[str, object]:
    nome = arquivo.stem
    normalizado = normalizar(nome)
    ano_encontrado = re.search(r"20(?:15|16|17|18)", nome)
    poluente_encontrado = re.search(r"mp\s*2[._-]?\s*5|mp\s*10", nome, re.I)
    ano = int(ano_encontrado.group()) if ano_encontrado else None
    poluente = None
    if poluente_encontrado:
        token_poluente = normalizar(poluente_encontrado.group())
        poluente = "MP2.5" if "2" in token_poluente else "MP10"
    estacao = next(
        (
            nome_estacao
            for chave, nome_estacao in ESTACOES.items()
            if chave in normalizado
        ),
        None,
    )
    formato = (
        "poluente-estacao-ano"
        if re.search(r"^mp(?:10|2[._-]?5)[-_]", nome, re.I)
        else "estacao-poluente-ano"
        if re.search(r"^(?:pinheiros|itaimpaulista|marginal[_-]?tiete)[-_]", nome, re.I)
        else "não reconhecido automaticamente"
    )
    return {
        "ano": ano,
        "estacao": estacao,
        "poluente": poluente,
        "formato": formato,
    }


def nome_convencional(poluente: str, estacao: str, ano: int) -> str:
    chave_estacao = normalizar(estacao)
    chave_poluente = "mp2.5" if poluente == "MP2.5" else "mp10"
    return f"{chave_poluente}-{chave_estacao}-{ano}.xlsx"


def relatar_arquivo(arquivo: Path) -> tuple[tuple[str, ...] | None, bool]:
    identidade = identificar_nome(arquivo)
    print(f"\n{'=' * 78}")
    print(f"Arquivo: {arquivo.name}")
    print(
        "Identificação pelo nome: "
        f"ano={identidade['ano']}, estação={identidade['estacao']}, "
        f"poluente={identidade['poluente']}, formato={identidade['formato']}"
    )
    try:
        quadro = pd.read_excel(arquivo)
    except (
        OSError,
        ValueError,
        ImportError,
        KeyError,
        IndexError,
        pd.errors.ParserError,
    ) as erro:
        print(f"ERRO ao ler: {type(erro).__name__}: {erro}")
        return None, False

    colunas = tuple(map(str, quadro.columns))
    print(f"Shape: {quadro.shape}")
    print(f"Colunas ({len(colunas)}): {list(colunas)}")
    print("Primeiras 3 linhas:")
    if quadro.empty:
        print("  (arquivo sem linhas de dados)")
    else:
        print(quadro.head(3).to_string(index=False, max_cols=None))

    colunas_normalizadas = {normalizar(coluna) for coluna in quadro.columns}
    faltantes = sorted(COLUNAS_QUALAR_ESPERADAS - colunas_normalizadas)
    extras = sorted(colunas_normalizadas - COLUNAS_QUALAR_ESPERADAS)
    extras_indice_excel = [extra for extra in extras if extra.startswith("unnamed")]
    extras_desconhecidas = sorted(set(extras) - set(extras_indice_excel))
    formato_esperado = not faltantes and not extras_desconhecidas
    if formato_esperado:
        print("Formato de colunas: compatível com o conjunto QUALAR esperado.")
        if extras_indice_excel:
            print(
                "Nota: coluna de índice exportada pelo Excel detectada: "
                f"{extras_indice_excel}"
            )
    else:
        print(
            "AVISO: formato de colunas diferente. "
            f"Ausentes={faltantes}; extras={extras_desconhecidas}"
        )
    return colunas, formato_esperado


def main() -> None:
    print("DIAGNÓSTICO QUALAR — ESCOPO 2015–2018")
    print(f"Pasta de entrada: {PASTA_ENTRADA}")
    if not PASTA_ENTRADA.is_dir():
        raise FileNotFoundError(f"Pasta não encontrada: {PASTA_ENTRADA}")

    arquivos = sorted(
        arquivo
        for arquivo in PASTA_ENTRADA.rglob("*")
        if arquivo.is_file() and arquivo.suffix.lower() == ".xlsx"
        and not arquivo.name.startswith("~$")
    )
    print(f"\nTotal de XLSX encontrados: {len(arquivos)}")
    print(f"Total esperado conforme o escopo: {ARQUIVOS_ESPERADOS}")
    print("\nLista de arquivos:")
    for arquivo in arquivos:
        print(f"  {arquivo.relative_to(PASTA_ENTRADA)}")

    formatos_nomes: dict[str, int] = {}
    identificados: set[tuple[str, str, int]] = set()
    for arquivo in arquivos:
        identificacao = identificar_nome(arquivo)
        formato = str(identificacao["formato"])
        formatos_nomes[formato] = formatos_nomes.get(formato, 0) + 1
        ano = identificacao["ano"]
        estacao = identificacao["estacao"]
        poluente = identificacao["poluente"]
        if isinstance(ano, int) and estacao and poluente:
            identificados.add((str(poluente), str(estacao), ano))

    print("\nPadrões de nome detectados:")
    for formato, quantidade in sorted(formatos_nomes.items()):
        print(f"  {formato}: {quantidade}")

    faltantes: list[str] = []
    for poluente in POLUENTES.values():
        for estacao in ESTACOES.values():
            for ano in range(2015, 2019):
                if (poluente, estacao, ano) not in identificados:
                    faltantes.append(nome_convencional(poluente, estacao, ano))
    print(f"\nArquivos faltantes calculados por estação/ano/poluente ({len(faltantes)}):")
    for nome in faltantes:
        print(f"  {nome}")
    print("\nFaltantes conhecidos informados:")
    for nome, identidade in ARQUIVOS_FALTANTES_CONHECIDOS:
        estado = "presente" if identidade in identificados else "ausente, confirmado"
        print(f"  {nome}: {estado}")

    print("\nLeitura e comparação dos formatos:")
    formatos_colunas: dict[tuple[str, ...], list[str]] = {}
    falhas_leitura = []
    formatos_incompativeis = []
    for numero, arquivo in enumerate(arquivos, start=1):
        print(f"\n[{numero}/{len(arquivos)}]", end=" ")
        colunas, formato_esperado = relatar_arquivo(arquivo)
        if colunas is None:
            falhas_leitura.append(arquivo.name)
            continue
        formatos_colunas.setdefault(colunas, []).append(arquivo.name)
        if not formato_esperado:
            formatos_incompativeis.append(arquivo.name)

    print("\n\nRESUMO DO DIAGNÓSTICO")
    print(f"XLSX encontrados: {len(arquivos)} de {ARQUIVOS_ESPERADOS} esperados.")
    print(f"Combinações identificadas: {len(identificados)}.")
    print(f"Layouts de colunas distintos (ordem incluída): {len(formatos_colunas)}.")
    for numero, (colunas, nomes) in enumerate(formatos_colunas.items(), start=1):
        print(
            f"  Layout {numero}: {len(nomes)} arquivo(s); "
            f"{len(colunas)} colunas; exemplo: {nomes[0]}"
        )
    print(f"Arquivos com colunas fora do formato QUALAR esperado: {len(formatos_incompativeis)}")
    for nome in formatos_incompativeis:
        print(f"  AVISO: {nome}")
    print(f"Falhas de leitura: {len(falhas_leitura)}")
    for nome in falhas_leitura:
        print(f"  ERRO: {nome}")


if __name__ == "__main__":
    main()
