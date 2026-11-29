"""
DEMONSTRAÇÃO GUIADA DO PDV - para a apresentação do trabalho

Mostra, passo a passo, todas as funcionalidades e regras do sistema,
usando os MESMOS métodos da classe PDV que o menu usa.

Como rodar:
    python demo.py              -> pausa a cada etapa (aperte ENTER para seguir)
    python demo.py --sem-pausa  -> roda tudo direto

A demonstração usa um arquivo e uma pasta temporários, então NÃO mexe
nos dados reais (dados.json) nem nos recibos do sistema.
"""

import os
import sys
import tempfile
from decimal import Decimal

import a3

PAUSAR = "--sem-pausa" not in sys.argv


def titulo(numero, texto):
    print("\n" + "#" * 60)
    print(f"#  ETAPA {numero}: {texto}")
    print("#" * 60)


def explicar(texto):
    print(f"\n>> {texto}")


def pausa():
    if PAUSAR:
        input("\n[ENTER para continuar]")


def tentar(descricao, funcao, *args):
    """Executa uma ação que DEVE ser bloqueada e mostra a mensagem do sistema."""
    print(f"\nTentando: {descricao}")
    try:
        funcao(*args)
        print("   -> (aceito)")
    except ValueError as erro:
        print(f"   -> BLOQUEADO pelo sistema: {erro}")


def demonstracao(pausar=True):
    global PAUSAR
    PAUSAR = pausar and PAUSAR

    pasta = tempfile.mkdtemp(prefix="pdv_demo_")
    arquivo = os.path.join(pasta, "dados.json")
    recibos = os.path.join(pasta, "recibos")
    pdv = a3.PDV(arquivo, recibos)

    print("=" * 60)
    print("      DEMONSTRAÇÃO DO SISTEMA PDV (PONTO DE VENDA)")
    print("=" * 60)
    print("Regras do projeto: imposto de 25%, comissão de 5%,")
    print("baixa automática de estoque, recibos e relatórios.")
    pausa()

    # ------------------------------------------------------------
    titulo(1, "CADASTROS PRONTOS (papelaria de exemplo)")
    explicar("Carregamos produtos, clientes, vendedores e 6 vendas já feitas.")
    pdv.carregar_exemplos()
    pdv.listar_clientes()
    pdv.listar_vendedores()
    pdv.relatorio_estoque()
    explicar("Repare no aviso << ESTOQUE BAIXO (estoque menor ou igual a "
             f"{a3.ESTOQUE_MINIMO}).")
    pausa()

    # ------------------------------------------------------------
    titulo(2, "UMA VENDA NOVA, PASSO A PASSO")
    venda = pdv.iniciar_venda(3, 2)
    explicar(f"Carrinho aberto: cliente {venda.cliente.nome}, "
             f"vendedora {venda.vendedor.nome}.")

    pdv.adicionar_item(venda, 1, 2)
    print(f"+ 2x Caderno 10 matérias   -> subtotal parcial R$ {venda.subtotal:.2f}")
    pdv.adicionar_item(venda, 8, 3)
    print(f"+ 3x Marca-texto           -> subtotal parcial R$ {venda.subtotal:.2f}")
    pdv.adicionar_item(venda, 1, 1)
    print(f"+ 1x Caderno (de novo)     -> subtotal parcial R$ {venda.subtotal:.2f}")
    explicar("O produto repetido SOMA a quantidade na mesma linha (agora são 3 cadernos).")
    pdv.adicionar_item(venda, 4, 2)
    print(f"+ 2x Borracha              -> subtotal parcial R$ {venda.subtotal:.2f}")
    pdv.remover_item(venda, 4)
    print(f"- Borracha removida        -> subtotal parcial R$ {venda.subtotal:.2f}")

    estoque_antes = pdv.produtos[1].estoque
    explicar(f"Estoque do caderno ANTES de finalizar: {estoque_antes} "
             "(o carrinho ainda não baixa o estoque).")
    pausa()

    pdv.finalizar_venda(venda)
    texto, caminho = pdv.gerar_recibo(venda)
    print("\n" + texto)
    if caminho:
        explicar(f"Recibo salvo em arquivo: {os.path.basename(caminho)}")
    explicar(f"Estoque do caderno DEPOIS: {pdv.produtos[1].estoque} "
             f"(baixou {estoque_antes - pdv.produtos[1].estoque} automaticamente).")
    explicar(f"Conta: subtotal R$ {venda.subtotal:.2f} + 25% de imposto "
             f"R$ {venda.imposto:.2f} = R$ {venda.total:.2f}.")
    explicar(f"Comissão da vendedora (5% do subtotal): R$ {venda.comissao:.2f}.")
    explicar("O CPF aparece mascarado no recibo, para proteger o cliente (LGPD).")
    pausa()

    # ------------------------------------------------------------
    titulo(3, "REGRAS DE NEGÓCIO E VALIDAÇÕES")
    explicar("O sistema impede operações erradas:")
    teste = pdv.iniciar_venda(1, 1)
    tentar("vender 10 agendas (só tem "
           f"{pdv.produtos[10].estoque} em estoque)",
           pdv.adicionar_item, teste, 10, 10)
    tentar("vender quantidade zero", pdv.adicionar_item, teste, 2, 0)
    tentar("vender um produto que não existe (código 999)",
           pdv.adicionar_item, teste, 999, 1)
    tentar("finalizar uma venda sem itens", pdv.finalizar_venda, teste)
    tentar("cadastrar o CPF inválido 123.456.789-00",
           pdv.cadastrar_cliente, "Teste", "123.456.789-00")
    tentar("cadastrar de novo o CPF da Maria, sem pontuação (52998224725)",
           pdv.cadastrar_cliente, "Maria Cópia", "52998224725")
    tentar("cadastrar produto com preço negativo",
           pdv.cadastrar_produto, "Produto X", Decimal("-5"), 10)
    pausa()

    # ------------------------------------------------------------
    titulo(4, "PREÇO CONGELADO NA VENDA")
    caderno = pdv.produtos[1]
    preco_antigo = caderno.preco
    caderno.preco = Decimal("29.90")
    explicar(f"O caderno subiu de R$ {preco_antigo:.2f} para R$ {caderno.preco:.2f}.")
    item = next(i for i in venda.itens if i.produto.codigo == 1)
    explicar(f"Mas a venda nº {venda.numero} continua com R$ {item.preco_unitario:.2f}, "
             "o preço do momento da compra.")
    caderno.preco = preco_antigo   # volta ao normal
    pausa()

    # ------------------------------------------------------------
    titulo(5, "RELATÓRIOS")
    pdv.relatorio_vendas()
    pdv.relatorio_comissoes()
    pdv.relatorio_estoque()
    pausa()

    # ------------------------------------------------------------
    titulo(6, "DADOS SALVOS (fechar e abrir o sistema)")
    reaberto = a3.PDV(arquivo, recibos)
    explicar("Abrimos o sistema de novo, lendo o arquivo dados.json:")
    print(f"   Produtos: {len(reaberto.produtos)} | Clientes: {len(reaberto.clientes)}"
          f" | Vendedores: {len(reaberto.vendedores)} | Vendas: {len(reaberto.vendas)}")
    explicar(f"A próxima venda será a nº {reaberto._prox_venda}: "
             "a numeração continua de onde parou.")
    explicar(f"Recibos gerados na demonstração: {len(os.listdir(recibos))}")

    print("\n" + "=" * 60)
    print("              FIM DA DEMONSTRAÇÃO. OBRIGADO!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        demonstracao()
    except (KeyboardInterrupt, EOFError):
        print("\nDemonstração encerrada.")
