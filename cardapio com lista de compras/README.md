# Chef da Semana

Planejador de cardápio semanal que sorteia o almoço e o jantar dos sete dias,
soma os ingredientes de todas as receitas e devolve uma **lista de compras
organizada por seção do mercado** — com custo estimado, em **PDF** e em
**Excel**.

O problema que ele resolve: decidir o que cozinhar é chato, e montar a lista de
compras conferindo receita por receita é pior ainda. Aqui as duas coisas saem
de um comando só.

---

## O que ele faz

- Sorteia o cardápio da semana com filtros: número de pessoas, tempo máximo de
  preparo e opção só de receitas vegetarianas
- Sorteio inteligente: em vez de escolher aleatoriamente a cada dia, embaralha
  as receitas disponíveis e vai tirando da "sacola", então um prato só repete
  quando as opções acabam
- Troca o prato de um dia específico sem refazer a semana inteira
- **Ajusta as quantidades para o tamanho da casa**: uma receita que rende 4
  porções tem os ingredientes recalculados quando a casa tem 2 pessoas
- Junta ingredientes repetidos de receitas diferentes em uma linha só
- Converte as medidas para as de compra (600 g viram 0,6 kg) e arredonda
  unidades para cima, porque não dá para comprar 2,4 ovos
- Calcula o custo da semana a partir de uma planilha de preços que você preenche
- Exporta um PDF com o cardápio e a lista com quadradinho para ir marcando, e
  uma planilha com três abas: cardápio, lista de compras e custo por seção com
  gráfico de pizza

---

## Como rodar

```bash
pip install -r requirements.txt
```

```bash
python main.py
```

Roteiro sugerido:

1. opção **1** — sorteia o cardápio da semana
2. opção **7** — gera a planilha de preços já preenchida com todos os
   ingredientes; abra e coloque os valores do seu mercado
3. opção **5** — mostra a lista de compras com o custo e gera o PDF
4. opção **6** — exporta tudo para Excel

O projeto já vem com 12 receitas em `dados/receitas.json`, e novas podem ser
cadastradas pela opção 8.

---

## Estrutura do projeto

```
03-chef-da-semana/
├── main.py             # menu do terminal
├── receitas.py         # leitura/escrita do JSON e filtros
├── cardapio.py         # sorteio da semana e cardápio salvo
├── lista_compras.py    # agregação de ingredientes, conversões e preços
├── exportar.py         # PDF (fpdf2) e Excel (openpyxl)
├── dados/
│   ├── receitas.json   # o "banco" de receitas
│   ├── cardapio_atual.json  # criado ao sortear
│   └── precos.xlsx     # criado pela opção 7
└── saidas/             # PDFs e planilhas geradas
```

---

## Por que JSON e não banco de dados

Uma receita tem listas dentro dela: vários ingredientes e vários passos de
preparo. Em SQLite isso viraria três tabelas e um `JOIN` para montar de volta.
Em JSON, a receita inteira já é um dicionário com listas dentro — que é
exatamente a estrutura que o Python usa para trabalhar com ela.

## A parte mais interessante do código

Somar os ingredientes é o coração do projeto. O truque é usar um **dicionário
com chave composta** — `(nome_do_ingrediente, unidade)`:

```python
quantidade, unidade_base = converter(ingrediente["quantidade"] * fator, unidade)
chave = (item.lower(), unidade_base)

if chave in acumulado:
    acumulado[chave]["quantidade"] += quantidade
else:
    acumulado[chave] = {...}
```

Assim, os 600 g de frango do strogonoff e os 400 g do frango grelhado viram uma
linha só de 1 kg, mesmo aparecendo em receitas diferentes. A unidade entra na
chave para nunca somar 2 unidades de tomate com 300 g de tomate.

---

## Tecnologias

| O quê | Para quê |
|---|---|
| `json` | banco de receitas e cardápio salvo |
| `openpyxl` | planilha de preços e exportação com gráfico |
| `fpdf2` | cardápio e lista de compras em PDF |
| `random` | sorteio sem repetição |
| `math` | arredondamento das quantidades de compra |
