"""
PROJETO 1 - SISTEMA PDV (Ponto de Venda)

Requisitos do projeto:
  - Cadastros: Produtos, Clientes e Vendedores
  - Controle automático de estoque (baixa a cada venda)
  - Cálculo de comissão (5%) e impostos (25%)
  - Emissão de recibos e relatórios

Como o sistema está organizado (visão geral da lógica):
  1. CONSTANTES      -> valores das regras de negócio (5%, 25%, estoque mínimo)
  2. FUNÇÕES ÚTEIS   -> dinheiro (Decimal) e CPF (limpar, validar, mascarar)
  3. CLASSES         -> Produto, Cliente, Vendedor, ItemVenda, Venda
                        (cada classe representa uma "coisa" do mundo real)
  4. CLASSE PDV      -> o "cérebro": guarda os cadastros, executa as operações
                        e salva tudo em um arquivo JSON
  5. FUNÇÕES DE ENTRADA -> leitura segura do que o usuário digita
  6. MENU            -> interface de texto que chama as funções do PDV
"""

import json
import os
import time
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# ============================================================
# 1. CONSTANTES (regras de negócio)
# ============================================================
# Ficam no topo para que, se a regra mudar, alteremos em UM só lugar.
# Usamos Decimal (e não float) porque float erra em contas com dinheiro:
#   0.1 + 0.2 em float = 0.30000000000000004
ALIQUOTA_IMPOSTO = Decimal("0.25")      # 25% de imposto sobre o valor da venda
PERCENTUAL_COMISSAO = Decimal("0.05")   # 5% de comissão para o vendedor
ESTOQUE_MINIMO = 5                      # abaixo (ou igual) a isso, o relatório avisa
PRECO_MAXIMO = Decimal("1000000")       # trava contra erro de digitação (ex.: 1500000 em vez de 15,00)

# Os arquivos ficam SEMPRE na pasta do a3.py, não importa de onde o programa
# foi aberto (VS Code, terminal, duplo clique). Sem isso, no Windows o
# dados.json podia ir parar numa pasta sem permissão ou "sumir".
PASTA_DO_PROGRAMA = os.path.dirname(os.path.abspath(__file__))
PASTA_RECIBOS = os.path.join(PASTA_DO_PROGRAMA, "recibos")      # recibos .txt
ARQUIVO_DADOS = os.path.join(PASTA_DO_PROGRAMA, "dados.json")   # cadastros e vendas

# ---------- Dados de exemplo para DEMONSTRAÇÃO (opção 8 do menu) ----------
# Uma locadora de veículos fictícia. Cada item é cobrado por diária (carros e
# adicionais) ou por serviço (entrega no aeroporto). Aqui o "estoque" é
# quantas diárias (ou serviços) ainda estão disponíveis na agenda do mês.
# Os estoques foram pensados para que, depois das locações de exemplo,
# alguns carros apareçam com "<< ESTOQUE BAIXO" (agenda quase lotada).
EXEMPLOS_PRODUTOS = [
    # (nome, preço, estoque inicial)
    ("Diária Fiat Mobi", "119.90", 40),         # código 1
    ("Seguro total", "39.90", 100),             # código 2  (por diária)
    ("Condutor adicional", "25.00", 80),        # código 3  (por diária)
    ("Cadeirinha infantil", "19.90", 60),       # código 4  (por diária)
    ("Diária Jeep Compass", "349.90", 7),       # código 5
    ("Diária Hyundai HB20", "139.90", 15),      # código 6
    ("Diária VW Virtus", "219.90", 8),          # código 7
    ("GPS", "14.90", 30),                       # código 8  (por diária)
    ("Entrega aeroporto", "60.00", 25),         # código 9  (por serviço)
    ("Diária Fiat Toro", "399.90", 6),          # código 10
]

EXEMPLOS_CLIENTES = [
    # (nome, CPF fictício válido)
    ("Maria Silva", "529.982.247-25"),          # código 1
    ("João Souza", "111.444.777-35"),           # código 2
    ("Ana Beatriz Lima", "526.018.159-06"),     # código 3
    ("Pedro Henrique Costa", "083.016.613-05"), # código 4
    ("Juliana Rocha", "186.091.390-34"),        # código 5
]

