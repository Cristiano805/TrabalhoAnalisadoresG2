from runtime.servicos import *

i = 1
for _ in range(3):
    ok = registrar_log("Execucao")
    print(i)
    i = i + 1
