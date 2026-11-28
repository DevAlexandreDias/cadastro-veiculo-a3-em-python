"""
Testes automáticos do PDV.
Para rodar:  python -m unittest test_a3.py
"""

import os
import tempfile
import unittest
from decimal import Decimal

import a3


class TestPDV(unittest.TestCase):

    def setUp(self):
        # Cada teste usa uma pasta temporária, para não mexer nos dados reais
        self.pasta = tempfile.mkdtemp()
        self.arquivo = os.path.join(self.pasta, "dados.json")
        self.recibos = os.path.join(self.pasta, "recibos")
        self.pdv = a3.PDV(self.arquivo, self.recibos)
        # Cadastro pequeno e controlado, para conferir as contas
        self.pdv.cadastrar_produto("Caderno", Decimal("15.00"), 20)
        self.pdv.cadastrar_produto("Caneta", Decimal("3.50"), 50)
        self.pdv.cadastrar_produto("Mochila", Decimal("89.90"), 8)
        self.pdv.cadastrar_cliente("Maria Silva", "529.982.247-25")
        self.pdv.cadastrar_cliente("João Souza", "111.444.777-35")
        self.pdv.cadastrar_vendedor("Carlos")

    def venda_simples(self):
        venda = self.pdv.iniciar_venda(1, 1)
        self.pdv.adicionar_item(venda, 1, 2)   # 2 cadernos de 15,00
        self.pdv.adicionar_item(venda, 2, 3)   # 3 canetas de 3,50
        return venda

    def test_calculos_da_venda(self):
        venda = self.venda_simples()
        self.assertEqual(venda.subtotal, Decimal("40.50"))
        self.assertEqual(venda.imposto, Decimal("10.13"))    # 25% arredondado
        self.assertEqual(venda.total, Decimal("50.63"))
        self.assertEqual(venda.comissao, Decimal("2.03"))    # 5% arredondado

    def test_baixa_de_estoque_so_ao_finalizar(self):
        venda = self.venda_simples()
        self.assertEqual(self.pdv.produtos[1].estoque, 20)
        self.pdv.finalizar_venda(venda)
        self.assertEqual(self.pdv.produtos[1].estoque, 18)
        self.assertEqual(self.pdv.vendedores[1].comissao_acumulada, Decimal("2.03"))

    def test_estoque_insuficiente(self):
        venda = self.pdv.iniciar_venda(1, 1)
        self.pdv.adicionar_item(venda, 3, 8)
        with self.assertRaises(ValueError):
            self.pdv.adicionar_item(venda, 3, 1)   # já tem 8 de 8 no carrinho

    def test_remover_item(self):
        venda = self.venda_simples()
        self.pdv.remover_item(venda, 1)
        self.assertEqual(venda.subtotal, Decimal("10.50"))

    def test_exemplos_so_com_sistema_vazio(self):
        with self.assertRaises(ValueError):
            self.pdv.carregar_exemplos()
        self.assertEqual(len(self.pdv.produtos), 3)

    def test_dados_de_demonstracao(self):
        pdv = a3.PDV(None, self.recibos)
        pdv.carregar_exemplos()
        self.assertEqual(len(pdv.produtos), len(a3.EXEMPLOS_PRODUTOS))
        self.assertEqual(len(pdv.vendas), len(a3.EXEMPLOS_VENDAS))
        # As vendas de exemplo baixaram o estoque de verdade
        self.assertEqual(pdv.produtos[1].estoque, 40 - 3 - 2)
        # Alguns produtos ficam com estoque baixo, para mostrar o alerta
        baixos = [p for p in pdv.produtos.values() if p.estoque <= a3.ESTOQUE_MINIMO]
        self.assertGreaterEqual(len(baixos), 3)
        # Comissão acumulada = soma das comissões das vendas
        total = sum(v.comissao for v in pdv.vendas)
        acumulado = sum(v.comissao_acumulada for v in pdv.vendedores.values())
        self.assertEqual(total, acumulado)
        # Vendas em ordem de data e com recibo gerado
        datas = [v.data for v in pdv.vendas]
        self.assertEqual(datas, sorted(datas))
        self.assertEqual(len(os.listdir(self.recibos)), len(a3.EXEMPLOS_VENDAS))

    def test_demonstracao_roda_inteira(self):
        import contextlib, io, demo
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            demo.demonstracao(pausar=False)
        self.assertIn("FIM DA DEMONSTRAÇÃO", saida.getvalue())
        self.assertNotIn("(aceito)", saida.getvalue())   # todas as validações bloquearam

    def test_cpf_com_e_sem_pontuacao_e_o_mesmo(self):
        with self.assertRaises(ValueError):
            self.pdv.cadastrar_cliente("Outra", "52998224725")

    def test_cpf_invalido(self):
        for cpf in ("111.111.111-11", "123.456.789-00", "123"):
            with self.assertRaises(ValueError):
                self.pdv.cadastrar_cliente("X", cpf)

    def test_recibos_nao_se_sobrescrevem(self):
        venda = self.venda_simples()
        self.pdv.finalizar_venda(venda)
        texto, caminho = self.pdv.gerar_recibo(venda)
        self.assertTrue(os.path.exists(caminho))
        self.assertIn("***.982.247-**", texto)     # CPF mascarado
        self.assertNotIn("529.982.247-25", texto)

    def test_dados_continuam_depois_de_fechar(self):
        self.pdv.finalizar_venda(self.venda_simples())
        reaberto = a3.PDV(self.arquivo, self.recibos)
        self.assertEqual(len(reaberto.vendas), 1)
        self.assertEqual(reaberto.vendas[0].total, Decimal("50.63"))
        self.assertEqual(reaberto.produtos[1].estoque, 18)
        self.assertEqual(reaberto._prox_venda, 2)    # numeração continua
        novo = reaberto.cadastrar_produto("Lápis", Decimal("2"), 10)
        self.assertEqual(novo.codigo, 4)


if __name__ == "__main__":
    unittest.main()
