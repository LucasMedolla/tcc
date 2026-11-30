"""Processa todos os XLSX longos do QUALAR encontrados em data/raw/qualar."""

from pathlib import Path
import re
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PASTA_ENTRADA = ROOT / "data" / "raw" / "qualar"
PASTA_SAIDA = ROOT / "data" / "processed"
ARQUIVO_SAIDA = PASTA_SAIDA / "qualar_mp10_bruto_2021_2024.csv"
VALORES_INVALIDOS = {44343.75, 44347.50, 44348.625}
COLUNAS = {
    "DATA": {"data", "date"},
    "HORA": {"hora", "horario", "time"},
    "ESTACAO": {"nomeestacao", "estacao", "station"},
    "POLUENTE": {"nomeparametro", "parametro", "poluente", "parameter"},
    "VALOR": ("mediahoraria", "media", "valor", "concentracao"),
}


def normalizar_nome(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor)).lower()
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return re.sub(r"[^a-z0-9]", "", texto)


def identificar_colunas(colunas: pd.Index) -> dict[str, object]:
    normalizados = {normalizar_nome(coluna): coluna for coluna in colunas}
    resultado = {}
    for padrao, alternativas in COLUNAS.items():
        coluna = next(
            (normalizados[alternativa] for alternativa in alternativas if alternativa in normalizados),
            None,
        )
        if coluna is None:
            raise ValueError(
                f"Não foi possível identificar {padrao}. "
                f"Colunas disponíveis: {list(colunas)}"
            )
        resultado[padrao] = coluna
    return resultado


def combinar_data_hora(datas: pd.Series, horas: pd.Series) -> pd.Series:
    data_convertida = pd.to_datetime(datas, errors="coerce").dt.normalize()
    texto_hora = horas.astype("string").str.replace("\xa0", "", regex=False).str.strip()
    horario = texto_hora.str.extract(
        r"(?P<hora>\d{1,2}):(?P<minuto>\d{2})(?::(?P<segundo>\d{2}))?"
    )
    hora = pd.to_numeric(horario["hora"], errors="coerce")
    minuto = pd.to_numeric(horario["minuto"], errors="coerce")
    segundo = pd.to_numeric(horario["segundo"], errors="coerce").fillna(0)
    duracao = (
        pd.to_timedelta(hora, unit="h")
        + pd.to_timedelta(minuto, unit="m")
        + pd.to_timedelta(segundo, unit="s")
    )
    return data_convertida + duracao


def ler_arquivo(arquivo: Path) -> pd.DataFrame:
    """Lê e padroniza um arquivo; erros são tratados individualmente pelo chamador."""
    bruto = pd.read_excel(arquivo)
    colunas = identificar_colunas(bruto.columns)
    dados = bruto[
        [colunas["DATA"], colunas["HORA"], colunas["ESTACAO"], colunas["POLUENTE"], colunas["VALOR"]]
    ].copy()
    dados.columns = ["DATA", "HORA", "ESTACAO", "POLUENTE", "VALOR"]

    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados["DATA_HORA"] = combinar_data_hora(dados["DATA"], dados["HORA"])
    dados["ESTACAO"] = dados["ESTACAO"].astype("string").str.strip()
    dados["POLUENTE"] = dados["POLUENTE"].astype("string").str.strip()
    dados["VALOR"] = pd.to_numeric(dados["VALOR"], errors="coerce")
    dados.loc[dados["VALOR"].isin(VALORES_INVALIDOS), "VALOR"] = float("nan")

    dados = dados[
        dados["POLUENTE"].str.contains(r"MP\s*10", case=False, na=False, regex=True)
        & dados["DATA_HORA"].notna()
        & dados["DATA"].dt.year.between(2021, 2024)
    ].copy()
    dados["ANO"] = dados["DATA"].dt.year
    dados["ARQUIVO_ORIGEM"] = arquivo.name
    return dados[
        ["DATA", "HORA", "ESTACAO", "POLUENTE", "VALOR", "DATA_HORA", "ANO", "ARQUIVO_ORIGEM"]
    ]


