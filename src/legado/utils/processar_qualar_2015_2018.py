"""Processa os XLSX QUALAR de MP10 e MP2.5 para 2015–2018."""

from datetime import datetime
from pathlib import Path
import re
import shutil
import unicodedata

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_ENTRADA = RAIZ_PROJETO / "data" / "raw" / "qualar_2015_2018"
PASTA_SAIDA = RAIZ_PROJETO / "data" / "processed"
VALORES_INVALIDOS = {44343.75, 44347.50, 44348.625}
COLUNAS = {
    "DATA": {"data"},
    "HORA": {"hora"},
    "ESTACAO": {"nomeestacao"},
    "POLUENTE": {"nomeparametro"},
    "VALOR": {"mediahoraria"},
}
COLUNAS_SAIDA = [
    "DATA",
    "HORA",
    "ESTACAO",
    "POLUENTE",
    "VALOR",
    "DATA_HORA",
    "ANO",
    "ARQUIVO_ORIGEM",
]
PADRAO_NOME = re.compile(r"^(mp10|mp2[._-]?5)-(.+)-(2015|2016|2017|2018)$", re.I)
ESTACOES = {
    "congonhas": "Congonhas",
    "grajau": "Grajaú",
    "pinheiros": "Pinheiros",
    "itaimpaulista": "Itaim Paulista",
    "marginaltiete": "Marg.Tietê-Pte Remédios",
}


def normalizar_nome(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor)).lower()
    texto = "".join(
        caractere for caractere in texto if not unicodedata.combining(caractere)
    )
    return re.sub(r"[^a-z0-9]", "", texto)


def identificar_arquivo(arquivo: Path) -> tuple[str, str, int]:
    correspondencia = PADRAO_NOME.fullmatch(arquivo.stem)
    if correspondencia is None:
        raise ValueError(
            "Nome não segue o padrão poluente-estação-ano: "
            f"{arquivo.name}"
        )
    token_poluente, token_estacao, token_ano = correspondencia.groups()
    poluente = "MP2.5" if "2" in normalizar_nome(token_poluente) else "MP10"
    estacao = ESTACOES.get(normalizar_nome(token_estacao))
    if estacao is None:
        raise ValueError(f"Estação não reconhecida no nome {arquivo.name}.")
    return poluente, estacao, int(token_ano)


def identificar_colunas(colunas: pd.Index) -> dict[str, object]:
    normalizadas = {normalizar_nome(coluna): coluna for coluna in colunas}
    resultado: dict[str, object] = {}
    for destino, alternativas in COLUNAS.items():
        coluna = next(
            (normalizadas[nome] for nome in alternativas if nome in normalizadas),
            None,
        )
        if coluna is None:
            raise ValueError(
                f"Coluna {destino} não identificada. "
                f"Colunas presentes: {list(colunas)}"
            )
        resultado[destino] = coluna
    return resultado


def combinar_data_hora(datas: pd.Series, horas: pd.Series) -> pd.Series:
    data_convertida = pd.to_datetime(datas, errors="coerce").dt.normalize()
    texto_hora = (
        horas.astype("string")
        .str.replace("\xa0", "", regex=False)
        .str.replace("\u202f", "", regex=False)
        .str.strip()
    )
    partes = texto_hora.str.extract(
        r"(?P<hora>\d{1,2}):(?P<minuto>\d{2})(?::(?P<segundo>\d{2}))?"
    )
    hora = pd.to_numeric(partes["hora"], errors="coerce")
    minuto = pd.to_numeric(partes["minuto"], errors="coerce")
    segundo = pd.to_numeric(partes["segundo"], errors="coerce").fillna(0)
    duracao = (
        pd.to_timedelta(hora, unit="h")
        + pd.to_timedelta(minuto, unit="m")
        + pd.to_timedelta(segundo, unit="s")
    )
    return data_convertida + duracao


