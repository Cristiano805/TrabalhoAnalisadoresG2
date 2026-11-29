# Roteiro de Estudo para a Arguição — OrqLang (INF1022)

> **Uso pessoal:** este arquivo é só para você estudar e **não** entra no ZIP de entrega.

---

## 1. Resumo de 30 segundos (se o professor pedir "me explica teu trabalho")

> *"Eu fiz um transpilador de OrqLang para Python usando **PLY** (Lex/Yacc em Python), separado em 3 fases:*
> 1. *O **`lexer.py`** transforma o texto `.orq` em tokens, ignorando espaços e comentários `#` e acusando caracteres ilegais com o número da linha.*
> 2. *O **`parser.py`** usa um analisador **LALR(1)** com zero conflitos para validar a gramática, resolver precedência e montar uma **AST feita de tuplas Python**.*
> 3. *O **`codegen.py`** percorre essa AST com `match/case` e gera o arquivo `.py` indentado, importando `runtime.servicos`.*
>
> *O **`main.py`** junta tudo e só grava o `.py` se não houver nenhum erro léxico ou sintático. Também implementei o bônus **`PARALELO`** usando `executar_paralelo` do runtime."*

---

## 2. Explicação passo a passo de cada arquivo

### 2.1 `src/lexer.py` — Análise Léxica (texto → tokens)

| Linhas | O que é | O que faz na prática |
| :--- | :--- | :--- |
| **3–17** | `reserved` | Dicionário com as 13 palavras reservadas (`INICIO`, `FIM`, `VAR`, `SERVICO`, `IMPRIMIR`, `VERDADEIRO`, `FALSO`, `SE`, `SENAO`, `ENTAO`, `REPITA`, `VEZES`, `PARALELO`). |
| **19–22** | `tokens` | Lista obrigatória do PLY com **todos** os nomes de tokens: os símbolos/literais + `list(reserved.values())`. |
| **24–38** | `t_SETA` … `t_ATRIB` | Regras simples (regex em string) para operadores e pontuação. **Detalhe do PLY:** regras em string são testadas **da maior regex para a menor**, por isso `->` casa antes de `-`, e `==`/`<=`/`>=` casam antes de `=`/`<`/`>`. |
| **41** | `t_ignore = ' \t\r'` | Espaços, tabs e `\r` (do Windows) são ignorados sem gerar token. `\n` **não** entra aqui porque precisamos contar as linhas. |
| **43–45** | `t_NUM` | Regex `\d+(\.\d+)?` reconhece inteiros (`10`) e decimais (`2.5`). Mantém o texto como string porque já é válido em Python. |
| **48–50** | `t_STR` | Regex `"[^"\n]*"` reconhece qualquer texto entre aspas duplas na mesma linha. Se a pessoa esquecer de fechar aspas, essa regex falha e o `"` cai em `t_error`. |
| **53–56** | `t_ID` | Regex `[a-zA-Z_][a-zA-Z0-9_]*`. Depois de ler a palavra, faz `reserved.get(t.value, 'ID')`: se estiver em `reserved`, vira a palavra reservada; senão, fica `ID`. |
| **59–61** | `t_COMMENT` | Regex `\#[^\n]*` sem `return` → o PLY descarta o comentário inteiro até o fim da linha. |
| **64–66** | `t_newline` | Cada `\n` soma em `t.lexer.lineno` para que as mensagens de erro mostrem a linha certa. |
| **69–76** | `erros_lexicos` e `t_error` | Quando aparece caractere proibido (`@`, `$`, etc.), imprime o erro com a linha, salva na lista `erros_lexicos` (que o `main.py` checa depois) e chama `t.lexer.skip(1)` para pular o caractere. |
| **79** | `lexer = lex.lex()` | Constrói o autômato léxico do PLY. |

---

### 2.2 `src/parser.py` — Análise Sintática (tokens → AST)