def salvar_resultado(novos: pd.DataFrame) -> pd.DataFrame:
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    resultado = novos.copy()
    chave = ["DATA_HORA", "ESTACAO", "POLUENTE", "ARQUIVO_ORIGEM"]
    resultado["DATA_HORA"] = pd.to_datetime(
        resultado["DATA_HORA"], errors="coerce"
    )
    resultado["DATA"] = pd.to_datetime(resultado["DATA"], errors="coerce")
    resultado["VALOR"] = pd.to_numeric(resultado["VALOR"], errors="coerce")
    resultado["ESTACAO"] = resultado["ESTACAO"].astype("string").str.strip()
    resultado["POLUENTE"] = resultado["POLUENTE"].astype("string").str.strip()
    resultado = resultado.drop_duplicates(subset=chave, keep="last")
    resultado = resultado.sort_values(["DATA_HORA", "ESTACAO"]).reset_index(drop=True)
    resultado["DATA"] = resultado["DATA"].dt.strftime("%Y-%m-%d")
    resultado["DATA_HORA"] = resultado["DATA_HORA"].dt.strftime("%Y-%m-%d %H:%M:%S")
    try:
        resultado.to_csv(ARQUIVO_SAIDA, index=False, encoding="utf-8-sig")
    except OSError as erro:
        raise OSError(f"Não foi possível salvar {ARQUIVO_SAIDA}: {erro}") from erro
    return resultado


def main() -> None:
    if not PASTA_ENTRADA.is_dir():
        raise FileNotFoundError(f"Pasta não encontrada: {PASTA_ENTRADA}")
    arquivos = sorted(
        arquivo
        for arquivo in PASTA_ENTRADA.rglob("*.xlsx")
        if arquivo.is_file() and not arquivo.name.startswith("~$")
    )
    print(f"Arquivos XLSX encontrados ({len(arquivos)}):")
    for arquivo in arquivos:
        print(f"  {arquivo.name}")
    print("Arquivos temporários do Excel (~$) são ignorados.")

    sucessos = []
    falhas = []
    partes = []
    for numero, arquivo in enumerate(arquivos, start=1):
        print(f"Processando {numero}/{len(arquivos)}: {arquivo.name}")
        try:
            parte = ler_arquivo(arquivo)
            partes.append(parte)
            sucessos.append(arquivo.name)
            print(f"  OK: {len(parte)} registros MP10 nos anos 2021-2024.")
        except Exception as erro:
            falhas.append((arquivo.name, f"{type(erro).__name__}: {erro}"))
            print(f"  ERRO: {type(erro).__name__}: {erro}")

    print(f"Arquivos processados com sucesso: {len(sucessos)}")
    print(f"Arquivos com falha: {len(falhas)}")
    arquivos_por_ano = {}
    for nome in sucessos:
        correspondencia = re.search(r"(20\d{2})", Path(nome).stem)
        if correspondencia:
            ano_arquivo = int(correspondencia.group(1))
            arquivos_por_ano[ano_arquivo] = arquivos_por_ano.get(ano_arquivo, 0) + 1
    print(f"Arquivos processados por ano: {dict(sorted(arquivos_por_ano.items()))}")
    for ano in range(2021, 2025):
        contagem = arquivos_por_ano.get(ano, 0)
        if contagem == 0:
            print(f"Aviso: nenhum XLSX reconhecido para {ano}.")
        elif ano == 2021 and contagem < 4:
            print(f"Aviso: {ano} tem {contagem} arquivos; esperados 4.")
        elif ano in (2022, 2023) and contagem < 5:
            print(f"Aviso: {ano} tem {contagem} arquivos; esperados 5.")
        elif ano == 2024 and contagem < 4:
            print(f"Aviso: {ano} tem {contagem} arquivos; esperados 4.")
    if falhas:
        for nome, erro in falhas:
            print(f"  {nome}: {erro}")
    if not partes:
        print("Nenhum arquivo foi processado; não foi gerado novo CSV.")
        return

    dados = pd.concat(partes, ignore_index=True)
    resultado = salvar_resultado(dados)
    print(f"Total de registros no CSV: {len(resultado)}")
    if resultado.empty:
        print("Nenhum registro MP10 válido foi encontrado no período solicitado.")
        return
    print(
        f"Range de datas: {resultado['DATA_HORA'].min()} a "
        f"{resultado['DATA_HORA'].max()}"
    )
    print("Registros por ano:")
    print(resultado.groupby("ANO").size().to_string())
    print("Estações por ano:")
    print(
        resultado.groupby("ANO")["ESTACAO"]
        .agg(lambda estacoes: ", ".join(sorted(estacoes.dropna().unique())))
        .to_string()
    )
    print("Registros por estação e ano:")
    print(resultado.groupby(["ANO", "ESTACAO"]).size().to_string())
    valores = pd.to_numeric(resultado["VALOR"], errors="coerce")
    print("Estatísticas MP10:")
    print(valores.describe(percentiles=[0.5]).loc[["min", "max", "mean", "50%"]].to_string())
    print(f"Valores NaN: {valores.isna().sum()}")
    print(f"CSV salvo: {ARQUIVO_SAIDA} | shape={resultado.shape}")


if __name__ == "__main__":
    main()
