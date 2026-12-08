# ⚖️ Distribuído em ECS Fargate — Quando usar, quando não usar e trade-offs

> **Veredito:** é o **melhor custo-benefício** para a maioria dos sistemas distribuídos na AWS: API, workers e jobs agendados com a mesma imagem, escala pela fila, Spot para os workers e **nada de servidor ou cluster para manter**. Os limites aparecem em **jobs muito longos**, **escala sub-minuto** e **controle fino de hosts**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | API + alguns tipos de worker + cron; times de produto sem time de plataforma |
| **Evite se** | Jobs de horas que não toleram interrupção; dezenas de componentes com necessidades de plataforma (mesh, operadores) |
| **Complexidade operacional** | 🟩🟩⬜⬜⬜ (2/5) |
| **Custo base mínimo** | ~US$ 120–180/mês (2 Tasks API + ALB + worker a 0) antes de dados |
| **Escala de workers** | ~1–2 min (alarme + start da Task) |

---

## ✅ Quando usar

1. **Separar API e processamento** sem adotar Kubernetes.
2. **Workers com carga variável** — escalam pela fila e voltam a **0** quando ociosos.
3. **Jobs agendados** que hoje rodam em um "servidor do cron" — viram Tasks efêmeras com retry.
4. **Spot sem complicação** — `FARGATE_SPOT` como capacity provider, sem gerenciar instâncias.
5. **Time pequeno/médio** focado em produto.

## ❌ Quando NÃO usar

1. **Jobs longos e não retomáveis** — `stopTimeout` máximo de 120 s; deploy, scale-in ou Spot podem interromper (prefira AWS Batch ou Tasks On-Demand avulsas).
2. **Precisa reagir em segundos** a picos de fila — Lambda escala mais rápido.
3. **Muitos componentes com necessidades de plataforma** (service mesh, operadores, CRDs, políticas OPA) — [EKS](../eks/README.md).
4. **GPU** — Fargate não oferece; use ECS em EC2 ou EKS.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Sem servidores e sem cluster | Escala por alarmes do CloudWatch (granularidade de 1 min) |
| Mesma imagem para todos os papéis | Configurações de escala por fila "montadas à mão" (sem KEDA) |
| Spot e scale-to-zero nos workers | `stopTimeout` ≤ 120 s; Tasks podem ser interrompidas |
| Scheduled Tasks pagam só a execução | Cold start de Task (~30–60 s) por job agendado |
| Integração nativa IAM/Secrets/Logs | *Lock-in* moderado (ECS) |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 4/5 | `████████░░` |
| Elasticidade dos workers | 4/5 | `████████░░` |
| Custo de processamento (Spot) | 4/5 | `████████░░` |
| Jobs longos | 3/5 | `██████░░░░` |
| Portabilidade (imagem) | 4/5 | `████████░░` |
| Custo fixo baixo | 4/5 | `████████░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Simplicidade x Poder para sistemas distribuidos
    x-axis Pouco poder --> Muito poder
    y-axis Complexo --> Simples
    quadrant-1 Ponto ideal
    quadrant-2 Simples mas limitado
    quadrant-3 Evitar
    quadrant-4 Poderoso e complexo
    ECS Fargate: [0.65, 0.75]
    Lambda + SQS: [0.45, 0.88]
    EKS + KEDA: [0.92, 0.25]
    EC2 ASGs: [0.6, 0.35]
    VMs: [0.55, 0.1]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Aproximado/mês |
|---|---|
| API: 2 Tasks 1 vCPU/2 GB ARM | US$ 60 |
| Workers: média de 4 Tasks 0,5 vCPU/1 GB em Spot, 8 h/dia | US$ 10–15 |
| Jobs agendados: 30 execuções × 20 min × 1 vCPU | < US$ 1 |
| ALB | US$ 20–30 |
| SQS | US$ 1–5 |
| **Total (sem banco/cache)** | **≈ US$ 95–110** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Muitos alarmes/políticas de escala difíceis de manter | [EKS + KEDA](../eks/README.md) |
| Jobs longos sendo interrompidos | AWS Batch ou Tasks On-Demand avulsas |
| Times diferentes querendo deploy independente | [Microsserviços em ECS](../../microsservicos/container-gerenciado/README.md) |

## 🔁 Alternativas

- **[Lambda + SQS](../serverless/README.md)** — se cada job dura segundos/minutos.
- **AWS Batch (Fargate)** — filas de jobs com prioridade, dependências e retry.
- **App Runner** para a API + ECS para workers.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
