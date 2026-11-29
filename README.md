# INF1022 — Trabalho Final: OrqLang
**Disciplina:** Analisadores Léxicos e Sintáticos  
**Semestre:** 2026.2  
**Professor:** Vitor Pinheiro de Almeida  

---

## Integrante
- **Nome:** Cristiano Ferreira De Mattos
- **Matrícula:** 2320397

---

## 1. Descrição do Projeto
Front-end de um compilador (transpilador) para a linguagem **OrqLang**, uma DSL de orquestração de tarefas e serviços. Um arquivo `.orq` é convertido em um programa Python executável que usa as funções de `runtime.servicos`.

Implementado em Python com **PLY** (Python Lex-Yacc):

1. **Análise léxica** — [src/lexer.py](src/lexer.py): tokens, palavras reservadas, números inteiros/decimais, strings, comentários `#` e detecção de caracteres ilegais.
2. **Análise sintática** — [src/parser.py](src/parser.py): parser LALR que constrói uma AST (tuplas Python), com precedência de operadores e blocos aninhados.
3. **Geração de código** — [src/codegen.py](src/codegen.py): percorre a AST e emite Python com indentação correta.

```
arquivo.orq ──► [ Lexer ──► Parser ──► Gerador ] ──► arquivo.py
                                                         │
                                                 runtime.servicos
```

---

## 2. Estrutura do Repositório
```text
TrabalhoAnalisadoresG2/
├── docs/        # Relatório e catálogo de serviços (servicos.md)
├── exemplos/    # Programas .orq válidos (fornecidos no orqlang-kit)
├── runtime/     # Biblioteca do professor: servicos.py, orqlang_runtime.py
├── saidas/      # Arquivos .py gerados pelo transpilador
├── src/
│   ├── lexer.py     # Analisador léxico
│   ├── parser.py    # Analisador sintático (gera a AST)
│   ├── codegen.py   # Gerador de código Python
│   ├── main.py      # Ponto de entrada (CLI do transpilador)
│   └── testar.py    # Bateria de testes automatizados
├── testes/      # Saídas esperadas (*.esperado.txt) e programas inválidos
├── Makefile     # Atalhos para compilar, testar e limpar
└── README.md
```

---

## 3. Gramática (EBNF)

```ebnf
programa    ::= INICIO comandos FIM
comandos    ::= comando { comando }
comando     ::= VAR ID = expr
              | SERVICO ID ( [ argumentos ] ) [ -> ID ]
              | IMPRIMIR expr
              | SE expr ENTAO comandos [ SENAO comandos ] FIM
              | REPITA expr VEZES comandos FIM
argumentos  ::= expr { , expr }

expr        ::= expr ( == | != | < | <= | > | >= ) expr     (não associativo)
              | expr ( + | - ) expr
              | expr ( * | / ) expr
              | - expr
              | ( expr )
              | ID | NUM | STR | VERDADEIRO | FALSO
```

### Precedência de operadores (da menor para a maior)
| Nível | Operadores | Associatividade |
| :---: | :--- | :---: |
| 1 | `==` `!=` `<` `<=` `>` `>=` | não associativo (rejeita `1 < x < 10`) |
| 2 | `+` `-` | esquerda |
| 3 | `*` `/` | esquerda |
| 4 | `-` unário | direita |
| 5 | valores, variáveis e `( expr )` | — |

> **Bônus `PARALELO`:** ainda não implementado — o exemplo `exemplos/06_paralelo_bonus.orq` é rejeitado.

---

## 4. Instalação e Execução

### 4.1 Pré-requisitos
- Python **3.10+** (o gerador usa `match`/`case`).
- PLY:
  ```bash
  pip install ply
  ```

> **Windows:** se `python`/`pip` não forem reconhecidos (ou abrirem a Microsoft Store), adicione ao `PATH` a pasta do Python e sua subpasta `Scripts`, ou desative os aliases em *Configurações → Aplicativos → Aliases de execução de aplicativos*.

### 4.2 Transpilar um programa
Execute **a partir da raiz do projeto**:
```bash
python src/main.py exemplos/02_loja.orq
```
Gera `saidas/02_loja.py`. Opções:

| Opção | Descrição |
| :--- | :--- |
| `-o ARQUIVO`, `--saida ARQUIVO` | define o caminho do `.py` gerado (padrão: `saidas/<nome>.py`) |
| `-x`, `--executar` | executa o programa logo após gerar |

Exemplo — transpilar e executar de uma vez:
```bash
python src/main.py exemplos/02_loja.orq --executar
```
Saída:
```
PEDIDO: Ana - R$ 180.00
180.0
```

Se houver erro léxico ou sintático, a mensagem indica **linha e token**, nenhum `.py` é gerado e o processo termina com código `1`:
```
Erro sintático na linha 3: token inesperado '->' (SETA)
Compilação abortada: 1 erro(s) em 'programa.orq'.
```

### 4.3 Executar manualmente o código gerado
O `.py` gerado faz `from runtime.servicos import *`, portanto a raiz do projeto precisa estar no `PYTHONPATH`:
```bash
# Linux / macOS
PYTHONPATH=. python saidas/02_loja.py
```
```powershell
# Windows (PowerShell)
$env:PYTHONPATH = "."
python saidas/02_loja.py
```

---

## 5. Testes
```bash
python src/testar.py
```
O script:
- transpila cada `exemplos/*.orq`, executa o Python gerado e compara a saída com `testes/<nome>.esperado.txt`;
- verifica que cada programa inválido (blocos de `testes/invalidos.orq.txt` e arquivos `testes/*.orq`) é **rejeitado**.

Testes da biblioteca de serviços fornecida:
```bash
python -m unittest testes.test_servicos
```

---

## 6. Makefile (opcional)
Atalhos para quem tem `make` (Linux/macOS, ou Git Bash/WSL no Windows):

| Comando | Ação |
| :--- | :--- |
| `make install` | instala o PLY |
| `make compilar ARQ=exemplos/02_loja.orq` | transpila um arquivo |
| `make rodar ARQ=exemplos/02_loja.orq` | transpila e executa |
| `make exemplos` | transpila todos os exemplos |
| `make test` | roda `src/testar.py` |
| `make test-servicos` | roda os testes da biblioteca |
| `make clean` | remove `__pycache__`, `saidas/*.py`, `parsetab.py` e `parser.out` |

Use `make PYTHON=py ...` se o comando do Python no seu sistema não for `python`.