| Linhas | O que é | O que faz na prática |
| :--- | :--- | :--- |
| **6–11** | `precedence` | Tabela de precedência **da menor para a maior** (de cima para baixo):<br>1. Comparações (`nonassoc`)<br>2. `+`, `-` (`left`)<br>3. `*`, `/` (`left`)<br>4. `UMINUS` (`right`, menos unário) |
| **14–16** | `p_programa` | Regra inicial (símbolo de partida): `INICIO comandos FIM` → retorna `('programa', lista_de_comandos)`. |
| **18–24** | `p_comandos_um` e `p_comandos_varios` | Lista de 1 ou mais comandos usando **recursão à esquerda** (`comandos : comandos comando`). O caso base `comandos : comando` é o que impede recursão infinita. |
| **28–54** | Comandos obrigatórios | Cada regra monta uma tupla:<br>• `VAR ID = expr` → `('var', nome, expr)`<br>• `IMPRIMIR expr` → `('imprimir', expr)`<br>• `SERVICO ID ( args )` → `('servico', nome, args, None)`<br>• `SERVICO ID ( args ) -> ID` → `('servico', nome, args, destino)`<br>• `SE expr ENTAO comandos FIM` → `('se', cond, entao, None)`<br>• `SE ... SENAO comandos FIM` → `('se', cond, entao, senao)`<br>• `REPITA expr VEZES comandos FIM` → `('repita', qtd, bloco)` |
| **61–97** | Bloco `PARALELO` (bônus) | `comando : PARALELO chamadas FIM`.<br>• **`chamadas`** começa com `chamada chamada` (exige **2 ou mais**).<br>• **`chamada`** só aceita `SERVICO ID ( argumentos_opc ) -> ID` (exige retorno e impede `VAR`, `IMPRIMIR`, `SE`, `REPITA` ou `PARALELO` aninhado pela própria gramática).<br>• **Regra 1 (linhas 68–73):** usa um `set` (`vistas`) para barrar duas chamadas gravando na mesma variável de saída.<br>• **Regra 2 (linhas 76–83):** usa `ids_da_expr` para barrar argumentos que dependem da saída de **outra** chamada do mesmo bloco. |
| **99–109** | `ids_da_expr` | Percorre recursivamente uma expressão da AST e devolve um `set` com todos os nomes de variáveis (`'id'`) usados nela. |
| **113–127** | `argumentos_opc` e `argumentos` | Permite 0 argumentos (`argumentos_opc :` → `[]`) ou 1+ argumentos separados por vírgula (`argumentos : argumentos VIRGULA expr`). |
| **133–144** | `p_expr_binaria` | Todas as operações binárias (`+ - * / == != < <= > >=`). Gera `('binop', op, esq, dir)`. A ambiguidade é resolvida pela tabela `precedence`. |
| **146–148** | `p_expr_uminus` | `expr : MENOS expr %prec UMINUS`. O `%prec UMINUS` diz ao PLY para usar a precedência de `UMINUS` (nível 4) em vez da de `MENOS` (nível 2). |
| **150–172** | Átomos e parênteses | `( expr )` → `('paren', e)`; `ID`, `NUM`, `STR`; `VERDADEIRO` → `('bool', True)`; `FALSO` → `('bool', False)`. |
| **176–185** | `registrar_erro` e `p_error` | Se `p` existe, mostra linha, texto e tipo do token inesperado. Se `p` é `None`, significa que acabou o arquivo antes da hora (ex.: faltou `FIM`). |
| **188** | `parser = yacc.yacc()` | Gera a tabela LALR(1) (`parsetab.py` e `parser.out`) com **0 conflitos**. |

---

### 2.3 `src/codegen.py` — Geração de Código (AST → Python)

