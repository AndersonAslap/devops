# ⚖️ Microsserviços Serverless — Quando usar, quando não usar e trade-offs

> **Veredito:** combina muito bem com microsserviços: **custo marginal por serviço ≈ 0**, isolamento por função, eventos nativos e zero operação de infraestrutura. Os riscos são **complexidade arquitetural** (muitos recursos pequenos, consistência eventual, depuração distribuída), **lock-in** e **custo em volume alto e constante**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Domínios orientados a eventos, tráfego variável, muitos serviços com uso desigual, times que querem autonomia total sem plataforma |
| **Evite se** | Volume alto e constante em todos os serviços, latência p99 crítica em cadeias síncronas, requisito multicloud |
| **Complexidade operacional** | 🟩⬜⬜⬜⬜ (1/5) — **arquitetural**: 🟧🟧🟧🟧⬜ |
| **Custo de um serviço novo ocioso** | ≈ US$ 0 |
| **Tempo até o 1º serviço** | Horas |

---

## ✅ Quando usar

1. **Arquitetura orientada a eventos** — pedidos, pagamentos, notificações, integrações: EventBridge + SQS + Lambda são nativos.
2. **Muitos serviços com tráfego desigual** — serviços pouco usados não custam nada parados (ao contrário de 2 Tasks/instâncias mínimas).
3. **Times autônomos** com contas/stacks próprios, sem depender de time de plataforma.
4. **Picos imprevisíveis** — escala por serviço em segundos.
5. **Startups e produtos novos** — custo proporcional à tração.

## ❌ Quando NÃO usar

1. **Volume alto e estável em todos os serviços** — containers custam menos por requisição.
2. **Cadeias síncronas longas** (A → B → C → D) com latência p99 exigente — cold starts se somam.
3. **Portabilidade** — Lambda, EventBridge, Step Functions e DynamoDB amarram à AWS.
4. **Time sem maturidade em observabilidade e design orientado a eventos** — consistência eventual e depuração distribuída são difíceis.
5. **Processamento longo/pesado** (> 15 min) como parte central do domínio.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Custo marginal por serviço ≈ 0 | Centenas de recursos (funções, filas, regras, roles) para governar |
| Isolamento forte (permissões por função) | Consistência eventual e sagas em vez de transações |
| Escala e HA automáticas por serviço | Depuração distribuída e testes de integração mais difíceis |
| Eventos, filas, agendas e orquestração nativos | *Lock-in* elevado |
| Autonomia total por time/stack | Custo por requisição alto em volume constante |
| Nenhum patch, cluster ou servidor | Limites de serviço (concorrência, payload, duração) |

```mermaid
flowchart TB
    A{Serviço tem tráfego<br/>alto e constante?} -->|Não| B[λ Serverless ✅]
    A -->|Sim| C{Precisa de latência<br/>p99 muito baixa?}
    C -->|Sim| D[📦 Container ✅]
    C -->|Não| E[Faça a conta:<br/>Lambda × Fargate]
```

> 💡 **Arquitetura híbrida é normal**: serviços de alto volume em [ECS](../container-gerenciado/README.md) e os demais em Lambda, todos conversando pelo mesmo EventBridge.

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 5/5 | `██████████` |
| Simplicidade arquitetural | 2/5 | `████░░░░░░` |
| Custo marginal por serviço | 5/5 | `██████████` |
| Custo em volume constante | 2/5 | `████░░░░░░` |
| Elasticidade | 5/5 | `██████████` |
| Portabilidade | 1/5 | `██░░░░░░░░` |
| Latência previsível | 3/5 | `██████░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo de manter um servico ocioso x Custo em alto volume
    x-axis Ocioso barato --> Ocioso caro
    y-axis Alto volume barato --> Alto volume caro
    quadrant-1 Caro sempre
    quadrant-2 Otimo para muitos servicos pouco usados
    quadrant-3 Ideal
    quadrant-4 Otimo para poucos servicos muito usados
    Lambda por servico: [0.05, 0.8]
    ECS Fargate por servico: [0.55, 0.5]
    EKS compartilhado: [0.35, 0.3]
    EC2 por servico: [0.85, 0.35]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

**10 serviços**, total de 20 milhões de requisições/mês, 100 ms médios, 512 MB ARM:

| Item | Mensal |
|---|---|
| Lambda (requisições + duração, descontando free tier) | ≈ US$ 15 |
| API Gateway HTTP API (20 M) | ≈ US$ 20 |
| EventBridge (5 M eventos) | ≈ US$ 5 |
| SQS (15 M req) | ≈ US$ 6 |
| DynamoDB on-demand (depende do volume) | US$ 10–100 |
| **Total** | **≈ US$ 60–150** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Ação |
|---|---|
| Um serviço domina a fatura com tráfego constante | Migrar **esse** serviço para [ECS](../container-gerenciado/README.md) |
| Cold start em cadeia afetando usuários | Reduzir chamadas síncronas; Provisioned Concurrency/SnapStart |
| Governança difícil (milhares de recursos) | Padrões (CDK constructs), contas por domínio, ferramentas de catálogo |

## 🔁 Alternativas

- **Híbrido** Lambda + [ECS Fargate](../container-gerenciado/README.md) no mesmo barramento.
- **[EKS + Knative](../eks/README.md)** — "serverless" portável com scale-to-zero.
- **Cloud Run / Azure Container Apps** — containers com scale-to-zero.

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
