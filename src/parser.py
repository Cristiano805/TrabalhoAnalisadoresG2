import ply.yacc as yacc
from lexer import tokens, lexer

erros_sintaticos = []

precedence = (
    ('nonassoc', 'IGUAL', 'DIFERENTE', 'MENOR', 'MENOR_IGUAL', 'MAIOR', 'MAIOR_IGUAL'),
    ('left', 'MAIS', 'MENOS'),
    ('left', 'MULT', 'DIV'),
    ('right', 'UMINUS'),
)

# --- ESTRUTURA PRINCIPAL ---
def p_programa(p):
    'programa : INICIO comandos FIM'
    p[0] = ('programa', p[2])

def p_comandos_um(p):
    'comandos : comando'
    p[0] = [p[1]]

def p_comandos_varios(p):
    'comandos : comandos comando'
    p[0] = p[1] + [p[2]]

# --- COMANDOS ---

def p_comando_var(p):
    'comando : VAR ID ATRIB expr'
    p[0] = ('var', p[2], p[4])

def p_comando_imprimir(p):
    'comando : IMPRIMIR expr'
    p[0] = ('imprimir', p[2])

def p_comando_servico_sem_retorno(p):
    'comando : SERVICO ID APAR argumentos_opc FPAR'
    p[0] = ('servico', p[2], p[4], None)

def p_comando_servico_com_retorno(p):
    'comando : SERVICO ID APAR argumentos_opc FPAR SETA ID'
    p[0] = ('servico', p[2], p[4], p[7])

def p_comando_se(p):
    'comando : SE expr ENTAO comandos FIM'
    p[0] = ('se', p[2], p[4], None)

def p_comando_se_senao(p):
    'comando : SE expr ENTAO comandos SENAO comandos FIM'
    p[0] = ('se', p[2], p[4], p[6])

def p_comando_repita(p):
    'comando : REPITA expr VEZES comandos FIM'
    p[0] = ('repita', p[2], p[4])

# --- ARGUMENTOS DE SERVIÇO ---

def p_argumentos_opc_vazio(p):
    'argumentos_opc :'
    p[0] = []

def p_argumentos_opc_lista(p):
    'argumentos_opc : argumentos'
    p[0] = p[1]

def p_argumentos_um(p):
    'argumentos : expr'
    p[0] = [p[1]]

def p_argumentos_varios(p):
    'argumentos : argumentos VIRGULA expr'
    p[0] = p[1] + [p[3]]

# --- EXPRESSÕES ---

# --- EXPRESSÕES ---

def p_expr_binaria(p):
    '''expr : expr MAIS expr
            | expr MENOS expr
            | expr MULT expr
            | expr DIV expr
            | expr IGUAL expr
            | expr DIFERENTE expr
            | expr MENOR expr
            | expr MENOR_IGUAL expr
            | expr MAIOR expr
            | expr MAIOR_IGUAL expr'''
    p[0] = ('binop', p[2], p[1], p[3])

def p_expr_uminus(p):
    'expr : MENOS expr %prec UMINUS'
    p[0] = ('uminus', p[2])

def p_expr_parenteses(p):
    'expr : APAR expr FPAR'
    p[0] = ('paren', p[2])

def p_expr_id(p):
    'expr : ID'
    p[0] = ('id', p[1])

def p_expr_num(p):
    'expr : NUM'
    p[0] = ('num', p[1])

def p_expr_str(p):
    'expr : STR'
    p[0] = ('str', p[1])

def p_expr_verdadeiro(p):
    'expr : VERDADEIRO'
    p[0] = ('bool', True)

def p_expr_falso(p):
    'expr : FALSO'
    p[0] = ('bool', False)

# --- TRATAMENTO DE ERRO SINTÁTICO ---

def p_error(p):
    if p:
        msg = f"Erro sintático na linha {p.lineno}: token inesperado '{p.value}' ({p.type})"
    else:
        msg = "Erro sintático: fim inesperado do arquivo (talvez falte um 'FIM')"
    print(msg)
    erros_sintaticos.append(msg)

# Constrói o analisador sintático
parser = yacc.yacc()

# Teste rápido rodando este arquivo diretamente
if __name__ == "__main__":
    with open("exemplos/02_loja.orq", "r", encoding="utf-8") as f:
        codigo = f.read()

    resultado = parser.parse(codigo, lexer=lexer)
    print("Árvore gerada:")
    print(resultado)