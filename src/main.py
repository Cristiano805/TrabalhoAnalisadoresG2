import argparse
import os
import subprocess
import sys

# Garante que os módulos de src/ sejam encontrados mesmo rodando de outra pasta
DIR_SRC = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.dirname(DIR_SRC)
if DIR_SRC not in sys.path:
    sys.path.insert(0, DIR_SRC)

import lexer as modulo_lexer
import parser as modulo_parser
from codegen import gerar_codigo


def transpilar(codigo_orq):
    """Recebe o código-fonte OrqLang e devolve (codigo_python, erros)."""
    # Reinicia o estado global entre compilações
    modulo_lexer.erros_lexicos.clear()
    modulo_parser.erros_sintaticos.clear()
    modulo_lexer.lexer.lineno = 1

    arvore = modulo_parser.parser.parse(codigo_orq, lexer=modulo_lexer.lexer)

    erros = modulo_lexer.erros_lexicos + modulo_parser.erros_sintaticos
    if erros or arvore is None:
        if not erros:
            erros = ["Erro sintático: programa inválido"]
        return None, erros

    return gerar_codigo(arvore), []


def caminho_saida_padrao(entrada):
    nome = os.path.splitext(os.path.basename(entrada))[0] + ".py"
    return os.path.join(DIR_RAIZ, "saidas", nome)


def executar(caminho_py):
    """Executa o .py gerado com a raiz do projeto no PYTHONPATH."""
    env = os.environ.copy()
    env["PYTHONPATH"] = DIR_RAIZ + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([sys.executable, caminho_py], env=env, cwd=DIR_RAIZ).returncode


def main():
    ap = argparse.ArgumentParser(description="Transpilador OrqLang (.orq) -> Python (.py)")
    ap.add_argument("entrada", help="arquivo .orq de entrada")
    ap.add_argument("-o", "--saida", help="arquivo .py de saída (padrão: saidas/<nome>.py)")
    ap.add_argument("-x", "--executar", action="store_true",
                    help="executa o programa gerado após a transpilação")
    args = ap.parse_args()

    try:
        with open(args.entrada, "r", encoding="utf-8") as f:
            codigo = f.read()
    except OSError as e:
        print(f"Erro ao abrir '{args.entrada}': {e}", file=sys.stderr)
        return 1

    codigo_py, erros = transpilar(codigo)
    if erros:
        # As mensagens detalhadas já são impressas pelo lexer/parser
        print(f"Compilação abortada: {len(erros)} erro(s) em '{args.entrada}'.", file=sys.stderr)
        return 1

    saida = args.saida or caminho_saida_padrao(args.entrada)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(codigo_py)
    print(f"Gerado: {saida}", file=sys.stderr)

    if args.executar:
        return executar(saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
