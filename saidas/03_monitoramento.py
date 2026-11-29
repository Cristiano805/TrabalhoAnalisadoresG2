from runtime.servicos import *

sensor = 102
temperatura = ler_temperatura(sensor)
alta = verificar_limite(temperatura, 60)
if alta:
    ok = gerar_alerta("Temperatura alta")
else:
    print("Temperatura normal")
