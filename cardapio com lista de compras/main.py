"""Chef da Semana - programa principal (menu do terminal).

Execute com:  python main.py
"""

import cardapio as mod_cardapio
import exportar
import lista_compras as mod_lista
import receitas as mod_receitas

LARGURA = 74


def titulo(texto):
    print()
    print("=" * LARGURA)
    print(texto.center(LARGURA))
    print("=" * LARGURA)


def perguntar_inteiro(pergunta, padrao):
    resposta = input(f"{pergunta} [{padrao}]: ").strip()
    if not resposta:
        return padrao
    if not resposta.isdigit() or int(resposta) < 1:
        print("Valor inválido, usando o padrão.")
        return padrao
    return int(resposta)


def sim_ou_nao(pergunta, padrao=False):
    marca = "s/N" if not padrao else "S/n"
    resposta = input(f"{pergunta} ({marca}): ").strip().lower()
    if not resposta:
        return padrao
    return resposta.startswith("s")


def exigir_cardapio():
    """Recupera o cardapio salvo, avisando quando ainda nao existe nenhum."""
    plano = mod_cardapio.carregar()
    if plano is None:
        print("\nNenhum cardápio gerado ainda. Use a opção 1 primeiro.")
    return plano


# ----------------------------- opcoes do menu ------------------------------

def sortear_cardapio():
    titulo("SORTEAR CARDÁPIO DA SEMANA")
    todas = mod_receitas.carregar()
    if not todas:
        print("Nenhuma receita cadastrada. Verifique o arquivo dados/receitas.json.")
        return

    pessoas = perguntar_inteiro("Quantas pessoas vão comer?", 2)

    refeicoes = ["almoço", "jantar"]
    if not sim_ou_nao("Incluir jantar no cardápio?", padrao=True):
        refeicoes = ["almoço"]

    apenas_vegetarianas = sim_ou_nao("Somente receitas vegetarianas?")

    tempo = input("Tempo máximo de preparo em minutos (Enter = sem limite): ").strip()
    tempo_maximo = int(tempo) if tempo.isdigit() else None

    try:
        plano = mod_cardapio.gerar(
            todas,
            pessoas=pessoas,
            refeicoes=tuple(refeicoes),
            tempo_maximo=tempo_maximo,
            apenas_vegetarianas=apenas_vegetarianas,
        )
    except mod_cardapio.SemReceitasSuficientes as erro:
        print(f"\n{erro}")
        print("Tente afrouxar os filtros ou cadastrar mais receitas.")
        return

    mod_cardapio.salvar(plano)
    mostrar_cardapio(plano)
    print("\nCardápio salvo. Use a opção 5 para gerar a lista de compras.")


def mostrar_cardapio(plano=None):
    if plano is None:
        plano = exigir_cardapio()
        if plano is None:
            return

    titulo("CARDÁPIO DA SEMANA")
    for linha in mod_cardapio.linhas_para_tela(plano):
        print(linha)

    mapa = mod_receitas.por_nome(mod_receitas.carregar())
    minutos = mod_cardapio.tempo_total(plano, mapa)
    print(f"\n  Para {plano['pessoas']} pessoa(s).")
    print(f"  Tempo de cozinha na semana: {minutos // 60}h{minutos % 60:02d}min")


def trocar_prato():
    plano = exigir_cardapio()
    if plano is None:
        return

    mostrar_cardapio(plano)
    dia = input("\nQual dia quer trocar? ").strip()
    refeicao = input("Qual refeição (almoço/jantar)? ").strip().lower()

    try:
        novo = mod_cardapio.trocar_prato(plano, mod_receitas.carregar(), dia, refeicao)
    except (ValueError, mod_cardapio.SemReceitasSuficientes) as erro:
        print(f"\n{erro}")
        return

    mod_cardapio.salvar(plano)
    print(f"\n{dia} - {refeicao}: agora é {novo}.")


