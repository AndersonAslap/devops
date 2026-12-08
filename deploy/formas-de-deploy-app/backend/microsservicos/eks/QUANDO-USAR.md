# ⚖️ Microsserviços no EKS — Quando usar, quando não usar e trade-offs

> **Veredito:** para **muitos microsserviços e vários times**, Kubernetes é o **padrão da indústria**: descoberta, escala, rollout, isolamento e um ecossistema imenso (mesh, GitOps, políticas, operadores). O preço é ter um **time de plataforma** e aceitar a complexidade — que só compensa **em escala**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | 10+ serviços, 3+ times, necessidade de padronização, portabilidade e recursos avançados (mesh, canary, políticas) |
| **Evite se** | Poucos serviços, um time só, nenhuma experiência com Kubernetes |
| **Complexidade operacional** | 🟥🟥🟥🟥⬜ (4/5) — plataforma; 2/5 para os times de produto se a plataforma for boa |
| **Custo base** | Cluster + add-ons + nós compartilhados (~US$ 500+/mês) — custo **marginal por serviço baixo** |
| **Pré-requisito** | Time de plataforma (2–5 pessoas) |

---

## ✅ Quando usar

1. **Muitos serviços** — o custo fixo da plataforma é diluído; cada serviço novo custa só os Pods.
2. **Vários times autônomos** — namespaces, RBAC e quotas dão isolamento; *golden path* (chart padrão) dá consistência.
3. **Recursos avançados de tráfego** — mTLS, canary por porcentagem/cabeçalho, *mirroring*, *fault injection*.
4. **GitOps e auditoria** — todo o estado no Git, rollback por `git revert`.
5. **Portabilidade/multicloud/híbrido** — mesmos manifests em EKS, AKS, GKE, OpenShift.
6. **Workloads heterogêneos** — APIs, consumidores, jobs, ML, operadores de banco no mesmo cluster.

## ❌ Quando NÃO usar

1. **Até ~5 serviços com um time** — [ECS Fargate](../container-gerenciado/README.md) entrega 80% do valor com 20% do esforço.
2. **Sem time de plataforma** — o cluster vira "terra de ninguém": upgrades atrasados, segurança fraca.
3. **Orçamento apertado em fase inicial** — custo fixo e de pessoas.
4. **Prazo curto para o produto** — montar a plataforma leva meses para ficar madura.
5. **Microsserviços como fim em si** — se o domínio não pede, um [monolito modular](../../monolito/README.md) será mais produtivo.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Descoberta, balanceamento e rollout nativos | Curva de aprendizado íngreme |
| Ecossistema enorme (Argo, Istio, KEDA, Kyverno…) | Muitas peças para manter compatíveis e atualizadas |
| Densidade: serviços compartilham nós | "Vizinhos barulhentos" sem quotas/limites bem feitos |
| Padronização via chart/golden path | Exige governança e time de plataforma |
| Canary/mTLS sem mudar código (mesh) | Overhead de CPU/memória/latência do mesh |
| Portabilidade | Abstrações vazam: rede, DNS e storage exigem conhecimento de AWS **e** Kubernetes |

```mermaid
flowchart LR
    subgraph Plataforma["Time de plataforma cuida"]
        P1[Cluster e upgrades] --- P2[Mesh, Ingress, GitOps] --- P3[Observabilidade] --- P4[Segurança e políticas]
    end
    subgraph Produto["Times de produto cuidam"]
        S1[Código] --- S2[values.yaml do serviço] --- S3[SLOs e alertas do serviço]
    end
    Plataforma -->|golden path| Produto
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade (plataforma) | 1/5 | `██░░░░░░░░` |
| Simplicidade (time de produto, com plataforma pronta) | 4/5 | `████████░░` |
| Custo marginal por serviço | 5/5 | `██████████` |
| Recursos de tráfego/segurança | 5/5 | `██████████` |
| Portabilidade | 5/5 | `██████████` |
| Velocidade de deploy por serviço | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Numero de servicos x Plataforma recomendada
    x-axis Poucos servicos --> Muitos servicos
    y-axis Pouca capacidade de plataforma --> Muita capacidade de plataforma
    quadrant-1 EKS
    quadrant-2 Exagero
    quadrant-3 ECS ou Serverless
    quadrant-4 Risco - crescer sem plataforma
    EKS + mesh: [0.85, 0.85]
    ECS Fargate: [0.4, 0.3]
    Serverless: [0.3, 0.2]
    EC2 por servico: [0.6, 0.15]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Aproximado/mês |
|---|---|
| Control plane | US$ 73 |
| Nós de plataforma (mesh, Argo, monitoring): 3× m7g.large | US$ 180 |
| Nós para 20 serviços × 3 réplicas × 0,25 vCPU (~15 vCPU, com folga) | US$ 400–550 (menos com Spot/SP) |
| ALB/NLB + NAT | US$ 80–120 |
| Observabilidade (storage de métricas/logs/traces) | US$ 100–400 |
| **Total (sem bancos)** | **≈ US$ 850–1.300** para 20 serviços |

> Compare: 20 serviços em [EC2 com 2 instâncias cada](../ec2/QUANDO-USAR.md) ou 20 serviços em Fargate com 2 Tasks cada — o EKS tende a ganhar a partir de ~10–15 serviços.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Ação |
|---|---|
| Plataforma não acompanha upgrades | EKS Auto Mode, reduzir add-ons, ou migrar para ECS |
| Mesh trazendo mais problemas que benefícios | Remover mesh; usar bibliotecas de resiliência + NetworkPolicy |
| Serviços demais para o tamanho do time | Consolidar serviços (menos, maiores) |

## 🔁 Alternativas

- **[ECS Fargate + Service Connect](../container-gerenciado/README.md)** — microsserviços sem cluster.
- **EKS Auto Mode** — menos trabalho com nós e add-ons essenciais.
- **[Serverless](../serverless/README.md)** — custo marginal por serviço ≈ 0 em baixa carga.

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
