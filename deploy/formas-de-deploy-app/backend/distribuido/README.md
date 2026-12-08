# 🔀 Backend Distribuído — Formas de Deploy

> Neste material, **arquitetura distribuída** é o meio-termo entre o monolito e os microsserviços: a aplicação é dividida em **poucos componentes com papéis diferentes** — tipicamente **API** (síncrona), **workers** (assíncronos), **scheduler** (tarefas agendadas) — que se comunicam por **fila/mensageria** e **cache**, geralmente **compartilhando o mesmo código-base e o mesmo banco**. Cada componente roda em **várias instâncias** e **escala de forma independente**.

![Estilos de arquitetura](../estilos-arquiteturais.svg)

## Por que distribuir?

```mermaid
flowchart LR
    subgraph Antes["❌ Monolito fazendo tudo na requisição"]
        direction LR
        C1((Cliente)) -->|POST /relatorio| M[API]
        M -->|gera PDF por 40 s| M
        M -->|"timeout 😱"| C1
    end
    subgraph Depois["✅ Distribuído"]
        direction LR
        C2((Cliente)) -->|POST /relatorio| A[API]
        A -->|"202 Accepted + id"| C2
        A -->|mensagem| Q[[Fila]]
        Q --> W[Worker]
        W -->|PDF| S3[(Storage)]
        W -->|status=pronto| DB[(Banco)]
    end
```

| Problema no monolito | Solução distribuída |
|---|---|
| Tarefas lentas travam requisições HTTP | Enfileirar e processar em **workers** |
| Picos de processamento derrubam a API | API e workers **escalam separadamente** |
| Cron roda N vezes (uma por instância) | **Scheduler** único/eleito ou serviço de agendamento |
| Sessão presa em uma instância | **Cache/sessão** compartilhados (Redis) |
| Falha temporária de terceiro perde o trabalho | **Retry** automático + **DLQ** (fila de mensagens mortas) |

## Componentes típicos

| Componente | Papel | Escala por | Exemplos |
|---|---|---|---|
| **API** | Atende HTTP, valida, grava, enfileira | CPU / requisições | Mesmo código do monolito |
| **Worker** | Consome fila, faz o trabalho pesado | **Profundidade da fila** | E-mails, PDFs, integrações, vídeos |
| **Scheduler** | Dispara tarefas periódicas | Fixo (1 ativo) | Fechamento diário, limpeza |
| **Fila / broker** | Desacopla produtores e consumidores | Gerenciado / cluster | SQS, RabbitMQ, Redis Streams, Kafka |
| **Cache** | Sessão, cache de leitura, locks | Memória | Redis / ElastiCache / Valkey |
| **Banco** | Estado persistente compartilhado | Vertical + réplicas de leitura | PostgreSQL, MySQL, DynamoDB |
| **Object storage** | Arquivos gerados/enviados | Ilimitado | S3, MinIO |

## Regras de ouro do processamento assíncrono

1. **Idempotência** — a mesma mensagem pode chegar **mais de uma vez** (*at-least-once*). Use chaves de idempotência ou `INSERT ... ON CONFLICT DO NOTHING`.
2. **Visibilidade/ack** — só confirme (*ack/delete*) a mensagem **depois** de concluir o trabalho.
3. **Retry com *backoff*** e **DLQ** — após N falhas, a mensagem vai para a fila de mortas e gera alerta.
4. **Timeout de visibilidade > tempo máximo de processamento** (SQS), senão outro worker pega a mesma mensagem.
5. **Desligamento gracioso** — ao receber `SIGTERM`, o worker termina a mensagem atual e para de buscar novas.
6. **Outbox** — se precisar "gravar no banco **e** publicar mensagem" atomicamente, grave a mensagem numa tabela *outbox* na mesma transação e publique depois.

```mermaid
stateDiagram-v2
    [*] --> NaFila: API publica
    NaFila --> EmProcessamento: worker recebe (invisível)
    EmProcessamento --> Concluida: sucesso → delete/ack
    EmProcessamento --> NaFila: erro/timeout → volta visível
    NaFila --> DLQ: excedeu maxReceiveCount
    DLQ --> [*]: alerta + análise manual
    Concluida --> [*]
```

## As 6 formas de deploy

| Forma | Ideia | Doc |
|---|---|---|
| 🖥️ **EC2** | Um Auto Scaling Group por componente; workers escalam pela fila | [ec2/](ec2/README.md) |
| 🗄️ **VM** | Pools de VMs por componente + RabbitMQ/Redis/PostgreSQL em HA | [vm/](vm/README.md) |
| ☸️ **EKS** | Deployments por componente, KEDA para escalar workers, CronJob | [eks/](eks/README.md) |
| 📦 **Container gerenciado** | ECS Services por componente + Scheduled Tasks | [container-gerenciado/](container-gerenciado/README.md) |
| λ **Serverless** | Lambdas ligadas por SQS/EventBridge + Step Functions | [serverless/](serverless/README.md) |
| 🟩 **NGINX** | NGINX em HA (VIP) balanceando nós de API em vários servidores | [nginx/](nginx/README.md) |

## Comparativo rápido

| Critério | EC2 | VM | EKS | ECS Fargate | Serverless | NGINX (+VMs) |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Escalar workers pela fila | 🟡 alarmes + ASG | 🔴 manual | 🟢 KEDA | 🟢 step scaling | 🟢 nativo | 🔴 manual |
| Esforço de operação | 🟡 | 🔴 | 🔴 | 🟢 | 🟢 | 🔴 |
| Jobs longos (> 15 min) | 🟢 | 🟢 | 🟢 | 🟢 | 🔴 (usar Step Functions/Fargate) | 🟢 |
| Custo ocioso | 🟡 | 🟡 | 🔴 | 🟡 | 🟢 | 🟡 |
| Portabilidade | 🟡 | 🟢 | 🟢 | 🟡 | 🔴 | 🟢 |

## Mesma base de código, vários "papéis"

Uma prática comum é **um único artefato/imagem** com vários pontos de entrada:

```bash
app serve      # API HTTP
app worker     # consumidor da fila
app schedule   # dispara jobs agendados
app migrate    # migrações de banco
```

Isso mantém a simplicidade do monolito (um repositório, um build, versões sincronizadas) e ganha a escalabilidade independente por papel.

➡️ Veja também o [guia de decisão do backend](../GUIA-DE-DECISAO.md).
