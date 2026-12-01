# Trabalho Final - INF1022 (OrqLang)

- **Disciplina:** Analisadores Léxicos e Sintáticos
- **Professor:** Vitor Pinheiro de Almeida
- **Aluno:** Cristiano Ferreira de Mattos - 2320397
- **Data:** 30 de Novembro de 2026

---

## 1. O que eu fiz

Fiz o transpilador da OrqLang: ele lê um arquivo `.orq` e gera um `.py` que chama as funções de `runtime.servicos`. Usei o PLY (Lex/Yacc para Python), então o parser que ele gera é LALR. Implementei a gramática inicial, as quatro extensões obrigatórias (expressões, `SE`, `REPITA` e reatribuição) e também o bônus `PARALELO`. Os operadores lógicos opcionais (`E`, `OU`, `NAO`) eu não fiz.

O programa tem três etapas, cada uma num arquivo da pasta `src/`:

- `lexer.py`: transforma o texto em tokens.
- `parser.py`: confere a gramática e monta uma árvore (AST).
- `codegen.py`: percorre a árvore e escreve o código Python.

O `main.py` junta as três e só grava o `.py` se não tiver dado nenhum erro. O `testar.py` roda todos os testes de uma vez.

## 2. Como rodar

```bash
pip install ply
python src/main.py exemplos/02_loja.orq              # gera saidas/02_loja.py
python src/main.py exemplos/02_loja.orq --executar   # gera e já executa
python src/testar.py                                 # roda todos os testes
```

## 3. Análise léxica

As palavras reservadas ficam num dicionário `reserved`. Eu não fiz uma regra para cada uma: a regra do `ID` lê a palavra inteira e só depois olha no dicionário se ela é reservada. Fiz assim para um nome como `SEtor` não ser quebrado em `SE` + `tor`. Como a busca no dicionário é exata, `inicio` em minúsculo vira um `ID` comum, que é o que o enunciado pede (reservadas sensíveis a maiúsculas).

O `NUM` aceita inteiro e decimal (`10`, `2.5`), a `STR` é o texto entre aspas duplas na mesma linha, e o comentário `#` é descartado até o fim da linha. Os espaços são ignorados, mas a quebra de linha tem uma regra própria só para contar a linha, que uso nas mensagens de erro. Caractere ilegal (como `@` ou `$`) mostra a mensagem com a linha e é pulado, e o erro fica guardado para o `main.py` não gerar o arquivo.

## 4. Análise sintática

Escrevi as expressões de forma ambígua (`expr : expr MAIS expr` e assim por diante) e deixei a tabela `precedence` do PLY resolver, do menos para o mais forte:

1. comparações (`==`, `!=`, `<`, `<=`, `>`, `>=`), declaradas como `nonassoc`;
2. `+` e `-`, `left`;
3. `*` e `/`, `left`;
4. menos unário, `right`.

O `nonassoc` é o que faz `1 < x < 10` dar erro, porque o parser não aceita um segundo comparador depois do primeiro. O menos unário usa `%prec UMINUS`, senão ele pegaria a precedência do `-` de subtração e `-2 * 3` seria lido como `-(2 * 3)`. Com isso `10 - 3 - 2` dá 5 e `2 + 3 * 4` dá 14. Quando rodei o PLY ele não reportou nenhum conflito.

Sobre o `SE`: não tive problema com o *dangling else* porque todo `SE` termina com `FIM`, então um `SENAO` sempre pertence ao `SE` aberto mais de dentro. A lista de comandos usa recursão à esquerda (`comandos : comandos comando`), que é o que funciona bem em parser LR.

Gramática final:

```
programa   ::= INICIO comandos FIM
comandos   ::= comando { comando }
comando    ::= VAR ID = expr
             | SERVICO ID ( [ argumentos ] ) [ -> ID ]
             | IMPRIMIR expr
             | SE expr ENTAO comandos [ SENAO comandos ] FIM
             | REPITA expr VEZES comandos FIM
             | PARALELO chamadas FIM
chamadas   ::= chamada chamada { chamada }
chamada    ::= SERVICO ID ( [ argumentos ] ) -> ID
argumentos ::= expr { , expr }
expr       ::= expr (== | != | < | <= | > | >=) expr
             | expr (+ | -) expr
             | expr (* | /) expr
             | - expr
             | ( expr )
             | ID | NUM | STR | VERDADEIRO | FALSO
```

