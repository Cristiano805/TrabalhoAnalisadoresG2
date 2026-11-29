# Trabalho Final - INF1022 (OrqLang)

- **Disciplina:** Analisadores Léxicos e Sintáticos
- **Professor:** Vitor Pinheiro de Almeida
- **Aluno:** Cristiano Ferreira de Mattos - 2320397
- **Data:** 29 de Novembro de 2026

---

## 1. Objetivo

O objetivo deste trabalho é implementar o front-end de um compilador para a linguagem **OrqLang**, uma DSL de orquestração de serviços. O programa lê um arquivo `.orq`, faz a análise léxica e sintática e transpila o código para um programa **Python** executável que chama as funções da biblioteca `runtime.servicos` fornecida pelo professor.

A implementação usa **PLY** (Python Lex-Yacc), que gera um analisador **LALR(1)** a partir das regras da gramática:

```
arquivo.orq ──► [ lexer ──► parser ──► gerador ] ──► arquivo.py ──► runtime.servicos
```

Foram implementadas a gramática inicial, todas as extensões obrigatórias (expressões, `SE`, `REPITA`, reatribuição) e o bônus **`PARALELO`**.

## 2. Como foi dividido

O código foi organizado em módulos dentro de `src/`, um para cada etapa do compilador:

| Arquivo | Responsabilidade |
| :--- | :--- |
| `lexer.py` | análise léxica: texto → tokens |
| `parser.py` | análise sintática: tokens → árvore sintática (AST) |
| `codegen.py` | geração de código: AST → texto Python |
| `main.py` | ponto de entrada; junta as três etapas e grava o `.py` |
| `testar.py` | bateria de testes automatizados |

### 3. `lexer.py` (Análise Léxica)

Define os tokens com expressões regulares do `ply.lex`:

- **a. Palavras reservadas:** `INICIO`, `FIM`, `VAR`, `SERVICO`, `IMPRIMIR`, `SE`, `ENTAO`, `SENAO`, `REPITA`, `VEZES`, `PARALELO`, `VERDADEIRO`, `FALSO`. Elas **não** têm uma regex própria: a regra `t_ID` reconhece qualquer identificador e depois consulta o dicionário `reserved`. Se a palavra estiver lá, o tipo do token vira a palavra reservada; caso contrário, fica `ID`. Isso evita que `SEtor` seja lido como `SE` + `tor` e garante que as reservadas sejam sensíveis a maiúsculas (`inicio` é só um `ID`).
- **b. Literais:** `NUM` (`\d+(\.\d+)?`, inteiros e decimais), `STR` (texto entre aspas duplas, sem quebra de linha) e `ID` (`[a-zA-Z_][a-zA-Z0-9_]*`).
- **c. Operadores e símbolos:** `-> == != <= >= < > + - * / ( ) , =`. O PLY ordena as regras definidas como string pela **regex mais longa primeiro**, então `->` não vira `-` + `>` e `<=` não vira `<` + `=`.
- **d. Ignorados:** espaços, tabs, `\r` e comentários `#` até o fim da linha. Quebras de linha não geram token, mas incrementam `lexer.lineno` para as mensagens de erro.
- **e. Erros léxicos:** `t_error` registra *"caractere ilegal"* com a linha, guarda a mensagem em `erros_lexicos` e pula o caractere.

### 4. `parser.py` (Análise Sintática)

Cada função `p_...` contém uma regra da gramática na docstring e monta um nó da AST como **tupla** Python:

- **a. Programa e comandos:** `programa : INICIO comandos FIM`. A lista de comandos usa recursão à esquerda (`comandos : comandos comando`), que é a forma recomendada para parsers LR por não acumular a pilha.
- **b. Comandos:** `('var', nome, expr)`, `('imprimir', expr)`, `('servico', nome, args, destino|None)`, `('se', cond, entao, senao|None)`, `('repita', qtd, bloco)` e `('paralelo', chamadas)`.
- **c. Expressões:** escritas de forma ambígua (`expr : expr MAIS expr | ...`) e desambiguadas pela tabela `precedence` do PLY (ver seção 10.2). Geram `('binop', op, esq, dir)`, `('uminus', e)`, `('paren', e)`, `('num', v)`, `('str', v)`, `('id', v)` e `('bool', v)`.
- **d. Erros sintáticos:** `p_error` registra a linha e o token inesperado, ou *"fim inesperado do arquivo"* quando falta `FIM`.

