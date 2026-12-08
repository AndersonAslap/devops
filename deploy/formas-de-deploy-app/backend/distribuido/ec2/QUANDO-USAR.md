# ⚖️ Distribuído em EC2 — Quando usar, quando não usar e trade-offs

> **Veredito:** boa escolha quando você **já opera EC2** e precisa separar **API** de **processamento pesado/assíncrono** com custo baixo (workers em **Spot**). Exige montar à mão o que plataformas de containers fazem nativamente — principalmente a **escala dos workers pela fila**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Processamento em lote/assíncrono intenso (mídia, relatórios, integrações), com workers longos e baratos em Spot |
| **Evite se** | Time pequeno sem experiência em ASG/AMIs; carga assíncrona esporádica (Lambda resolve) |
| **Complexidade operacional** | 🟧🟧🟧🟧⬜ (3,5/5) |
| **Custo base mínimo** | ~US$ 200/mês (ALB + 2 API + 1 worker + Redis + RDS Multi-AZ) |
| **Escala de workers** | Minutos (boot de instância) |

---

## ✅ Quando usar

1. **Jobs pesados e longos** (transcodificação, ML batch, geração de relatórios grandes) que excedem limites de Lambda e se beneficiam de instâncias grandes ou especializadas (GPU, memória alta).
2. **Workers tolerantes a interrupção** → **Spot** com até ~70–90% de desconto.
3. **O time já tem automação de EC2** (AMIs com Packer, CodeDeploy, Terraform) para o monolito.
4. **Processos que precisam de disco local rápido** (NVMe de instância) ou software instalado no SO.
5. **Carga estável e alta** em que Savings Plans tornam EC2 o mais barato.

## ❌ Quando NÃO usar

1. **Volume assíncrono pequeno/irregular** — instâncias ociosas esperando mensagens; [Lambda + SQS](../serverless/README.md) custa quase nada.
2. **Precisa de escala em segundos** — boot de EC2 + app leva minutos; com containers é mais rápido.
3. **Muitos tipos de worker diferentes** — um ASG + Launch Template + política por tipo vira muita infraestrutura; [ECS](../container-gerenciado/README.md)/[EKS](../eks/README.md) simplificam.
4. **Time sem tempo para patches e AMIs** em vários grupos de instâncias.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Escala e custo **independentes** para API e workers | Um conjunto ASG/Launch Template/alarme **por componente** |
| Workers em Spot muito baratos | Tratar interrupção de Spot e scale-in no meio do job |
| Sem limites de duração/memória dos jobs | Escala lenta (minutos) e granularidade grossa (instância inteira) |
| Instâncias especializadas (GPU, NVMe, memória) | Patches e AMIs multiplicados |
| SQS gerenciado, sem broker para operar | Métrica de escala pela fila precisa ser montada (backlog/instância) |

```mermaid
flowchart TB
    subgraph Monolito["Monolito em EC2"]
        M1[ASG único]
    end
    subgraph Distribuido["Distribuído em EC2"]
        D1[ASG API<br/>On-Demand]
        D2[ASG Workers<br/>Spot]
        D3[SQS + DLQ]
        D4[ElastiCache]
        D5[EventBridge Scheduler]
    end
    Monolito -->|"+ desacoplamento<br/>+ custo menor no processamento<br/>− mais peças"| Distribuido
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 2/5 | `████░░░░░░` |
| Elasticidade dos workers | 3/5 | `██████░░░░` |
| Custo de processamento pesado | 5/5 | `██████████` |
| Jobs longos/especiais | 5/5 | `██████████` |
| Velocidade de deploy | 3/5 | `██████░░░░` |
| Portabilidade | 3/5 | `██████░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo por job pesado x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Job pesado caro --> Job pesado barato
    quadrant-1 Barato mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Simples mas caro
    quadrant-4 Evitar
    EC2 Spot: [0.68, 0.88]
    EKS Spot: [0.85, 0.85]
    ECS Fargate Spot: [0.35, 0.65]
    Lambda: [0.12, 0.25]
    VM: [0.88, 0.6]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Aproximado/mês |
|---|---|
| ALB | US$ 20–30 |
| 2× API t4g.medium (On-Demand) | US$ 50 |
| Workers c7g.large: média de 3 instâncias em **Spot** | US$ 35–45 (vs ~US$ 135 On-Demand) |
| ElastiCache cache.t4g.small × 2 (primário + réplica) | US$ 50 |
| RDS db.t4g.medium Multi-AZ | US$ 100 |
| SQS (10 milhões de mensagens) | ≈ US$ 4 |
| **Total** | **≈ US$ 260–280** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Muitos tipos de worker e Launch Templates | [ECS Fargate](../container-gerenciado/README.md) ou [EKS + KEDA](../eks/README.md) |
| Workers ociosos a maior parte do tempo | [Serverless](../serverless/README.md) |
| Times diferentes donos de partes diferentes | [Microsserviços](../../microsservicos/README.md) |

## 🔁 Alternativas

- **AWS Batch** — fila de jobs + escalonamento de instâncias/Fargate gerenciado, ideal para *batch* puro.
- **ECS em EC2** — mesmos hosts, mas com deploy de containers.
- **[EKS + Karpenter + KEDA](../eks/README.md)** — escala mais fina e rápida.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
