# Sistema PDV (Ponto de Venda) em Python

Sistema de Ponto de Venda (PDV) feito em Python puro, usando Programação Orientada a Objetos (POO) e uma interface de linha de comando (CLI) protegida contra erros de digitação. Os dados de exemplo simulam uma **locadora de veículos**: diárias de carros e adicionais como seguro, GPS e cadeirinha.

## Funcionalidades

- **Cadastros:** produtos, clientes e vendedores.
- **Validação de dados:**
  - CPF validado pelos dígitos verificadores e guardado só com números (`111.444.777-35` e `11144477735` são o mesmo cliente, sem duplicar).
  - Se o CPF estiver errado, o sistema pergunta o CPF de novo, sem cancelar o cadastro.
  - Preço positivo (até R$ 1.000.000), estoque não negativo e entradas numéricas seguras.
  - O preço aceita o formato brasileiro: `12,50`, `R$ 1.234,56` ou `1234.56`.
- **Não fecha sozinho:** se o Windows bloquear o `dados.json` (antivírus, OneDrive, arquivo aberto), o sistema avisa e continua funcionando. Erros inesperados mostram uma mensagem e voltam ao menu.
- **Carrinho de compras:** adicionar e remover itens, com validação de estoque em tempo real, e cancelar a venda a qualquer momento.
- **Controle automático de estoque:** a baixa acontece só quando a venda é finalizada.
- **Regras de negócio:**
  - Imposto de 25% sobre o subtotal.
  - Comissão de 5% para o vendedor, sobre o subtotal dos itens.
  - Preço unitário congelado no item, para o histórico continuar certo mesmo se o preço mudar depois.
  - Valores em `Decimal` com arredondamento de centavos (sem os erros de `float`).
- **Recibos e relatórios:**
  - Recibo salvo na pasta `recibos/`, com data e hora no nome do arquivo (um recibo nunca apaga outro).
  - CPF mascarado no recibo (`***.444.777-**`), seguindo boas práticas da LGPD.
  - Relatório de estoque com alerta `<< ESTOQUE BAIXO`.
  - Relatório de vendas com faturamento e impostos.
  - Relatório de comissões por vendedor.
- **Dados salvos:** cadastros e vendas ficam no arquivo `dados.json`, na mesma pasta do `a3.py` (não importa de onde o programa foi aberto), e continuam lá quando o programa é aberto de novo.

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

Dica: use a opção **8** para carregar os dados de demonstração (só funciona com o sistema vazio).

No carrinho, digite:

| Entrada     | Ação                         |
|-------------|------------------------------|
| `2`         | adiciona o produto 2         |
| `-2`        | remove o produto 2           |
| `0`         | finaliza a venda             |
| `C`         | cancela a venda              |

Para começar do zero, apague o arquivo `dados.json`.

## Demonstração para a apresentação

### Dados prontos (opção 8 do menu)

Uma locadora de veículos fictícia já montada, para os relatórios aparecerem preenchidos:

- **10 itens de locação:**
  - Diárias de carros: Fiat Mobi, Hyundai HB20, VW Virtus, Jeep Compass e Fiat Toro.
  - Adicionais por diária: seguro total, condutor adicional, cadeirinha infantil e GPS.
  - Serviço: entrega no aeroporto.
- Na locadora, o **estoque** é quantas diárias ainda estão livres na agenda do mês. Três carros ficam com o alerta `<< ESTOQUE BAIXO` (agenda quase lotada).
- **5 clientes**, com CPFs fictícios válidos.
- **3 vendedores:** Carlos, Fernanda e Rafael.
- **6 locações já realizadas** nos últimos dias, com recibos gerados na pasta `recibos/`.

As vendas de exemplo passam pelo mesmo caminho de uma venda real (iniciar, adicionar itens, finalizar), então o estoque baixa e as comissões são creditadas de verdade.

### Demonstração guiada (opção 9 do menu ou `demo.py`)

```bash
python demo.py              # pausa a cada etapa (ENTER para seguir)
python demo.py --sem-pausa  # roda tudo direto
```

Mostra o sistema inteiro em 6 etapas, usando dados temporários (não mexe no `dados.json`):

1. **Cadastros prontos:** clientes, vendedores e estoque com alertas.
2. **Locação passo a passo:** adicionar diárias do carro e do seguro, somar item repetido, remover o GPS, finalizar e gerar o recibo. Mostra as diárias livres antes e depois.
3. **Regras e validações:** diárias insuficientes, quantidade zero, item inexistente, venda vazia, CPF inválido, CPF duplicado e preço negativo são todos bloqueados.
4. **Preço congelado:** a diária sobe na alta temporada e a locação antiga não muda.
5. **Relatórios:** vendas, faturamento, impostos e comissões.
6. **Dados salvos:** o sistema é reaberto e tudo continua lá.

### Roteiro sugerido (cerca de 10 minutos)

| Tempo | O que mostrar | O que falar |
|-------|---------------|-------------|
| 1 min | Abertura do `a3.py` | Os requisitos: cadastros, estoque automático, imposto de 25%, comissão de 5%, recibos e relatórios. |
| 2 min | As 6 partes do código | Constantes num só lugar, classes do mundo real, o PDV como "cérebro", entradas seguras e o menu. |
| 5 min | `python demo.py` | Seguir as 6 etapas. Destacar a baixa de estoque só ao finalizar, o `@property` calculando os valores e as validações. |
| 1 min | Menu ao vivo (opção 4) | Uma venda feita na hora, se der tempo. |
| 1 min | `python -m unittest test_a3.py -v` | Os testes automáticos provam que as regras funcionam. |

**Perguntas que o professor pode fazer:**

- *Por que `Decimal` e não `float`?* Porque `float` erra contas com centavos (`0.1 + 0.2` dá `0.30000000000000004`).
- *Por que o estoque só baixa ao finalizar?* Porque, se a venda for cancelada, o estoque fica certo sem precisar devolver nada.
- *Por que guardar o preço no item?* Para o recibo e o histórico continuarem certos mesmo que o preço do produto mude depois.
- *A comissão é sobre o total?* Não. É sobre o subtotal, porque o imposto não é receita da locadora.
- *Como os dados não se perdem?* Cada operação grava o `dados.json`. A gravação é feita num arquivo temporário e depois trocada, para não corromper se o programa cair.

## Testes

```bash
python -m unittest test_a3.py -v
```
