import re
import sys
from pathlib import Path

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_RAW = RAIZ_PROJETO / "data" / "raw"
PASTA_SIH = PASTA_RAW / "parquet"
MUNICIPIO_SP = "355030"

MUNICIPIOS = {
    "355030": "São Paulo",
    "351880": "Guarulhos",
    "350950": "Campinas",
    "354870": "São Bernardo do Campo",
    "354780": "Santo André"
}

CID_NOMES = {
    "J180": "Broncopneumonia não especificada",
    "J181": "Pneumonia lobar não especificada",
    "J189": "Pneumonia não especificada",
    "J068": "Infecções agudas das vias respiratórias superiores de localizações múltiplas",
    "J069": "Infecção aguda das vias respiratórias superiores não especificada",
    "J209": "Bronquite aguda não especificada",
    "J219": "Bronquiolite aguda não especificada",
    "J440": "Doença pulmonar obstrutiva crônica com infecção respiratória aguda",
    "J441": "Doença pulmonar obstrutiva crônica com exacerbação aguda não especificada",
    "J449": "Doença pulmonar obstrutiva crônica não especificada",
    "J459": "Asma não especificada",
    "J342": "Hipertrofia do corneto nasal",
    "J350": "Hipertrofia das amígdalas",
    "J351": "Hipertrofia das adenóides",
    "J352": "Hipertrofia das amígdalas com hipertrofia das adenóides",
    "J353": "Hipertrofia das amígdalas e das adenóides",
    "J81": "Edema pulmonar",
    "J90": "Derrame pleural não classificado em outra parte",
    "J960": "Insuficiência respiratória aguda",
    "J158": "Pneumonia bacteriana por outros agentes especificados",
    "J159": "Pneumonia bacteriana não especificada"
}

MAPA_SEXO = {"1": "Masculino", "2": "Feminino", "M": "Masculino", "F": "Feminino"}
MAPA_OBITO = {"0": "Não", "1": "Sim", "N": "Não", "S": "Sim"}
COLUNAS_SIH = ["DIAG_PRINC", "DT_INTER", "DT_SAIDA", "MUNIC_RES", "IDADE", "SEXO", "DIAS_PERM", "MORTE"]


def classificar_doenca(cid):
    cid = str(cid).upper()
    if cid.startswith(("J18", "J15", "J16", "J17")):
        return "Pneumonia"
    if cid.startswith("J44"):
        return "DPOC"
    if cid.startswith("J45"):
        return "Asma"
    if cid.startswith(("J00", "J01", "J02", "J03", "J04", "J05", "J06", "J20", "J21")):
        return "Infecção respiratória aguda"
    if cid.startswith("J96"):
        return "Insuficiência respiratória"
    if cid.startswith("J90"):
        return "Derrame pleural"
    if cid.startswith("J81"):
        return "Edema pulmonar"
    if cid.startswith("J35"):
        return "Doença das amígdalas/adenoides"
    return "Outras doenças respiratórias"


def corrigir_texto_latin1(df):
    for coluna in df.select_dtypes(include="object").columns:
        df[coluna] = df[coluna].map(
            lambda valor: (
                valor.encode("latin1").decode("utf-8")
                if isinstance(valor, str) and "Ã" in valor
                else valor
            )
        )
    return df


def ler_dbc(arquivo):
    try:
        from pysus.utilities.readdbc import read_dbc
        return read_dbc(str(arquivo), encoding="iso-8859-1")
    except Exception as erro_read_dbc:
        print(f"  read_dbc falhou: {erro_read_dbc}")

    arquivo_dbf = arquivo.with_suffix(".dbf")
    try:
        try:
            from pysus.utilities.readdbc import dbc2dbf
        except ImportError:
            from pyreaddbc import dbc2dbf
        from dbfread import DBF

        dbc2dbf(str(arquivo), str(arquivo_dbf))
        return pd.DataFrame(iter(DBF(str(arquivo_dbf), encoding="iso-8859-1")))
    except Exception as erro_dbf:
        print(f"  Conversão DBC falhou: {erro_dbf}")
        return pd.DataFrame()


def ler_arquivo(arquivo):
    try:
        if arquivo.suffix.lower() == ".parquet":
            import pyarrow.parquet as pq
            return pq.read_table(arquivo).to_pandas()
        return ler_dbc(arquivo)
    except Exception as erro:
        print(f"  Erro ao ler {arquivo.name}: {erro}")
        return pd.DataFrame()


