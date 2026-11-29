# Makefile - Transpilador OrqLang (INF1022)
#
# Uso:
#   make install                     instala dependências (PLY)
#   make compilar ARQ=exemplos/02_loja.orq   gera saidas/02_loja.py
#   make rodar    ARQ=exemplos/02_loja.orq   gera e executa
#   make exemplos                    transpila todos os exemplos/*.orq
#   make test                        roda a bateria de testes (válidos + inválidos)
#   make clean                       remove arquivos gerados
#
# No Windows: use "make PYTHON=py" ou "make PYTHON=python" conforme seu ambiente.

PYTHON ?= python
ARQ    ?= exemplos/01_basico.orq

.PHONY: all help install compilar rodar exemplos test test-servicos clean

all: help

help:
	@echo "Alvos: install | compilar ARQ=... | rodar ARQ=... | exemplos | test | test-servicos | clean"

install:
	$(PYTHON) -m pip install ply

compilar:
	$(PYTHON) src/main.py $(ARQ)

rodar:
	$(PYTHON) src/main.py $(ARQ) --executar

exemplos:
	$(foreach f,$(wildcard exemplos/*.orq),$(PYTHON) src/main.py $(f);)

test:
	$(PYTHON) src/testar.py

test-servicos:
	$(PYTHON) -m unittest testes.test_servicos

clean:
	$(PYTHON) -c "import shutil, glob, os; [shutil.rmtree(p, ignore_errors=True) for p in glob.glob('**/__pycache__', recursive=True)]; [os.remove(p) for p in glob.glob('saidas/*.py') + ['src/parsetab.py', 'src/parser.out'] if os.path.exists(p)]"
