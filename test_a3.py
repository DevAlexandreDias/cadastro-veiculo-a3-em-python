"""
Testes automáticos do PDV.
Para rodar:  python -m unittest test_a3.py
"""

import contextlib
import io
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
        self.pdv.cadastrar_produto("Diária Fiat Mobi", Decimal("120.00"), 20)
        self.pdv.cadastrar_produto("Seguro total", Decimal("35.50"), 50)
        self.pdv.cadastrar_produto("Diária Jeep Compass", Decimal("349.90"), 8)
        self.pdv.cadastrar_cliente("Maria Silva", "529.982.247-25")
        self.pdv.cadastrar_cliente("João Souza", "111.444.777-35")
        self.pdv.cadastrar_vendedor("Carlos")

    def venda_simples(self):
        venda = self.pdv.iniciar_venda(1, 1)
        self.pdv.adicionar_item(venda, 1, 2)   # 2 diárias do Mobi de 120,00
        self.pdv.adicionar_item(venda, 2, 3)   # 3 diárias de seguro de 35,50
        return venda

    def test_calculos_da_venda(self):
        venda = self.venda_simples()
        self.assertEqual(venda.subtotal, Decimal("346.50"))
        self.assertEqual(venda.imposto, Decimal("86.63"))    # 25% arredondado
        self.assertEqual(venda.total, Decimal("433.13"))
        self.assertEqual(venda.comissao, Decimal("17.33"))   # 5% arredondado

    def test_baixa_de_estoque_so_ao_finalizar(self):
        venda = self.venda_simples()
        self.assertEqual(self.pdv.produtos[1].estoque, 20)
        self.pdv.finalizar_venda(venda)
        self.assertEqual(self.pdv.produtos[1].estoque, 18)
        self.assertEqual(self.pdv.vendedores[1].comissao_acumulada, Decimal("17.33"))

    def test_estoque_insuficiente(self):
        venda = self.pdv.iniciar_venda(1, 1)
        self.pdv.adicionar_item(venda, 3, 8)
        with self.assertRaises(ValueError):
            self.pdv.adicionar_item(venda, 3, 1)   # já tem 8 de 8 no carrinho

    def test_remover_item(self):
        venda = self.venda_simples()
        self.pdv.remover_item(venda, 1)
        self.assertEqual(venda.subtotal, Decimal("106.50"))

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
        self.assertEqual(reaberto.vendas[0].total, Decimal("433.13"))
        self.assertEqual(reaberto.produtos[1].estoque, 18)
        self.assertEqual(reaberto._prox_venda, 2)    # numeração continua
        novo = reaberto.cadastrar_produto("Cadeirinha infantil", Decimal("20"), 10)
        self.assertEqual(novo.codigo, 4)

    def test_cadastro_continua_se_nao_conseguir_salvar(self):
        # No Windows, antivírus/OneDrive podem bloquear o dados.json.
        # O cadastro não pode quebrar o programa por causa disso.
        def bloqueado(*args, **kwargs):
            raise PermissionError(13, "Acesso negado")
        original = a3.os.replace
        a3.os.replace = bloqueado
        try:
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                cliente = self.pdv.cadastrar_cliente("Ana", "526.018.159-06")
        finally:
            a3.os.replace = original
        self.assertIn(cliente.codigo, self.pdv.clientes)
        self.assertIn("não foi possível salvar", saida.getvalue().lower())
        self.assertFalse(os.path.exists(self.arquivo + ".tmp"))

    def test_menu_nao_quebra_com_erro_inesperado(self):
        entradas = iter(["1", "Diária Teste", "99999999999999999999999999999", "1", "0"])
        original = a3.input if hasattr(a3, "input") else None
        a3.input = lambda mensagem="": next(entradas)
        arquivo_original = a3.ARQUIVO_DADOS
        a3.ARQUIVO_DADOS = os.path.join(self.pasta, "menu.json")  # não mexe nos dados reais
        try:
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                a3.menu()
        finally:
            a3.ARQUIVO_DADOS = arquivo_original
            del a3.input
        self.assertIn("não pode passar", saida.getvalue())
        self.assertIn("Encerrando", saida.getvalue())

    def test_preco_no_formato_brasileiro(self):
        for digitado, esperado in (("12,50", "12.50"), ("R$ 1.234,56", "1234.56"),
                                   ("1234.56", "1234.56"), ("r$15", "15")):
            entradas = iter([digitado])          # só uma tentativa
            a3.input = lambda mensagem="", e=entradas: next(e)
            try:
                self.assertEqual(a3.ler_decimal("Preço: "), Decimal(esperado))
            finally:
                del a3.input

    def test_cpf_e_perguntado_de_novo_ate_ficar_certo(self):
        entradas = iter(["123.456.789-00", "111.444.777-35"])
        a3.input = lambda mensagem="": next(entradas)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                cpf = a3.ler_cpf("CPF: ")
        finally:
            del a3.input
        self.assertEqual(cpf, "111.444.777-35")
        self.assertIn("CPF inválido", saida.getvalue())

    def test_dados_ficam_na_pasta_do_programa(self):
        pasta_do_programa = os.path.dirname(os.path.abspath(a3.__file__))
        self.assertEqual(os.path.dirname(a3.ARQUIVO_DADOS), pasta_do_programa)
        self.assertEqual(os.path.dirname(a3.PASTA_RECIBOS), pasta_do_programa)


if __name__ == "__main__":
    unittest.main()