| Linhas | O que é | O que faz na prática |
| :--- | :--- | :--- |
| **2** | `VAR_PARALELO` | Nome da variável temporária (`_orq_paralelo`) usada para receber o dicionário retornado por `executar_paralelo`. |
| **5–18** | `gerar_expr` | Usa `match/case` recursivo para transformar cada nó de expressão em string Python:<br>• `num`/`id`/`str` → o próprio valor<br>• `bool` → `"True"` ou `"False"`<br>• `paren` → `f"({gerar_expr(expr)})"`<br>• `uminus` → `f"-{gerar_expr(expr)}"`<br>• `binop` → `f"{esq} {op} {dir}"` |
| **21–66** | `gerar_comandos(lista, nivel=0)` | Calcula `indent = "    " * nivel` (4 espaços por nível de bloco). Traduz cada comando para linhas Python. Em `se` e `repita`, chama `gerar_comandos(..., nivel + 1)` recursivamente para indentar o bloco interno. |
| **48–50** | Tradução de `REPITA` | `REPITA n VEZES ...` vira `for _ in range(n):`. O `_` é convenção do Python para variável de laço não utilizada. |
| **52–61** | Tradução de `PARALELO` | Gera `_orq_paralelo = executar_paralelo([...])` com `('saida', partial(func, arg1, arg2))` para cada chamada, seguido de `saida = _orq_paralelo['saida']` para disponibilizar as variáveis depois do `FIM`. |
| **69–81** | `usa_paralelo` | Varre a AST (inclusive dentro de `se` e `repita`) para saber se o programa usa `PARALELO`. Só inclui os imports extras se precisar. |
| **84–95** | `gerar_codigo` | Coloca `from runtime.servicos import *` no topo (mais `executar_paralelo` e `partial` se usar `PARALELO`), gera todos os comandos no nível 0 e junta com `\n`. |

---

### 2.4 `src/main.py` — Orquestrador (CLI)

| Linhas | O que é | O que faz na prática |
| :--- | :--- | :--- |
| **7–10** | `sys.path.insert` | Garante que `import lexer`, `import parser` e `from codegen` funcionem mesmo rodando `python src/main.py` da raiz. |
| **17–32** | `transpilar(codigo_orq)` | **1)** Limpa `erros_lexicos`, `erros_sintaticos` e reseta `lexer.lineno = 1` (essencial quando `testar.py` compila 30 arquivos em sequência).<br>**2)** Roda `parser.parse(...)`.<br>**3)** Junta os erros léxicos + sintáticos; se houver qualquer erro ou `arvore is None`, retorna `(None, erros)` e **não chama `gerar_codigo`**. |
| **40–44** | `executar(caminho_py)` | Roda o `.py` gerado via `subprocess.run` colocando a raiz do projeto no `PYTHONPATH` para o `from runtime.servicos import *` funcionar. |
| **47–76** | `main()` | Lê argumentos com `argparse` (`entrada`, `-o`/`--saida`, `-x`/`--executar`), chama `transpilar`, aborta com código de saída `1` se houver erro, ou grava o `.py` em `saidas/<nome>.py` (por padrão). |

---

## 3. Perguntas que o professor pode fazer (e respostas prontas)

### A. Análise Léxica

**P1: Por que você usou um dicionário `reserved` dentro de `t_ID` em vez de criar uma regra `t_SE = r'SE'` para cada palavra reservada?**
> *"Porque se eu criasse `t_SE = r'SE'`, um identificador como `SEtor` ou `SE_ativo` poderia ser quebrado em `SE` + `tor`. Reconhecendo primeiro o identificador completo com `[a-zA-Z_][a-zA-Z0-9_]*` e só depois consultando `reserved.get(t.value, 'ID')`, eu garanto o casamento mais longo (longest match) e também garanto que palavras reservadas são sensíveis a maiúsculas (`inicio` vira `ID`, não `INICIO`)."*

