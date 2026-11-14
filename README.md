# INF1022 — Trabalho Final: OrqLang
**Disciplina:** Analisadores Léxicos e Sintáticos  
**Semestre:** 2026.2  
**Professor:** Vitor Pinheiro de Almeida  

---

## Integrante
- **Nome:** Cristiano Ferreira De Mattos 

---

## 1. Descrição do Projeto
Desenvolvimento do front-end de um compilador/transpilador para a linguagem **OrqLang**, uma DSL voltada à orquestração de tarefas e serviços. O programa realiza as etapas de:
1. **Análise Léxica (Lexer):** Reconhecimento de tokens, literais, identificadores, palavras reservadas e comentários.
2. **Análise Sintática (Parser):** Reconhecimento estrutural baseado na gramática formal com tratamento de precedência de operadores e blocos.
3. **Geração de Código (Transpilação):** Tradução dirigida para Python executável, utilizando as funções auxiliares fornecidas pelo pacote `runtime.servicos`.

Fluxo de execução:
```
arquivo.orq ──► [ Lexer ──► Parser ──► Gerador ] ──► arquivo.py
                                                           │
                                                   runtime.servicos
```

---

## 2. Estrutura do Repositório
```text
TrabalhoAnalisadoresG2/
├── docs/           # Relatório final, gramática formal, decisões de design e limitações
├── exemplos/       # Arquivos .orq de demonstração (fornecidos no orqlang-kit)
├── runtime/        # Módulos Python de suporte (servicos.py, orqlang_runtime.py)
├── saidas/         # Arquivos .py gerados durante a transpilação
├── src/            # Código-fonte do transpilador (lexer, parser, gerador de código)
├── testes/         # Casos de teste (.orq) e saídas esperadas (*.esperado.txt)
└── README.md       # Documentação principal e instruções de uso
```

---

## 3. Gramática Formal (EBNF)

### 3.1 Gramática Base
```ebnf
programa    ::= INICIO comandos FIM
comandos    ::= comando { comando }
comando     ::= VAR ID = expr
              | SERVICO ID ( [ argumentos ] ) [ -> ID ]
              | IMPRIMIR expr
              | SE expr ENTAO comandos [ SENAO comandos ] FIM
              | REPITA expr VEZES comandos FIM
              | PARALELO chamadas FIM

argumentos  ::= expr { , expr }
chamadas    ::= SERVICO ID ( [ argumentos ] ) -> ID { SERVICO ID ( [ argumentos ] ) -> ID }
```

### 3.2 Precedência e Associatividade de Operadores
| Nível | Ordem / Precedência | Operadores | Associatividade |
| :---: | :--- | :--- | :---: |
| **1** | Mais Baixa | Comparações: `==`, `!=`, `<`, `<=`, `>`, `>=` | Não encadeada |
| **2** | Soma e Subtração | `+`, `-` | À esquerda |
| **3** | Multiplicação e Divisão | `*`, `/` | À esquerda |
| **4** | Menos Unário | `-` (ex.: `-5`, `-x`) | À direita |
| **5** | Mais Alta (Átomos) | `NUM`, `STR`, `ID`, `VERDADEIRO`, `FALSO`, `( expr )` | — |

---

## 4. Instruções de Instalação e Execução

### 4.1 Pré-requisitos
- Python 3.10+ instalado.
- Dependências da ferramenta de análise sintática (ex.: PLY):
  ```bash
  pip install ply
  ```

### 4.2 Execução do Transpilador
Para transpilar um arquivo `.orq` para Python:
```bash
python -m src.main caminho/para/arquivo.orq -o saidas/programa.py
```

### 4.3 Execução do Código Gerado
O código gerado deve ser executado com a raiz do projeto no `PYTHONPATH`:
```bash
# Linux / macOS
export PYTHONPATH=.
python saidas/programa.py

# Windows (PowerShell)
$env:PYTHONPATH="."
python saidas/programa.py
```

---

## 5. Casos de Teste e Validação
A pasta `testes/` contém conjuntos de validação:
- Casos válidos com saída esperada em `testes/<nome>.esperado.txt`.
- Casos inválidos para validação de erros léxicos e sintáticos (falta de delimitador `FIM`, ausência de `ENTAO`, operadores sem operandos, caracteres ilegais, etc.).

Para rodar a bateria de testes automatizados:
```bash
python -m unittest discover -s testes
```

---

## 6. Critérios de Avaliação
- **Análise Léxica (15%):** Tratamento de tokens, palavras-chave, literais, comentários e erros léxicos.
- **Análise Sintática e Extensões (30%):** Precedência de operadores, condicionais (`SE/SENAO`), repetição (`REPITA`) e reatribuição.
- **Geração de Código Python (25%):** Indentação correta, chamadas de serviço, `print` e preservação semântica.
- **Testes e Tratamento de Erros (20%):** Aprovação nos exemplos e rejeição adequada de programas inválidos.
- **Relatório e Documentação (10%):** Clareza das decisões de implementação e gramática.
- **Bônus (+10%):** Suporte ao bloco `PARALELO` com validação de variáveis de saída distintas.
