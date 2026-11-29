"""
Executa a bateria de testes do transpilador.

Programas VÁLIDOS (devem compilar, executar e produzir a saída esperada):
  - exemplos/<nome>.orq        -> saída esperada em testes/<nome>.esperado.txt
  - testes/validos/<nome>.orq  -> saída esperada em testes/validos/<nome>.esperado.txt

Programas INVÁLIDOS (devem ser REJEITADOS pelo compilador):
  - cada bloco de testes/invalidos.orq.txt (separados por linhas "# N: descrição")
  - testes/invalidos/*.orq

Uso: python src/testar.py
"""
import glob
import os
import re
import subprocess
import sys

DIR_SRC = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.dirname(DIR_SRC)
DIR_TESTES = os.path.join(DIR_RAIZ, "testes")
sys.path.insert(0, DIR_SRC)

from main import transpilar  # noqa: E402


def normalizar(texto):
    # Alguns .esperado.txt do professor usam "\n" literal em vez de quebra de linha real
    return texto.replace("\\n", "\n").replace("\r\n", "\n").strip()


def rodar_python(codigo_py):
    env = os.environ.copy()
    env["PYTHONPATH"] = DIR_RAIZ + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run([sys.executable, "-c", codigo_py], env=env, cwd=DIR_RAIZ,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


# ---------------------------------------------------------------- válidos

def casos_validos():
    """Gera pares (caminho_orq, caminho_esperado)."""
    for orq in sorted(glob.glob(os.path.join(DIR_RAIZ, "exemplos", "*.orq"))):
        nome = os.path.splitext(os.path.basename(orq))[0]
        yield orq, os.path.join(DIR_TESTES, nome + ".esperado.txt")

    for orq in sorted(glob.glob(os.path.join(DIR_TESTES, "validos", "*.orq"))):
        yield orq, os.path.splitext(orq)[0] + ".esperado.txt"


def testar_validos():
    ok = falhas = 0
    for orq, esperado_path in casos_validos():
        nome = os.path.relpath(orq, DIR_RAIZ)
        with open(orq, encoding="utf-8") as f:
            codigo_py, erros = transpilar(f.read())

        if erros:
            print(f"[FALHOU] {nome}: rejeitado pelo compilador")
            falhas += 1
            continue

        rc, out, err = rodar_python(codigo_py)
        if rc != 0:
            print(f"[FALHOU] {nome}: erro em execução\n{err}")
            falhas += 1
            continue

        if not os.path.exists(esperado_path):
            print(f"[  OK  ] {nome} (executou; sem .esperado.txt para comparar)")
            ok += 1
            continue

        with open(esperado_path, encoding="utf-8") as f:
            esperado = normalizar(f.read())
        if normalizar(out) == esperado:
            print(f"[  OK  ] {nome}")
            ok += 1
        else:
            print(f"[FALHOU] {nome}: saída diferente\n"
                  f"  esperado: {esperado!r}\n  obtido:   {normalizar(out)!r}")
            falhas += 1
    return ok, falhas


# -------------------------------------------------------------- inválidos

def casos_invalidos():
    """Gera pares (descrição, código) dos programas que devem ser rejeitados."""
    agrupado = os.path.join(DIR_TESTES, "invalidos.orq.txt")
    if os.path.exists(agrupado):
        with open(agrupado, encoding="utf-8") as f:
            texto = f.read()
        partes = re.split(r"^#\s*(\d+:.*)$", texto, flags=re.MULTILINE)
        # partes = [cabeçalho, desc1, cod1, desc2, cod2, ...]
        for i in range(1, len(partes), 2):
            yield f"invalidos.orq.txt #{partes[i].strip()}", partes[i + 1]

    for orq in sorted(glob.glob(os.path.join(DIR_TESTES, "invalidos", "*.orq"))):
        with open(orq, encoding="utf-8") as f:
            yield os.path.relpath(orq, DIR_RAIZ), f.read()


def testar_invalidos():
    ok = falhas = 0
    for desc, codigo in casos_invalidos():
        print(f"--- {desc}")
        _, erros = transpilar(codigo)   # o lexer/parser imprime a mensagem de erro
        if erros:
            print("[  OK  ] rejeitado")
            ok += 1
        else:
            print("[FALHOU] foi aceito, mas deveria ser rejeitado")
            falhas += 1
    return ok, falhas


if __name__ == "__main__":
    print("=== Programas válidos ===")
    ok1, f1 = testar_validos()
    print("\n=== Programas inválidos ===")
    ok2, f2 = testar_invalidos()
    print(f"\nResumo: {ok1 + ok2} OK, {f1 + f2} falha(s)")
    sys.exit(1 if f1 + f2 else 0)
