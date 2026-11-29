from runtime.servicos import *

usuario = 1
produto = 10
quantidade = 2
nome = buscar_usuario(usuario)
ativo = usuario_ativo(usuario)
if ativo:
    preco = buscar_preco(produto)
    estoque = verificar_estoque(produto)
    if estoque >= quantidade:
        total = calcular_total(preco, quantidade)
        final = aplicar_desconto(total, 10)
        resultado = registrar_pedido(nome, final)
        print(final)
    else:
        print("Estoque insuficiente")
else:
    print("Usuario inativo")
