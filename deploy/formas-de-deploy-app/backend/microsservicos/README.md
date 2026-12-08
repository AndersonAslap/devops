# 🧩 Backend em Microsserviços — Formas de Deploy

> **Microsserviços** dividem o sistema em **serviços pequenos e independentes**, cada um alinhado a um **domínio de negócio** (usuários, pedidos, pagamentos…), com **seu próprio código, seu próprio banco, seu próprio pipeline** e **um time dono**. A grande promessa é **deploy independente**: mudar `payments` sem reimplantar mais nada.

![Estilos de arquitetura](../estilos-arquiteturais.svg)

## O que muda em relação ao monolito e ao distribuído

| Aspecto | Monolito | Distribuído | Microsserviços |
|---|---|---|---|
| Unidades de deploy | 1 | Poucas (mesmo código) | **Muitas** (códigos separados) |
| Banco de dados | 1 | 1 compartilhado | **1 por serviço** |
| Comunicação | Chamada de função | Fila interna | **Rede**: HTTP/gRPC + eventos |
| Consistência | Transação ACID | ACID + jobs | **Eventual** (sagas, outbox) |
| Times | 1–3 | 1–3 | **Vários**, autônomos |
| Complexidade operacional | Baixa | Média | **Alta** |

## Peças que todo deploy de microsserviços precisa

```mermaid
flowchart LR
    C((Clientes)) --> GW[API Gateway<br/>auth · rate limit · roteamento]
    GW --> U[users]
    GW --> O[orders]
    GW --> P[payments]
    O -. HTTP/gRPC via<br/>service discovery .-> P
    O -->|evento OrderCreated| BUS{{Barramento de eventos}}
    BUS --> P
    BUS --> N[notifications]
    U --> DU[(db users)]
    O --> DO[(db orders)]
    P --> DP[(db payments)]
    subgraph OBS["Observabilidade transversal"]
        T[Tracing distribuído] --- M[Métricas] --- L[Logs com trace_id]
    end
```

| Peça | Função | Exemplos |
|---|---|---|
| **API Gateway / Ingress** | Porta de entrada única: roteamento, autenticação, *rate limit* | API Gateway, ALB, Kong, NGINX, Istio Gateway |
| **Service discovery** | Encontrar o endereço de outro serviço | DNS do Kubernetes, Cloud Map, ECS Service Connect, Consul |
| **Comunicação síncrona** | Consultas que precisam de resposta imediata | HTTP/REST, gRPC |
| **Comunicação assíncrona** | Eventos de domínio, desacoplamento | SNS/SQS, EventBridge, Kafka/MSK, RabbitMQ |
| **Banco por serviço** | Autonomia de dados | RDS, Aurora, DynamoDB por serviço |
| **Resiliência** | Timeouts, retries, *circuit breaker* | Service mesh, bibliotecas (Resilience4j, Polly) |
| **Observabilidade distribuída** | Seguir uma requisição entre serviços | OpenTelemetry, X-Ray, Jaeger, Tempo |
| **Pipeline por serviço** | Deploy independente | Um pipeline/repositório (ou pasta) por serviço |

## Padrões essenciais

| Padrão | Problema que resolve |
|---|---|
| **Database per service** | Evitar acoplamento pelo banco |
| **Saga** (orquestrada ou coreografada) | Transações que atravessam serviços, com compensação |
| **Transactional Outbox** | Gravar no banco e publicar evento sem perder nenhum dos dois |
| **API Gateway / BFF** | Um ponto de entrada por tipo de cliente |
| **Circuit breaker + timeout + retry com backoff** | Falha de um serviço não derrubar os outros |
| **Strangler Fig** | Migrar do monolito aos poucos |
| **Consumer-driven contracts** | Mudar APIs sem quebrar consumidores (Pact) |

```mermaid
sequenceDiagram
    participant O as orders
    participant DB as db orders
    participant OB as tabela outbox
    participant R as relay (CDC/poller)
    participant B as Barramento
    O->>DB: BEGIN
    O->>DB: INSERT pedido
    O->>OB: INSERT evento OrderCreated
    O->>DB: COMMIT (atômico)
    R->>OB: lê eventos pendentes
    R->>B: publica OrderCreated
    R->>OB: marca como publicado
```

## ⚠️ Antes de adotar

> "Não comece com microsserviços." A maioria dos sistemas deve **começar como monolito modular** e extrair serviços quando houver **motivo concreto**: times diferentes bloqueando-se, partes com necessidades de escala muito distintas, ou requisitos de isolamento (ex.: PCI em pagamentos).

**Pré-requisitos mínimos:** CI/CD automatizado por serviço, infraestrutura como código, observabilidade com tracing, cultura de *ownership* (time dono opera o serviço) e contratos de API versionados.

## As 6 formas de deploy

| Forma | Ideia | Doc |
|---|---|---|
| 🖥️ **EC2** | ASG por serviço, ALB com regras por path, SNS/SQS, Cloud Map | [ec2/](ec2/README.md) |
| 🗄️ **VM** | Gateway (Kong/NGINX) + VMs por serviço + Consul + Kafka | [vm/](vm/README.md) |
| ☸️ **EKS** | Namespaces por domínio, service mesh, GitOps, observabilidade completa | [eks/](eks/README.md) |
| 📦 **Container gerenciado** | ECS Service por microsserviço + Service Connect + EventBridge | [container-gerenciado/](container-gerenciado/README.md) |
| λ **Serverless** | Stacks por serviço (funções + tabela), EventBridge e sagas com Step Functions | [serverless/](serverless/README.md) |
| 🟩 **NGINX** | NGINX como API Gateway na frente de upstreams por serviço | [nginx/](nginx/README.md) |

## Comparativo rápido

| Critério | EC2 | VM | EKS | ECS Fargate | Serverless | NGINX (+hosts) |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Custo por serviço adicional | 🔴 | 🔴 | 🟢 | 🟡 | 🟢 | 🟡 |
| Service discovery pronto | 🟡 Cloud Map | 🔴 Consul | 🟢 DNS nativo | 🟢 Service Connect | 🟢 (eventos/URLs) | 🔴 manual |
| Deploy independente | 🟡 | 🟡 | 🟢 | 🟢 | 🟢 | 🟡 |
| Esforço de plataforma | 🔴 | 🔴 | 🔴 | 🟢 | 🟢 | 🔴 |
| Ecossistema (mesh, operadores) | 🔴 | 🔴 | 🟢 | 🟡 | 🟡 | 🔴 |
| Portabilidade | 🟡 | 🟢 | 🟢 | 🟡 | 🔴 | 🟢 |

➡️ Veja também o [guia de decisão do backend](../GUIA-DE-DECISAO.md).