def transformar_mes(df, arquivo, ano):
    if df.empty:
        return pd.DataFrame()

    df.columns = [str(coluna).upper() for coluna in df.columns]
    ausentes = [coluna for coluna in COLUNAS_SIH if coluna not in df.columns]
    if ausentes:
        print(f"  Colunas ausentes em {arquivo.name}: {ausentes}")
        return pd.DataFrame()

    df = corrigir_texto_latin1(df[COLUNAS_SIH].copy())
    df["DIAG_PRINC"] = df["DIAG_PRINC"].astype(str).str.strip().str.upper()
    df["MUNIC_RES"] = df["MUNIC_RES"].astype(str).str.strip()
    df = df[df["DIAG_PRINC"].str.startswith("J") & (df["MUNIC_RES"] == MUNICIPIO_SP)].copy()

    df["DATA_INTERNACAO"] = pd.to_datetime(df["DT_INTER"].astype(str), format="%Y%m%d", errors="coerce")
    df["DATA_SAIDA"] = pd.to_datetime(df["DT_SAIDA"].astype(str), format="%Y%m%d", errors="coerce")
    df = df[df["DATA_INTERNACAO"].dt.year == ano].copy()

    df["MUNICIPIO_RESIDENCIA"] = MUNICIPIOS[MUNICIPIO_SP]
    df["DIAGNOSTICO"] = df["DIAG_PRINC"].map(CID_NOMES).fillna(
        "Doença respiratória - CID " + df["DIAG_PRINC"]
    )
    df["GRUPO_DOENCA"] = df["DIAG_PRINC"].apply(classificar_doenca)
    df["SEXO_NOME"] = df["SEXO"].astype(str).str.strip().map(MAPA_SEXO).fillna("Não informado")
    df["OBITO"] = df["MORTE"].astype(str).str.strip().map(MAPA_OBITO).fillna("Não informado")

    return df[["DATA_INTERNACAO", "DATA_SAIDA", "MUNICIPIO_RESIDENCIA", "DIAGNOSTICO", "GRUPO_DOENCA", "IDADE", "SEXO_NOME", "DIAS_PERM", "OBITO"]]


def localizar_arquivos():
    arquivos = []
    for padrao in ("RDSP*.dbc", "RDPS*.dbc", "RDSP*.parquet", "RDPS*.parquet"):
        arquivos.extend(PASTA_SIH.rglob(padrao))
    encontrados = []
    for arquivo in arquivos:
        correspondencia = re.fullmatch(
            r"R(?:DSP|DPS)(\d{2})(\d{2})\.(dbc|parquet)",
            arquivo.name,
            re.IGNORECASE
        )
        if correspondencia:
            encontrados.append((arquivo, 2000 + int(correspondencia.group(1))))
    return sorted(set(encontrados))


def processar_ano(ano, arquivos):
    resultados = []
    for numero, arquivo in enumerate(arquivos, start=1):
        print(f"  [{numero}/{len(arquivos)}] {arquivo.name}")
        dados = transformar_mes(ler_arquivo(arquivo), arquivo, ano)
        print(f"    Registros válidos: {len(dados)}")
        if not dados.empty:
            resultados.append(dados)

    if not resultados:
        print(f"  Nenhum registro válido encontrado em {ano}.")
        return

    df_final = pd.concat(resultados, ignore_index=True).sort_values("DATA_INTERNACAO")
    arquivo_saida = RAIZ_PROJETO / "data" / "processed" / f"internacoes_respiratorias_sp_{ano}.csv"
    arquivo_saida.parent.mkdir(parents=True, exist_ok=True)
    df_final.to_csv(arquivo_saida, index=False, encoding="utf-8-sig")

    print(f"  Arquivo salvo: {arquivo_saida}")
    print(f"  Shape salvo: {df_final.shape}")
    print(f"  Range: {df_final['DATA_INTERNACAO'].min()} a {df_final['DATA_INTERNACAO'].max()}")


print("==============================================")
print("COLETA SIH-SP MULTI-ANO")
print("==============================================")

arquivos_ano = {}
for arquivo, ano in localizar_arquivos():
    arquivos_ano.setdefault(ano, []).append(arquivo)

if len(sys.argv) > 1:
    try:
        anos = [int(sys.argv[1])]
    except ValueError:
        print("Ano inválido. Use: python src/02_coleta_sih.py 2022")
        sys.exit(1)
else:
    anos = sorted(arquivos_ano)

for ano in anos:
    arquivos = arquivos_ano.get(ano, [])
    print(f"\nAno {ano}: {len(arquivos)} arquivos")
    if arquivos:
        processar_ano(ano, arquivos)
    else:
        print(
            f"Nenhum arquivo RDSP{str(ano)[2:]}*.dbc ou "
            f"RDPS{str(ano)[2:]}*.dbc/parquet encontrado."
        )
