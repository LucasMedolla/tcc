"""Processa arquivos SIH DBC de São Paulo exclusivamente para 2015–2018."""

import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_SIH = RAIZ_PROJETO / "data" / "raw" / "parquet_2015_2018"
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
MUNICIPIO_SP = "355030"
ANOS = range(2015, 2019)
COLUNAS_SIH = [
    "DIAG_PRINC",
    "DT_INTER",
    "DT_SAIDA",
    "MUNIC_RES",
    "IDADE",
    "COD_IDADE",
    "SEXO",
    "DIAS_PERM",
    "MORTE",
]
COLUNAS_SAIDA = [
    "DATA_INTERNACAO",
    "DATA_SAIDA",
    "MUNICIPIO_RESIDENCIA",
    "DIAGNOSTICO",
    "GRUPO_DOENCA",
    "IDADE",
    "IDADE_ANOS",
    "FAIXA_ETARIA",
    "SEXO_NOME",
    "DIAS_PERM",
    "OBITO",
]
CID_NOMES = {
    "J180": "Broncopneumonia não especificada",
    "J181": "Pneumonia lobar não especificada",
    "J189": "Pneumonia não especificada",
    "J068": "Infecções agudas das vias respiratórias superiores",
    "J069": "Infecção aguda das vias respiratórias superiores",
    "J209": "Bronquite aguda não especificada",
    "J219": "Bronquiolite aguda não especificada",
    "J440": "DPOC com infecção respiratória aguda",
    "J441": "DPOC com exacerbação aguda",
    "J449": "DPOC não especificada",
    "J459": "Asma não especificada",
    "J960": "Insuficiência respiratória aguda",
    "J158": "Pneumonia bacteriana por outros agentes",
    "J159": "Pneumonia bacteriana não especificada",
}
MAPA_SEXO = {
    "1": "Masculino",
    "2": "Feminino",
    "3": "Não informado",
    "M": "Masculino",
    "F": "Feminino",
}
MAPA_OBITO = {"0": "Não", "1": "Sim", "N": "Não", "S": "Sim"}


def classificar_doenca(cid: object) -> str:
    codigo = str(cid).strip().upper()
    if codigo.startswith(("J18", "J15", "J16", "J17")):
        return "Pneumonia"
    if codigo.startswith("J44"):
        return "DPOC"
    if codigo.startswith("J45"):
        return "Asma"
    if codigo.startswith("J96"):
        return "Insuficiência respiratória"
    if codigo.startswith(
        ("J00", "J01", "J02", "J03", "J04", "J05", "J06", "J20", "J21")
    ):
        return "Infecção respiratória aguda"
    if codigo.startswith("J90"):
        return "Derrame pleural"
    if codigo.startswith("J81"):
        return "Edema pulmonar"
    return "Outras doenças respiratórias"


def idade_em_anos(cod_idade: pd.Series, idade: pd.Series) -> pd.Series:
    codigo = cod_idade.astype("string").str.strip().str.lstrip("0")
    quantidade = pd.to_numeric(idade, errors="coerce")
    anos = pd.Series(float("nan"), index=idade.index, dtype="float64")
    anos.loc[codigo == "4"] = quantidade.loc[codigo == "4"]
    anos.loc[codigo == "3"] = quantidade.loc[codigo == "3"] / 12
    anos.loc[codigo == "2"] = quantidade.loc[codigo == "2"] / 365.25
    anos.loc[codigo == "1"] = quantidade.loc[codigo == "1"] / (24 * 365.25)
    return anos


def classificar_faixa_etaria(anos: pd.Series) -> pd.Series:
    faixas = pd.Series(pd.NA, index=anos.index, dtype="string")
    faixas.loc[anos < 5] = "Crianças <5"
    faixas.loc[anos.between(5, 64, inclusive="both")] = "Adultos 5-64"
    faixas.loc[anos >= 65] = "Idosos >=65"
    return faixas


