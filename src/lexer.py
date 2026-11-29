import ply.lex as lex

reserved = {
    'INICIO': 'INICIO',
    'FIM': 'FIM',
    'VAR': 'VAR',
    'SERVICO': 'SERVICO',
    'IMPRIMIR': 'IMPRIMIR',
    'VERDADEIRO': 'VERDADEIRO',
    'FALSO': 'FALSO',
    'SE': 'SE',
    'SENAO': 'SENAO',
    'ENTAO': 'ENTAO',
    'REPITA': 'REPITA',
    'VEZES': 'VEZES',
    'PARALELO': 'PARALELO'
}

tokens = ['ID', 'NUM', 'STR','SETA', 'IGUAL',
 'DIFERENTE','MENOR_IGUAL', 'MAIOR_IGUAL', 'MENOR', 'MAIOR',
  'MAIS', 'MENOS', 'MULT', 'DIV', 'APAR', 'FPAR', 'VIRGULA', 'ATRIB'
] + list(reserved.values())

t_SETA = r'->'
t_IGUAL = r'=='
t_MAIS = r'\+'
t_DIFERENTE = r'!='
t_MENOR_IGUAL = r'<='
t_MAIOR_IGUAL = r'>='
t_MENOR = r'<'
t_MAIOR = r'>'
t_MULT = r'\*'
t_MENOS = r'-'
t_DIV = r'/'
t_APAR = r'\('
t_VIRGULA = r','
t_FPAR= r'\)'
t_ATRIB = r'='

# Ignora espaços, tabs e retornos de carro durante a leitura, sem gerar tokens.
t_ignore = ' \t\r'

def t_NUM(t):
    r'\d+(\.\d+)?'
    return t

# Reconhece textos entre aspas duplas, ex: "Ana"
def t_STR(t):
    r'"[^"\n]*"'
    return t

# Reconhece nomes de variáveis e serviços (e checa se é palavra reservada)
def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    t.type = reserved.get(t.value, 'ID')
    return t

# Ignora comentários que começam com # até o fim da linha (sem return)
def t_COMMENT(t):
    r'\#[^\n]*'
    pass

# Conta as quebras de linha para sabermos em qual linha deu erro
def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)

# Guarda se houve erro léxico (vamos usar isso depois para travar a geração do .py)
erros_lexicos = []

# Chamada quando aparece um caractere proibido, tipo @ ou $
def t_error(t):
    msg = f"Erro na linha {t.lexer.lineno}: caractere ilegal '{t.value[0]}'"
    print(msg)
    erros_lexicos.append(msg)
    t.lexer.skip(1)

# Constrói o analisador léxico
lexer = lex.lex()

# Teste rápido rodando este arquivo diretamente
if __name__ == "__main__":
    with open("exemplos/01_basico.orq", "r", encoding="utf-8") as f:
        codigo = f.read()

    lexer.input(codigo)
    for tok in lexer:
        print(tok)