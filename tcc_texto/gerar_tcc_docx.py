"""Gera a versão revisada do TCC I a partir do .docx original do aluno.

Mantém capa, logotipo, margens e numeração do arquivo original; corrige os
elementos pré-textuais e reescreve o capítulo 1, as referências e o apêndice.

Uso:  .venv\\Scripts\\python.exe tcc_texto/gerar_tcc_docx.py
Saída: Entrega TCC/TCC - PARTE 2 - Revisado.docx (o original não é alterado)
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conteudo_tcc import (  # noqa: E402
    ABSTRACT,
    KEYWORDS,
    PALAVRAS_CHAVE,
    REFERENCIAS,
    RESUMO,
    TITULO,
    corpo,
)

RAIZ = Path(__file__).resolve().parents[1]
ORIGEM = Path(r"C:\Users\atria\OneDrive\Documentos\Entrega TCC\TCC - PARTE 2 - Corrigido.docx")
DESTINO = ORIGEM.with_name("TCC - PARTE 2 - Revisado.docx")
FONTE = "Arial"


# ----------------------------------------------------------------- utilidades
def definir_texto(par, texto: str) -> None:
    """Troca o texto mantendo a formatação do primeiro run."""
    runs = par.runs
    if not runs:
        par.add_run(texto)
        return
    runs[0].text = texto
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def remover(par) -> None:
    par._p.getparent().remove(par._p)


def fonte(run, tam=12, negrito=False, italico=False):
    run.font.name = FONTE
    run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONTE)
    run.font.size = Pt(tam)
    run.font.bold = negrito
    run.font.italic = italico
    return run


def runs_formatados(par, texto: str, tam=12) -> None:
    """Aceita **negrito** no texto (sublinhados ficam literais: N_AIH, DT_INTER)."""
    import re

    for p in re.split(r"(\*\*[^*]+\*\*)", texto):
        if not p:
            continue
        if p.startswith("**"):
            fonte(par.add_run(p[2:-2]), tam, negrito=True)
        else:
            fonte(par.add_run(p), tam)


class Escritor:
    def __init__(self, doc):
        self.doc = doc
        self.n_quadro = 0
        self.n_tabela = 0

    def _fmt(self, par, alinhamento=WD_ALIGN_PARAGRAPH.JUSTIFY, recuo=True, entre=1.5,
             antes=0, depois=6):
        pf = par.paragraph_format
        par.alignment = alinhamento
        pf.line_spacing = entre
        pf.space_before = Pt(antes)
        pf.space_after = Pt(depois)
        pf.first_line_indent = Cm(1.25) if recuo else Cm(0)
        return par

    def titulo(self, nivel: int, texto: str, nova_pagina=False):
        estilo = {1: "Heading 1", 2: "Heading 2", 3: "Heading 3"}[nivel]
        par = self.doc.add_paragraph(style=estilo)
        if nova_pagina:
            par.paragraph_format.page_break_before = True
        r = fonte(par.add_run(texto if nivel == 3 else texto.upper()), 12, negrito=nivel <= 2)
        if nivel == 3:
            r.font.bold = True
        r.font.color.rgb = RGBColor(0, 0, 0)
        pf = par.paragraph_format
        pf.space_before = Pt(18 if nivel == 1 else 12)
        pf.space_after = Pt(12 if nivel == 1 else 6)
        pf.line_spacing = 1.5
        pf.keep_with_next = True
        return par

    def paragrafo(self, texto: str):
        par = self.doc.add_paragraph(style="Normal")
        runs_formatados(par, texto)
        return self._fmt(par)

    def destaque(self, texto: str):
        par = self.doc.add_paragraph(style="Normal")
        runs_formatados(par, texto)
        self._fmt(par, recuo=False)
        par.paragraph_format.left_indent = Cm(1.25)
        par.paragraph_format.right_indent = Cm(1.25)
        for r in par.runs:
            r.font.bold = True
        return par

    def alineas(self, itens: list[str]):
        for i, item in enumerate(itens):
            letra = "abcdefghijklmnopqrstuvwxyz"[i]
            par = self.doc.add_paragraph(style="Normal")
            runs_formatados(par, f"{letra}) {item}")
            self._fmt(par, recuo=False, depois=3)
            par.paragraph_format.left_indent = Cm(1.25)
            par.paragraph_format.first_line_indent = Cm(-0.6)

    def numerada(self, itens: list[str]):
        for i, item in enumerate(itens, 1):
            par = self.doc.add_paragraph(style="Normal")
            runs_formatados(par, f"{i}. {item}")
            self._fmt(par, recuo=False, depois=3)
            par.paragraph_format.left_indent = Cm(1.25)
            par.paragraph_format.first_line_indent = Cm(-0.6)

    def equacao(self, texto: str):
        par = self.doc.add_paragraph(style="Normal")
        fonte(par.add_run(texto), 12, italico=True)
        return self._fmt(par, WD_ALIGN_PARAGRAPH.CENTER, recuo=False, antes=6, depois=6)

    def quadro(self, titulo: str, cabecalho: list[str], linhas: list[list[str]], fonte_txt: str,
               larguras: list[float] | None = None, tipo="Quadro"):
        if tipo == "Quadro":
            self.n_quadro += 1
            n = self.n_quadro
        else:
            self.n_tabela += 1
            n = self.n_tabela
        cap = self.doc.add_paragraph(style="Normal")
        fonte(cap.add_run(f"{tipo} {n} – {titulo}"), 10, negrito=False)
        self._fmt(cap, WD_ALIGN_PARAGRAPH.CENTER, recuo=False, entre=1.0, antes=6, depois=4)
        cap.paragraph_format.keep_with_next = True
        tab = self.doc.add_table(rows=1 + len(linhas), cols=len(cabecalho))
        tab.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordas(tab, fechado=tipo == "Quadro")
        for j, h in enumerate(cabecalho):
            celula(tab.cell(0, j), h, negrito=True)
        for i, lin in enumerate(linhas, 1):
            for j, v in enumerate(lin):
                celula(tab.cell(i, j), v)
        repetir_cabecalho(tab.rows[0])
        if larguras:
            for row in tab.rows:
                for j, w in enumerate(larguras):
                    row.cells[j].width = Cm(w)
        fnt = self.doc.add_paragraph(style="Normal")
        fonte(fnt.add_run(f"Fonte: {fonte_txt}"), 10)
        self._fmt(fnt, WD_ALIGN_PARAGRAPH.LEFT, recuo=False, entre=1.0, antes=2, depois=10)
        return n

    def referencia(self, texto: str):
        par = self.doc.add_paragraph(style="Normal")
        runs_formatados(par, texto)
        return self._fmt(par, WD_ALIGN_PARAGRAPH.LEFT, recuo=False, entre=1.0, depois=12)


def celula(cel, texto: str, negrito=False):
    cel.text = ""
    par = cel.paragraphs[0]
    runs_formatados(par, str(texto), tam=10)
    if negrito:
        for r in par.runs:
            r.font.bold = True
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.first_line_indent = Cm(0)


def bordas(tab, fechado=True):
    tbl = tab._tbl
    tblPr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    lados = ["top", "left", "bottom", "right", "insideH", "insideV"] if fechado else ["top", "bottom", "insideH"]
    for lado in lados:
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        b.append(e)
    tblPr.append(b)


def repetir_cabecalho(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trPr.append(e)


def campo_sumario(doc) -> None:
    """Substitui o conteúdo do controle de sumário por um campo TOC novo."""
    body = doc.element.body
    sdt = body.find(qn("w:sdt"))
    if sdt is None:
        return
    content = sdt.find(qn("w:sdtContent"))
    for filho in list(content):
        content.remove(filho)
    p = OxmlElement("w:p")
    for tipo, texto in (("begin", None), ("instr", ' TOC \\o "1-3" \\h \\z \\u '),
                        ("separate", None),
                        ("text", "Clique com o botão direito aqui e escolha “Atualizar campo” para gerar o sumário."),
                        ("end", None)):
        r = OxmlElement("w:r")
        if tipo in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tipo)
            if tipo == "begin":
                fc.set(qn("w:dirty"), "true")
            r.append(fc)
        elif tipo == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = texto
            r.append(it)
        else:
            t = OxmlElement("w:t")
            t.text = texto
            r.append(t)
        p.append(r)
    content.append(p)
    settings = doc.settings.element
    upd = settings.find(qn("w:updateFields"))
    if upd is None:
        upd = OxmlElement("w:updateFields")
        settings.append(upd)
    upd.set(qn("w:val"), "true")


# ------------------------------------------------------------------ principal
def main() -> None:
    doc = docx.Document(ORIGEM)
    pars = doc.paragraphs

    # Capa (0–38)
    definir_texto(pars[19], TITULO)
    # Folha de rosto (39–79)
    definir_texto(pars[39], "LUCAS DE PAULA CARVALHO MEDOLLA")
    definir_texto(pars[51], TITULO)
    definir_texto(pars[55], (
        "Projeto de Trabalho de Conclusão de Curso (TCC I) apresentado à Escola Politécnica e de "
        "Artes da Pontifícia Universidade Católica de Goiás, como parte dos requisitos para a "
        "obtenção do título de Bacharel em Ciência da Computação, sob orientação do "
        "Prof. Dr. André Luiz Barreto Esperidião."))
    # par 79 = "2026" + quebra de página + início da folha de aprovação → mantém só "2026"
    p79 = pars[79]
    vistos_quebra = False
    for r in list(p79.runs):
        if vistos_quebra:
            r._r.getparent().remove(r._r)
            continue
        if "w:br" in r._r.xml and 'type="page"' in r._r.xml:
            vistos_quebra = True
            r._r.getparent().remove(r._r)
    definir_texto(p79, "2026")
    # Folha de aprovação (80–116) não se aplica ao TCC I (proposta)
    for p in pars[80:117]:
        remover(p)
    # O texto da folha de rosto ficou mais longo: retira linhas em branco
    # para que "GOIÂNIA - GO / 2026" permaneça na mesma página
    for p in pars[63:67]:
        if not p.text.strip():
            remover(p)

    # Resumo / Abstract
    definir_texto(pars[119], RESUMO)
    pars[121].runs[0].text = "Palavras-chave: "
    for r in pars[121].runs[1:]:
        r._r.getparent().remove(r._r)
    fonte(pars[121].add_run(PALAVRAS_CHAVE), 12)
    definir_texto(pars[125], ABSTRACT)
    pars[127].runs[0].text = "Keywords: "
    for r in pars[127].runs[1:]:
        r._r.getparent().remove(r._r)
    fonte(pars[127].add_run(KEYWORDS), 12)

    campo_sumario(doc)

    # Remove o corpo antigo (capítulo 1), mantendo a quebra de seção (par 133)
    for p in pars[134:]:
        remover(p)
    body = doc.element.body
    for tbl in body.findall(qn("w:tbl")):
        body.remove(tbl)

    esc = Escritor(doc)
    corpo(esc)

    esc.titulo(1, "REFERÊNCIAS", nova_pagina=True)
    for ref in sorted(REFERENCIAS, key=lambda s: s.upper()):
        esc.referencia(ref)

    apendice(esc)

    doc.save(DESTINO)
    print(f"Gerado: {DESTINO}")


def apendice(esc: Escritor) -> None:
    tab = RAIZ / "resultados" / "tabelas"
    esc.titulo(1, "APÊNDICE A – EVIDÊNCIAS DE DISPONIBILIDADE E GRANULARIDADE DOS DADOS",
               nova_pagina=True)
    esc.paragrafo(
        "Este apêndice documenta a verificação de viabilidade realizada durante a elaboração da "
        "proposta, atendendo à recomendação de comprovar a disponibilidade e a granularidade das "
        "bases. São apresentadas apenas contagens e coberturas dos dados; nenhuma estimativa de "
        "associação é reportada, pois a análise propriamente dita será executada no TCC II.")
    fluxo = pd.read_csv(tab / "sih_fluxo_selecao.csv", encoding="utf-8-sig")
    esc.quadro("Fluxo de seleção dos registros do SIH-SUS (arquivos RDSP, competências 01/2015 a 06/2019)",
               ["Etapa", "Registros"],
               [[e, f"{int(n):,}".replace(",", ".")] for e, n in fluxo.values],
               "elaborado pelo autor a partir do SIH-SUS (DATASUS).", [12, 3], tipo="Tabela")
    por_ano = pd.read_csv(tab / "sih_internacoes_por_ano_grupo.csv", encoding="utf-8-sig")
    cols = ["ANO", "Pneumonia", "Asma", "DPOC", "Outras respiratórias", "TOTAL"]
    fmt = lambda v: f"{int(v):,}".replace(",", ".")  # noqa: E731
    esc.quadro("Internações por doenças respiratórias (CID-10 J00–J99) de residentes no município de "
               "São Paulo, por ano e grupo diagnóstico",
               ["Ano", "Pneumonia (J12–J18)", "Asma (J45–J46)", "DPOC (J40–J44)", "Outras (cap. J)", "Total"],
               [[str(r["ANO"])] + [fmt(r[c]) for c in cols[1:]] for _, r in por_ano.iterrows()],
               "elaborado pelo autor a partir do SIH-SUS (DATASUS). Nota: as internações de 2018 "
               "incluem as processadas com atraso nas competências de janeiro a junho de 2019.",
               tipo="Tabela")
    cob = pd.read_csv(tab / "qualar_cobertura_planilhas.csv", encoding="utf-8-sig")
    linhas = []
    for (pol, est), g in cob.groupby(["POLUENTE", "ESTACAO"], sort=True):
        dias = {int(a): int(d) for a, d in zip(g["ANO"], g["DIAS_COM_DADO"])}
        tipo = dict(zip(g["ANO"].astype(int), g["TIPO_EXPORTACAO"]))
        celulas = []
        for a in (2015, 2016, 2017, 2018):
            if tipo.get(a) == "AUSENTE":
                celulas.append("ausente")
            else:
                celulas.append(str(dias.get(a, 0)) + ("*" if str(tipo.get(a, "")).startswith("Média") else ""))
        linhas.append([pol, est] + celulas)
    esc.quadro("Dias com dados horários válidos por estação e ano nas planilhas obtidas do QUALAR",
               ["Poluente", "Estação", "2015", "2016", "2017", "2018"], linhas,
               "elaborado pelo autor a partir do sistema QUALAR (CETESB). (*) Planilha exportada como "
               "média móvel de 24 h. Valores muito inferiores a 365 correspondem a períodos sem "
               "dados disponíveis no QUALAR para a estação; as planilhas de Pinheiros de 2016 "
               "não estão disponíveis.",
               [2.2, 5.3, 1.8, 1.8, 1.8, 1.8], tipo="Tabela")
    diaria = pd.read_csv(tab / "qualar_cobertura_diaria.csv", encoding="utf-8-sig")
    esc.quadro("Cobertura da série diária municipal de material particulado (média das estações com "
               "pelo menos 16 médias horárias válidas no dia)",
               ["Poluente", "Ano", "Dias com exposição", "Cobertura (%)", "Estações/dia (média)"],
               [[r["POLUENTE"], str(r["ANO"]), str(r["DIAS_COM_EXPOSICAO"]),
                 f"{r['COBERTURA_%']:.1f}".replace(".", ","),
                 f"{r['MEDIA_ESTACOES_POR_DIA']:.2f}".replace(".", ",")] for _, r in diaria.iterrows()],
               "elaborado pelo autor a partir do sistema QUALAR (CETESB).", tipo="Tabela")
    esc.paragrafo(
        "As cinco estações apresentaram correlações elevadas entre si nas médias diárias de MP10 "
        "(coeficientes de Pearson entre 0,74 e 0,94) e de MP2,5 (entre 0,70 e 0,92), o que "
        "sustenta a construção de um indicador municipal de exposição a partir da média das "
        "estações, procedimento usual em estudos de séries temporais multiestação.")


if __name__ == "__main__":
    main()