def ler_arquivo(arquivo: Path) -> pd.DataFrame:
    poluente_nome, estacao_nome, ano_nome = identificar_arquivo(arquivo)
    bruto = pd.read_excel(arquivo)
    colunas = identificar_colunas(bruto.columns)
    dados = bruto[
        [
            colunas["DATA"],
            colunas["HORA"],
            colunas["ESTACAO"],
            colunas["POLUENTE"],
            colunas["VALOR"],
        ]
    ].copy()
    dados.columns = ["DATA", "HORA", "ESTACAO", "POLUENTE", "VALOR"]

    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados["DATA_HORA"] = combinar_data_hora(dados["DATA"], dados["HORA"])
    dados["VALOR"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    dados.loc[dados["VALOR"].isin(VALORES_INVALIDOS), "VALOR"] = float("nan")
    dados["ESTACAO"] = dados["ESTACAO"].astype("string").str.strip()
    dados["POLUENTE_ORIGINAL"] = dados["POLUENTE"].astype("string").str.strip()

    padrao_poluente = r"MP\s*2\s*[.,]?\s*5" if poluente_nome == "MP2.5" else r"MP\s*10"
    mascara_poluente = dados["POLUENTE_ORIGINAL"].str.contains(
        padrao_poluente, case=False, na=False, regex=True
    )
    dados = dados[
        mascara_poluente
        & dados["DATA_HORA"].notna()
        & dados["DATA"].dt.year.eq(ano_nome)
    ].copy()
    if dados.empty:
        raise ValueError(
            f"Nenhum registro de {poluente_nome} no ano {ano_nome} "
            f"após conferir os dados de {arquivo.name}."
        )

    estacoes_no_arquivo = set(dados["ESTACAO"].dropna().astype(str))
    if estacoes_no_arquivo and not any(
        normalizar_nome(estacao_nome) in normalizar_nome(estacao)
        for estacao in estacoes_no_arquivo
    ):
        print(
            f"  Aviso: estação no nome ({estacao_nome}) difere do conteúdo: "
            f"{sorted(estacoes_no_arquivo)}"
        )

    dados["POLUENTE"] = poluente_nome
    dados["ANO"] = dados["DATA"].dt.year.astype("int16")
    dados["ARQUIVO_ORIGEM"] = arquivo.name
    return dados[COLUNAS_SAIDA]


def salvar_resultado(quadro: pd.DataFrame, destino: Path) -> pd.DataFrame:
    resultado = quadro.copy()
    if "DATA" in resultado.columns:
        resultado["DATA"] = pd.to_datetime(
            resultado["DATA"], errors="coerce"
        ).dt.strftime("%Y-%m-%d")
    if "DATA_HORA" in resultado.columns:
        resultado["DATA_HORA"] = pd.to_datetime(
            resultado["DATA_HORA"], errors="coerce"
        ).dt.strftime("%Y-%m-%d %H:%M:%S")
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        pasta_backup = PASTA_SAIDA / "backup"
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
        resultado.to_csv(destino, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Não foi possível salvar {destino}: {erro}") from erro
    datas = pd.to_datetime(resultado["DATA"], errors="coerce")
    print(
        f"Salvo: {destino} | shape={resultado.shape} | "
        f"range={datas.min()} a {datas.max()}"
    )
    return resultado


def relatar_estatisticas(quadro: pd.DataFrame, rotulo: str) -> None:
    print(f"\nResumo {rotulo}:")
    print(f"  Registros: {len(quadro)}")
    if quadro.empty:
        print("  Sem dados válidos.")
        return
    datas = pd.to_datetime(quadro["DATA"], errors="coerce")
    print(f"  Range: {datas.min()} a {datas.max()}")
    print(f"  Registros por ano: {datas.dt.year.value_counts().sort_index().to_dict()}")
    print(
        "  Registros por estação: "
        f"{quadro['ESTACAO'].value_counts().sort_index().to_dict()}"
    )
    print(
        "  Registros por poluente: "
        f"{quadro['POLUENTE'].value_counts().sort_index().to_dict()}"
    )
    valores = pd.to_numeric(quadro["VALOR"], errors="coerce")
    print(
        f"  MP {rotulo}: mínimo={valores.min()}, máximo={valores.max()}, "
        f"média={valores.mean():.3f}; NaN={int(valores.isna().sum())}"
    )


def main() -> None:
    if not PASTA_ENTRADA.is_dir():
        raise FileNotFoundError(f"Pasta de entrada não encontrada: {PASTA_ENTRADA}")

    arquivos = sorted(
        arquivo
        for arquivo in PASTA_ENTRADA.rglob("*")
        if arquivo.is_file()
        and arquivo.suffix.lower() == ".xlsx"
        and not arquivo.name.startswith("~$")
    )
    print(f"Arquivos XLSX encontrados ({len(arquivos)}):")
    for arquivo in arquivos:
        print(f"  {arquivo.relative_to(PASTA_ENTRADA)}")
    if not arquivos:
        raise FileNotFoundError(f"Nenhum XLSX encontrado em {PASTA_ENTRADA}.")

    resultados: dict[str, list[pd.DataFrame]] = {"MP10": [], "MP2.5": []}
    sucessos = []
    falhas = []
    for numero, arquivo in enumerate(arquivos, start=1):
        print(f"\n[{numero}/{len(arquivos)}] {arquivo.name}")
        try:
            poluente, _, ano = identificar_arquivo(arquivo)
            quadro = ler_arquivo(arquivo)
            resultados[poluente].append(quadro)
            sucessos.append((arquivo.name, ano, poluente, len(quadro)))
            print(f"  OK: {len(quadro)} registros válidos de {poluente} em {ano}.")
        except (
            OSError,
            UnicodeError,
            ValueError,
            ImportError,
            KeyError,
            IndexError,
            pd.errors.ParserError,
        ) as erro:
            falhas.append((arquivo.name, f"{type(erro).__name__}: {erro}"))
            print(f"  ERRO: {type(erro).__name__}: {erro}")

    print(f"\nArquivos processados com sucesso: {len(sucessos)}")
    print(f"Arquivos com falha: {len(falhas)}")
    for arquivo, erro in falhas:
        print(f"  Falha {arquivo}: {erro}")

    for poluente, prefixo in (("MP10", "mp10"), ("MP2.5", "mp25")):
        partes = resultados[poluente]
        quadro = (
            pd.concat(partes, ignore_index=True)
            if partes
            else pd.DataFrame(columns=COLUNAS_SAIDA)
        )
        if not quadro.empty:
            quadro = quadro.drop_duplicates(
                ["DATA_HORA", "ESTACAO", "ARQUIVO_ORIGEM"], keep="last"
            ).sort_values(["DATA_HORA", "ESTACAO"]).reset_index(drop=True)
        destino = PASTA_SAIDA / f"qualar_{prefixo}_bruto_2015_2018.csv"
        salvo = salvar_resultado(quadro, destino)
        relatar_estatisticas(salvo, poluente)


if __name__ == "__main__":
    main()