## 5. Geração de código

O parser não escreve Python direto, ele monta uma árvore de tuplas, por exemplo `('var', nome, expr)` ou `('se', cond, entao, senao)`. Depois o `codegen.py` percorre essa árvore com `match/case` e vai escrevendo as linhas. Deixei separado porque assim o código só é gerado depois que o arquivo inteiro foi aceito pelo parser.

As principais decisões de tradução:

- **Indentação:** `gerar_comandos` recebe o nível do bloco e usa 4 espaços por nível. Para o conteúdo de um `SE` ou `REPITA` ele chama a si mesmo com `nivel + 1`.
- **Serviços:** `SERVICO f(a, b) -> x` vira `x = f(a, b)`, e sem o `->` vira só `f(a, b)`. O gerador não conhece nenhum nome de serviço, qualquer `ID` vira uma chamada.
- **`REPITA n VEZES`:** vira `for _ in range(n):`. O `range` avalia o `n` uma vez só, então mesmo que a variável mude dentro do laço a quantidade de voltas não muda (testei isso no `t03_repeticao`).
- **`VAR`:** vira uma atribuição simples, serve tanto para criar quanto para atualizar.
- **Expressões:** os operadores são copiados como estão, já que a precedência e a associatividade da OrqLang são as mesmas do Python. `5 / 2` dá `2.5`.
- **Condição do `SE`:** vira o `if` direto, então vale a regra de verdade do Python.

Exemplo, o `02_loja.orq` vira:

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

e a saída é `PEDIDO: Ana - R$ 180.00` e `180.0`.

## 6. O PARALELO (bônus)

Boa parte das regras do bloco saiu da própria gramática: dentro do `PARALELO` só entra o não-terminal `chamada`, que exige o `-> ID`, e `chamadas` pede pelo menos duas. Por isso `VAR`, `IMPRIMIR`, `SE`, `REPITA`, outro `PARALELO` ou uma chamada sem `->` dão erro de sintaxe sozinhos.

Duas regras eu verifiquei na ação do parser: se duas chamadas gravam na mesma variável de saída, e se o argumento de uma chamada usa a variável de saída de outra do mesmo bloco. Nos dois casos mostra o erro com a linha do `PARALELO`.

No Python gerado, cada chamada vira `partial(funcao, args...)` e a lista vai para o `executar_paralelo` do runtime. Usei `partial` e não `lambda` porque o enunciado diz que os argumentos têm que ser avaliados antes de começar a execução paralela: o `partial` avalia na hora que é criado, já o `lambda` só avaliaria dentro da thread. Depois que o `executar_paralelo` termina, cada resultado é copiado para a sua variável (`a = _orq_paralelo['a']`), e assim elas ficam disponíveis depois do `FIM`. No exemplo `06_paralelo_bonus` o programa leva uns 2,1 segundos, e se fosse em sequência seriam 3 (1 s + 2 s), então dá para ver que está paralelo.

## 7. Testes

Rodando `python src/testar.py` dão **30 OK e 0 falhas**.

- **Exemplos do professor:** os 7 de `exemplos/` são aceitos e a saída bate com os `.esperado.txt`, incluindo o `PARALELO`. Os 3 inválidos do `invalidos.orq.txt` (sem `FIM`, sem `ENTAO` e chamada sem fechar o parêntese) são rejeitados.
- **Meus válidos** (em `testes/validos/`, cada um com seu `.esperado.txt`): `t01_expressoes` (precedência, associatividade, menos unário, divisão), `t02_condicionais` (`SE` aninhado, sem `SENAO`, `0` e `""` como falso), `t03_repeticao` (contagem avaliada uma vez, `REPITA 0`, laço dentro de laço), `t04_servicos` (com e sem retorno, expressão como argumento), `t05_reatribuicao` e `t06_paralelo`.
- **Meus inválidos** (em `testes/invalidos/`, 14 no total): caractere ilegal, operador sem operando, comparação encadeada, bloco sem `FIM`, string sem fechar, `inicio` minúsculo, serviço sem parênteses, `SENAO` sem `SE`, e seis casos do `PARALELO` (saída repetida, `IMPRIMIR` dentro do bloco, chamada sem `->`, uma chamada só, dependência entre chamadas e `PARALELO` aninhado).

