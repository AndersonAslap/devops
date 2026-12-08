# ⚖️ Distribuído Serverless — Quando usar, quando não usar e trade-offs

> **Veredito:** processamento assíncrono é o **caso de uso perfeito** para serverless: filas, eventos e agendas são **nativos**, a escala acompanha a fila automaticamente e você **não paga nada parado**. Os limites são **duração (15 min)**, **custo em volume alto e constante** e **dependência forte da AWS**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Processamento orientado a eventos (uploads, webhooks, integrações), jobs curtos, fluxos com Step Functions, carga irregular |
| **Evite se** | Jobs > 15 min que não podem ser divididos; processamento contínuo de altíssimo volume; necessidade de rodar fora da AWS |
| **Complexidade operacional** | 🟩⬜⬜⬜⬜ (1/5) — mas complexidade **arquitetural** maior |
| **Custo ocioso** | ≈ US$ 0 |
| **Escala** | Segundos |

---

## ✅ Quando usar

1. **Trabalho disparado por eventos** — upload no S3, mensagem em fila, webhook, mudança no DynamoDB.
2. **Picos imprevisíveis de jobs** — a fila absorve e as funções escalam sozinhas.
3. **Fluxos de negócio com várias etapas** e compensação — Step Functions dá *retry*, *timeout*, paralelismo e histórico visual.
4. **Rotinas agendadas** — EventBridge Scheduler substitui o "servidor do cron".
5. **Time pequeno** que quer resiliência (retry, DLQ, multi-AZ) sem operar nada.

## ❌ Quando NÃO usar

1. **Jobs longos indivisíveis** (> 15 min) — vídeo pesado, ML training: use Fargate/Batch (Step Functions pode orquestrá-los).
2. **Fluxo contínuo e enorme de mensagens** (milhões por hora, 24×7) — workers em container/EC2 podem custar uma fração.
3. **Ordem estrita global** e baixíssima latência entre etapas — várias saltos gerenciados somam latência.
4. **Requisito de portabilidade** — SQS/EventBridge/Step Functions/Lambda são proprietários.
5. **Equipe sem maturidade em observabilidade distribuída** — muitos componentes pequenos dificultam o *debug* sem tracing.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Escala automática com a fila, a zero quando ociosa | Limite de 15 min por invocação |
| Retry, DLQ, *batching* e falha parcial nativos | Custo por invocação/GB-s cresce linearmente com volume |
| Orquestração visual (Step Functions) | *Lock-in* alto |
| Zero servidores, patches ou clusters | Muitos recursos pequenos para governar (IaC obrigatória) |
| Isolamento de falhas por função | Testes locais/integração mais difíceis |

```mermaid
flowchart LR
    A[Volume baixo/irregular] -->|✅ serverless muito barato| X[Decisão]
    B[Volume alto e constante] -->|⚠️ comparar com Fargate/EC2| X
    C[Jobs > 15 min] -->|❌ use Fargate/Batch| X
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 5/5 | `██████████` |
| Elasticidade | 5/5 | `██████████` |
| Custo em carga irregular | 5/5 | `██████████` |
| Custo em volume constante | 2/5 | `████░░░░░░` |
| Jobs longos | 2/5 | `████░░░░░░` |
| Portabilidade | 1/5 | `██░░░░░░░░` |
| Observabilidade "pronta" | 4/5 | `████████░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Regularidade da carga x Duracao dos jobs
    x-axis Carga irregular --> Carga constante
    y-axis Jobs curtos --> Jobs longos
    quadrant-1 EC2 / EKS com Spot
    quadrant-2 Fargate / Batch
    quadrant-3 Serverless ideal
    quadrant-4 Containers ou Lambda - faca a conta
    Lambda + SQS: [0.15, 0.15]
    Step Functions + Fargate: [0.3, 0.75]
    ECS Fargate workers: [0.65, 0.45]
    EC2 Spot workers: [0.85, 0.85]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

**Exemplo:** 5 milhões de jobs/mês, 300 ms cada, 512 MB (ARM)

| Item | Cálculo | Mensal |
|---|---|---|
| SQS | ~15 milhões de requisições (envio, recebimento em lote, delete) | ≈ US$ 6 |
| Lambda requisições | 5 M × US$ 0,20/M (lotes reduzem) | ≈ US$ 1 |
| Lambda duração | 5 M × 0,3 s × 0,5 GB = 750.000 GB-s (− 400 mil grátis) | ≈ US$ 5 |
| Step Functions Standard | US$ 0,025 por 1.000 transições | depende do fluxo |
| **Total** | | **≈ US$ 12–20** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Fatura de Lambda dominada por workers 24×7 | [Workers em ECS Fargate Spot](../container-gerenciado/README.md) |
| Jobs batendo no limite de 15 min | Fargate/Batch orquestrado por Step Functions |
| Funções demais, donos diferentes | [Microsserviços serverless](../../microsservicos/serverless/README.md) com stacks por domínio |

## 🔁 Alternativas

- **Híbrido**: API em Lambda + workers pesados em Fargate disparados por Step Functions (`ecs:runTask.sync`).
- **AWS Batch** para *batch* puro.
- **[ECS Fargate](../container-gerenciado/README.md)** para workers contínuos.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
