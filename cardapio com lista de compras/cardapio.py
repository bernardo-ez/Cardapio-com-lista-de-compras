"""Sorteio do cardapio da semana e persistencia do cardapio atual.

O cardapio e um dicionario assim:

    {
      "pessoas": 2,
      "dias": [
        {"dia": "Segunda", "refeicoes": {"almoço": "Strogonoff de frango",
                                          "jantar": "Sopa de legumes"}},
        ...
      ]
    }
"""

import json
import random
from pathlib import Path

import receitas as mod_receitas

PASTA_DADOS = Path(__file__).parent / "dados"
CAMINHO_CARDAPIO = PASTA_DADOS / "cardapio_atual.json"

DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")


class SemReceitasSuficientes(Exception):
    """Levantada quando nenhum prato atende aos filtros escolhidos."""


def _sorteador(disponiveis):
    """Devolve uma funcao que sorteia sem repetir enquanto houver opcoes.

    Quando a lista embaralhada acaba, ela e remontada. Assim, uma semana de 7
    dias com 5 receitas disponiveis repete o minimo possivel, em vez de sortear
    o mesmo prato tres vezes por azar.
    """
    sacola = []

    def sortear():
        if not sacola:
            sacola.extend(random.sample(disponiveis, len(disponiveis)))
        return sacola.pop()

    return sortear


def gerar(todas_receitas, pessoas=2, refeicoes=("almoço", "jantar"),
          tempo_maximo=None, apenas_vegetarianas=False, dias=DIAS):
    """Monta o cardapio da semana respeitando os filtros."""
    sorteadores = {}

    for refeicao in refeicoes:
        opcoes = mod_receitas.filtrar(
            todas_receitas,
            refeicao=refeicao,
            tempo_maximo=tempo_maximo,
            apenas_vegetarianas=apenas_vegetarianas,
        )
        if not opcoes:
            raise SemReceitasSuficientes(
                f"Nenhuma receita de {refeicao} atende a esses filtros."
            )
        sorteadores[refeicao] = _sorteador(opcoes)

    plano = []
    for dia in dias:
        escolhas = {}
        for refeicao in refeicoes:
            escolhas[refeicao] = sorteadores[refeicao]()["nome"]
        plano.append({"dia": dia, "refeicoes": escolhas})

    return {"pessoas": pessoas, "dias": plano}


def salvar(cardapio):
    PASTA_DADOS.mkdir(exist_ok=True)
    with open(CAMINHO_CARDAPIO, "w", encoding="utf-8") as arquivo:
        json.dump(cardapio, arquivo, ensure_ascii=False, indent=2)


def carregar():
    """Le o ultimo cardapio salvo. Devolve None se ainda nao existir."""
    if not CAMINHO_CARDAPIO.exists():
        return None
    with open(CAMINHO_CARDAPIO, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def trocar_prato(cardapio, todas_receitas, dia, refeicao):
    """Sorteia outro prato para um dia especifico, sem refazer a semana toda."""
    opcoes = mod_receitas.filtrar(todas_receitas, refeicao=refeicao)
    if not opcoes:
        raise SemReceitasSuficientes(f"Nenhuma receita de {refeicao} cadastrada.")

    for entrada in cardapio["dias"]:
        if entrada["dia"].lower() == dia.lower():
            atual = entrada["refeicoes"].get(refeicao)
            # evita sortear o mesmo prato que ja estava la
            candidatos = [r for r in opcoes if r["nome"] != atual] or opcoes
            entrada["refeicoes"][refeicao] = random.choice(candidatos)["nome"]
            return entrada["refeicoes"][refeicao]

    raise ValueError(f"Dia nao encontrado no cardapio: {dia}")


def tempo_total(cardapio, mapa_receitas):
    """Soma o tempo de preparo da semana inteira, em minutos."""
    total = 0
    for entrada in cardapio["dias"]:
        for nome in entrada["refeicoes"].values():
            receita = mapa_receitas.get(nome)
            if receita:
                total += receita.get("tempo_minutos", 0)
    return total


def linhas_para_tela(cardapio):
    """Monta as linhas de texto do cardapio para imprimir no terminal."""
    refeicoes = []
    for entrada in cardapio["dias"]:
        for refeicao in entrada["refeicoes"]:
            if refeicao not in refeicoes:
                refeicoes.append(refeicao)

    cabecalho = f"  {'DIA':<10}" + "".join(f"{r.upper():<34}" for r in refeicoes)
    linhas = [cabecalho, "  " + "-" * (10 + 34 * len(refeicoes))]

    for entrada in cardapio["dias"]:
        linha = f"  {entrada['dia']:<10}"
        for refeicao in refeicoes:
            linha += f"{entrada['refeicoes'].get(refeicao, '-'):<34}"
        linhas.append(linha)

    return linhas
