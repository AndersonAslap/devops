# 01 — O que é o KEDA

## Índice

1. [O problema: o HPA escala por CPU/memória](#1-o-problema-o-hpa-escala-por-cpumemória)
2. [O que é o KEDA](#2-o-que-é-o-keda)
3. [Quando usar (casos de uso)](#3-quando-usar-casos-de-uso)
4. [KEDA vs. HPA vs. VPA vs. Cluster Autoscaler](#4-keda-vs-hpa-vs-vpa-vs-cluster-autoscaler)
5. [Scale to zero](#5-scale-to-zero)
6. [Os objetos do KEDA em resumo](#6-os-objetos-do-keda-em-resumo)
7. [Quando NÃO usar](#7-quando-não-usar)
8. [Resumo](#8-resumo)

---

# 1. O problema: o HPA escala por CPU/memória

O **HorizontalPodAutoscaler (HPA)** nativo ajusta o número de réplicas de um Deployment com base, principalmente, em **CPU e memória**. Isso funciona para APIs síncronas, mas falha em muitos cenários reais:

```mermaid
flowchart LR
    subgraph PROBLEMA["Cenário: worker que consome uma fila"]
        direction LR
        F["Fila com 50.000 mensagens"] --> W["1 worker (CPU 10%)"]
    end
    HPA["HPA por CPU:<br/>'CPU baixa, não preciso escalar'"] -. "decisão ruim" .-> W
```

O worker pode estar esperando I/O (rede, banco), com CPU baixa, enquanto a fila cresce. Mais problemas do HPA nativo:

| Limitação do HPA | Consequência |
|------------------|--------------|
| Só vê CPU/memória (ou métricas customizadas que **você** precisa expor via adapter) | Não reage a fila, lag, eventos, agenda |
| **Mínimo de 1 réplica** | Workers ociosos custando 24h/dia |
| Configurar métricas externas exige instalar e manter um *metrics adapter* por fonte | Trabalho alto |
| Reage a *sintomas* (carga já alta) e não à **causa** (fila crescendo) | Escala atrasada |

# 2. O que é o KEDA

**KEDA** = *Kubernetes Event-driven Autoscaling*. É um projeto da **CNCF (graduated)** que adiciona ao Kubernetes autoscaling **dirigido por eventos**:

- Lê a métrica **direto da fonte** (tamanho da fila, lag do Kafka, query do Prometheus, horário…) por meio de **scalers** (≈ 60-70 integrações prontas).
- Escala **de 0 a N** réplicas (e de volta a 0).
- **Não substitui o HPA**: ele o **cria e alimenta** com métricas externas. Você não precisa escrever um HPA.
- Funciona com `Deployment`, `StatefulSet`, qualquer recurso com subresource `/scale` e também com **`Job`** (via `ScaledJob`).
- É leve, sem dependências, instalado com um chart Helm. Não altera sua aplicação: ela continua sendo um Deployment comum.

```mermaid
flowchart LR
    A["Você declara um<br/>ScaledObject (YAML)<br/>'escale o deploy X<br/>conforme a fila Y'"] --> K["KEDA"]
    K -- "consulta a fila a cada 30s" --> Y[("Fila Y")]
    K -- "cria/gerencia" --> H["HPA"]
    H --> X["Deployment X<br/>0…N réplicas"]
```

# 3. Quando usar (casos de uso)

| Caso | Scaler típico | Exemplo |
|------|---------------|---------|
| **Workers de fila** | RabbitMQ, SQS, Azure Service Bus, Pub/Sub, Redis lists | Processar pedidos: 1 worker para cada 20 mensagens |
| **Consumidores de streaming** | Kafka (lag), Pulsar, NATS | Escalar por *lag* do consumer group |
| **Batch/jobs sob demanda** | `ScaledJob` + fila | 1 Job por mensagem/arquivo (transcodificar vídeo) |
| **Escalar por métrica de negócio** | Prometheus | Requisições por segundo, pedidos em andamento |
| **Horário previsível** | Cron | Subir antes do horário comercial; desligar à noite |
| **Economia em não produtivo** | Cron + scale to zero | Dev/hml com 0 réplicas fora do expediente |
| **HTTP com scale to zero** | KEDA HTTP Add-on | Serviços raros que dormem e acordam na requisição |
| **Bancos/armazenamento** | PostgreSQL, MySQL, MongoDB (query) | Escalar por número de registros pendentes |
| **Combinações** | Vários triggers no mesmo ScaledObject | Cron (piso) + fila (picos) |

# 4. KEDA vs. HPA vs. VPA vs. Cluster Autoscaler

São camadas **complementares** de escalonamento:

```mermaid
flowchart TB
    subgraph APP["Camada da aplicação (pods)"]
        HPA["HPA: nº de réplicas por CPU/mem"]
        KEDA["KEDA: nº de réplicas por eventos (0..N)"]
        VPA["VPA: tamanho (CPU/mem) de cada pod"]
    end
    subgraph INFRA["Camada de infraestrutura (nós)"]
        CA["Cluster Autoscaler / Karpenter:<br/>adiciona e remove nós"]
    end
    KEDA -- "gera pods pendentes" --> CA
    HPA -- "gera pods pendentes" --> CA
    CA -- "dá lugar para os pods" --> APP
```

| | HPA | **KEDA** | VPA | Cluster Autoscaler / Karpenter |
|---|---|---|---|---|
| O que escala | Nº de réplicas | Nº de réplicas (e Jobs) | Requests/limits do pod | Nº de **nós** |
| Gatilho | CPU, memória, métricas custom/externas já expostas | **Eventos/fontes externas diretas** | Uso histórico de recursos | Pods `Pending` sem lugar |
| Scale to zero | ❌ (mínimo 1) | ✅ | ❌ | Nós sim |
| Config | HPA | `ScaledObject` / `ScaledJob` | VPA | Config do cluster/cloud |
| Relação | Base do mecanismo | **Usa o HPA por baixo** | Não combinar com HPA no mesmo recurso/métrica | Atende os pods que os outros criam |

Resumo da combinação saudável: **KEDA (réplicas) + Karpenter/Cluster Autoscaler (nós)**, e VPA só em modo recomendação para ajustar `requests`.

# 5. Scale to zero

```mermaid
stateDiagram-v2
    [*] --> Zero: sem eventos<br/>(após cooldownPeriod)
    Zero --> Um: evento detectado<br/>(ativação feita pelo KEDA)
    Um --> N: métrica acima do alvo<br/>(HPA assume)
    N --> Um: métrica cai
    Um --> Zero: sem eventos por<br/>cooldownPeriod
```

- **0 → 1** é feito pelo **KEDA operator** (o HPA não consegue partir de 0).
- **1 → N** e **N → 1** são feitos pelo **HPA** que o KEDA criou.
- **1 → 0** volta ao KEDA após `cooldownPeriod` sem atividade.

Vantagem: custo zero para workloads ociosos. Contrapartida: **cold start**: o primeiro evento espera o pod iniciar (imagem a baixar, app a aquecer). Para fluxos sensíveis à latência, use `minReplicaCount: 1`.

> **Importante:** com **apenas** triggers de `cpu`/`memory`, não há scale to zero (sem pods, não há métrica de CPU). Para zero é preciso um trigger de evento (fila, cron, prometheus…).

# 6. Os objetos do KEDA em resumo

| CRD | Função |
|-----|--------|
| **`ScaledObject`** | Liga um workload (`Deployment`, `StatefulSet`…) a **triggers** e define limites (min/max, polling, cooldown) |
| **`ScaledJob`** | Cria **Jobs** conforme os eventos (um Job por unidade de trabalho) |
| **`TriggerAuthentication`** | Credenciais usadas pelos scalers (Secret, env, workload identity, Vault), no namespace |
| **`ClusterTriggerAuthentication`** | Igual, mas global do cluster (compartilhada entre namespaces) |

Detalhes de uso: [04](04-usando-scaledobject-scaledjob.md).

# 7. Quando NÃO usar

- API que escala bem por **CPU/memória** e sempre tem tráfego: o HPA nativo é mais simples (um componente a menos).
- Workload que **não pode** ser reiniciado/morto a qualquer hora e não tem *graceful shutdown* (scale down de consumidores precisa ser seguro).
- Aplicação **stateful** que não reparte trabalho (mais réplicas não ajudam).
- Quando o gargalo é a **fonte** (banco, API externa): mais workers só pioram a sobrecarga. Limite com `maxReplicaCount`.

# 8. Resumo

- KEDA escala workloads por **eventos** (fila, lag, métrica, cron…), não só CPU/memória.
- **Complementa o HPA**: cria e alimenta um HPA; faz sozinho a transição **0 ⇄ 1**.
- Habilita **scale to zero**, ótimo para custo.
- Você declara um `ScaledObject` (ou `ScaledJob`); a aplicação não muda.
- Combine com um autoscaler de nós para completar o ciclo.

Próximo: [02 — Arquitetura e funcionamento](02-arquitetura-e-funcionamento.md)
