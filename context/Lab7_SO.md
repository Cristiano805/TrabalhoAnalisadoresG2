# Lab 7 - Sistemas Operacionais

- **Disciplina:** Sistemas Operacionais
- **Professor:** Luiz Fernando Bessa Seibel
- **Aluno:** Cristiano Ferreira de Mattos - 2320397
- **Aluno:** Pedro Mesquita Maia - 2312664
- **Data:** 29 de Outubro de 2026

---

## 1. Objetivo

O objetivo deste trabalho é implementar a comunicação entre processos (IPC) utilizando **Filas de Mensagens System V** (`msgget`, `msgsnd`, `msgrcv`, `msgctl`) em C no Linux.

O laboratório foi separado em duas partes práticas focadas no modelo Produtor/Consumidor:

- **Parte 1 (`lab7.c`):** Um processo produtor envia dados para dois consumidores com velocidades diferentes que leem da mesma fila. O tamanho da fila é ajustado e a finalização é feita por uma mensagem de parada (*poison pill*).
- **Parte 2 (`lab7-2.c`):** Um produtor e um consumidor conversam de forma totalmente sincronizada via handshake (ACK), usando os tipos de mensagem (`mtype`) para garantir que o próximo dado só seja enviado após a confirmação do anterior.

## 2. Como foi dividido

O código foi organizado em dois programas principais:

### 3. `lab7.c` (Produtor e Dois Consumidores)

O processo pai cria uma fila de mensagens com `IPC_PRIVATE` e ajusta a capacidade máxima para 64 inteiros com `msgctl(IPC_SET)`. Em seguida, cria dois processos filhos via `fork()`:

- **a. Produtor (Pai):** Gera números de 1 a 256 (`mtype = 1`), colocando-os na fila com intervalo de 1 segundo (`sleep(1)`). No final, envia duas mensagens com valor `-1` para avisar os consumidores que a produção terminou, espera os filhos com `wait()` e remove a fila via `IPC_RMID`.
- **b. Consumidor 1 (Filho 1):** Lê qualquer mensagem disponível (`mtype = 0`) e processa cada item esperando 1 segundo (`sleep(1)`).
- **c. Consumidor 2 (Filho 2):** Lê da mesma fila, mas processa mais devagar, esperando 2 segundos (`sleep(2)`). Ambos encerram o laço assim que leem o dado `-1`.

### 4. `lab7-2.c` (Sincronização com Handshake)

Implementa uma troca de mensagens direta e sincronizada entre pai e filho:

- **a. Produtor (Pai):** Envia os valores de 1 a 32 com `mtype = 1`. Logo após enviar, fica bloqueado em `msgrcv` esperando uma confirmação com `mtype = 2` antes de avançar para o próximo número.
- **b. Consumidor (Filho):** Fica à espera de mensagens com `mtype = 1`. Assim que recebe uma, envia de volta uma resposta com `mtype = 2`, liberando o produtor para a próxima iteração.

## 5. Compilação e execução

```bash
gcc -Wall -Wextra -g -o lab7 lab7.c
gcc -Wall -Wextra -g -o lab7-2 lab7-2.c
./lab7
./lab7-2
```

Aqui o produtor envia o dado e fica travado até receber o sinal de retorno com `mtype = 2`:

```c
struct msg_buffer mensagem_envio, mensagem_resp_rec;
mensagem_envio.mtype = 1;
for (int i = 1; i <= 32; i++) {
    mensagem_envio.dado = i;
    // Envia o dado
    msgsnd(msgid, &mensagem_envio, sizeof(mensagem_envio.dado), 0);
    printf("Produtor - PID: %d Enviou o dado: %d e aguarda sincronizacao\n",
           getpid(), mensagem_envio.dado);
    // Espera a confirmação (ACK)
    msgrcv(msgid, &mensagem_resp_rec, sizeof(mensagem_resp_rec.dado), 2, 0);
    printf("Produtor - PID: %d Recebeu ACK. Sincronizado para o dado: %d\n\n",
           getpid(), mensagem_resp_rec.dado);
}
```

### Exemplo da saída (Parte 1, `lab7`)