def ver_receita():
    titulo("VER RECEITA")
    todas = mod_receitas.carregar()
    procurado = input("Nome (ou parte do nome) da receita: ").strip()
    if not procurado:
        return

    encontradas = mod_receitas.buscar(todas, procurado)
    if not encontradas:
        print("Nenhuma receita encontrada com esse nome.")
        return

    if len(encontradas) > 1:
        print("\nEncontrei mais de uma:")
        for numero, receita in enumerate(encontradas, start=1):
            print(f"  {numero} - {receita['nome']}")
        escolha = input("Escolha: ").strip()
        if not escolha.isdigit() or not 1 <= int(escolha) <= len(encontradas):
            print("Opção inválida.")
            return
        receita = encontradas[int(escolha) - 1]
    else:
        receita = encontradas[0]

    titulo(receita["nome"].upper())
    print(f"  Tempo: {receita['tempo_minutos']} min   |   Rende: {receita['porcoes']} porções")
    if receita.get("tags"):
        print(f"  Tags: {', '.join(receita['tags'])}")

    print("\n  INGREDIENTES")
    for ingrediente in receita["ingredientes"]:
        if ingrediente["unidade"] == "a gosto":
            print(f"    - {ingrediente['item']} a gosto")
        else:
            print(f"    - {ingrediente['quantidade']}{ingrediente['unidade']} de {ingrediente['item']}")

    print("\n  MODO DE PREPARO")
    for numero, passo in enumerate(receita["modo_preparo"], start=1):
        print(f"    {numero}. {passo}")


def gerar_lista():
    plano = exigir_cardapio()
    if plano is None:
        return

    todas = mod_receitas.carregar()
    mapa = mod_receitas.por_nome(todas)
    lista = mod_lista.montar(plano, mapa)

    itens, custo_total, sem_preco = mod_lista.aplicar_precos(lista)
    tem_precos = custo_total > 0

    titulo("LISTA DE COMPRAS")
    secao_atual = None
    for item in itens:
        if item["secao"] != secao_atual:
            secao_atual = item["secao"]
            print(f"\n  {secao_atual.upper()}")
        quantidade = mod_lista.formatar_quantidade(item)
        if tem_precos and item.get("custo"):
            custo = f"R$ {item['custo']:.2f}".replace(".", ",")
            print(f"    [ ] {item['item']:<24}{quantidade:>12}{custo:>12}")
        else:
            print(f"    [ ] {item['item']:<24}{quantidade:>12}")

    if lista["a_gosto"]:
        print(f"\n  Confira se tem em casa: {', '.join(lista['a_gosto'])}")

    if tem_precos:
        total = f"R$ {custo_total:.2f}".replace(".", ",")
        print(f"\n  Custo estimado da semana: {total}")
        if sem_preco:
            print(f"  Sem preço cadastrado ({len(sem_preco)} itens): {', '.join(sem_preco[:5])}...")
    else:
        print("\n  Preços não cadastrados. Use a opção 7 para criar a planilha de preços.")

    if sim_ou_nao("\nGerar o PDF do cardápio + lista?", padrao=True):
        caminho = exportar.gerar_pdf(
            plano, lista, custo_total=custo_total if tem_precos else None
        )
        print(f"\nPDF criado em: {caminho}")


def exportar_excel():
    plano = exigir_cardapio()
    if plano is None:
        return

    todas = mod_receitas.carregar()
    mapa = mod_receitas.por_nome(todas)
    lista = mod_lista.montar(plano, mapa)
    _, custo_total, _ = mod_lista.aplicar_precos(lista)

    caminho = exportar.gerar_excel(plano, lista, mapa, mostrar_custo=custo_total > 0)
    print(f"\nPlanilha criada em: {caminho}")


def planilha_de_precos():
    titulo("PLANILHA DE PREÇOS")
    todas = mod_receitas.carregar()
    caminho = mod_lista.gerar_planilha_precos(todas)
    print(f"\nPlanilha criada/atualizada em: {caminho}")
    print("Abra o arquivo, preencha os preços e volte para gerar a lista com o custo.")
    print("Os preços já preenchidos são preservados quando a planilha é atualizada.")


