"""Verifica os CSVs de MP10, internações e resultados de correlação existentes."""

from pathlib import Path
import re
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = ROOT / "data" / "processed"


def normalizar_coluna(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor)).upper()
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return re.sub(r"[^A-Z0-9]", "", texto)


def ler_csv(caminho: Path) -> tuple[pd.DataFrame | None, str | None]:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig"), None
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        return None, f"{type(erro).__name__}: {erro}"


def coluna_data(quadro: pd.DataFrame) -> str | None:
    return next((coluna for coluna in quadro.columns if normalizar_coluna(coluna) == "DATA"), None)


def coluna_mp10(quadro: pd.DataFrame) -> str | None:
    for coluna in quadro.columns:
        nome = normalizar_coluna(coluna)
        if nome in {"MP10MEDIO", "MP10"}:
            return coluna
    return None


def coluna_total(quadro: pd.DataFrame) -> str | None:
    candidatas = [
        coluna
        for coluna in quadro.columns
        if any(
            termo in normalizar_coluna(coluna)
            for termo in ("INTERN", "TOTAL", "CASO", "RESP", "CONTAGEM")
        )
        and normalizar_coluna(coluna) != "DATA"
    ]
    if candidatas:
        return candidatas[0]
    numericas = [
        coluna
        for coluna in quadro.columns
        if normalizar_coluna(coluna) != "DATA"
        and pd.api.types.is_numeric_dtype(quadro[coluna])
    ]
    return numericas[0] if len(numericas) == 1 else None


def relatar_serie(
    nome: str,
    quadro: pd.DataFrame | None,
    erro: str | None,
    tipo: str,
) -> None:
    print(f"\n[{nome}]")
    if erro:
        print(f"ERRO de leitura: {erro}")
        return
    if quadro is None:
        print("Arquivo indisponível.")
        return
    print(f"Shape: {quadro.shape}")
    print(f"Colunas: {list(quadro.columns)}")
    c_data = coluna_data(quadro)
    if c_data is None:
        print("ERRO: coluna DATA não encontrada.")
        return
    datas = pd.to_datetime(quadro[c_data], errors="coerce")
    validas = datas.dropna()
    if validas.empty:
        print("Range de datas: sem datas válidas.")
    else:
        print(f"Range de datas: {validas.min().date()} a {validas.max().date()}")
        contagem_ano = validas.dt.year.value_counts().sort_index()
        print(f"Dias/registros por ano: {contagem_ano.to_dict()}")

    if tipo == "mp10":
        coluna = coluna_mp10(quadro)
        if coluna is None:
            print("Média MP10: coluna MP10_MEDIO/MP10 não encontrada.")
        else:
            valores = pd.to_numeric(quadro[coluna], errors="coerce")
            print(f"Média de MP10 ({coluna}): {valores.mean()}")
    elif tipo == "internacoes":
        coluna = coluna_total(quadro)
        if coluna is None:
            print(
                "Total de internações: não identificado automaticamente; "
                "nenhuma coluna inequívoca de total."
            )
        else:
            valores = pd.to_numeric(quadro[coluna], errors="coerce")
            print(f"Coluna usada para internações: {coluna}")
            print(f"Total de internações: {valores.sum()}")


def comparar_mp10_2021(
    arquivo_2021: pd.DataFrame | None,
    erro_2021: str | None,
    completo: pd.DataFrame | None,
) -> None:
    print("\n[Comparação MP10 2021 vs completo]")
    if erro_2021:
        print(f"ERRO ao ler MP10 2021: {erro_2021}")
        return
    if arquivo_2021 is None:
        print("mp10_diario_sp_2021.csv não existe.")
        return
    print(f"mp10_diario_sp_2021.csv existe; shape={arquivo_2021.shape}.")
    if completo is None:
        print("Não é possível comparar: MP10 completo não foi lido.")
        return
    data_2021, data_completo = coluna_data(arquivo_2021), coluna_data(completo)
    mp_2021, mp_completo = coluna_mp10(arquivo_2021), coluna_mp10(completo)
    if not all((data_2021, data_completo, mp_2021, mp_completo)):
        print("Comparação por valor indisponível: DATA ou coluna MP10 ausente.")
        return

    serie_2021 = pd.DataFrame(
        {
            "DATA": pd.to_datetime(arquivo_2021[data_2021], errors="coerce"),
            "MP10_2021": pd.to_numeric(arquivo_2021[mp_2021], errors="coerce"),
        }
    ).dropna(subset=["DATA"])
    serie_completa = pd.DataFrame(
        {
            "DATA": pd.to_datetime(completo[data_completo], errors="coerce"),
            "MP10_COMPLETO": pd.to_numeric(completo[mp_completo], errors="coerce"),
        }
    ).dropna(subset=["DATA"])
    anos = serie_completa["DATA"].dt.year
    serie_completa = serie_completa[anos == 2021]
    coluna_estacao_2021 = next(
        (coluna for coluna in arquivo_2021 if normalizar_coluna(coluna) == "ESTACAO"),
        None,
    )
    coluna_estacao_completo = next(
        (coluna for coluna in completo if normalizar_coluna(coluna) == "ESTACAO"),
        None,
    )
    if coluna_estacao_2021 is not None:
        mascara_cidade = (
            arquivo_2021[coluna_estacao_2021]
            .map(normalizar_coluna)
            .eq("SAOPAULO")
        )
        serie_2021 = serie_2021.loc[mascara_cidade.to_numpy()]
    if coluna_estacao_completo is not None:
        mascara_cidade = (
            completo[coluna_estacao_completo].map(normalizar_coluna).eq("SAOPAULO")
        )
        datas_cidade = pd.to_datetime(
            completo.loc[mascara_cidade, data_completo], errors="coerce"
        )
        valores_cidade = pd.to_numeric(
            completo.loc[mascara_cidade, mp_completo], errors="coerce"
        )
        serie_completa = pd.DataFrame(
            {"DATA": datas_cidade, "MP10_COMPLETO": valores_cidade}
        ).dropna(subset=["DATA"])
        serie_completa = serie_completa[
            serie_completa["DATA"].dt.year == 2021
        ]
    serie_2021 = serie_2021.drop_duplicates("DATA", keep="last")
    serie_completa = serie_completa.drop_duplicates("DATA", keep="last")
    comparacao = serie_2021.merge(serie_completa, on="DATA", how="outer", indicator=True)
    comuns = comparacao[comparacao["_merge"] == "both"]
    valores_iguais = (
        (comuns["MP10_2021"] - comuns["MP10_COMPLETO"]).abs() <= 1e-9
    ) | (comuns["MP10_2021"].isna() & comuns["MP10_COMPLETO"].isna())
    print(f"Dias 2021 no arquivo específico: {serie_2021['DATA'].nunique()}")
    print(f"Dias 2021 no arquivo completo: {serie_completa['DATA'].nunique()}")
    print(f"Dias comuns: {len(comuns)}")
    print(f"Dias com valores MP10 iguais: {int(valores_iguais.sum())}/{len(comuns)}")
    print(
        f"Dias só no arquivo 2021: {(comparacao['_merge'] == 'left_only').sum()}; "
        f"só no completo: {(comparacao['_merge'] == 'right_only').sum()}."
    )


