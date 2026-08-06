"""Transforma o cardapio da semana em lista de compras (e no custo estimado).

Duas coisas acontecem aqui:
  1. as quantidades sao ajustadas para o numero de pessoas da casa;
  2. ingredientes repetidos em receitas diferentes viram uma linha so.
"""

import math
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

import receitas as mod_receitas

PASTA_DADOS = Path(__file__).parent / "dados"
CAMINHO_PRECOS = PASTA_DADOS / "precos.xlsx"

# unidade da receita -> (unidade de compra, fator de conversao)
CONVERSOES = {
    "g": ("kg", 0.001),
    "kg": ("kg", 1.0),
    "ml": ("L", 0.001),
    "l": ("L", 1.0),
    "un": ("un", 1.0),
}


def converter(quantidade, unidade):
    """Converte a medida da receita para a medida de compra.

    600 g viram 0,6 kg; 500 ml viram 0,5 L; unidades continuam unidades.
    """
    unidade_base, fator = CONVERSOES.get(unidade.lower(), ("un", 1.0))
    return quantidade * fator, unidade_base


def arredondar_compra(quantidade, unidade):
    """Arredonda pensando em quem vai comprar.

    Nao da para comprar 2,4 ovos: unidades sobem para o proximo inteiro. Peso e
    volume ficam com duas casas.
    """
    if unidade == "un":
        return math.ceil(quantidade)
    return round(quantidade, 2)


def montar(cardapio, mapa_receitas):
    """Gera a lista de compras a partir do cardapio.

    Devolve um dicionario com os itens agregados, os temperos "a gosto" e
    quantas vezes cada receita aparece na semana.
    """
    pessoas = cardapio.get("pessoas", 2)
    acumulado = {}   # chave: (item_minusculo, unidade_base)
    a_gosto = {}     # nome do tempero -> secao
    vezes_por_receita = {}

    for entrada in cardapio["dias"]:
        for nome_receita in entrada["refeicoes"].values():
            receita = mapa_receitas.get(nome_receita)
            if receita is None:
                continue

            vezes_por_receita[nome_receita] = vezes_por_receita.get(nome_receita, 0) + 1

            # quanto a receita precisa crescer (ou encolher) para a casa toda
            porcoes = receita.get("porcoes", 1) or 1
            fator = pessoas / porcoes

            for ingrediente in receita["ingredientes"]:
                item = ingrediente["item"]
                unidade = ingrediente["unidade"]
                secao = ingrediente.get("secao", "Mercearia")

                if unidade == "a gosto":
                    a_gosto[item] = secao
                    continue

                quantidade, unidade_base = converter(
                    ingrediente["quantidade"] * fator, unidade
                )
                chave = (item.lower(), unidade_base)

                if chave in acumulado:
                    acumulado[chave]["quantidade"] += quantidade
                else:
                    acumulado[chave] = {
                        "item": item,
                        "quantidade": quantidade,
                        "unidade": unidade_base,
                        "secao": secao,
                    }

    itens = list(acumulado.values())
    for item in itens:
        item["quantidade"] = arredondar_compra(item["quantidade"], item["unidade"])

    def ordem(item):
        secao = item["secao"]
        posicao = (
            mod_receitas.SECOES.index(secao)
            if secao in mod_receitas.SECOES
            else len(mod_receitas.SECOES)
        )
        return (posicao, item["item"].lower())

    itens.sort(key=ordem)

    return {
        "pessoas": pessoas,
        "itens": itens,
        "a_gosto": sorted(a_gosto.keys()),
        "receitas_usadas": vezes_por_receita,
    }


def gerar_planilha_precos(todas_receitas):
    """Cria (ou atualiza) a planilha de precos com todos os ingredientes.

    Se o arquivo ja existir, os precos que voce digitou sao preservados e apenas
    os ingredientes novos entram com o valor zerado.
    """
    precos_atuais = carregar_precos()

    planilha = Workbook()
    aba = planilha.active
    aba.title = "Preços"

    cabecalho = ("Ingrediente", "Unidade", "Preço por unidade (R$)")
    for coluna, titulo in enumerate(cabecalho, start=1):
        celula = aba.cell(row=1, column=coluna, value=titulo)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="4A7C3F")
        celula.alignment = Alignment(horizontal="center")

    linha = 2
    for item, unidade_receita, _secao in mod_receitas.ingredientes_distintos(todas_receitas):
        _, unidade_base = converter(1, unidade_receita)
        salvo = precos_atuais.get(item.lower())

        aba.cell(row=linha, column=1, value=item)
        aba.cell(row=linha, column=2, value=unidade_base)
        celula = aba.cell(row=linha, column=3, value=salvo["preco"] if salvo else 0)
        celula.number_format = 'R$ #,##0.00'
        linha += 1

    aba.column_dimensions["A"].width = 26
    aba.column_dimensions["B"].width = 12
    aba.column_dimensions["C"].width = 24
    aba.freeze_panes = "A2"

    PASTA_DADOS.mkdir(exist_ok=True)
    planilha.save(CAMINHO_PRECOS)
    return CAMINHO_PRECOS


def carregar_precos():
    """Le a planilha de precos e devolve {ingrediente: {'unidade', 'preco'}}."""
    if not CAMINHO_PRECOS.exists():
        return {}

    planilha = load_workbook(CAMINHO_PRECOS, data_only=True)
    aba = planilha["Preços"] if "Preços" in planilha.sheetnames else planilha.active

    precos = {}
    for linha in aba.iter_rows(min_row=2, values_only=True):
        if not linha or linha[0] is None:
            continue
        item = str(linha[0]).strip()
        unidade = str(linha[1]).strip() if len(linha) > 1 and linha[1] else "un"
        try:
            preco = float(linha[2]) if len(linha) > 2 and linha[2] is not None else 0.0
        except (TypeError, ValueError):
            preco = 0.0
        precos[item.lower()] = {"unidade": unidade, "preco": preco}

    return precos


def aplicar_precos(lista):
    """Calcula o custo de cada item da lista usando a planilha de precos.

    Devolve (itens_com_custo, custo_total, itens_sem_preco).
    """
    precos = carregar_precos()
    total = 0.0
    sem_preco = []

    for item in lista["itens"]:
        registro = precos.get(item["item"].lower())
        preco_unitario = registro["preco"] if registro else 0.0

        item["preco_unitario"] = preco_unitario
        item["custo"] = round(item["quantidade"] * preco_unitario, 2)
        total += item["custo"]

        if preco_unitario == 0:
            sem_preco.append(item["item"])

    return lista["itens"], round(total, 2), sem_preco


def custo_por_secao(itens):
    """Agrupa o custo por secao do mercado. Devolve lista de tuplas."""
    totais = {}
    for item in itens:
        secao = item["secao"]
        totais[secao] = totais.get(secao, 0) + item.get("custo", 0)

    return sorted(totais.items(), key=lambda par: par[1], reverse=True)


def formatar_quantidade(item):
    """Texto da quantidade: '0,6 kg', '3 un', '1,5 L'."""
    quantidade = item["quantidade"]
    if item["unidade"] == "un":
        return f"{int(quantidade)} un"
    texto = f"{quantidade:.2f}".rstrip("0").rstrip(".")
    return f"{texto.replace('.', ',')} {item['unidade']}"