EXEMPLOS_VENDEDORES = ["Carlos", "Fernanda", "Rafael"]   # códigos 1, 2 e 3

EXEMPLOS_VENDAS = [
    # (dias atrás, hora, cód. cliente, cód. vendedor, [(cód. produto, quantidade), ...])
    # Ex.: (1, 3) = 3 diárias do Fiat Mobi
    (6, 9,  1, 1, [(1, 3), (2, 3), (8, 3)]),    # Mobi + seguro + GPS, 3 dias
    (5, 14, 2, 2, [(5, 2), (2, 2), (9, 1)]),    # Compass 2 dias + entrega no aeroporto
    (4, 10, 3, 1, [(7, 3), (3, 3)]),            # Virtus + condutor adicional, 3 dias
    (3, 16, 4, 3, [(6, 4), (4, 4), (2, 4)]),    # HB20 + cadeirinha + seguro, 4 dias
    (2, 11, 5, 2, [(10, 3), (3, 3), (9, 1)]),   # Toro + condutor, 3 dias + entrega
    (1, 15, 1, 3, [(1, 2), (2, 2), (8, 2)]),    # Mobi + seguro + GPS, 2 dias
]


# ============================================================
# 2. FUNÇÕES ÚTEIS (dinheiro e CPF)
# ============================================================
def arredondar(valor):
    """Arredonda para 2 casas decimais (centavos), do jeito do comércio."""
    return Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def limpar_cpf(cpf):
    """Deixa só os números: '111.444.777-35' -> '11144477735'."""
    return "".join(c for c in cpf if c.isdigit())


def cpf_valido(cpf):
    """
    Confere se o CPF é válido pelos dígitos verificadores.
    Recebe o CPF já limpo (só números).
    """
    if len(cpf) != 11 or cpf == cpf[0] * 11:   # ex.: 111.111.111-11 é inválido
        return False
    for posicao in (9, 10):                    # calcula o 1º e o 2º dígito
        soma = sum(int(cpf[i]) * (posicao + 1 - i) for i in range(posicao))
        digito = (soma * 10) % 11 % 10
        if digito != int(cpf[posicao]):
            return False
    return True


def formatar_cpf(cpf):
    """'11144477735' -> '111.444.777-35'."""
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def mascarar_cpf(cpf):
    """
    Esconde parte do CPF no recibo (boa prática da LGPD):
    '11144477735' -> '***.444.777-**'.
    """
    return f"***.{cpf[3:6]}.{cpf[6:9]}-**"


def cortar(texto, tamanho):
    """Corta textos longos para não desalinhar as tabelas."""
    return texto if len(texto) <= tamanho else texto[:tamanho - 1] + "…"


# ============================================================
# 3. CLASSES DE DADOS
# ============================================================
class Produto:
    """Representa um produto à venda."""

    def __init__(self, codigo, nome, preco, estoque):
        self.codigo = codigo          # identificador único (ex.: 1, 2, 3...)
        self.nome = nome
        self.preco = arredondar(preco)  # preço de venda unitário
        self.estoque = estoque        # quantidade disponível agora


class Cliente:
    """Representa um cliente que compra no PDV."""

    def __init__(self, codigo, nome, cpf):
        self.codigo = codigo
        self.nome = nome
        self.cpf = cpf                # guardado só com números


class Vendedor:
    """Representa um vendedor. Acumula a comissão que ele já ganhou."""

    def __init__(self, codigo, nome):
        self.codigo = codigo
        self.nome = nome
        self.comissao_acumulada = Decimal("0.00")   # soma das comissões de todas as vendas


class ItemVenda:
    """
    Uma linha dentro de uma venda (ex.: 3 diárias do Fiat Mobi).

    IMPORTANTE: guardamos o preço no MOMENTO da venda (preco_unitario).
    Assim, se o preço do produto mudar depois, o recibo antigo continua correto.
    """

    def __init__(self, produto, quantidade, preco_unitario=None):
        self.produto = produto
        self.quantidade = quantidade
        # "congela" o preço atual (ou usa o preço salvo, ao carregar do arquivo)
        self.preco_unitario = produto.preco if preco_unitario is None else preco_unitario

    @property
    def subtotal(self):
        # Valor desta linha = preço unitário x quantidade
        return arredondar(self.preco_unitario * self.quantidade)
