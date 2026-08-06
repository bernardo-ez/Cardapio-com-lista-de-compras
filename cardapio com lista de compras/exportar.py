"""Exportacao do cardapio e da lista de compras para PDF e Excel."""

from datetime import date
from pathlib import Path

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.chart import PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import lista_compras as mod_lista

PASTA_SAIDA = Path(__file__).parent / "saidas"

VERDE = (74, 124, 63)
VERDE_CLARO = (235, 243, 232)
CINZA = (120, 120, 120)


# =========================== PDF ===========================================

class CardapioPDF(FPDF):
    def __init__(self, subtitulo):
        super().__init__()
        self.subtitulo = subtitulo
        self.set_auto_page_break(auto=True, margin=18)

    def header(self):
        self.set_fill_color(*VERDE)
        self.rect(0, 0, self.w, 24, style="F")

        self.set_xy(self.l_margin, 6)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 8, "Chef da Semana")

        self.set_xy(self.l_margin, 14)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 5, self.subtitulo)

        self.set_text_color(0, 0, 0)
        self.set_y(32)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*CINZA)
        self.cell(0, 6, f"Página {self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)


def _titulo_secao(pdf, texto):
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*VERDE)
    pdf.cell(0, 8, texto)
    pdf.ln(10)
    pdf.set_text_color(0, 0, 0)


def _tabela_cardapio(pdf, cardapio):
    """Tabela dos sete dias com almoco e jantar."""
    largura_util = pdf.w - pdf.l_margin - pdf.r_margin

    nomes_refeicoes = []
    for entrada in cardapio["dias"]:
        for refeicao in entrada["refeicoes"]:
            if refeicao not in nomes_refeicoes:
                nomes_refeicoes.append(refeicao)

    largura_dia = 26
    largura_prato = (largura_util - largura_dia) / len(nomes_refeicoes)

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*VERDE)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(largura_dia, 8, "  DIA", fill=True)
    for refeicao in nomes_refeicoes:
        pdf.cell(largura_prato, 8, f"  {refeicao.upper()}", fill=True)
    pdf.ln(8)
    pdf.set_text_color(0, 0, 0)

    pdf.set_font("Helvetica", "", 9)
    for indice, entrada in enumerate(cardapio["dias"]):
        if indice % 2 == 0:
            pdf.set_fill_color(*VERDE_CLARO)
            pdf.rect(pdf.l_margin, pdf.get_y(), largura_util, 8, style="F")

        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(largura_dia, 8, f"  {entrada['dia']}")
        pdf.set_font("Helvetica", "", 9)
        for refeicao in nomes_refeicoes:
            prato = entrada["refeicoes"].get(refeicao, "-")
            if len(prato) > 34:
                prato = prato[:31] + "..."
            pdf.cell(largura_prato, 8, f"  {prato}")
        pdf.ln(8)

    pdf.ln(6)


def _lista_de_compras(pdf, lista, mostrar_custo):
    """Lista agrupada por secao do mercado, com quadradinho para marcar."""
    largura_util = pdf.w - pdf.l_margin - pdf.r_margin
    secao_atual = None

    pdf.set_font("Helvetica", "", 10)
    for item in lista["itens"]:
        if pdf.get_y() > pdf.h - 35:
            pdf.add_page()
            secao_atual = None

        if item["secao"] != secao_atual:
            secao_atual = item["secao"]
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(*VERDE)
            pdf.cell(0, 7, secao_atual)
            pdf.ln(7)
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Helvetica", "", 10)

        y = pdf.get_y()
        pdf.rect(pdf.l_margin + 2, y + 1.5, 3.5, 3.5, style="D")

        pdf.set_xy(pdf.l_margin + 9, y)
        pdf.cell(70, 6, item["item"])
        pdf.cell(28, 6, mod_lista.formatar_quantidade(item))

        if mostrar_custo:
            preco = item.get("custo", 0)
            texto = f"R$ {preco:.2f}".replace(".", ",") if preco else "-"
            pdf.set_text_color(*CINZA)
            pdf.cell(largura_util - 107, 6, texto, align="R")
            pdf.set_text_color(0, 0, 0)

        pdf.ln(6)

    if lista["a_gosto"]:
        pdf.ln(3)
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*CINZA)
        pdf.multi_cell(
            largura_util,
            5,
            "Confira se tem em casa (usados a gosto): " + ", ".join(lista["a_gosto"]) + ".",
        )
        pdf.set_text_color(0, 0, 0)