def ler_dbc(arquivo: Path) -> pd.DataFrame:
    try:
        from pyreaddbc import dbc2dbf
        from dbfread import DBF
    except ImportError as erro:
        raise RuntimeError(
            "Leitura de DBC requer pyreaddbc e dbfread no ambiente selecionado."
        ) from erro

    with tempfile.TemporaryDirectory(prefix="sih_2015_2018_") as pasta_temporaria:
        dbf_temporario = Path(pasta_temporaria) / f"{arquivo.stem}.dbf"
        dbc2dbf(str(arquivo), str(dbf_temporario))
        tabela = DBF(
            str(dbf_temporario),
            encoding="iso-8859-1",
            load=False,
        )
        caminho_dbf = Path(tabela.filename)
        with caminho_dbf.open("rb") as fluxo:
            cabecalho = fluxo.read(32)
            quantidade = int.from_bytes(cabecalho[4:8], "little")
            tamanho_cabecalho = int.from_bytes(cabecalho[8:10], "little")
            tamanho_registro = int.from_bytes(cabecalho[10:12], "little")

            campos = []
            posicao = 32
            while posicao + 32 <= tamanho_cabecalho:
                fluxo.seek(posicao)
                descritor = fluxo.read(32)
                if not descritor or descritor[0] == 0x0D:
                    break
                nome = descritor[:11].split(b"\0", 1)[0].decode("ascii")
                largura = descritor[16]
                if not nome or largura <= 0:
                    raise ValueError(
                        f"Descritor DBF inválido em {arquivo.name}, "
                        f"posição {posicao}."
                    )
                campos.append((nome, largura))
                posicao += 32

        nomes = {nome.upper(): (nome, largura) for nome, largura in campos}
        ausentes = [coluna for coluna in COLUNAS_SIH if coluna not in nomes]
        if ausentes:
            raise ValueError(f"Colunas ausentes no DBF de {arquivo.name}: {ausentes}")

        deslocamentos = {}
        deslocamento = 1
        for nome, largura in campos:
            deslocamentos[nome] = deslocamento
            deslocamento += largura
        nomes_dtype = ["_DELETED"] + [nome for nome, _ in campos]
        formatos_dtype = ["S1"] + [f"S{largura}" for _, largura in campos]
        offsets_dtype = [0] + [deslocamentos[nome] for nome, _ in campos]
        dtype = np.dtype(
            {
                "names": nomes_dtype,
                "formats": formatos_dtype,
                "offsets": offsets_dtype,
                "itemsize": tamanho_registro,
            }
        )
        if quantidade == 0:
            return pd.DataFrame(columns=COLUNAS_SIH)
        registros = np.memmap(
            caminho_dbf,
            dtype=dtype,
            mode="r",
            offset=tamanho_cabecalho,
            shape=(quantidade,),
        )
        ativos = registros["_DELETED"] != b"*"
        dados = {
            coluna: np.char.strip(
                np.char.decode(registros[nomes[coluna][0]][ativos], "iso-8859-1")
            )
            for coluna in COLUNAS_SIH
        }
        quadro = pd.DataFrame(dados)
        del registros
        return quadro


def transformar_mes(bruto: pd.DataFrame, arquivo: Path, ano: int) -> pd.DataFrame:
    if bruto.empty:
        return pd.DataFrame(columns=COLUNAS_SAIDA)
    bruto.columns = [str(coluna).strip().upper() for coluna in bruto.columns]
    ausentes = [coluna for coluna in COLUNAS_SIH if coluna not in bruto.columns]
    if ausentes:
        raise ValueError(f"Colunas ausentes em {arquivo.name}: {ausentes}")

    dados = bruto[COLUNAS_SIH].copy()
    dados["DIAG_PRINC"] = dados["DIAG_PRINC"].astype("string").str.strip().str.upper()
    dados["MUNIC_RES"] = dados["MUNIC_RES"].astype("string").str.strip()
    dados = dados[
        dados["DIAG_PRINC"].str.startswith("J", na=False)
        & dados["MUNIC_RES"].eq(MUNICIPIO_SP)
    ].copy()
    dados["DATA_INTERNACAO"] = pd.to_datetime(
        dados["DT_INTER"].astype("string"), format="%Y%m%d", errors="coerce"
    )
    dados["DATA_SAIDA"] = pd.to_datetime(
        dados["DT_SAIDA"].astype("string"), format="%Y%m%d", errors="coerce"
    )
    dados = dados[dados["DATA_INTERNACAO"].dt.year.eq(ano)].copy()
    if dados.empty:
        return pd.DataFrame(columns=COLUNAS_SAIDA)

    dados["IDADE_ANOS"] = idade_em_anos(dados["COD_IDADE"], dados["IDADE"])
    dados["FAIXA_ETARIA"] = classificar_faixa_etaria(dados["IDADE_ANOS"])
    dados["DIAGNOSTICO"] = dados["DIAG_PRINC"].map(CID_NOMES).fillna(
        "Doença respiratória - CID " + dados["DIAG_PRINC"].astype(str)
    )
    dados["GRUPO_DOENCA"] = dados["DIAG_PRINC"].map(classificar_doenca)
    dados["SEXO_NOME"] = (
        dados["SEXO"].astype("string").str.strip().str.upper().map(MAPA_SEXO)
    ).fillna("Não informado")
    dados["OBITO"] = (
        dados["MORTE"].astype("string").str.strip().str.upper().map(MAPA_OBITO)
    ).fillna("Não informado")
    dados["MUNICIPIO_RESIDENCIA"] = "São Paulo"
    resultado = dados[COLUNAS_SAIDA].copy()
    resultado = resultado.sort_values("DATA_INTERNACAO").reset_index(drop=True)
    return resultado


def salvar_ano(quadro: pd.DataFrame, ano: int) -> Path:
    destino = PASTA_PROCESSADOS / f"internacoes_respiratorias_sp_{ano}.csv"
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
        raise OSError(f"Não foi possível salvar {destino}: {erro}") from erro
    datas = pd.to_datetime(quadro["DATA_INTERNACAO"], errors="coerce")
    print(
        f"Salvo: {destino} | shape={quadro.shape} | "
        f"range={datas.min()} a {datas.max()}"
    )
    return destino