def relatar_resultados(quadro: pd.DataFrame | None, erro: str | None) -> None:
    print("\n[resultados_correlacao.csv]")
    if erro:
        print(f"ERRO de leitura: {erro}")
        return
    if quadro is None:
        print("Arquivo não existe.")
        return
    print(f"Shape: {quadro.shape}")
    print(f"Colunas: {list(quadro.columns)}")
    print("Conteúdo:")
    if quadro.empty:
        print("  sem linhas")
    else:
        print(quadro.to_string(index=False))
    esperado = {"POLUENTE", "ANO", "METRICA", "VALOR", "P_VALOR", "N_DIAS"}
    estrutura_valida = esperado.issubset(quadro.columns)
    chaves_esperadas = {
        ("MP10", str(ano), metrica)
        for ano in (2021, 2022, 2023)
        for metrica in ("PEARSON_R", "SPEARMAN_RHO", "OLS_SLOPE", "GLM_POISSON_COEF")
    }
    chaves_esperadas.update(
        ("MP10", "CONSOLIDADO", metrica)
        for metrica in ("PEARSON_R", "SPEARMAN_RHO", "OLS_SLOPE", "GLM_POISSON_COEF")
    )
    if estrutura_valida:
        chaves_presentes = {
            (str(linha.POLUENTE), str(linha.ANO), str(linha.METRICA))
            for linha in quadro.itertuples()
        }
        faltantes = sorted(chaves_esperadas - chaves_presentes)
        pares_estimados = (
            pd.to_numeric(quadro["N_DIAS"], errors="coerce").fillna(0) > 0
        ).any()
        atualizado = not faltantes and pares_estimados
        print(
            f"Atualizado para métricas por ano e consolidado: {'SIM' if atualizado else 'NÃO'}."
        )
        if faltantes:
            print(f"Métricas ausentes: {faltantes}")
        if not pares_estimados:
            print("Nenhuma linha informa N_DIAS > 0; resultados sem estimativas pareadas.")
    else:
        print("Atualizado: NÃO; faltam colunas obrigatórias do esquema final.")


def main() -> None:
    if not PASTA_PROCESSADOS.is_dir():
        raise FileNotFoundError(f"Pasta não encontrada: {PASTA_PROCESSADOS}")

    caminho_mp10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo.csv"
    caminho_mp10_2021 = PASTA_PROCESSADOS / "mp10_diario_sp_2021.csv"
    arquivos_hospital = [
        PASTA_PROCESSADOS / f"internacoes_diarias_sp_{ano}.csv"
        for ano in (2021, 2022, 2023)
    ]
    caminho_resultados = PASTA_PROCESSADOS / "resultados_correlacao.csv"

    mp10, erro_mp10 = ler_csv(caminho_mp10)
    relatar_serie("MP10 diário completo", mp10, erro_mp10, "mp10")

    for caminho in arquivos_hospital:
        quadro, erro = ler_csv(caminho)
        relatar_serie(caminho.name, quadro, erro, "internacoes")

    resultados, erro_resultados = ler_csv(caminho_resultados)
    relatar_resultados(resultados, erro_resultados)

    mp10_2021, erro_2021 = ler_csv(caminho_mp10_2021)
    comparar_mp10_2021(mp10_2021, erro_2021, mp10)


if __name__ == "__main__":
    main()