def gerar_pdf(cardapio, lista, custo_total=None, nome_arquivo=None):
    """Gera o PDF com o cardapio da semana e a lista de compras."""
    hoje = date.today().strftime("%d/%m/%Y")
    pessoas = lista["pessoas"]
    subtitulo = f"Cardápio para {pessoas} pessoa(s)  |  gerado em {hoje}"

    pdf = CardapioPDF(subtitulo=subtitulo)
    pdf.add_page()

    _titulo_secao(pdf, "Cardápio da semana")
    _tabela_cardapio(pdf, cardapio)

    _titulo_secao(pdf, "Lista de compras")
    _lista_de_compras(pdf, lista, mostrar_custo=custo_total is not None)

    if custo_total:
        pdf.ln(4)
        largura_util = pdf.w - pdf.l_margin - pdf.r_margin
        y = pdf.get_y()
        pdf.set_fill_color(*VERDE_CLARO)
        pdf.rect(pdf.l_margin, y, largura_util, 12, style="F")
        pdf.set_xy(pdf.l_margin + 5, y + 3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(60, 6, "Custo estimado")
        texto = f"R$ {custo_total:.2f}".replace(".", ",")
        pdf.cell(largura_util - 70, 6, texto, align="R")
        pdf.ln(14)

    PASTA_SAIDA.mkdir(exist_ok=True)
    if nome_arquivo is None:
        nome_arquivo = f"cardapio_{date.today().strftime('%Y-%m-%d')}.pdf"
    caminho = PASTA_SAIDA / nome_arquivo
    pdf.output(str(caminho))
    return caminho


# =========================== Excel =========================================

_LINHA = Side(style="thin", color="C6D9C0")
BORDA = Border(left=_LINHA, right=_LINHA, top=_LINHA, bottom=_LINHA)
FONTE_CABECALHO = Font(bold=True, color="FFFFFF")
FUNDO_CABECALHO = PatternFill("solid", fgColor="4A7C3F")


def _cabecalho_excel(aba, titulos, linha=1):
    for coluna, titulo in enumerate(titulos, start=1):
        celula = aba.cell(row=linha, column=coluna, value=titulo)
        celula.font = FONTE_CABECALHO
        celula.fill = FUNDO_CABECALHO
        celula.alignment = Alignment(horizontal="center")
        celula.border = BORDA


def _aba_cardapio(aba, cardapio, mapa_receitas):
    aba.title = "Cardápio"

    nomes_refeicoes = []
    for entrada in cardapio["dias"]:
        for refeicao in entrada["refeicoes"]:
            if refeicao not in nomes_refeicoes:
                nomes_refeicoes.append(refeicao)

    titulos = ["Dia"] + [r.capitalize() for r in nomes_refeicoes] + ["Tempo total (min)"]
    _cabecalho_excel(aba, titulos)

    for indice, entrada in enumerate(cardapio["dias"]):
        linha = indice + 2
        aba.cell(row=linha, column=1, value=entrada["dia"]).font = Font(bold=True)

        minutos_do_dia = 0
        for posicao, refeicao in enumerate(nomes_refeicoes, start=2):
            nome_prato = entrada["refeicoes"].get(refeicao, "-")
            aba.cell(row=linha, column=posicao, value=nome_prato)
            receita = mapa_receitas.get(nome_prato)
            if receita:
                minutos_do_dia += receita.get("tempo_minutos", 0)

        aba.cell(row=linha, column=len(titulos), value=minutos_do_dia)

    aba.column_dimensions["A"].width = 12
    for coluna in range(2, len(titulos)):
        aba.column_dimensions[get_column_letter(coluna)].width = 34
    aba.column_dimensions[get_column_letter(len(titulos))].width = 18
    aba.freeze_panes = "A2"


def _aba_lista(aba, lista, mostrar_custo):
    aba.title = "Lista de compras"
    titulos = ["Seção", "Ingrediente", "Quantidade", "Unidade"]
    if mostrar_custo:
        titulos += ["Preço unitário", "Custo"]
    _cabecalho_excel(aba, titulos)

    for indice, item in enumerate(lista["itens"]):
        linha = indice + 2
        aba.cell(row=linha, column=1, value=item["secao"])
        aba.cell(row=linha, column=2, value=item["item"])
        aba.cell(row=linha, column=3, value=item["quantidade"])
        aba.cell(row=linha, column=4, value=item["unidade"])

        if mostrar_custo:
            celula_preco = aba.cell(row=linha, column=5, value=item.get("preco_unitario", 0))
            celula_preco.number_format = 'R$ #,##0.00'
            # custo como formula: se o preco for corrigido na planilha, o total acompanha
            celula_custo = aba.cell(row=linha, column=6, value=f"=C{linha}*E{linha}")
            celula_custo.number_format = 'R$ #,##0.00'

    ultima = len(lista["itens"]) + 1
    if mostrar_custo and lista["itens"]:
        linha_total = ultima + 1
        aba.cell(row=linha_total, column=5, value="TOTAL").font = Font(bold=True)
        celula = aba.cell(row=linha_total, column=6, value=f"=SUM(F2:F{ultima})")
        celula.font = Font(bold=True)
        celula.number_format = 'R$ #,##0.00'

    larguras = {"A": 15, "B": 26, "C": 13, "D": 11, "E": 16, "F": 14}
    for coluna, largura in larguras.items():
        aba.column_dimensions[coluna].width = largura
    aba.freeze_panes = "A2"
    aba.auto_filter.ref = f"A1:{'F' if mostrar_custo else 'D'}{max(2, ultima)}"


def _aba_custos(aba, itens):
    aba.title = "Custo por seção"
    _cabecalho_excel(aba, ["Seção", "Custo (R$)"])

    dados = mod_lista.custo_por_secao(itens)
    for indice, (secao, custo) in enumerate(dados):
        linha = indice + 2
        aba.cell(row=linha, column=1, value=secao)
        celula = aba.cell(row=linha, column=2, value=round(custo, 2))
        celula.number_format = 'R$ #,##0.00'

    aba.column_dimensions["A"].width = 20
    aba.column_dimensions["B"].width = 16

    if dados:
        grafico = PieChart()
        grafico.title = "Onde o dinheiro do mercado vai"
        grafico.height = 9
        grafico.width = 13

        valores = Reference(aba, min_col=2, min_row=1, max_row=len(dados) + 1)
        rotulos = Reference(aba, min_col=1, min_row=2, max_row=len(dados) + 1)
        grafico.add_data(valores, titles_from_data=True)
        grafico.set_categories(rotulos)
        aba.add_chart(grafico, "D2")


def gerar_excel(cardapio, lista, mapa_receitas, mostrar_custo=True, nome_arquivo=None):
    """Gera a planilha com cardapio, lista de compras e custo por secao."""
    planilha = Workbook()
    _aba_cardapio(planilha.active, cardapio, mapa_receitas)
    _aba_lista(planilha.create_sheet(), lista, mostrar_custo)
    if mostrar_custo:
        _aba_custos(planilha.create_sheet(), lista["itens"])

    PASTA_SAIDA.mkdir(exist_ok=True)
    if nome_arquivo is None:
        nome_arquivo = f"cardapio_{date.today().strftime('%Y-%m-%d')}.xlsx"
    caminho = PASTA_SAIDA / nome_arquivo
    planilha.save(caminho)
    return caminho
