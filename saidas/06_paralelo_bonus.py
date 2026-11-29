from runtime.servicos import *
from runtime.orqlang_runtime import executar_paralelo
from functools import partial

_orq_paralelo = executar_paralelo([
    ('a', partial(consultar_sistema_a, 10)),
    ('b', partial(consultar_sistema_b, 10)),
])
a = _orq_paralelo['a']
b = _orq_paralelo['b']
resultado = combinar_resultados(a, b)
print(resultado)