# O decorador @property em Python serve para transformar um método de uma classe em um atributo gerenciado.
# Na prática, ele permite que você execute códigos (como validações ou cálculos) ao ler, modificar ou deletar o valor de um atributo,
# mas mantendo uma sintaxe limpa de acesso direto — sem precisar chamar métodos com parênteses (como .get_x() ou .set_x())


class Venda:
    """
    Uma venda completa: quem comprou, quem vendeu e a lista de itens.
    Os valores (subtotal, imposto, total, comissão) são calculados
    automaticamente a partir dos itens, usando @property.
    """

    def __init__(self, numero, cliente, vendedor):
        self.numero = numero
        self.data = None             # preenchida quando a venda é FINALIZADA
        self.cliente = cliente
        self.vendedor = vendedor
        self.itens = []              # lista de ItemVenda

    @property
    def subtotal(self):
        # Soma de todos os itens (valor dos produtos, ainda sem imposto)
        return sum((item.subtotal for item in self.itens), Decimal("0.00"))

    @property
    def imposto(self):
        # 25% do subtotal
        return arredondar(self.subtotal * ALIQUOTA_IMPOSTO)

    @property
    def total(self):
        # O que o cliente efetivamente paga: produtos + imposto
        return self.subtotal + self.imposto

    @property
    def comissao(self):
        # 5% do subtotal (comissão calculada sobre o valor dos produtos,
        # não sobre o imposto, pois imposto não é receita da locadora)
        return arredondar(self.subtotal * PERCENTUAL_COMISSAO)


