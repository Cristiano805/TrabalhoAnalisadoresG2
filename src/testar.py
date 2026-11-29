import glob
import os
import re
import subprocess
import sys

DIR_SRC = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.dirname(DIR_SRC)
sys.path.insert(0, DIR_SRC)

from main import transpilar  # noqa: E402


def normalizar(texto):
    # Alguns .esperado.txt usam "\n" literal em vez de quebra de linha real
    return texto.replace("\\n", "\n").replace("\r\n", "\n").strip()


def rodar_python(codigo_py):
    env = os.environ.copy()
    env["PYTHONPATH"] = DIR_RAIZ + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run([sys.executable, "-c", codigo_py], env=env, cwd=DIR_RAIZ,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


def testar_validos():
    ok = falhas = 0
    for orq in sorted(glob.glob(os.path.join(DIR_RAIZ, "exemplos", "*.orq"))):
        nome = os.path.splitext(os.path.basename(orq))[0]
        esperado_path = os.path.join(DIR_RAIZ, "testes", nome + ".esperado.txt")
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
            print(f"[  OK  ] {nome}: executou (sem .esperado.txt)")
            ok += 1
            continue

        with open(esperado_path, encoding="utf-8") as f:
            esperado = normalizar(f.read())
        if normalizar(out) == esperado:
            print(f"[  OK  ] {nome}")
            ok += 1
        else:
            print(f"[FALHOU] {nome}: saída diferente\n  esperado: {esperado!r}\n  obtido:   {normalizar(out)!r}")
            falhas += 1
    return ok, falhas


def casos_invalidos():
    """Gera pares (descrição, código) dos programas que devem ser rejeitados."""
    agrupado = os.path.join(DIR_RAIZ, "testes", "invalidos.orq.txt")
    if os.path.exists(agrupado):
        with open(agrupado, encoding="utf-8") as f:
            texto = f.read()
        partes = re.split(r"^#\s*(\d+:.*)$", texto, flags=re.MULTILINE)
        # partes = [cabecalho, desc1, cod1, desc2, cod2, ...]
        for i in range(1, len(partes), 2):
            yield partes[i].strip(), partes[i + 1]

    for orq in sorted(glob.glob(os.path.join(DIR_RAIZ, "testes", "*.orq"))):
        with open(orq, encoding="utf-8") as f:
            yield os.path.basename(orq), f.read()


def testar_invalidos():
    ok = falhas = 0
    for desc, codigo in casos_invalidos():
        print(f"--- inválido: {desc}")
        _, erros = transpilar(codigo)
        if erros:
            print(f"[  OK  ] rejeitado")
            ok += 1
        else:
            print(f"[FALHOU] foi aceito, mas deveria ser rejeitado")
            falhas += 1
    return ok, falhas


if __name__ == "__main__":
    print("=== Programas válidos ===")
    ok1, f1 = testar_validos()
    print("\n=== Programas inválidos ===")
    ok2, f2 = testar_invalidos()
    print(f"\nResumo: {ok1 + ok2} OK, {f1 + f2} falha(s)")
    sys.exit(1 if f1 + f2 else 0)
