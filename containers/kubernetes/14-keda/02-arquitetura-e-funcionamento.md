# 02 — Arquitetura e funcionamento do KEDA

## Índice

1. [Componentes](#1-componentes)
2. [Diagrama de arquitetura](#2-diagrama-de-arquitetura)
3. [Fluxo: do ScaledObject às réplicas](#3-fluxo-do-scaledobject-às-réplicas)
4. [Como o número de réplicas é calculado](#4-como-o-número-de-réplicas-é-calculado)
5. [Ativação (0 ⇄ 1) vs. escala (1 ⇄ N)](#5-ativação-0--1-vs-escala-1--n)
6. [Múltiplos triggers](#6-múltiplos-triggers)
7. [Como o ScaledJob funciona](#7-como-o-scaledjob-funciona)
8. [Autenticação](#8-autenticação)
9. [O que o KEDA cria no cluster](#9-o-que-o-keda-cria-no-cluster)

---

# 1. Componentes

O KEDA instala três deployments no namespace `keda`:

| Componente | Função |
|------------|--------|
| **`keda-operator`** | Controller. Observa os CRDs (`ScaledObject`, `ScaledJob`…), consulta os scalers, **cria/atualiza o HPA** e faz a **ativação 0 ⇄ 1** |
| **`keda-operator-metrics-apiserver`** | **Adaptador de métricas externas**: implementa a API `external.metrics.k8s.io`, que o HPA consulta para obter os valores das fontes |
| **`keda-admission-webhooks`** | Valida os CRDs na criação (ex.: bloqueia dois `ScaledObject` no mesmo alvo, ou conflito com HPA existente) |

# 2. Diagrama de arquitetura

```mermaid
flowchart TB
    subgraph EXT["Fontes externas de eventos"]
        RMQ[("RabbitMQ / SQS / Kafka")]
        PROM[("Prometheus")]
        DB[("Postgres / Redis / ...")]
    end

    subgraph K8S["Cluster Kubernetes"]
        subgraph KNS["namespace keda"]
            OP["keda-operator<br/>• observa ScaledObject/ScaledJob<br/>• consulta scalers (polling)<br/>• ativa 0⇄1<br/>• gerencia o HPA"]
            MS["keda-operator-metrics-apiserver<br/>external.metrics.k8s.io"]
            WH["keda-admission-webhooks"]
        end

        API["kube-apiserver"]
        HPA["HPA keda-hpa-NOME<br/>(controller do K8s)"]

        subgraph APPNS["namespace da aplicação"]
            SO["ScaledObject"]
            TA["TriggerAuthentication"]
            SEC["Secret"]
            DEP["Deployment worker"]
            PODS["Pods 0…N"]
        end
    end

    SO -. "observado por" .-> OP
    TA -. "credenciais" .-> OP
    TA --> SEC
    WH -. "valida CRDs" .-> API
    OP -- "① consulta (gRPC/HTTP)" --> EXT
    OP -- "② cria/atualiza" --> HPA
    OP -- "③ escala 0⇄1 (/scale)" --> DEP
    HPA -- "④ pede métricas externas" --> API
    API -- "aggregated API" --> MS
    MS -- "⑤ lê valores do operator (gRPC)" --> OP
    HPA -- "⑥ ajusta 1⇄N (/scale)" --> DEP
    DEP --> PODS
    PODS -- "consomem" --> RMQ
```

Pontos-chave:

- O **metrics-apiserver não chama as fontes diretamente**: ele pergunta ao operator (que mantém conexão e cache).
- O **HPA é o mesmo do Kubernetes**, só que alimentado por métricas externas servidas pelo KEDA.
- O workload **continua sendo um Deployment comum**; o KEDA só ajusta o `scale`.

# 3. Fluxo: do ScaledObject às réplicas

```mermaid
sequenceDiagram
    autonumber
    actor U as Você
    participant API as kube-apiserver
    participant OP as keda-operator
    participant SRC as Fonte (ex.: RabbitMQ)
    participant HPA as HPA (controller K8s)
    participant MS as metrics-apiserver
    participant D as Deployment

    U->>API: kubectl apply ScaledObject
    API->>OP: Evento: novo ScaledObject
    OP->>API: Cria HPA "keda-hpa-NOME" (métrica externa)
    loop a cada pollingInterval (padrão 30s)
        OP->>SRC: Consulta (ex.: tamanho da fila)
        SRC-->>OP: 120 mensagens
        alt réplicas = 0 e métrica ativa (> activation)
            OP->>D: scale 0 → 1 (ativação)
        else réplicas ≥ 1 e inativo por cooldownPeriod
            OP->>D: scale 1 → 0
        end
    end
    loop a cada 15s (ciclo do HPA)
        HPA->>MS: Valor da métrica externa?
        MS->>OP: Pede valor (cache)
        OP-->>MS: 120
        MS-->>HPA: 120
        HPA->>HPA: réplicas = ceil(120 / alvo por réplica)
        HPA->>D: scale para N (respeitando min/max e behavior)
    end
```

Dois relógios diferentes:
- **`pollingInterval`** (KEDA): frequência com que o operator consulta a fonte para decidir **ativar/desativar** (0 ⇄ 1).
- **Ciclo do HPA** (~15 s): frequência com que o HPA recalcula **1 ⇄ N**.

# 4. Como o número de réplicas é calculado

Para um trigger de fila com `value: "20"` (alvo de **20 mensagens por réplica**) e 120 mensagens:

```text
réplicas desejadas = ceil( métrica_atual / alvo_por_réplica )
                   = ceil( 120 / 20 ) = 6
```

Depois o valor é limitado por `minReplicaCount` e `maxReplicaCount` e filtrado pelo `behavior` do HPA (estabilização, políticas).

```mermaid
flowchart LR
    M["Métrica: 120 msgs"] --> C["ceil(120 / 20) = 6"]
    C --> L{"Limites<br/>min 0 / max 10"}
    L --> B["behavior do HPA<br/>(estabilização, velocidade)"]
    B --> R["Deployment com 6 réplicas"]
```

Tipos de métrica (`metricType` do trigger):

| `metricType` | Cálculo | Uso típico |
|--------------|---------|------------|
| `AverageValue` (padrão da maioria) | `ceil(total / alvo)` | Filas, lag: valor total dividido entre as réplicas |
| `Value` | Compara o valor absoluto com o alvo | Métricas que não se dividem por réplica |
| `Utilization` | % do `request` (só `cpu`/`memory`) | CPU/memória |

# 5. Ativação (0 ⇄ 1) vs. escala (1 ⇄ N)

Cada trigger tem dois limiares:

| Limiar | Decide | Exemplo (RabbitMQ) |
|--------|--------|--------------------|
| **Ativação** (`activationValue` etc., padrão 0) | Se o workload deve **existir** (0 → 1) | `activationValue: "5"`: só acorda com mais de 5 mensagens |
| **Alvo** (`value`) | **Quantas** réplicas (1 → N) | `value: "20"`: 20 mensagens por réplica |

O valor de ativação evita "acordar" para uma única mensagem (cold start caro) e permite filtrar ruído.

# 6. Múltiplos triggers

Um `ScaledObject` aceita **vários triggers**. O KEDA/HPA calcula as réplicas de **cada** um e usa o **maior** resultado (o gatilho mais exigente vence). A workload é ativada se **qualquer** trigger estiver ativo.

```yaml
triggers:
  - type: cron          # piso: 5 réplicas em horário comercial
    metadata: { timezone: America/Sao_Paulo, start: "0 8 * * 1-5", end: "0 19 * * 1-5", desiredReplicas: "5" }
  - type: rabbitmq      # picos: escala pela fila
    metadata: { queueName: pedidos, mode: QueueLength, value: "20" }
```

Para fórmulas customizadas combinando triggers existe `advanced.scalingModifiers`.

# 7. Como o ScaledJob funciona

Em vez de ajustar réplicas de um Deployment, o `ScaledJob` **cria objetos `Job`** conforme a quantidade de eventos pendentes. Cada Job processa uma unidade de trabalho e termina.

```mermaid
flowchart LR
    Q[("Fila: 7 mensagens")] --> OP["keda-operator<br/>(polling)"]
    OP -- "cria até maxReplicaCount Jobs" --> J1["Job 1"] & J2["Job 2"] & J3["Job … 7"]
    J1 & J2 & J3 -- "processam e terminam" --> DONE["Concluídos<br/>(histórico limitado)"]
```

| | `ScaledObject` | `ScaledJob` |
|---|---|---|
| Resultado | Pods de longa duração ajustados em número | Jobs (executam e terminam) |
| Tarefa longa (min/horas) | Risco de o scale down matar tarefa em andamento | **Ideal:** o Job termina a tarefa |
| Processamento | Contínuo | Um item por Job (isolamento) |

# 8. Autenticação

Scalers precisam de credenciais (senha da fila, token da nuvem). Elas **não ficam no `ScaledObject`**, e sim em:

```mermaid
flowchart LR
    SO["ScaledObject<br/>triggers[].authenticationRef"] --> TA["TriggerAuthentication"]
    TA --> S1["secretTargetRef<br/>→ Secret do K8s"]
    TA --> S2["env<br/>→ variáveis do container alvo"]
    TA --> S3["podIdentity<br/>→ IAM Roles for SA / Azure WI / GCP WI"]
    TA --> S4["hashiCorpVault / azureKeyVault / awsSecretManager"]
```

Preferência para produção: **identidade da carga de trabalho** (IRSA/Workload Identity), que dispensa segredo estático; depois cofre de segredos; por último Secret do Kubernetes. Veja [04](04-usando-scaledobject-scaledjob.md#4-triggerauthentication).

# 9. O que o KEDA cria no cluster

```bash
kubectl get crd | grep keda                    # CRDs instalados
kubectl get scaledobject -A                    # seus ScaledObjects (coluna READY/ACTIVE)
kubectl get hpa -A                             # HPAs "keda-hpa-<nome>" criados pelo KEDA
kubectl get apiservice v1beta1.external.metrics.k8s.io   # adaptador de métricas (deve estar Available=True)
kubectl get --raw "/apis/external.metrics.k8s.io/v1beta1" | jq .   # recursos de métricas externas
```

A coluna **ACTIVE** do `ScaledObject` indica se algum trigger está acima do limiar de ativação (ou seja, o workload deveria estar rodando).

Próximo: [03 — Instalação](03-instalacao.md)