# ============================================================
# 4. CLASSE PDV (o "cérebro" do sistema)
# ============================================================
class PDV:
    """Guarda todos os cadastros e executa as operações do sistema."""

    def __init__(self, arquivo=ARQUIVO_DADOS, pasta_recibos=PASTA_RECIBOS):
        # Dicionários: a chave é o código, o valor é o objeto.
        # Isso torna a busca por código muito rápida e simples.
        self.produtos = {}
        self.clientes = {}
        self.vendedores = {}
        self.vendas = []             # histórico de vendas finalizadas

        # Contadores para gerar códigos automáticos e únicos
        self._prox_produto = 1
        self._prox_cliente = 1
        self._prox_vendedor = 1
        self._prox_venda = 1

        # Onde salvar os dados (None = não salva, útil para testes)
        self.arquivo = arquivo
        self.pasta_recibos = pasta_recibos
        self.carregar_dados()

    # ---------------- CADASTROS ----------------
    def cadastrar_produto(self, nome, preco, estoque):
        if preco <= 0:
            raise ValueError("O preço deve ser maior que zero.")
        if preco > PRECO_MAXIMO:
            raise ValueError(f"O preço não pode passar de R$ {PRECO_MAXIMO:,.2f}.")
        if estoque < 0:
            raise ValueError("O estoque não pode ser negativo.")
        produto = Produto(self._prox_produto, nome, preco, estoque)
        self.produtos[produto.codigo] = produto
        self._prox_produto += 1      # prepara o próximo código
        self.salvar_dados()
        return produto

    def cadastrar_cliente(self, nome, cpf):
        # Guardamos o CPF só com números, assim "111.444.777-35" e
        # "11144477735" são reconhecidos como o MESMO CPF.
        cpf = limpar_cpf(cpf)
        if not cpf_valido(cpf):
            raise ValueError("CPF inválido.")
        # Regra: não permitir dois clientes com o mesmo CPF
        for c in self.clientes.values():
            if c.cpf == cpf:
                raise ValueError("Já existe um cliente com esse CPF.")
        cliente = Cliente(self._prox_cliente, nome, cpf)
        self.clientes[cliente.codigo] = cliente
        self._prox_cliente += 1
        self.salvar_dados()
        return cliente

    def cadastrar_vendedor(self, nome):
        vendedor = Vendedor(self._prox_vendedor, nome)
        self.vendedores[vendedor.codigo] = vendedor
        self._prox_vendedor += 1
        self.salvar_dados()
        return vendedor

    # ---------------- VENDA ----------------
    def iniciar_venda(self, cod_cliente, cod_vendedor):
        """Cria uma venda vazia (um 'carrinho'), validando cliente e vendedor."""
        if cod_cliente not in self.clientes:
            raise ValueError("Cliente não encontrado.")
        if cod_vendedor not in self.vendedores:
            raise ValueError("Vendedor não encontrado.")
        return Venda(self._prox_venda,
                     self.clientes[cod_cliente],
                     self.vendedores[cod_vendedor])

    def adicionar_item(self, venda, cod_produto, quantidade):
        """
        Adiciona um produto ao carrinho SEM baixar o estoque ainda.
        A baixa só acontece quando a venda é finalizada.
        """
        if cod_produto not in self.produtos:
            raise ValueError("Produto não encontrado.")
        if quantidade <= 0:
            raise ValueError("A quantidade deve ser maior que zero.")

        produto = self.produtos[cod_produto]

        # Se o produto já está no carrinho, somamos as quantidades.
        # Assim a checagem de estoque considera o TOTAL pedido.
        for item in venda.itens:
            if item.produto.codigo == cod_produto:
                if item.quantidade + quantidade > produto.estoque:
                    raise ValueError(
                        f"Estoque insuficiente. Disponível: {produto.estoque}")
                item.quantidade += quantidade
                return

        # Produto novo no carrinho: confere se há estoque suficiente
        if quantidade > produto.estoque:
            raise ValueError(f"Estoque insuficiente. Disponível: {produto.estoque}")
        venda.itens.append(ItemVenda(produto, quantidade))

    def remover_item(self, venda, cod_produto):
        """Tira um produto do carrinho (o estoque não muda, pois ainda não baixou)."""
        for item in venda.itens:
            if item.produto.codigo == cod_produto:
                venda.itens.remove(item)
                return
        raise ValueError("Esse produto não está no carrinho.")

    def finalizar_venda(self, venda):
        """
        Confirma a venda. Aqui acontece o CONTROLE AUTOMÁTICO DE ESTOQUE:
        para cada item, subtraímos a quantidade vendida do estoque do produto.
        Também creditamos a comissão ao vendedor e guardamos a venda no histórico.
        """
        if not venda.itens:
            raise ValueError("A venda não possui itens.")

        # Confere o estoque de novo antes de baixar (segurança extra)
        for item in venda.itens:
            if item.quantidade > item.produto.estoque:
                raise ValueError(f"Estoque insuficiente de {item.produto.nome}.")

        for item in venda.itens:
            item.produto.estoque -= item.quantidade     # baixa automática

        venda.data = datetime.now()   # data/hora em que a venda foi CONCLUÍDA
        venda.vendedor.comissao_acumulada += venda.comissao
        self.vendas.append(venda)
        self._prox_venda += 1
        self.salvar_dados()

    # ---------------- RECIBO ----------------
    def gerar_recibo(self, venda):
        """Monta o texto do recibo, mostra na tela e salva em arquivo .txt."""
        linhas = []
        linhas.append("=" * 52)
        linhas.append("                 RECIBO DE VENDA")
        linhas.append("=" * 52)
        linhas.append(f"Venda nº: {venda.numero:05d}")
        linhas.append(f"Data....: {venda.data.strftime('%d/%m/%Y %H:%M:%S')}")
        linhas.append(f"Cliente.: {cortar(venda.cliente.nome, 25)} "
                      f"(CPF {mascarar_cpf(venda.cliente.cpf)})")
        linhas.append(f"Vendedor: {venda.vendedor.nome}")
        linhas.append("-" * 52)
        linhas.append(f"{'Produto':<20}{'Qtd':>5}{'Unit.':>11}{'Subtotal':>13}")
        linhas.append("-" * 52)
        for item in venda.itens:
            linhas.append(
                f"{cortar(item.produto.nome, 19):<20}{item.quantidade:>5}"
                f"{item.preco_unitario:>11.2f}{item.subtotal:>13.2f}")
        linhas.append("-" * 52)
        linhas.append(f"{'Subtotal:':<36}R$ {venda.subtotal:>11.2f}")
        linhas.append(f"{'Imposto (25%):':<36}R$ {venda.imposto:>11.2f}")
        linhas.append(f"{'TOTAL A PAGAR:':<36}R$ {venda.total:>11.2f}")
        linhas.append("=" * 52)

        texto = "\n".join(linhas)

        # Salva em arquivo: recibos/recibo_00001_20261128-180700.txt
        # A data/hora no nome garante que um recibo nunca apague outro.
        nome_arquivo = f"recibo_{venda.numero:05d}_{venda.data.strftime('%Y%m%d-%H%M%S')}.txt"
        caminho = os.path.join(self.pasta_recibos, nome_arquivo)
        try:
            os.makedirs(self.pasta_recibos, exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as arq:
                arq.write(texto)
        except OSError as erro:
            # A venda já foi registrada; só o arquivo .txt não pôde ser criado
            print(f"Aviso: não foi possível salvar o recibo ({erro}).")
            caminho = None

        return texto, caminho

    # ---------------- RELATÓRIOS ----------------
    def relatorio_estoque(self):
        print("\n--- RELATÓRIO DE ESTOQUE ---")
        if not self.produtos:
            print("Nenhum produto cadastrado.")
            return
        print(f"{'Cód':<5}{'Produto':<25}{'Preço':>10}{'Estoque':>10}  Aviso")
        for p in self.produtos.values():
            # Alerta se o estoque estiver baixo
            aviso = "<< ESTOQUE BAIXO" if p.estoque <= ESTOQUE_MINIMO else ""
            print(f"{p.codigo:<5}{cortar(p.nome, 24):<25}{p.preco:>10.2f}"
                  f"{p.estoque:>10}  {aviso}")

    def relatorio_vendas(self):
        print("\n--- RELATÓRIO DE VENDAS ---")
        if not self.vendas:
            print("Nenhuma venda realizada.")
            return
        print(f"{'Nº':<7}{'Data':<18}{'Cliente':<18}{'Vendedor':<14}"
              f"{'Subtotal':>10}{'Imposto':>10}{'Total':>10}")
        for v in self.vendas:
            print(f"{v.numero:<7}{v.data.strftime('%d/%m/%Y %H:%M'):<18}"
                  f"{cortar(v.cliente.nome, 17):<18}{cortar(v.vendedor.nome, 13):<14}"
                  f"{v.subtotal:>10.2f}{v.imposto:>10.2f}{v.total:>10.2f}")

        # Totais gerais do período
        print("-" * 87)
        print(f"Faturamento (total pago): R$ {sum(v.total for v in self.vendas):.2f}")
        print(f"Impostos arrecadados....: R$ {sum(v.imposto for v in self.vendas):.2f}")

    def relatorio_comissoes(self):
        print("\n--- RELATÓRIO DE COMISSÕES (5%) ---")
        if not self.vendedores:
            print("Nenhum vendedor cadastrado.")
            return
        for vend in self.vendedores.values():
            qtd = sum(1 for v in self.vendas if v.vendedor.codigo == vend.codigo)
            print(f"{cortar(vend.nome, 19):<20} Vendas: {qtd:<4} "
                  f"Comissão: R$ {vend.comissao_acumulada:.2f}")

    # ---------------- LISTAGENS ----------------
    def listar_clientes(self):
        print("\n--- CLIENTES ---")
        for c in self.clientes.values():
            print(f"{c.codigo} - {c.nome} (CPF {formatar_cpf(c.cpf)})")
        if not self.clientes:
            print("Nenhum cliente cadastrado.")

    def listar_vendedores(self):
        print("\n--- VENDEDORES ---")
        for v in self.vendedores.values():
            print(f"{v.codigo} - {v.nome}")
        if not self.vendedores:
            print("Nenhum vendedor cadastrado.")

    # ---------------- DADOS DE EXEMPLO ----------------
    def carregar_exemplos(self):
        """
        Monta uma locadora de veículos pronta para DEMONSTRAÇÃO: diárias e
        adicionais, clientes, vendedores e um histórico de locações, para que os relatórios
        já apareçam preenchidos na apresentação.
        """
        # Só carrega com o sistema vazio, para não duplicar produtos
        if self.produtos or self.clientes or self.vendedores:
            raise ValueError("Os dados de exemplo só podem ser carregados "
                             "com o sistema vazio.")

        # Produtos: (nome, preço, estoque inicial)
        for nome, preco, estoque in EXEMPLOS_PRODUTOS:
            self.cadastrar_produto(nome, Decimal(preco), estoque)

        # Clientes com CPFs fictícios, mas válidos
        for nome, cpf in EXEMPLOS_CLIENTES:
            self.cadastrar_cliente(nome, cpf)

        for nome in EXEMPLOS_VENDEDORES:
            self.cadastrar_vendedor(nome)

        # Vendas já realizadas, feitas pelo MESMO caminho de uma venda real
        # (iniciar -> adicionar itens -> finalizar). Assim o estoque baixa
        # e a comissão é creditada de verdade.
        agora = datetime.now().replace(microsecond=0)
        for dias_atras, hora, cliente, vendedor, itens in EXEMPLOS_VENDAS:
            venda = self.iniciar_venda(cliente, vendedor)
            for cod_produto, quantidade in itens:
                self.adicionar_item(venda, cod_produto, quantidade)
            self.finalizar_venda(venda)
            # Coloca a venda em um dia anterior, para o histórico ficar realista
            venda.data = (agora - timedelta(days=dias_atras)).replace(
                hour=hora, minute=(venda.numero * 17) % 60, second=0)
            self.gerar_recibo(venda)
        self.salvar_dados()

    # ---------------- SALVAR E CARREGAR (arquivo JSON) ----------------
    # Sem isso, tudo se perderia ao fechar o programa.
    # O JSON não entende Decimal nem datetime, então convertemos para texto.
    def salvar_dados(self):
        if self.arquivo is None:
            return
        dados = {
            "produtos": [{"codigo": p.codigo, "nome": p.nome,
                          "preco": str(p.preco), "estoque": p.estoque}
                         for p in self.produtos.values()],
            "clientes": [{"codigo": c.codigo, "nome": c.nome, "cpf": c.cpf}
                         for c in self.clientes.values()],
            "vendedores": [{"codigo": v.codigo, "nome": v.nome,
                            "comissao_acumulada": str(v.comissao_acumulada)}
                           for v in self.vendedores.values()],
            "vendas": [{"numero": v.numero,
                        "data": v.data.isoformat(),
                        "cliente": v.cliente.codigo,
                        "vendedor": v.vendedor.codigo,
                        "itens": [{"produto": i.produto.codigo,
                                   "quantidade": i.quantidade,
                                   "preco_unitario": str(i.preco_unitario)}
                                  for i in v.itens]}
                       for v in self.vendas],
        }
        # Grava primeiro num arquivo temporário e depois troca:
        # se o programa cair no meio, o arquivo antigo não fica corrompido.
        temporario = self.arquivo + ".tmp"
        try:
            with open(temporario, "w", encoding="utf-8") as arq:
                json.dump(dados, arq, ensure_ascii=False, indent=2)
            # No Windows, antivírus ou OneDrive às vezes "seguram" o arquivo
            # por um instante. Tentamos algumas vezes antes de desistir.
            for tentativa in range(5):
                try:
                    os.replace(temporario, self.arquivo)
                    return
                except PermissionError:
                    if tentativa == 4:
                        raise
                    time.sleep(0.2)
        except OSError as erro:
            # Não salvar NÃO pode quebrar o cadastro: o dado continua na
            # memória e será gravado na próxima operação que conseguir salvar.
            print(f"Aviso: não foi possível salvar em {self.arquivo} ({erro}). "
                  "Os dados continuam no sistema enquanto ele estiver aberto.")
            if os.path.exists(temporario):
                try:
                    os.remove(temporario)
                except OSError:
                    pass

    def carregar_dados(self):
        if self.arquivo is None or not os.path.exists(self.arquivo):
            return
        try:
            with open(self.arquivo, encoding="utf-8") as arq:
                dados = json.load(arq)

            for p in dados["produtos"]:
                self.produtos[p["codigo"]] = Produto(
                    p["codigo"], p["nome"], Decimal(p["preco"]), p["estoque"])
            for c in dados["clientes"]:
                self.clientes[c["codigo"]] = Cliente(c["codigo"], c["nome"], c["cpf"])
            for v in dados["vendedores"]:
                vendedor = Vendedor(v["codigo"], v["nome"])
                vendedor.comissao_acumulada = Decimal(v["comissao_acumulada"])
                self.vendedores[v["codigo"]] = vendedor
            for v in dados["vendas"]:
                venda = Venda(v["numero"], self.clientes[v["cliente"]],
                              self.vendedores[v["vendedor"]])
                venda.data = datetime.fromisoformat(v["data"])
                for i in v["itens"]:
                    venda.itens.append(ItemVenda(self.produtos[i["produto"]],
                                                 i["quantidade"],
                                                 Decimal(i["preco_unitario"])))
                self.vendas.append(venda)
        except (KeyError, ValueError, InvalidOperation, json.JSONDecodeError) as erro:
            raise SystemExit(f"Erro ao ler {self.arquivo}: arquivo corrompido ({erro}).")

        # Os próximos códigos continuam de onde pararam
        self._prox_produto = max(self.produtos, default=0) + 1
        self._prox_cliente = max(self.clientes, default=0) + 1
        self._prox_vendedor = max(self.vendedores, default=0) + 1
        self._prox_venda = max((v.numero for v in self.vendas), default=0) + 1


# ============================================================
# 5. FUNÇÕES DE ENTRADA (evitam que o programa quebre)
# ============================================================
def ler_texto(mensagem):
    """Lê um texto e não aceita vazio."""
    while True:
        valor = input(mensagem).strip()
        if valor:
            return valor
        print("Valor obrigatório.")


def ler_inteiro(mensagem):
    """Lê um número inteiro; repete a pergunta se o usuário digitar errado."""
    while True:
        try:
            return int(input(mensagem))
        except ValueError:
            print("Digite um número inteiro válido.")


def texto_para_decimal(texto):
    """
    Converte o valor digitado em Decimal, aceitando o jeito brasileiro:
    '12,50' -> 12.50 | 'R$ 1.234,56' -> 1234.56 | '1234.56' -> 1234.56
    """
    texto = texto.strip().upper().replace("R$", "").replace(" ", "")
    if "," in texto:
        # Com vírgula, o ponto é separador de milhar: 1.234,56
        texto = texto.replace(".", "").replace(",", ".")
    return Decimal(texto)


def ler_decimal(mensagem):
    """Lê um valor em dinheiro; aceita vírgula e R$ (ex.: 12,50 ou R$ 1.234,56)."""
    while True:
        try:
            valor = texto_para_decimal(input(mensagem))
            if valor.is_finite():
                return valor
        except InvalidOperation:
            pass
        print("Digite um valor numérico válido (ex.: 12,50).")


def ler_cpf(mensagem):
    """
    Lê um CPF e só aceita se os dígitos verificadores estiverem certos.
    Antes, um CPF errado cancelava o cadastro inteiro e o usuário tinha
    que começar de novo; agora o sistema só pergunta o CPF outra vez.
    """
    while True:
        cpf = ler_texto(mensagem)
        if cpf_valido(limpar_cpf(cpf)):
            return cpf
        print("CPF inválido: confira os 11 números (os 2 últimos são "
              "dígitos verificadores). Ex. de CPF de teste: 111.444.777-35")


# ============================================================
# 6. MENU (interface com o usuário)
# ============================================================
def tela_nova_venda(pdv):
    """Fluxo completo de uma venda: escolher cliente/vendedor, itens e finalizar."""
    if not pdv.produtos or not pdv.clientes or not pdv.vendedores:
        print("Cadastre ao menos 1 produto, 1 cliente e 1 vendedor antes de vender.")
        return

    pdv.listar_clientes()
    cod_cliente = ler_inteiro("Código do cliente: ")
    pdv.listar_vendedores()
    cod_vendedor = ler_inteiro("Código do vendedor: ")

    try:
        venda = pdv.iniciar_venda(cod_cliente, cod_vendedor)
    except ValueError as erro:
        print(f"Erro: {erro}")
        return

    # Loop do "carrinho": continua até o usuário finalizar ou cancelar
    while True:
        pdv.relatorio_estoque()
        print("\n[código] adicionar produto | -[código] remover (ex.: -2) "
              "| 0 finalizar | C cancelar")
        entrada = ler_texto("Opção: ")

        if entrada.upper() == "C":
            print("Venda cancelada. Nenhum estoque foi alterado.")
            return
        try:
            codigo = int(entrada)
        except ValueError:
            print("Digite um número.")
            continue

        if codigo == 0:
            break
        try:
            if codigo < 0:
                pdv.remover_item(venda, -codigo)
                print(f"Item removido. Subtotal parcial: R$ {venda.subtotal:.2f}")
            else:
                quantidade = ler_inteiro("Quantidade: ")
                pdv.adicionar_item(venda, codigo, quantidade)
                print(f"Item adicionado. Subtotal parcial: R$ {venda.subtotal:.2f}")
        except ValueError as erro:
            print(f"Erro: {erro}")

    try:
        pdv.finalizar_venda(venda)
    except ValueError as erro:
        print(f"Venda cancelada: {erro}")
        return

    texto, caminho = pdv.gerar_recibo(venda)
    print("\n" + texto)
    if caminho:
        print(f"Recibo salvo em: {caminho}")
    print(f"Comissão do vendedor nesta venda: R$ {venda.comissao:.2f}")


def menu():
    pdv = PDV(ARQUIVO_DADOS, PASTA_RECIBOS)

    # Loop principal: roda até o usuário escolher sair
    while True:
        print("\n========== PDV ==========")
        print("1 - Cadastrar produto")
        print("2 - Cadastrar cliente")
        print("3 - Cadastrar vendedor")
        print("4 - Nova venda")
        print("5 - Relatório de estoque")
        print("6 - Relatório de vendas")
        print("7 - Relatório de comissões")
        print("8 - Carregar dados de exemplo")
        print("9 - Demonstração guiada (apresentação)")
        print("0 - Sair")
        opcao = ler_inteiro("Escolha: ")

        try:
            if opcao == 1:
                nome = ler_texto("Nome do produto: ")
                preco = ler_decimal("Preço: ")
                estoque = ler_inteiro("Quantidade em estoque: ")
                p = pdv.cadastrar_produto(nome, preco, estoque)
                print(f"Produto cadastrado com código {p.codigo}.")
            elif opcao == 2:
                nome = ler_texto("Nome do cliente: ")
                cpf = ler_cpf("CPF: ")
                c = pdv.cadastrar_cliente(nome, cpf)
                print(f"Cliente cadastrado com código {c.codigo}.")
            elif opcao == 3:
                nome = ler_texto("Nome do vendedor: ")
                v = pdv.cadastrar_vendedor(nome)
                print(f"Vendedor cadastrado com código {v.codigo}.")
            elif opcao == 4:
                tela_nova_venda(pdv)
            elif opcao == 5:
                pdv.relatorio_estoque()
            elif opcao == 6:
                pdv.relatorio_vendas()
            elif opcao == 7:
                pdv.relatorio_comissoes()
            elif opcao == 8:
                pdv.carregar_exemplos()
                print(f"Dados de exemplo carregados: {len(pdv.produtos)} produtos, "
                      f"{len(pdv.clientes)} clientes, {len(pdv.vendedores)} vendedores "
                      f"e {len(pdv.vendas)} vendas.")
            elif opcao == 9:
                # A demonstração usa dados temporários: não mexe nos dados reais
                import demo
                demo.demonstracao()
            elif opcao == 0:
                print("Encerrando o sistema. Até logo!")
                break
            else:
                print("Opção inválida.")
        except ValueError as erro:
            # Captura erros de regra de negócio lançados pelo PDV
            print(f"Erro: {erro}")
        except ImportError:
            print("Erro: o arquivo demo.py precisa estar na mesma pasta do a3.py.")
        except EOFError:
            raise   # fim da entrada (Ctrl+Z/Ctrl+D): deixa o programa fechar normalmente
        except Exception as erro:
            # Qualquer outro problema mostra a mensagem e volta ao menu,
            # em vez de fechar o programa e perder o que estava sendo feito.
            print(f"Erro inesperado: {erro}. Tente novamente.")


# Só executa o menu se o arquivo for rodado diretamente
# (e não quando importado por outro arquivo).
if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C ou fim da entrada: fecha sem mostrar erro na tela.
        # Os dados já estão salvos, pois cada operação grava o dados.json.
        print("\nSistema encerrado. Os dados foram salvos.")