### 5. `codegen.py` (Geração de Código)

Percorre a AST com `match`/`case` (Python 3.10+):

- **a. `gerar_expr`:** transforma um nó de expressão em texto Python.
- **b. `gerar_comandos(lista, nivel)`:** transforma cada comando em linha(s) Python, com indentação de `4 * nivel` espaços. Os blocos de `SE` e `REPITA` são gerados recursivamente com `nivel + 1`.
- **c. `gerar_codigo`:** escreve o cabeçalho `from runtime.servicos import *` (e os imports do paralelismo, só se o programa usar `PARALELO`) e junta tudo.

### 6. `main.py` e `testar.py`

- **a. `main.py`:** lê o `.orq`, zera as listas de erros e o contador de linha, chama o parser e, **somente se não houver nenhum erro**, chama o gerador e grava o `.py` (padrão: `saidas/<nome>.py`). Com erro, nada é gravado e o processo termina com código `1`. A opção `--executar` roda o programa gerado com a raiz do projeto no `PYTHONPATH`.
- **b. `testar.py`:** compila e executa todos os programas válidos comparando a saída com o `.esperado.txt`, e confirma que todos os inválidos são rejeitados.

## 7. Gramática final

```ebnf
programa    ::= INICIO comandos FIM
comandos    ::= comando { comando }
comando     ::= VAR ID = expr
              | SERVICO ID ( [ argumentos ] ) [ -> ID ]
              | IMPRIMIR expr
              | SE expr ENTAO comandos [ SENAO comandos ] FIM
              | REPITA expr VEZES comandos FIM
              | PARALELO chamadas FIM
chamadas    ::= chamada chamada { chamada }                    (duas ou mais)
chamada     ::= SERVICO ID ( [ argumentos ] ) -> ID
argumentos  ::= expr { , expr }

expr        ::= expr ( == | != | < | <= | > | >= ) expr
              | expr ( + | - ) expr
              | expr ( * | / ) expr
              | - expr
              | ( expr )
              | ID | NUM | STR | VERDADEIRO | FALSO
```

Precedência (da menor para a maior), declarada em `precedence`:

| Nível | Operadores | Associatividade no PLY |
| :---: | :--- | :--- |
| 1 | `==` `!=` `<` `<=` `>` `>=` | `nonassoc` |
| 2 | `+` `-` | `left` |
| 3 | `*` `/` | `left` |
| 4 | `-` unário (`UMINUS`) | `right` |
| 5 | valores, variáveis, `( expr )` | — |

Os operadores lógicos opcionais `E`, `OU`, `NAO` **não** foram implementados.

## 8. Compilação e execução

```bash
pip install ply
python src/main.py exemplos/02_loja.orq              # gera saidas/02_loja.py
python src/main.py exemplos/02_loja.orq --executar   # gera e executa
python src/testar.py                                 # roda todos os testes
```

Aqui está a tradução do exemplo `02_loja.orq`. Os blocos `SE` aninhados viram `if`/`else` com a indentação correta:

```python
from runtime.servicos import *

usuario = 1
produto = 10
quantidade = 2
nome = buscar_usuario(usuario)
ativo = usuario_ativo(usuario)
if ativo:
    preco = buscar_preco(produto)
    estoque = verificar_estoque(produto)
    if estoque >= quantidade:
        total = calcular_total(preco, quantidade)
        final = aplicar_desconto(total, 10)
        resultado = registrar_pedido(nome, final)
        print(final)
    else:
        print("Estoque insuficiente")
else:
    print("Usuario inativo")
```

### Saída do exemplo `02_loja`

```
PEDIDO: Ana - R$ 180.00
180.0
```

### Tradução do bônus (`06_paralelo_bonus.orq`)

```
PARALELO
    SERVICO consultar_sistema_a(10) -> a
    SERVICO consultar_sistema_b(10) -> b
FIM
```

vira:

