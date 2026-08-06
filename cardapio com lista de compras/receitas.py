"""Leitura e escrita do arquivo de receitas (JSON) e filtros de busca.

O JSON foi escolhido no lugar do banco de dados porque uma receita tem listas
dentro dela (ingredientes e modo de preparo), e isso encaixa direto em
dicionarios e listas do Python.
"""

import json
from pathlib import Path

PASTA_DADOS = Path(__file__).parent / "dados"
CAMINHO_RECEITAS = PASTA_DADOS / "receitas.json"

REFEICOES = ("almoço", "jantar", "lanche")
UNIDADES = ("g", "ml", "un", "a gosto")

# Ordem em que as secoes aparecem na lista de compras (a ordem do supermercado)
SECOES = ("Hortifruti", "Açougue", "Laticínios", "Padaria", "Mercearia", "Bebidas")


def carregar():
    """Le o arquivo de receitas e devolve a lista de dicionarios."""
    if not CAMINHO_RECEITAS.exists():
        return []

    with open(CAMINHO_RECEITAS, "r", encoding="utf-8") as arquivo:
        conteudo = json.load(arquivo)

    return conteudo.get("receitas", [])


def salvar(receitas):
    """Grava a lista de receitas de volta no JSON."""
    PASTA_DADOS.mkdir(exist_ok=True)
    with open(CAMINHO_RECEITAS, "w", encoding="utf-8") as arquivo:
        json.dump({"receitas": receitas}, arquivo, ensure_ascii=False, indent=2)


def adicionar(receita):
    """Acrescenta uma receita ao arquivo."""
    receitas = carregar()
    receitas.append(receita)
    salvar(receitas)
    return len(receitas)


def por_nome(receitas):
    """Monta um dicionario {nome_da_receita: receita} para busca rapida.

    Assim o cardapio guarda so o nome da receita e a gente recupera os dados
    completos sem percorrer a lista toda de novo.
    """
    return {receita["nome"]: receita for receita in receitas}


def filtrar(receitas, refeicao=None, tempo_maximo=None, apenas_vegetarianas=False):
    """Devolve as receitas que atendem aos filtros informados."""
    resultado = []

    for receita in receitas:
        if refeicao and refeicao not in receita.get("refeicoes", []):
            continue
        if tempo_maximo and receita.get("tempo_minutos", 0) > tempo_maximo:
            continue
        if apenas_vegetarianas and "vegetariano" not in receita.get("tags", []):
            continue
        resultado.append(receita)

    return resultado


def buscar(receitas, texto):
    """Busca receitas cujo nome contenha o texto digitado."""
    texto = texto.strip().lower()
    return [r for r in receitas if texto in r["nome"].lower()]


def ingredientes_distintos(receitas):
    """Lista todos os ingredientes que aparecem nas receitas, sem repetir.

    Devolve uma lista de tuplas (item, unidade, secao) ordenada por secao e
    nome. Usada para montar a planilha de precos.
    """
    vistos = {}

    for receita in receitas:
        for ingrediente in receita["ingredientes"]:
            if ingrediente["unidade"] == "a gosto":
                continue  # sal, orégano e afins não entram na conta de preço
            chave = ingrediente["item"].lower()
            if chave not in vistos:
                vistos[chave] = (
                    ingrediente["item"],
                    ingrediente["unidade"],
                    ingrediente.get("secao", "Mercearia"),
                )

    def ordem(dados):
        item, _, secao = dados
        posicao = SECOES.index(secao) if secao in SECOES else len(SECOES)
        return (posicao, item.lower())

    return sorted(vistos.values(), key=ordem)


def resumo(receita):
    """Texto curto de uma receita, para listar na tela."""
    tags = ", ".join(receita.get("tags", [])) or "-"
    refeicoes = "/".join(receita.get("refeicoes", []))
    return (
        f"{receita['nome']:<32}{receita['tempo_minutos']:>3} min  "
        f"{receita['porcoes']} porções  [{refeicoes}]  {tags}"
    )
