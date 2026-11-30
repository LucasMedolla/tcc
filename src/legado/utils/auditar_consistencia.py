"""Audita a integridade das séries consolidadas sem alterar os dados."""

from pathlib import Path

import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_PROCESSADOS = RAIZ_PROJETO / "data" / "processed"
ARQUIVO_MP10 = PASTA_PROCESSADOS / "mp10_diario_sp_completo.csv"
ARQUIVO_INTERNACOES = (
    PASTA_PROCESSADOS / "internacoes_diarias_sp_completo.csv"
)
ARQUIVO_RELATORIO = RAIZ_PROJETO / "docs" / "auditoria_final.md"
ANOS_MP10 = (2021, 2022, 2023, 2024)
ANOS_INTERNACOES = (2021, 2022, 2023)
DIAS_MP10_ESPERADOS_POR_ANO = {2021: 339, 2022: 365, 2023: 350}
TOTAL_PAREADO_ESPERADO = 1054


def fmt_numero(valor: object, casas: int = 3) -> str:
    if pd.isna(valor):
        return "N/D"
    return f"{float(valor):.{casas}f}"


def tabela_markdown(cabecalhos: list[str], linhas: list[list[object]]) -> str:
    resultado = [
        "| " + " | ".join(cabecalhos) + " |",
        "| " + " | ".join("---" for _ in cabecalhos) + " |",
    ]
    resultado.extend(
        "| " + " | ".join(str(valor).replace("|", "\\|") for valor in linha) + " |"
        for linha in linhas
    )
    return "\n".join(resultado)


def ler_csv(caminho: Path, rotulo: str) -> tuple[pd.DataFrame | None, str | None]:
    try:
        return pd.read_csv(caminho, encoding="utf-8-sig"), None
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as erro:
        mensagem = f"{type(erro).__name__}: {erro}"
        print(f"ERRO ao ler {rotulo} ({caminho}): {mensagem}")
        return None, mensagem


def validar_colunas(
    quadro: pd.DataFrame, obrigatorias: set[str], rotulo: str
) -> list[str]:
    ausentes = sorted(obrigatorias - set(quadro.columns))
    if ausentes:
        raise ValueError(f"{rotulo}: colunas obrigatórias ausentes: {ausentes}")
    return ausentes


def resumir_datas(
    quadro: pd.DataFrame,
    coluna_data: str = "DATA",
) -> tuple[pd.Series, pd.Series, int]:
    datas = pd.to_datetime(quadro[coluna_data], errors="coerce").dt.normalize()
    invalidas = int(datas.isna().sum())
    datas_validas = datas.dropna()
    duplicatas = int(datas_validas.duplicated(keep="first").sum())
    return datas, datas_validas, duplicatas


def analisar_buracos(datas: pd.Series) -> list[dict[str, object]]:
    dias = pd.DatetimeIndex(datas.dropna().unique()).sort_values()
    buracos: list[dict[str, object]] = []
    for anterior, seguinte in zip(dias[:-1], dias[1:]):
        dias_sem_dado = int((seguinte - anterior).days) - 1
        if dias_sem_dado > 7:
            buracos.append(
                {
                    "início": anterior.strftime("%Y-%m-%d"),
                    "fim": seguinte.strftime("%Y-%m-%d"),
                    "dias_sem_dado": dias_sem_dado,
                }
            )
    return buracos