```python
from runtime.servicos import *
from runtime.orqlang_runtime import executar_paralelo
from functools import partial

_orq_paralelo = executar_paralelo([
    ('a', partial(consultar_sistema_a, 10)),
    ('b', partial(consultar_sistema_b, 10)),
])
a = _orq_paralelo['a']
b = _orq_paralelo['b']
```

A saída é `300` e a execução leva **~2,1 s**. Em sequência levaria 3 s (1 s + 2 s), o que mostra que as chamadas rodam em paralelo.

### Exemplo de erro

```
$ python src/main.py programa_com_erro.orq
Erro sintático na linha 3: token inesperado '->' (SETA)
Compilação abortada: 1 erro(s) em 'programa_com_erro.orq'.
```

## 9. Testes

Resultado de `python src/testar.py`: **30 OK, 0 falhas**.

| Grupo | Quantidade | Conteúdo |
| :--- | :---: | :--- |
| `exemplos/` (professor) | 7 | todos aceitos e com a saída igual a `testes/*.esperado.txt`, incluindo o `PARALELO` |
| `testes/invalidos.orq.txt` (professor) | 3 | sem `FIM`, sem `ENTAO`, chamada sem `)` — todos rejeitados |
| `testes/validos/` (próprios) | 6 | ver abaixo |
| `testes/invalidos/` (próprios) | 14 | ver abaixo |

**Válidos próprios** (cada um com seu `.esperado.txt`):

| Teste | O que verifica |
| :--- | :--- |
| `t01_expressoes` | `2+3*4=14`, `(2+3)*4=20`, `10-3-2=5`, `8/2/2=2.0`, `-2*3=-6`, `5/2=2.5`, comparações com menor precedência |
| `t02_condicionais` | `SE` aninhado, `SE` sem `SENAO`, `SENAO` do `SE` mais próximo, `0` e `""` falsos |
| `t03_repeticao` | contagem avaliada uma única vez (`n` muda dentro do laço e mesmo assim são 3 voltas), `REPITA 0`, laços aninhados |
| `t04_servicos` | serviço com e sem retorno, expressão como argumento, serviço dentro de `SENAO` |
| `t05_reatribuicao` | reatribuição, booleanos, identificador com `_` |
| `t06_paralelo` | 3 chamadas paralelas, argumentos com expressões, `PARALELO` dentro de `SE` |

**Inválidos próprios:** caractere ilegal (`$`), operador sem operando, comparação encadeada (`1 < x < 10`), bloco sem `FIM`, string sem fechar, `inicio` minúsculo, serviço sem parênteses, `SENAO` sem `SE`, e no `PARALELO`: saída repetida, `IMPRIMIR` dentro do bloco, chamada sem `->`, uma única chamada, dependência entre chamadas e `PARALELO` aninhado.

## 10. Explicação do funcionamento e decisões de tradução

### 10.1 AST de tuplas e tradução em duas fases

O parser não gera texto Python diretamente; ele monta uma árvore de tuplas e o gerador percorre essa árvore. Separar as fases deixa cada módulo simples. Também garante que nenhum `.py` seja gravado se houver erro em qualquer ponto do arquivo, porque a geração só começa depois que o parse inteiro terminou sem erros.

O gerador não tem nenhuma regra para nomes específicos de serviço: `SERVICO qualquer_nome(...)` vira `qualquer_nome(...)`, como pede o enunciado.

### 10.2 Precedência sem ambiguidade

A gramática de expressões é ambígua de propósito (`expr : expr MAIS expr`). Quem resolve os conflitos *shift/reduce* é a tabela `precedence` do PLY:

- `left` em `+ - * /` faz `10 - 3 - 2` ser `(10 - 3) - 2`.
- Como `* /` foi declarado depois de `+ -`, ele tem precedência maior.
- O `-` unário usa `%prec UMINUS` para ganhar de `*`, então `-2 * 3` é `(-2) * 3`. Sem isso, ele herdaria a precedência do `-` binário.
- `nonassoc` nas comparações faz o parser gerar **erro** ao ver um segundo comparador, rejeitando `1 < x < 10` (em Python isso seria uma comparação encadeada válida, com outro significado).

