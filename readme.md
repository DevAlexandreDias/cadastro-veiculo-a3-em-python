# Sistema PDV (Ponto de Venda) em Python

Sistema de Ponto de Venda (PDV) feito em Python puro, usando Programação Orientada a Objetos (POO) e uma interface de linha de comando (CLI) protegida contra erros de digitação.

## Funcionalidades

- **Cadastros:** produtos, clientes e vendedores.
- **Validação de dados:**
  - CPF validado pelos dígitos verificadores e guardado só com números (`111.444.777-35` e `11144477735` são o mesmo cliente, sem duplicar).
  - Preço positivo, estoque não negativo e entradas numéricas seguras.
- **Carrinho de compras:** adicionar e remover itens, com validação de estoque em tempo real, e cancelar a venda a qualquer momento.
- **Controle automático de estoque:** a baixa acontece só quando a venda é finalizada.
- **Regras de negócio:**
  - Imposto de 25% sobre o subtotal.
  - Comissão de 5% para o vendedor, sobre o subtotal dos produtos.
  - Preço unitário congelado no item, para o histórico continuar certo mesmo se o preço mudar depois.
  - Valores em `Decimal` com arredondamento de centavos (sem os erros de `float`).
- **Recibos e relatórios:**
  - Recibo salvo na pasta `recibos/`, com data e hora no nome do arquivo (um recibo nunca apaga outro).
  - CPF mascarado no recibo (`***.444.777-**`), seguindo boas práticas da LGPD.
  - Relatório de estoque com alerta `<< ESTOQUE BAIXO`.
  - Relatório de vendas com faturamento e impostos.
  - Relatório de comissões por vendedor.
- **Dados salvos:** cadastros e vendas ficam no arquivo `dados.json` e continuam lá quando o programa é aberto de novo.

## Tecnologias

- Python 3.8 ou superior
- Só módulos nativos: `json`, `os`, `datetime`, `decimal` e `unittest` (testes)

## Arquitetura

O código (`a3.py`) está dividido em 6 partes:

1. **Constantes:** regras de negócio em um só lugar (`ALIQUOTA_IMPOSTO`, `PERCENTUAL_COMISSAO`, `ESTOQUE_MINIMO` etc.).
2. **Funções úteis:** arredondamento de dinheiro e tratamento de CPF (limpar, validar, formatar e mascarar).
3. **Classes de dados:** `Produto`, `Cliente`, `Vendedor`, `ItemVenda` e `Venda`.
4. **Classe PDV:** o "cérebro" do sistema. Guarda os cadastros e o histórico, executa as operações e salva e carrega o `dados.json`.
5. **Funções de entrada:** `ler_texto`, `ler_inteiro` e `ler_decimal`, que não deixam o programa quebrar com entradas inválidas.
6. **Menu:** loop principal da interface de texto.

## Como executar

```bash
python a3.py
```

Dica: use a opção **8** para carregar dados de exemplo (só funciona com o sistema vazio).

No carrinho, digite:

| Entrada     | Ação                         |
|-------------|------------------------------|
| `2`         | adiciona o produto 2         |
| `-2`        | remove o produto 2           |
| `0`         | finaliza a venda             |
| `C`         | cancela a venda              |

Para começar do zero, apague o arquivo `dados.json`.

## Testes

```bash
python -m unittest test_a3.py -v
```