**P2: Por que `->` não é confundido com `MENOS` (`-`) seguido de `MAIOR` (`>`), e `==` não vira dois `ATRIB` (`=`)?**
> *"No PLY, as regras definidas como string (como `t_SETA = r'->'` e `t_MENOS = r'-'`) são ordenadas automaticamente da regex mais longa para a mais curta. Então `->`, `==`, `!=`, `<=` e `>=` são sempre testados antes dos operadores de 1 caractere."*

**P3: Como o lexer sabe em qual linha ocorreu um erro se `t_ignore` ignora espaços?**
> *"Eu não coloquei `\n` no `t_ignore`. Criei a regra `t_newline` que casa `\n+` e soma `len(t.value)` em `t.lexer.lineno`. E no `main.py` eu reseto `lexer.lineno = 1` antes de cada compilação."*

**P4: O que acontece se eu esquecer de fechar aspas numa string, tipo `IMPRIMIR "oi`?**
> *"A regex `t_STR` é `"[^"\n]*"`, então ela não atravessa quebra de linha. Como não fecha aspas, a regra não casa, o caractere `"` cai em `t_error` como caractere ilegal naquela linha, o erro entra em `erros_lexicos` e o `main.py` aborta a compilação sem gerar o `.py`."*

---

### B. Análise Sintática e Gramática

**P5: A regra `expr : expr MAIS expr | expr MULT expr` é ambígua. Por que o PLY não acusou conflito shift/reduce?**
> *"Porque eu declarei a tabela `precedence` no topo do `parser.py`, da menor para a maior precedência. Quando há conflito shift/reduce, o PLY consulta essa tabela: como `MULT` está abaixo de `MAIS`, ele tem precedência maior; e como ambos são `left`, `10 - 3 - 2` reduz da esquerda para a direita como `(10 - 3) - 2`. O `parser.out` confirma 0 conflitos."*

**P6: Como você impediu comparações encadeadas como `1 < x < 10`?**
> *"Colocando os operadores de comparação com associatividade `'nonassoc'` na tabela `precedence`. Quando o parser já tem `1 < x` e vê outro `<`, em vez de escolher shift ou reduce, o `nonassoc` força um erro sintático."*

**P7: Para que serve o `%prec UMINUS` na regra `expr : MENOS expr %prec UMINUS`?**
> *"O token `MENOS` é o mesmo para subtração e para sinal negativo. Sem `%prec UMINUS`, o menos unário herdaria a precedência baixa do `MENOS` binário (nível 2), e `-2 * 3` seria interpretado como `-(2 * 3)` em vez de `(-2) * 3`. O `UMINUS` é um token fictício na tabela `precedence` com nível 4 (acima de `*` e `/`) e associatividade `'right'`."*

**P8: Por que o seu `SE ... ENTAO ... SENAO ... FIM` não sofre do problema clássico do *dangling else* (ambiguidade do `else`)?**
> *"Porque em OrqLang todo bloco `SE` é explicitamente fechado por `FIM`. Não existe `SE` aberto sem delimitador final, então um `SENAO` só pode pertencer ao `SE` mais interno que ainda não foi fechado. Por isso não há conflito shift/reduce nessa regra."*

**P9: Por que você escreveu `comandos : comandos comando` (recursão à esquerda) em vez de `comandos : comando comandos` (recursão à direita)?**
> *"Porque o PLY gera um parser **LR** (bottom-up). Em parsers LR, recursão à esquerda é preferida porque reduz cada comando assim que ele termina, mantendo a pilha pequena (tamanho constante), enquanto recursão à direita empilha todos os comandos do programa antes de começar a reduzir."*

**P10: Por que você construiu uma AST de tuplas em vez de gerar o código Python direto dentro das regras `p_...`?**
> *"Separar análise sintática de geração de código deixa cada arquivo mais limpo e fácil de dar manutenção. Além disso, garante que o código só seja gerado depois que o arquivo inteiro foi validado sem erros — e me permitiu fazer a função `usa_paralelo` percorrer a AST antes de escrever os imports no topo do `.py`."*

---

### C. Geração de Código e Semântica

**P11: Como você garante que em `REPITA expr VEZES` a expressão de contagem é avaliada uma única vez?**
> *"Traduzindo para `for _ in range(expr):`. Em Python, o argumento de `range(...)` é avaliado uma única vez antes da primeira iteração. Mesmo que a variável usada na expressão mude dentro do laço (como no teste `t03_repeticao`), o número de voltas não altera."*

**P12: O seu compilador tem regras especiais para `buscar_usuario` ou `calcular_total`?**
> *"Não. Qualquer `ID` válido em `SERVICO ID(...)` vira diretamente uma chamada `ID(...)` em Python. O gerador não conhece nenhum nome de serviço da biblioteca."*

**P13: O que acontece se um programa tiver um erro léxico ou sintático? Ele gera um `.py` pela metade?**
> *"Não. No `main.py`, a função `transpilar` junta `erros_lexicos + erros_sintaticos` e só chama `gerar_codigo(arvore)` se a lista estiver vazia e `arvore` não for `None`. Se houver erro, imprime a mensagem, não cria o arquivo e encerra com código de saída 1."*

---

### D. Bônus `PARALELO`

**P14: Como você impediu `VAR`, `IMPRIMIR`, `SE`, `REPITA`, `PARALELO` aninhado e chamadas sem `->` dentro do `PARALELO`?**
> *"Pela própria gramática. A regra é `comando : PARALELO chamadas FIM`, onde `chamadas` só aceita o não-terminal `chamada` (e não `comando`). Como `chamada` é `SERVICO ID ( argumentos_opc ) SETA ID`, qualquer outro comando ou serviço sem `->` gera erro sintático imediatamente. E como o caso base é `chamadas : chamada chamada`, menos de 2 chamadas também é rejeitado."*

**P15: Como você impede duas chamadas gravando na mesma variável de saída no `PARALELO`?**
> *"Na ação da regra `p_comando_paralelo`, eu coleto todas as variáveis de destino (`saidas`) e percorro usando um `set` (`vistas`). Se um nome já foi visto, chamo `registrar_erro` informando a linha do `PARALELO` e a variável repetida. Também checo dependência: usando `ids_da_expr`, verifico se algum argumento usa uma variável que é saída de outra chamada do mesmo bloco."*

**P16: Por que você usou `functools.partial(funcao, arg1, arg2)` em vez de `lambda: funcao(arg1, arg2)` no código gerado do `PARALELO`?** *(PERGUNTA CLÁSSICA!)*
> *"Porque o enunciado exige que os argumentos sejam avaliados **antes** de iniciar a execução paralela. Com `lambda`, as expressões dos argumentos só seriam avaliadas dentro das threads, na hora em que o `ThreadPoolExecutor` chamasse a função. Com `partial(funcao, arg1, arg2)`, o Python avalia `arg1` e `arg2` imediatamente na hora de montar a lista, antes de `executar_paralelo` disparar as threads."*

**P17: Como você sabe que o `06_paralelo_bonus.orq` está realmente rodando em paralelo?**
> *"`consultar_sistema_a` dorme 1 segundo e `consultar_sistema_b` dorme 2 segundos. Em sequência levaria 3 segundos; rodando o `.py` gerado, termina em ~2,1 segundos e imprime `300`."*

---

### E. Limitações (se o professor tentar "quebrar" seu compilador)

**P18: O que acontece se eu escrever `VAR for = 1` ou `VAR x = y + 1` (sem declarar `y`)?**
> *"Na OrqLang `for` é um `ID` válido e não há tabela de símbolos nem checagem semântica (não exigidas pelo enunciado). Então o transpilador aceita, mas na hora de rodar o Python vai dar `SyntaxError` (por `for` ser palavra reservada do Python) ou `NameError` (por `y` não existir). Eu documentei essas limitações na seção 11 do relatório."*

**P19: O que acontece em `REPITA -2 VEZES` ou `REPITA 2.5 VEZES`?**
> *"Como não há validação estática de tipo/valor da contagem, vira `range(-2)` (executa 0 vezes) ou `range(2.5)` (gera `TypeError` no Python em tempo de execução)."*

---

## 4. Desafios práticos ao vivo ("Faça essa alteração agora")

O enunciado avisa que o professor pode pedir pequenas alterações durante a demonstração. Aqui está o "mapa" para não travar na hora:

### Cenário 1: *"Adicione o operador de resto `%` (com a mesma precedência de `*` e `/`)."*
1. **`src/lexer.py`**:
   - Adicionar `'MOD'` na lista `tokens`.
   - Adicionar `t_MOD = r'%'`.
2. **`src/parser.py`**:
   - Na `precedence`: mudar `('left', 'MULT', 'DIV')` para `('left', 'MULT', 'DIV', 'MOD')`.
   - Em `p_expr_binaria`: adicionar `| expr MOD expr`.
3. **`src/codegen.py`**:
   - **Não precisa mudar nada!** O `binop` já usa `p[2]` (que é `'%'`), e `%` em Python é igual.

### Cenário 2: *"Adicione os operadores lógicos `E`, `OU`, `NAO`."*
1. **`src/lexer.py`**:
   - Em `reserved`: adicionar `'E': 'E'`, `'OU': 'OU'`, `'NAO': 'NAO'`.
2. **`src/parser.py`**:
   - Na `precedence` (no topo, **acima** das comparações, da menor para a maior):
     ```python
     ('left', 'OU'),
     ('left', 'E'),
     ('right', 'NAO'),
     ('nonassoc', 'IGUAL', 'DIFERENTE', 'MENOR', 'MENOR_IGUAL', 'MAIOR', 'MAIOR_IGUAL'),
     ```
   - Em `p_expr_binaria`: adicionar `| expr E expr` e `| expr OU expr`.
   - Criar regra unária:
     ```python
     def p_expr_nao(p):
         'expr : NAO expr'
         p[0] = ('nao', p[2])
     ```
3. **`src/codegen.py`** (em `gerar_expr`):
   - Mapear `'E'` → `'and'`, `'OU'` → `'or'` no `binop`.
   - Adicionar `case ('nao', expr): return f"(not {gerar_expr(expr)})"`.

### Cenário 3: *"Adicione um comando `ENQUANTO expr FACA comandos FIM`."*
1. **`src/lexer.py`**: adicionar `'ENQUANTO': 'ENQUANTO'` e `'FACA': 'FACA'` em `reserved`.
2. **`src/parser.py`**:
   ```python
   def p_comando_enquanto(p):
       'comando : ENQUANTO expr FACA comandos FIM'
       p[0] = ('enquanto', p[2], p[4])
   ```
3. **`src/codegen.py`** (em `gerar_comandos`):
   ```python
   case ('enquanto', cond, bloco):
       linhas.append(f"{indent}while {gerar_expr(cond)}:")
       linhas.extend(gerar_comandos(bloco, nivel + 1))
   ```

---

## 5. Checklist de 5 minutos antes da arguição

- [ ] Testar no terminal que `python src/testar.py` roda e imprime `Resumo: 30 OK, 0 falha(s)`.
- [ ] Testar `python src/main.py exemplos/02_loja.orq --executar` e abrir `saidas/02_loja.py` para mostrar o código gerado.
- [ ] Testar `python src/main.py exemplos/06_paralelo_bonus.orq --executar` para mostrar o bônus funcionando.
- [ ] Testar `python src/main.py testes/invalidos/i03_comparacao_encadeada.orq` para mostrar erro com linha e token.
- [ ] Lembrar de memória dos 3 pontos que mais impressionam: **0 conflitos LALR**, **`nonassoc` nas comparações** e **`partial` no `PARALELO`**.
