"""Etapa KDD 1–2 (Seleção e Pré-processamento) — internações SIH-SUS.

Lê os arquivos RDSPaamm.dbc (AIH reduzida, SP) das competências 01/2015 a
06/2019 — as de 2019 trazem internações de 2018 processadas com atraso — e gera um registro por internação com:

* residência no município de São Paulo (MUNIC_RES = 355030);
* diagnóstico principal no capítulo J da CID-10 (doenças respiratórias);
* data de internação (DT_INTER) entre 01/01/2015 e 31/12/2018;
* AIH do tipo 1 (normal) — AIH tipo 5 (longa permanência/continuação) é
  descartada para não contar a mesma internação duas vezes;
* uma linha por número de AIH (N_AIH), mantendo a competência mais recente.

Correção em relação à versão anterior: o arquivo de uma competência contém
internações de meses anteriores (ex.: internações de dez/2015 processadas em
jan/2016). Por isso, todos os arquivos são lidos e o filtro é feito pela
data de internação, e não pelo nome do arquivo.

Uso:  .venv\\Scripts\\python.exe src/01_processar_sih.py
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.comum import (  # noqa: E402
    FIM,
    INICIO,
    MUNICIPIO_SP,
    PASTA_INTERMEDIARIOS,
    PASTA_RAW_SIH,
    PASTA_TABELAS,
    faixa_etaria,
    grupo_cid,
    salvar_csv,
)

COLUNAS = [
    "N_AIH", "IDENT", "ANO_CMPT", "MES_CMPT", "MUNIC_RES", "DIAG_PRINC",
    "DT_INTER", "DT_SAIDA", "COD_IDADE", "IDADE", "SEXO", "CAR_INT",
    "DIAS_PERM", "MORTE",
]
PADRAO = re.compile(r"RDSP(\d{2})(\d{2})\.dbc$", re.I)


def ler_dbc(arquivo: Path) -> pd.DataFrame:
    """Converte DBC→DBF e lê só as colunas necessárias via memmap (rápido)."""
    from pyreaddbc import dbc2dbf

    with tempfile.TemporaryDirectory(prefix="sih_") as tmp:
        dbf = Path(tmp) / f"{arquivo.stem}.dbf"
        dbc2dbf(str(arquivo), str(dbf))
        with dbf.open("rb") as fluxo:
            cab = fluxo.read(32)
            n = int.from_bytes(cab[4:8], "little")
            tam_cab = int.from_bytes(cab[8:10], "little")
            tam_reg = int.from_bytes(cab[10:12], "little")
            campos, pos = [], 32
            while pos + 32 <= tam_cab:
                fluxo.seek(pos)
                desc = fluxo.read(32)
                if not desc or desc[0] == 0x0D:
                    break
                campos.append((desc[:11].split(b"\0", 1)[0].decode("ascii"), desc[16]))
                pos += 32
        offs, o = {}, 1
        for nome, larg in campos:
            offs[nome] = (o, larg)
            o += larg
        faltando = [c for c in COLUNAS if c not in offs]
        if faltando:
            raise ValueError(f"{arquivo.name}: colunas ausentes {faltando}")
        dtype = np.dtype({
            "names": ["_DEL"] + COLUNAS,
            "formats": ["S1"] + [f"S{offs[c][1]}" for c in COLUNAS],
            "offsets": [0] + [offs[c][0] for c in COLUNAS],
            "itemsize": tam_reg,
        })
        reg = np.memmap(dbf, dtype=dtype, mode="r", offset=tam_cab, shape=(n,))
        ativos = reg["_DEL"] != b"*"
        dados = {
            c: np.char.strip(np.char.decode(reg[c][ativos], "iso-8859-1"))
            for c in COLUNAS
        }
        del reg
    return pd.DataFrame(dados)


def idade_em_anos(cod: pd.Series, idade: pd.Series) -> pd.Series:
    """COD_IDADE: 2=dias, 3=meses, 4=anos, 5=centenas de anos (100+)."""
    cod = cod.astype(str).str.strip()
    q = pd.to_numeric(idade, errors="coerce")
    anos = pd.Series(np.nan, index=idade.index)
    anos[cod == "4"] = q[cod == "4"]
    anos[cod == "5"] = 100 + q[cod == "5"]
    anos[cod.isin(["0", "1", "2", "3"])] = 0  # horas, dias ou meses → < 1 ano
    return np.floor(anos)


def main() -> None:
    arquivos = sorted(p for p in PASTA_RAW_SIH.glob("*.dbc") if PADRAO.search(p.name))
    print(f"Arquivos DBC encontrados: {len(arquivos)} "
          "(48 competências de 2015–2018 + 01–06/2019 para internações processadas com atraso)")
    partes, log = [], []
    for i, arq in enumerate(arquivos, 1):
        bruto = ler_dbc(arq)
        sel = bruto[
            bruto["MUNIC_RES"].eq(MUNICIPIO_SP)
            & bruto["DIAG_PRINC"].str.upper().str.startswith("J")
        ].copy()
        sel["ARQUIVO"] = arq.name
        partes.append(sel)
        log.append({"ARQUIVO": arq.name, "REGISTROS_TOTAIS": len(bruto),
                    "RESIDENTES_SP_CAP_J": len(sel)})
        print(f"  [{i:2d}/{len(arquivos)}] {arq.name}: {len(bruto):>7} AIH, "
              f"{len(sel):>5} respiratórias de residentes em SP")

    dados = pd.concat(partes, ignore_index=True)
    n0 = len(dados)
    dados["DATA_INTERNACAO"] = pd.to_datetime(dados["DT_INTER"], format="%Y%m%d", errors="coerce")
    dados["DATA_SAIDA"] = pd.to_datetime(dados["DT_SAIDA"], format="%Y%m%d", errors="coerce")
    dados = dados[dados["IDENT"].eq("1")]
    n1 = len(dados)
    dados["CMPT"] = dados["ANO_CMPT"] + dados["MES_CMPT"]
    dados = dados.sort_values("CMPT").drop_duplicates("N_AIH", keep="last")
    n2 = len(dados)
    dados = dados[dados["DATA_INTERNACAO"].between(INICIO, FIM)]
    n3 = len(dados)

    dados["CID3"] = dados["DIAG_PRINC"].str.upper().str[:3]
    dados["GRUPO_DIAGNOSTICO"] = dados["CID3"].map(grupo_cid)
    dados["IDADE_ANOS"] = idade_em_anos(dados["COD_IDADE"], dados["IDADE"])
    dados["FAIXA_ETARIA"] = dados["IDADE_ANOS"].map(faixa_etaria)
    dados["CARATER"] = dados["CAR_INT"].map({"01": "Eletivo", "02": "Urgência"}).fillna("Outros")
    dados["SEXO"] = dados["SEXO"].map({"1": "M", "3": "F", "2": "F"}).fillna("I")
    dados["OBITO"] = dados["MORTE"].eq("1").astype(int)
    dados["DIAS_PERM"] = pd.to_numeric(dados["DIAS_PERM"], errors="coerce")

    saida = dados[[
        "N_AIH", "DATA_INTERNACAO", "DATA_SAIDA", "DIAG_PRINC", "CID3",
        "GRUPO_DIAGNOSTICO", "IDADE_ANOS", "FAIXA_ETARIA", "SEXO", "CARATER",
        "DIAS_PERM", "OBITO", "CMPT", "ARQUIVO",
    ]].sort_values("DATA_INTERNACAO").reset_index(drop=True)
    saida["DATA_INTERNACAO"] = saida["DATA_INTERNACAO"].dt.strftime("%Y-%m-%d")
    saida["DATA_SAIDA"] = saida["DATA_SAIDA"].dt.strftime("%Y-%m-%d")

    print("\nFluxo de seleção:")
    fluxo = pd.DataFrame([
        {"ETAPA": f"Residentes em SP com diagnóstico principal J00–J99 ({len(arquivos)} arquivos, "
                  "competências 01/2015 a 06/2019)", "REGISTROS": n0},
        {"ETAPA": "Somente AIH tipo 1 (exclui tipo 5 – continuação)", "REGISTROS": n1},
        {"ETAPA": "Uma linha por N_AIH (competência mais recente)", "REGISTROS": n2},
        {"ETAPA": "Data de internação entre 01/01/2015 e 31/12/2018", "REGISTROS": n3},
    ])
    print(fluxo.to_string(index=False))
    sem_idade = int(saida["FAIXA_ETARIA"].isna().sum())
    print(f"Registros sem idade interpretável: {sem_idade}")

    salvar_csv(saida, PASTA_INTERMEDIARIOS / "sih_internacoes_respiratorias_sp_2015_2018.csv")
    salvar_csv(fluxo, PASTA_TABELAS / "sih_fluxo_selecao.csv")
    salvar_csv(pd.DataFrame(log), PASTA_TABELAS / "sih_arquivos_lidos.csv")
    resumo = (saida.assign(ANO=saida["DATA_INTERNACAO"].str[:4])
              .pivot_table(index="ANO", columns="GRUPO_DIAGNOSTICO", values="N_AIH",
                           aggfunc="count", fill_value=0))
    resumo["TOTAL"] = resumo.sum(axis=1)
    salvar_csv(resumo.reset_index(), PASTA_TABELAS / "sih_internacoes_por_ano_grupo.csv")
    print(resumo)


if __name__ == "__main__":
    main()