def montar_relatorio() -> tuple[str, list[str]]:
    alertas: list[str] = []
    secoes: list[str] = [
        "# Auditoria final de consistência dos dados",
        "",
        "Este relatório foi gerado por leitura dos CSVs consolidados. "
        "Os arquivos de dados não são alterados.",
        "",
    ]

    mp10, erro_mp10 = ler_csv(ARQUIVO_MP10, "MP10 consolidado")
    internacoes, erro_internacoes = ler_csv(
        ARQUIVO_INTERNACOES, "internações consolidadas"
    )

    secoes.extend(["## MP10 consolidado", ""])
    if mp10 is None:
        alertas.append(f"Não foi possível ler o MP10 consolidado: {erro_mp10}")
        secoes.append(f"- **ERRO:** não foi possível ler `{ARQUIVO_MP10}`: {erro_mp10}")
        mp10_datas = pd.Series(dtype="datetime64[ns]")
        mp10_datas_validas = pd.Series(dtype="datetime64[ns]")
        mp10_duplicatas = 0
        buracos: list[dict[str, object]] = []
    else:
        secoes.append(f"- Shape: `{mp10.shape}`")
        secoes.append(f"- Colunas: `{', '.join(map(str, mp10.columns))}`")
        try:
            validar_colunas(mp10, {"DATA", "MP10_MEDIO"}, "MP10 consolidado")
            mp10_datas, mp10_datas_validas, mp10_duplicatas = resumir_datas(mp10)
        except (ValueError, KeyError) as erro:
            alertas.append(str(erro))
            secoes.append(f"- **ERRO de estrutura:** {erro}")
            mp10_datas = pd.Series(dtype="datetime64[ns]")
            mp10_datas_validas = pd.Series(dtype="datetime64[ns]")
            mp10_duplicatas = 0

        if not mp10_datas_validas.empty:
            secoes.append(
                f"- Range de datas: **{mp10_datas_validas.min():%Y-%m-%d} a "
                f"{mp10_datas_validas.max():%Y-%m-%d}**"
            )
        else:
            secoes.append("- Range de datas: indisponível")

        contagens_mp10: dict[int, int] = {}
        linhas_ano: list[list[object]] = []
        for ano in ANOS_MP10:
            contagem = int(
                mp10_datas_validas[mp10_datas_validas.dt.year == ano].nunique()
            )
            contagens_mp10[ano] = contagem
            esperado = (
                DIAS_MP10_ESPERADOS_POR_ANO.get(ano, "até 2024-11-05")
            )
            linhas_ano.append([ano, contagem, esperado])
        secoes.extend(
            [
                "",
                tabela_markdown(["Ano", "Dias únicos", "Referência"], linhas_ano),
                "",
                f"- Datas duplicadas (linhas excedentes): **{mp10_duplicatas}**",
                f"- Datas inválidas: **{int(mp10_datas.isna().sum())}**",
            ]
        )
        if mp10_duplicatas:
            alertas.append(f"MP10 contém {mp10_duplicatas} linhas com DATA duplicada.")
        if mp10_datas.isna().any():
            alertas.append(
                f"MP10 contém {int(mp10_datas.isna().sum())} datas inválidas."
            )

        buracos = analisar_buracos(mp10_datas_validas)
        secoes.extend(["", "### Intervalos com mais de 7 dias sem medição", ""])
        if buracos:
            secoes.append(
                tabela_markdown(
                    ["Data anterior", "Data seguinte", "Dias sem dado"],
                    [
                        [item["início"], item["fim"], item["dias_sem_dado"]]
                        for item in buracos
                    ],
                )
            )
        else:
            secoes.append("Nenhum intervalo acima de 7 dias.")
        buracos_maiores_30 = [
            item for item in buracos if int(item["dias_sem_dado"]) > 30
        ]
        if buracos_maiores_30:
            alertas.append(
                f"MP10 contém {len(buracos_maiores_30)} intervalo(s) acima "
                "de 30 dias sem dados."
            )

        secoes.extend(["", "### Estatísticas de MP10_MEDIO", ""])
        if "MP10_MEDIO" in mp10.columns:
            valores_mp10 = pd.to_numeric(mp10["MP10_MEDIO"], errors="coerce")
            estatisticas = [
                ["Mínimo", fmt_numero(valores_mp10.min())],
                ["Máximo", fmt_numero(valores_mp10.max())],
                ["Média", fmt_numero(valores_mp10.mean())],
                ["Mediana", fmt_numero(valores_mp10.median())],
                ["Valores não numéricos/ausentes", int(valores_mp10.isna().sum())],
            ]
            secoes.append(tabela_markdown(["Métrica", "Valor"], estatisticas))
            extremos = int((valores_mp10 > 500).sum())
            secoes.append("")
            secoes.append(f"- Valores acima de 500 µg/m³: **{extremos}**")
            if extremos:
                alertas.append(
                    f"MP10 contém {extremos} valor(es) acima de 500 µg/m³."
                )
        else:
            secoes.append("Estatísticas indisponíveis: coluna `MP10_MEDIO` ausente.")

    secoes.extend(["", "## Internações consolidadas", ""])
    if internacoes is None:
        alertas.append(
            f"Não foi possível ler as internações consolidadas: {erro_internacoes}"
        )
        secoes.append(
            f"- **ERRO:** não foi possível ler `{ARQUIVO_INTERNACOES}`: "
            f"{erro_internacoes}"
        )
        hosp_datas = pd.Series(dtype="datetime64[ns]")
        hosp_datas_validas = pd.Series(dtype="datetime64[ns]")
        hosp_duplicatas = 0
        valores_hosp = pd.Series(dtype="float64")
    else:
        secoes.append(f"- Shape: `{internacoes.shape}`")
        secoes.append(f"- Colunas: `{', '.join(map(str, internacoes.columns))}`")
        try:
            validar_colunas(
                internacoes, {"DATA", "INTERNACOES"}, "Internações consolidadas"
            )
            hosp_datas, hosp_datas_validas, hosp_duplicatas = resumir_datas(
                internacoes
            )
        except (ValueError, KeyError) as erro:
            alertas.append(str(erro))
            secoes.append(f"- **ERRO de estrutura:** {erro}")
            hosp_datas = pd.Series(dtype="datetime64[ns]")
            hosp_datas_validas = pd.Series(dtype="datetime64[ns]")
            hosp_duplicatas = 0

        if not hosp_datas_validas.empty:
            secoes.append(
                f"- Range de datas: **{hosp_datas_validas.min():%Y-%m-%d} a "
                f"{hosp_datas_validas.max():%Y-%m-%d}**"
            )
        else:
            secoes.append("- Range de datas: indisponível")

        contagens_hosp: list[list[object]] = []
        for ano in ANOS_INTERNACOES:
            contagem = int(
                hosp_datas_validas[hosp_datas_validas.dt.year == ano].nunique()
            )
            contagens_hosp.append([ano, contagem])
        secoes.extend(
            [
                "",
                tabela_markdown(["Ano", "Dias únicos"], contagens_hosp),
                "",
                f"- Datas duplicadas (linhas excedentes): **{hosp_duplicatas}**",
                f"- Datas inválidas: **{int(hosp_datas.isna().sum())}**",
            ]
        )
        if hosp_duplicatas:
            alertas.append(
                f"Internações contêm {hosp_duplicatas} linhas com DATA duplicada."
            )
        if hosp_datas.isna().any():
            alertas.append(
                f"Internações contêm {int(hosp_datas.isna().sum())} datas inválidas."
            )

        if "INTERNACOES" in internacoes.columns:
            valores_hosp = pd.to_numeric(
                internacoes["INTERNACOES"], errors="coerce"
            )
            total_hosp = valores_hosp.sum(min_count=1)
            media_hosp = valores_hosp.mean()
            secoes.extend(
                [
                    f"- Total de internações: **{fmt_numero(total_hosp, 0)}**",
                    f"- Média diária: **{fmt_numero(media_hosp)}**",
                    f"- Valores ausentes/não numéricos: **{int(valores_hosp.isna().sum())}**",
                    f"- Valores negativos: **{int((valores_hosp < 0).sum())}**",
                    f"- Valores iguais a zero: **{int((valores_hosp == 0).sum())}**",
                ]
            )
            if (valores_hosp < 0).any():
                alertas.append("Há valores negativos de internações.")
            if (valores_hosp == 0).any():
                alertas.append("Há dias com zero internações.")
        else:
            valores_hosp = pd.Series(dtype="float64")
            secoes.append("Estatísticas indisponíveis: coluna `INTERNACOES` ausente.")

    secoes.extend(["", "## Merge MP10 × internações", ""])
    if mp10 is not None and internacoes is not None:
        if "DATA" in mp10.columns and "DATA" in internacoes.columns:
            dias_mp10 = set(mp10_datas_validas.unique())
            dias_hosp = set(hosp_datas_validas.unique())
            dias_comuns = sorted(dias_mp10 & dias_hosp)
            comum_por_ano = pd.Series(dias_comuns, dtype="datetime64[ns]")
            linhas_merge = [
                [
                    ano,
                    int(comum_por_ano[comum_por_ano.dt.year == ano].nunique()),
                    DIAS_MP10_ESPERADOS_POR_ANO.get(ano, "—"),
                ]
                for ano in ANOS_INTERNACOES
            ]
            contagens_pareadas_ano = {
                ano: int(comum_por_ano[comum_por_ano.dt.year == ano].nunique())
                for ano in ANOS_INTERNACOES
            }
            secoes.extend(
                [
                    tabela_markdown(
                        ["Ano", "Dias pareados", "Referência MP10"], linhas_merge
                    ),
                    "",
                    f"- Total de datas pareadas únicas: **{len(dias_comuns)}** "
                    f"(referência aproximada: {TOTAL_PAREADO_ESPERADO})",
                ]
            )
            if dias_comuns:
                secoes.append(
                    f"- Range do merge: **{dias_comuns[0]:%Y-%m-%d} a "
                    f"{dias_comuns[-1]:%Y-%m-%d}**"
                )
            else:
                secoes.append("- Range do merge: sem datas comuns")
            soma_esperada = sum(DIAS_MP10_ESPERADOS_POR_ANO.values())
            secoes.append(
                f"- Verificação da soma anual de referência: "
                f"339 + 365 + 350 = **{soma_esperada}** "
                f"({'correto' if soma_esperada == TOTAL_PAREADO_ESPERADO else 'divergente'})"
            )
            anos_divergentes = {
                ano: (contagens_pareadas_ano[ano], esperado)
                for ano, esperado in DIAS_MP10_ESPERADOS_POR_ANO.items()
                if contagens_pareadas_ano[ano] != esperado
            }
            if anos_divergentes:
                alertas.append(
                    "Dias pareados por ano diferem das referências: "
                    + ", ".join(
                        f"{ano}={observado} (esperado {esperado})"
                        for ano, (observado, esperado) in anos_divergentes.items()
                    )
                    + "."
                )
            if len(dias_comuns) != TOTAL_PAREADO_ESPERADO:
                alertas.append(
                    f"O merge tem {len(dias_comuns)} dias, não "
                    f"{TOTAL_PAREADO_ESPERADO} esperados."
                )
        else:
            secoes.append("Merge indisponível: coluna `DATA` ausente.")
    else:
        secoes.append("Merge indisponível: não foi possível ler as duas séries.")

    secoes.extend(["", "## Status e recomendações", ""])
    status = "ALERTA" if alertas else "OK"
    secoes.append(f"**Status geral: {status}**")
    if alertas:
        secoes.extend(["", "### Alertas", ""])
        secoes.extend(f"- {alerta}" for alerta in alertas)
    secoes.extend(["", "### Recomendações", ""])
    if not alertas:
        secoes.append(
            "- Nenhuma das condições críticas configuradas foi detectada. "
            "Preserve os arquivos-fonte e documente a cobertura temporal no TCC."
        )
    else:
        secoes.append(
            "- Revise os alertas listados e confirme se representam lacunas "
            "esperadas, duplicação de dias ou problemas de qualidade."
        )
        if any("buraco" in alerta or "intervalo" in alerta for alerta in alertas):
            secoes.append(
                "- Verifique nos arquivos QUALAR se os intervalos sem medições "
                "decorrem de indisponibilidade das estações."
            )
        if any("500 µg/m³" in alerta for alerta in alertas):
            secoes.append(
                "- Confira os valores extremos no arquivo bruto antes de "
                "excluí-los; não altere a série sem justificativa metodológica."
            )
        if any("duplicada" in alerta for alerta in alertas):
            secoes.append(
                "- Investigue as datas duplicadas e mantenha a regra de "
                "deduplicação documentada antes de análises inferenciais."
            )

    secoes.append("")
    return "\n".join(secoes), alertas


def main() -> None:
    relatorio, alertas = montar_relatorio()
    try:
        ARQUIVO_RELATORIO.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_RELATORIO.write_text(relatorio, encoding="utf-8")
    except OSError as erro:
        raise OSError(
            f"Não foi possível salvar o relatório {ARQUIVO_RELATORIO}: {erro}"
        ) from erro
    print(f"Relatório salvo: {ARQUIVO_RELATORIO}")
    print(f"Status geral: {'ALERTA' if alertas else 'OK'}")
    print(f"Alertas encontrados: {len(alertas)}")
    print(f"Linhas do relatório: {len(relatorio.splitlines())}")


if __name__ == "__main__":
    main()