O PLY gera as tabelas LALR **sem nenhum conflito**.

### 10.3 Por que o `SENAO` não é ambíguo

O clássico problema do *dangling else* não acontece porque todo `SE` termina com `FIM`. Quando o parser vê um `SENAO`, ele só pode pertencer ao `SE` mais interno que ainda não foi fechado.

### 10.4 Tradução das expressões

- Números e strings são copiados como texto (`2.5`, `"Ana"`), já válidos em Python. `VERDADEIRO`/`FALSO` viram `True`/`False`.
- Os parênteses do programa original são mantidos (nó `paren`), e operações binárias são geradas **sem** parênteses extras. Isso é seguro porque a precedência e a associatividade da OrqLang para esses operadores são as mesmas do Python, e comparações encadeadas já foram barradas pelo parser.
- `/` é traduzido para `/` do Python, então `5 / 2` resulta em `2.5`.

### 10.5 `SE`, `REPITA` e reatribuição

- `SE c ENTAO ... SENAO ... FIM` → `if c:` / `else:`. A condição usa a regra de verdade do próprio Python.
- `REPITA n VEZES ... FIM` → `for _ in range(n):`. O `range(n)` é avaliado **uma única vez** na entrada do laço, exatamente como pede o enunciado; alterar variáveis dentro do bloco não muda a quantidade de voltas.
- `VAR x = e` → `x = e`, servindo tanto para criar quanto para atualizar variáveis (sem tabela de símbolos).

### 10.6 `PARALELO` (bônus)

- **Restrições pela gramática:** `chamadas` só aceita o não-terminal `chamada`, que exige `-> ID`. Então `VAR`, `IMPRIMIR`, `SE`, `REPITA`, `PARALELO` aninhado e serviço sem retorno são erros **sintáticos**. A regra `chamadas : chamada chamada` exige pelo menos duas chamadas.
- **Restrições verificadas na ação da regra:** saídas repetidas e argumentos que usam a saída de **outra** chamada do mesmo bloco são rejeitados, com a mensagem de erro indicando a linha do `PARALELO`.
- **Avaliação dos argumentos antes da execução:** cada chamada vira `partial(funcao, arg1, arg2)`. O `functools.partial` avalia a função e os argumentos **no momento em que é criado**, ou seja, todos são calculados ao montar a lista, antes de `executar_paralelo` iniciar as threads. Um `lambda` não serviria, porque só leria as variáveis quando a thread rodasse.
- **Concorrência:** fica a cargo de `executar_paralelo` (runtime do professor, com `ThreadPoolExecutor`), que espera todas as tarefas terminarem e devolve um dicionário. Depois disso, cada resultado é copiado para sua variável (`a = _orq_paralelo['a']`), então todas ficam disponíveis após o `FIM`.

## 11. Limitações

- **Sem recuperação de erros:** após um erro, o PLY descarta tokens e pode emitir mensagens adicionais em cascata (ex.: um caractere ilegal gera também um erro sintático no token seguinte). O programa sempre é rejeitado corretamente, mas nem toda mensagem extra é significativa.
- **String não fechada** é reportada como *"caractere ilegal '\"'"*, e não com uma mensagem específica.
- **Sem análise semântica** (não exigida): variáveis não definidas, serviços inexistentes ou argumentos errados só aparecem como erro na execução do Python (`NameError`, `TypeError`...).
- **Contagem do `REPITA` não é validada:** uma contagem negativa resulta em zero iterações (comportamento do `range`) em vez de erro; um número decimal gera `TypeError` na execução.
- **Palavras reservadas do Python como identificadores:** `VAR for = 1` é aceito pela OrqLang, mas gera Python inválido (`for = 1`). Da mesma forma, um `ID` igual a um nome do runtime (`print`, `partial`, `executar_paralelo`, `_orq_paralelo`) pode sobrescrevê-lo.
- **Verificação de dependência no `PARALELO` é conservadora:** se um argumento usa uma variável com o mesmo nome da saída de outra chamada do bloco, o programa é rejeitado, mesmo que essa variável já existisse antes do bloco.
- **Operadores lógicos `E`/`OU`/`NAO`** (opcionais) não foram implementados.