def obter_anos(argumentos: list[str]) -> list[int]:
    if len(argumentos) > 1:
        raise ValueError(
            "Uso: python src/02_coleta_sih_2015_2018.py [2015|2016|2017|2018]"
        )
    if not argumentos:
        return list(ANOS)
    try:
        ano = int(argumentos[0])
    except ValueError as erro:
        raise ValueError(f"Ano inválido: {argumentos[0]!r}.") from erro
    if ano not in ANOS:
        raise ValueError(f"Ano fora do escopo 2015–2018: {ano}.")
    return [ano]


def main() -> None:
    if not PASTA_SIH.is_dir():
        raise FileNotFoundError(f"Pasta SIH não encontrada: {PASTA_SIH}")
    try:
        anos_solicitados = obter_anos(sys.argv[1:])
    except ValueError as erro:
        print(erro)
        raise SystemExit(2) from erro

    anos_existentes = [
        ano
        for ano in ANOS
        if (PASTA_PROCESSADOS / f"internacoes_respiratorias_sp_{ano}.csv").is_file()
    ]
    anos_a_processar = [
        ano for ano in anos_solicitados if ano not in anos_existentes
    ]
    print("=" * 40)
    print("SIH-SUS 2015-2018 - PROCESSAMENTO")
    print("=" * 40)
    print(
        "Anos já processados: "
        + (", ".join(map(str, anos_existentes)) if anos_existentes else "nenhum")
    )
    print(
        "Anos a processar:    "
        + (", ".join(map(str, anos_a_processar)) if anos_a_processar else "nenhum")
    )
    for ano in anos_solicitados:
        if ano in anos_existentes:
            print(
                f"Ano {ano}: CSV já existe; pulando sem ler ou alterar o arquivo."
            )

    correspondencia_nome = re.compile(r"RD(?:SP|PS)(\d{2})(\d{2})\.dbc$", re.I)
    arquivos_ano: dict[int, list[Path]] = {ano: [] for ano in ANOS}
    for arquivo in sorted(PASTA_SIH.rglob("*.dbc")):
        correspondencia = correspondencia_nome.fullmatch(arquivo.name)
        if correspondencia is None:
            print(f"Aviso: nome DBC não reconhecido, pulando: {arquivo.name}")
            continue
        ano = 2000 + int(correspondencia.group(1))
        if ano in arquivos_ano:
            arquivos_ano[ano].append(arquivo)

    processados_com_sucesso = []
    totais_por_ano: dict[int, int] = {}
    erros_encontrados: list[tuple[int, str, str]] = []
    for ano in anos_a_processar:
        arquivos = arquivos_ano[ano]
        print(f"\nAno {ano}: {len(arquivos)} arquivos DBC encontrados.")
        for arquivo in arquivos:
            print(f"  {arquivo.name}")
        if len(arquivos) != 12:
            print(f"  Aviso: esperados 12 arquivos mensais; encontrados {len(arquivos)}.")
        resultados = []
        for numero, arquivo in enumerate(arquivos, start=1):
            print(f"  [{numero}/{len(arquivos)}] {arquivo.name}...", end=" ", flush=True)
            try:
                dados = transformar_mes(ler_dbc(arquivo), arquivo, ano)
                print(f"{len(dados)} registros válidos")
                if not dados.empty:
                    resultados.append(dados)
            except Exception as erro:
                mensagem = f"{type(erro).__name__}: {erro}"
                erros_encontrados.append((ano, arquivo.name, mensagem))
                print(f"ERRO, arquivo ignorado: {mensagem}")

        if not resultados:
            print(f"  Aviso: nenhum registro válido para {ano}; CSV não foi gerado.")
            continue
        anual = pd.concat(resultados, ignore_index=True)
        anual = anual.sort_values("DATA_INTERNACAO").reset_index(drop=True)
        try:
            salvar_ano(anual, ano)
        except (OSError, ValueError) as erro:
            mensagem = f"{type(erro).__name__}: {erro}"
            erros_encontrados.append((ano, "salvar CSV anual", mensagem))
            print(f"ERRO ao salvar ano {ano}: {mensagem}")
            continue
        processados_com_sucesso.append(ano)
        totais_por_ano[ano] = len(anual)

    print("\n========================================")
    print("RESUMO DO PROCESSAMENTO SIH")
    print("========================================")
    print(
        "Anos processados com sucesso: "
        + (
            ", ".join(map(str, processados_com_sucesso))
            if processados_com_sucesso
            else "nenhum"
        )
    )
    for ano in processados_com_sucesso:
        print(f"Total de internações {ano}: {totais_por_ano[ano]}")
    print(f"Erros encontrados: {len(erros_encontrados)}")
    for ano, arquivo, mensagem in erros_encontrados:
        print(f"  {ano} / {arquivo}: {mensagem}")


if __name__ == "__main__":
    main()