```
Produtor - PID: 11211 Produziu e enviou o dado: 1
Consumidor 1 - PID: 11212 Retirou o dado: 1
Produtor - PID: 11211 Produziu e enviou o dado: 2
Consumidor 2 - PID: 11213 Retirou o dado: 2
Produtor - PID: 11211 Produziu e enviou o dado: 3
Consumidor 1 - PID: 11212 Retirou o dado: 3
...
Consumidor 1 - PID: 11212 Retirou o dado: 256
Consumidor 2 - PID: 11213 Sinal de parada recebido. Encerrando.
Consumidor 1 - PID: 11212 Sinal de parada recebido. Encerrando.
```

> **Trecho que aparece no PDF original logo após a saída acima** (parece de outro laboratório, de escalonamento; mantido por fidelidade):
>
> ```
> t= 2.0 IRQ0 | RUN=A3 | READY=[A1 A2] | D1=[] | PC: A1=1/8 A2=1/5 A3=0/5
> [A3] PC=1/5
> t= 3.0 IRQ0 | RUN=A1 | READY=[A2 A3] | D1=[] | PC: A1=1/8 A2=1/5 A3=1/5
> [A1] PC=2/8
> ```

### Saída da Parte 2 (`lab7-2`)

```
Produtor - PID: 49367 Enviou o dado: 1 e aguarda sincronização
Consumidor - PID: 49368 Recebeu o dado: 1
Produtor - PID: 49367 Recebeu ACK. Sincronizado para o dado: 1
Produtor - PID: 49367 Enviou o dado: 2 e aguarda sincronização
Consumidor - PID: 49368 Recebeu o dado: 2
Produtor - PID: 49367 Recebeu ACK. Sincronizado para o dado: 1
...
Produtor - PID: 49367 Enviou o dado: 32 e aguarda sincronização
Consumidor - PID: 49368 Recebeu o dado: 32
Produtor - PID: 49367 Recebeu ACK. Sincronizado para o dado: 1
```

## Explicação do funcionamento

### 1. Fila de mensagens e limite de capacidade

A fila é criada com `msgget` usando `IPC_PRIVATE`, o que garante que apenas este processo e os seus filhos tenham acesso a ela.

No `lab7.c`, usamos o comando `IPC_STAT` para obter as configurações da fila e alteramos o campo `msg_qbytes` para `64 * sizeof(int)` com `IPC_SET`. Dessa forma, se a fila atingir esse limite de bytes, novas chamadas de `msgsnd` ficam automaticamente bloqueadas até que os consumidores retirem dados e abram espaço no buffer.

### 2. Dois consumidores em ritmos diferentes

Como ambos os consumidores usam `mtype = 0`, o sistema operacional entrega sempre a mensagem mais antiga da fila (ordem FIFO).

O Consumidor 1 processa itens a cada 1 segundo e o Consumidor 2 a cada 2 segundos. Com isso, o Consumidor 1 acaba pegando o dobro de mensagens em relação ao Consumidor 2. A própria fila do SO se encarrega de sincronizar o acesso concorrente, sem necessidade de semáforos extras nem risco de os dois lerem o mesmo item.

### 3. Finalização com mensagem sentinela

Em vez de encerrar os processos filhos à força com sinais (`kill`), o produtor insere duas mensagens de valor `-1` no final da fila. Cada consumidor, ao ler esse valor, sai do laço e finaliza normalmente. O processo pai executa dois `wait()` para recolher os filhos, evitando processos zumbis, e no final remove a fila do sistema com `IPC_RMID`.

### 4. Sincronização passo a passo com `mtype` (Handshake)

No `lab7-2.c`, aproveitamos os tipos de mensagem para criar dois fluxos separados dentro da mesma fila:

- `mtype = 1`: mensagens com os dados enviados pelo produtor.
- `mtype = 2`: confirmações (ACK) enviadas pelo consumidor.

O consumidor pede apenas mensagens do tipo 1. Assim que retira o dado, envia uma resposta do tipo 2. Como o produtor só avança depois de ler essa confirmação com tipo 2, os dois processos operam em sincronia perfeita, passo a passo, mesmo sem pausas manuais com

*(o texto termina aqui no PDF original, truncado)*
