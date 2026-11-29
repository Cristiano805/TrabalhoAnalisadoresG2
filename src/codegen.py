# Nome da variável auxiliar que guarda o dicionário de resultados do PARALELO
VAR_PARALELO = "_orq_paralelo"


def gerar_expr(no):
    match no:
        case ('num', valor) | ('id', valor) | ('str', valor):
            return valor
        case ('bool', valor):
            return str(valor)  # True ou False
        case ('paren', expr):
            return f"({gerar_expr(expr)})"
        case ('uminus', expr):
            return f"-{gerar_expr(expr)}"
        case ('binop', op, esq, dir):
            return f"{gerar_expr(esq)} {op} {gerar_expr(dir)}"
        case _:
            raise ValueError(f"Expressão desconhecida: {no}")


def gerar_comandos(lista_comandos, nivel=0):
    indent = "    " * nivel
    linhas = []

    for cmd in lista_comandos:
        match cmd:
            case ('var', nome, expr):
                linhas.append(f"{indent}{nome} = {gerar_expr(expr)}")

            case ('imprimir', expr):
                linhas.append(f"{indent}print({gerar_expr(expr)})")

            case ('servico', nome, args, None):
                args_str = ", ".join(gerar_expr(a) for a in args)
                linhas.append(f"{indent}{nome}({args_str})")

            case ('servico', nome, args, destino):
                args_str = ", ".join(gerar_expr(a) for a in args)
                linhas.append(f"{indent}{destino} = {nome}({args_str})")

            case ('se', cond, bloco_entao, bloco_senao):
                linhas.append(f"{indent}if {gerar_expr(cond)}:")
                linhas.extend(gerar_comandos(bloco_entao, nivel + 1))
                if bloco_senao is not None:
                    linhas.append(f"{indent}else:")
                    linhas.extend(gerar_comandos(bloco_senao, nivel + 1))

            case ('repita', qtd, bloco):
                linhas.append(f"{indent}for _ in range({gerar_expr(qtd)}):")
                linhas.extend(gerar_comandos(bloco, nivel + 1))

            case ('paralelo', chamadas):
                # partial(f, a1, a2) avalia f e os argumentos AGORA, antes de
                # executar_paralelo iniciar as threads; cada thread só chama f(a1, a2).
                linhas.append(f"{indent}{VAR_PARALELO} = executar_paralelo([")
                for (_, nome, args, destino) in chamadas:
                    partes = [nome] + [gerar_expr(a) for a in args]
                    linhas.append(f"{indent}    ({destino!r}, partial({', '.join(partes)})),")
                linhas.append(f"{indent}])")
                for (_, _, _, destino) in chamadas:
                    linhas.append(f"{indent}{destino} = {VAR_PARALELO}[{destino!r}]")

            case _:
                raise ValueError(f"Comando desconhecido: {cmd}")

    return linhas


def usa_paralelo(comandos):
    """Verifica (recursivamente) se algum comando é um bloco PARALELO."""
    for cmd in comandos:
        match cmd:
            case ('paralelo', _):
                return True
            case ('se', _, entao, senao):
                if usa_paralelo(entao) or (senao and usa_paralelo(senao)):
                    return True
            case ('repita', _, bloco):
                if usa_paralelo(bloco):
                    return True
    return False


def gerar_codigo(arvore):
    match arvore:
        case ('programa', comandos):
            linhas = ["from runtime.servicos import *"]
            if usa_paralelo(comandos):
                linhas += ["from runtime.orqlang_runtime import executar_paralelo",
                           "from functools import partial"]
            linhas.append("")
            linhas.extend(gerar_comandos(comandos, nivel=0))
            return "\n".join(linhas) + "\n"
        case _:
            raise ValueError(f"Raiz da árvore inválida: {arvore}")