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
        self.pdv.carregar_exemplos()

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

    def test_exemplos_nao_duplicam(self):
        with self.assertRaises(ValueError):
            self.pdv.carregar_exemplos()
        self.assertEqual(len(self.pdv.produtos), 3)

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
