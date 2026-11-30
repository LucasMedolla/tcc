"""Compara MP10 diário de 2021 da API antiga com a nova série QUALAR."""

from pathlib import Path
import unicodedata

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = ROOT / "data" / "processed"
ARQUIVO_ANTIGO = PASTA_PROCESSADOS / "mp10_diario_sp_2021.csv"
ARQUIVO_NOVO = PASTA_PROCESSADOS / "mp10_diario_sp_2021_2024.csv"
ARQUIVO_RELATORIO = ROOT / "docs" / "comparacao_2021_fontes.md"


def ler_csv(caminho: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig")
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        raise ValueError(f"Falha ao ler {caminho}: {erro}") from erro


def normalizar(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor)).casefold()
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return "".join(caractere for caractere in texto if caractere.isalnum())


def estatisticas(nome: str, serie: pd.Series) -> list[str]:
    valores = pd.to_numeric(serie, errors="coerce").dropna()
    if valores.empty:
        return [f"- {nome}: sem valores válidos."]
    return [
        f"- {nome}: média={valores.mean():.3f}; mediana={valores.median():.3f}; "
        f"mínimo={valores.min():.3f}; máximo={valores.max():.3f}."
    ]


def preparar_antigo(quadro: pd.DataFrame) -> pd.DataFrame:
    if not {"DATA", "MP10_MEDIO"}.issubset(quadro.columns):
        raise ValueError(
            "Arquivo antigo precisa conter as colunas DATA e MP10_MEDIO."
        )
    dados = quadro.copy()
    if "ESTACAO" in dados.columns:
        mascara = dados["ESTACAO"].map(normalizar) == "saopaulo"
        if mascara.any():
            dados = dados[mascara]
        elif dados["ESTACAO"].notna().any():
            raise ValueError(
                "O arquivo antigo contém estações, mas não há linha "
                "ESTACAO='São Paulo' para comparar médias da cidade."
            )
    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados["MP10_ANTIGO"] = pd.to_numeric(dados["MP10_MEDIO"], errors="coerce")
    return (
        dados.loc[dados["DATA"].dt.year == 2021, ["DATA", "MP10_ANTIGO"]]
        .dropna(subset=["DATA"])
        .drop_duplicates("DATA", keep="last")
    )


def preparar_novo(quadro: pd.DataFrame) -> pd.DataFrame:
    if not {"DATA", "MP10_MEDIO"}.issubset(quadro.columns):
        raise ValueError(
            "Arquivo QUALAR diário precisa conter DATA e MP10_MEDIO."
        )
    dados = quadro.copy()
    dados["DATA"] = pd.to_datetime(dados["DATA"], errors="coerce").dt.normalize()
    dados["MP10_QUALAR"] = pd.to_numeric(dados["MP10_MEDIO"], errors="coerce")
    return (
        dados.loc[dados["DATA"].dt.year == 2021, ["DATA", "MP10_QUALAR"]]
        .dropna(subset=["DATA"])
        .drop_duplicates("DATA", keep="last")
    )


def main() -> None:
    antigo = preparar_antigo(ler_csv(ARQUIVO_ANTIGO))
    novo = preparar_novo(ler_csv(ARQUIVO_NOVO))
    comum = antigo.merge(novo, on="DATA", how="inner")
    comparacao = antigo.merge(novo, on="DATA", how="outer", indicator=True)

    if comum.empty:
        media_diferenca = float("nan")
        diferenca_assinada = float("nan")
        iguais = 0
    else:
        denominador = comum["MP10_ANTIGO"].abs().replace(0, float("nan"))
        percentuais = (
            (comum["MP10_QUALAR"] - comum["MP10_ANTIGO"]).abs()
            / denominador
            * 100
        )
        assinadas = (
            (comum["MP10_QUALAR"] - comum["MP10_ANTIGO"])
            / denominador
            * 100
        )
        media_diferenca = percentuais.mean()
        diferenca_assinada = assinadas.mean()
        iguais = int(
            (
                (comum["MP10_ANTIGO"] - comum["MP10_QUALAR"]).abs()
                <= 1e-9
            ).sum()
        )

    divergencia = pd.notna(media_diferenca) and media_diferenca > 10
    linhas = [
        "# Comparação das fontes de MP10 para 2021",
        "",
        "A série antiga é da API QA_Hist; a série nova é a média diária QUALAR. "
        "A comparação usa apenas as datas presentes em ambas as fontes.",
        "",
        "## Cobertura",
        "",
        f"- Dias na série antiga: {antigo['DATA'].nunique()}",
        f"- Dias na série QUALAR: {novo['DATA'].nunique()}",
        f"- Dias em comum: {len(comum)}",
        f"- Dias apenas na série antiga: {(comparacao['_merge'] == 'left_only').sum()}",
        f"- Dias apenas na série QUALAR: {(comparacao['_merge'] == 'right_only').sum()}",
        f"- Dias com valores iguais (tolerância 1e-9): {iguais}/{len(comum)}",
        "",
        "## Estatísticas por fonte",
        "",
        *estatisticas("API QA_Hist antiga", antigo["MP10_ANTIGO"]),
        *estatisticas("QUALAR 2021", novo["MP10_QUALAR"]),
        "",
        "## Diferença nos dias em comum",
        "",
        f"- Diferença percentual absoluta média: "
        f"{media_diferenca:.2f}%"
        if pd.notna(media_diferenca)
        else "- Diferença percentual absoluta média: indisponível.",
        f"- Diferença percentual assinada média (QUALAR em relação à API): "
        f"{diferenca_assinada:.2f}%"
        if pd.notna(diferenca_assinada)
        else "- Diferença percentual assinada média: indisponível.",
        f"- Divergência média superior a 10%: {'SIM' if divergencia else 'NÃO'}"
        if pd.notna(media_diferenca)
        else "- Divergência >10%: indeterminada, sem valores comparáveis.",
        "",
    ]
    ARQUIVO_RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    try:
        ARQUIVO_RELATORIO.write_text("\n".join(linhas), encoding="utf-8")
    except OSError as erro:
        raise OSError(f"Falha ao salvar {ARQUIVO_RELATORIO}: {erro}") from erro

    print(f"Arquivo antigo: dias={antigo['DATA'].nunique()}")
    print(f"Arquivo QUALAR: dias={novo['DATA'].nunique()}")
    print(f"Dias em comum: {len(comum)}; valores iguais: {iguais}")
    print(f"Diferença percentual absoluta média: {media_diferenca:.2f}%")
    print(f"Divergência significativa (>10%): {'SIM' if divergencia else 'NÃO'}")
    print(f"Relatório: {ARQUIVO_RELATORIO}")


if __name__ == "__main__":
    main()
