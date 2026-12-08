# ⚖️ Distribuído no EKS — Quando usar, quando não usar e trade-offs

> **Veredito:** para sistemas distribuídos, o Kubernetes **começa a se pagar**: API, workers e jobs ficam padronizados em um só lugar, **KEDA escala workers pela fila até zero** e **Karpenter** compra só os nós necessários (Spot). Ainda é uma plataforma cara de operar — justifique com **escala**, **vários componentes** ou **plataforma já existente**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Vários tipos de worker/job, cargas assíncronas com picos, empresas com plataforma K8s |
| **Evite se** | 1 API + 1 worker simples e time sem Kubernetes ([ECS](../container-gerenciado/README.md) resolve) |
| **Complexidade operacional** | 🟥🟥🟥🟥⬜ (4/5) |
| **Custo base mínimo** | ~US$ 350–450/mês (control plane + nós + ALB + NAT), antes de dados |
| **Escala de workers** | Segundos (Pods) + ~1 min (nós novos) |

---

## ✅ Quando usar

1. **Muitos papéis** — API, 5 tipos de worker, 10 CronJobs: tudo vira YAML padronizado, versionado e implantado junto (Helm/Argo CD).
2. **Escala orientada a eventos** — KEDA tem *scalers* para SQS, Kafka, RabbitMQ, Redis, Prometheus, cron… e escala a zero.
3. **Custo de processamento** — Karpenter + Spot + consolidação reduzem muito o custo de workers.
4. **Portabilidade** — o mesmo chart roda em outro Kubernetes (on-prem/outra nuvem), trocando SQS por RabbitMQ no KEDA.
5. **Plataforma existente** com observabilidade, segurança e GitOps já resolvidos.

## ❌ Quando NÃO usar

1. **Sistema pequeno** (1 API + 1 worker) — o custo fixo e a complexidade superam os ganhos.
2. **Time sem experiência em Kubernetes e sem tempo para aprender** — KEDA + Karpenter + HPA + PDB + IRSA são muitas peças.
3. **Jobs de horas em Spot sem *checkpoint*** — interrupções frequentes geram retrabalho (use On-Demand ou AWS Batch).
4. **Carga assíncrona rara** — [Lambda + SQS](../serverless/README.md) é mais barato e simples.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Um modelo único para API, workers e cron | Curva de aprendizado e muitos componentes (KEDA, Karpenter, LB Controller…) |
| Escala por evento, inclusive a zero | Custo fixo do cluster mesmo sem carga |
| Densidade e Spot com consolidação automática | Tratar interrupções e *graceful shutdown* corretamente |
| GitOps: estado desejado no Git, rollback por `git revert` | Upgrades do cluster e dos add-ons (compatibilidade de versões) |
| Portável entre nuvens | Depuração distribuída (Pods efêmeros, rede, DNS) |

```mermaid
flowchart LR
    subgraph Sem["Sem KEDA (HPA por CPU)"]
        A1[Fila cheia] --> A2[CPU dos workers baixa<br/>esperando I/O] --> A3[❌ não escala]
    end
    subgraph Com["Com KEDA (por fila)"]
        B1[Fila cheia] --> B2[métrica = mensagens] --> B3[✅ escala proporcional]
        B4[Fila vazia] --> B5[✅ 0 réplicas]
    end
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 2/5 | `████░░░░░░` |
| Elasticidade (eventos) | 5/5 | `██████████` |
| Custo de processamento | 4/5 | `████████░░` |
| Padronização de muitos componentes | 5/5 | `██████████` |
| Portabilidade | 5/5 | `██████████` |
| Custo fixo baixo | 2/5 | `████░░░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Numero de componentes x Adequacao da plataforma
    x-axis Poucos componentes --> Muitos componentes
    y-axis Plataforma simples --> Plataforma poderosa
    quadrant-1 EKS brilha aqui
    quadrant-2 Exagero
    quadrant-3 Simples e suficiente
    quadrant-4 Plataforma insuficiente
    EKS + KEDA: [0.82, 0.9]
    ECS Fargate: [0.45, 0.55]
    Lambda + SQS: [0.3, 0.35]
    EC2 ASGs: [0.6, 0.4]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Aproximado/mês |
|---|---|
| Control plane EKS | US$ 73 |
| Nós API: 2× m7g.large On-Demand | US$ 120 |
| Nós workers Spot (média de 2× c7g.xlarge) | US$ 60–80 |
| ALB + NAT | US$ 60–80 |
| ElastiCache + RDS (pequenos, HA) | US$ 150 |
| **Total** | **≈ US$ 470–500** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Plataforma consome mais tempo que o produto | [ECS Fargate](../container-gerenciado/README.md) |
| Partes do sistema com donos e ciclos diferentes | [Microsserviços no EKS](../../microsservicos/eks/README.md) |
| Workers quase sempre em zero | [Serverless](../serverless/README.md) |

## 🔁 Alternativas

- **[ECS Fargate](../container-gerenciado/README.md)** — Services e Scheduled Tasks sem cluster para manter.
- **AWS Batch on EKS** — para *batch* pesado com filas de jobs.
- **Argo Workflows** — pipelines de processamento com DAG dentro do cluster.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