def cadastrar_receita():
    titulo("NOVA RECEITA")

    nome = input("Nome da receita: ").strip()
    if not nome:
        print("Nome obrigatório. Cadastro cancelado.")
        return

    print(f"\nRefeições ({', '.join(mod_receitas.REFEICOES)}) - separe por vírgula:")
    escolhidas = input("Refeições: ").strip().lower()
    lista_refeicoes = [r.strip() for r in escolhidas.split(",") if r.strip() in mod_receitas.REFEICOES]
    if not lista_refeicoes:
        print("Nenhuma refeição válida. Cadastro cancelado.")
        return

    tempo = perguntar_inteiro("Tempo de preparo (min)", 30)
    porcoes = perguntar_inteiro("Rende quantas porções?", 2)

    tags = [t.strip() for t in input("Tags (separe por vírgula, opcional): ").split(",") if t.strip()]

    print("\nIngredientes (Enter no nome encerra):")
    ingredientes = []
    while True:
        item = input("  Ingrediente: ").strip()
        if not item:
            break

        unidade = input(f"  Unidade ({' / '.join(mod_receitas.UNIDADES)}): ").strip().lower()
        if unidade not in mod_receitas.UNIDADES:
            print("  Unidade inválida, ingrediente ignorado.")
            continue

        if unidade == "a gosto":
            quantidade = 0
        else:
            texto = input("  Quantidade: ").strip()
            if not texto.replace(".", "").isdigit():
                print("  Quantidade inválida, ingrediente ignorado.")
                continue
            quantidade = float(texto) if "." in texto else int(texto)

        print(f"  Seções: {', '.join(mod_receitas.SECOES)}")
        secao = input("  Seção: ").strip().title()
        if secao not in mod_receitas.SECOES:
            secao = "Mercearia"

        ingredientes.append(
            {"item": item, "quantidade": quantidade, "unidade": unidade, "secao": secao}
        )
        print()

    if not ingredientes:
        print("Receita sem ingredientes. Cadastro cancelado.")
        return

    print("Modo de preparo (um passo por linha, Enter vazio encerra):")
    passos = []
    while True:
        passo = input(f"  Passo {len(passos) + 1}: ").strip()
        if not passo:
            break
        passos.append(passo)

    mod_receitas.adicionar(
        {
            "nome": nome,
            "refeicoes": lista_refeicoes,
            "tempo_minutos": tempo,
            "porcoes": porcoes,
            "tags": tags,
            "ingredientes": ingredientes,
            "modo_preparo": passos,
        }
    )
    print(f"\nReceita '{nome}' cadastrada com {len(ingredientes)} ingredientes.")


def listar_receitas():
    titulo("RECEITAS CADASTRADAS")
    todas = mod_receitas.carregar()
    if not todas:
        print("Nenhuma receita cadastrada.")
        return

    for receita in sorted(todas, key=lambda r: r["nome"]):
        print("  " + mod_receitas.resumo(receita))
    print(f"\n  Total: {len(todas)} receitas.")


def menu():
    opcoes = {
        "1": ("Sortear cardápio da semana", sortear_cardapio),
        "2": ("Ver cardápio atual", mostrar_cardapio),
        "3": ("Trocar o prato de um dia", trocar_prato),
        "4": ("Ver uma receita completa", ver_receita),
        "5": ("Gerar lista de compras (e PDF)", gerar_lista),
        "6": ("Exportar cardápio e lista para Excel", exportar_excel),
        "7": ("Gerar/atualizar planilha de preços", planilha_de_precos),
        "8": ("Cadastrar nova receita", cadastrar_receita),
        "9": ("Listar receitas", listar_receitas),
    }

    while True:
        titulo("CHEF DA SEMANA")
        for chave, (rotulo, _) in opcoes.items():
            print(f"  {chave} - {rotulo}")
        print("  0 - Sair")

        escolha = input("\nEscolha uma opção: ").strip()
        if escolha == "0":
            print("\nBom apetite!")
            break

        if escolha in opcoes:
            opcoes[escolha][1]()
        else:
            print("\nOpção inválida.")

        input("\nPressione Enter para continuar...")


if __name__ == "__main__":
    try:
        menu()
    except KeyboardInterrupt:
        print("\n\nPrograma encerrado.")
