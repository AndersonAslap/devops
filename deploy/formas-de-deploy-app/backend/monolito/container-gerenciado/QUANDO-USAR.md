# ⚖️ Monolito em Container Gerenciado — Quando usar, quando não usar e trade-offs

> **Veredito:** é o **ponto de partida recomendado** para a maioria dos monolitos novos na AWS: você ganha portabilidade de containers, escala automática e deploy sem downtime **sem administrar servidores nem cluster**. Paga um pouco mais por vCPU do que EC2 e abre mão de controle do host.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | APIs e aplicações web com tráfego contínuo, times de produto sem time de infra dedicado |
| **Evite se** | Precisa de acesso ao host (kernel, GPU específica, agentes), tráfego quase nulo, ou custo por vCPU é crítico em escala muito grande |
| **Complexidade operacional** | 🟩🟩⬜⬜⬜ (2/5) — App Runner: 1/5 |
| **Custo base mínimo (HA)** | ~US$ 60–90/mês (2 Tasks 0,5 vCPU/1 GB + ALB), antes do banco |
| **Tempo até o 1º deploy** | Horas |

---

## ✅ Quando usar

1. **Você quer focar no produto**: sem patch de SO, sem AMI, sem upgrade de cluster.
2. **A aplicação já é (ou pode ser) containerizada** — imagem roda igual no laptop, no CI e em produção.
3. **Tráfego contínuo com variações** — autoscaling por CPU/requisições em ~1 minuto.
4. **Deploys frequentes** com rollback automático (circuit breaker / blue-green nativo).
5. **Precisa de rede privada** (RDS, ElastiCache) e integração nativa com IAM, Secrets, CloudWatch.
6. **Time pequeno ou médio**, sem especialista em Kubernetes.
7. **Workers e jobs também** — ECS roda Services sem HTTP e Tasks agendadas (App Runner não).

## ❌ Quando NÃO usar

1. **Precisa de acesso privilegiado ao host** — módulos de kernel, `--privileged`, GPUs em Fargate (não suportado), agentes de segurança no host.
2. **Tráfego muito baixo ou esporádico** — você paga as Tasks mínimas 24×7; [Lambda](../serverless/README.md) custa quase zero ocioso.
3. **Escala gigantesca e estável** — em milhares de vCPUs, EC2 com Savings Plans (ou ECS em EC2) sai mais barato que Fargate.
4. **A empresa padronizou Kubernetes** — use o [EKS](../eks/README.md) da plataforma.
5. **Requisitos de disco local grande e persistente** — Fargate tem storage efêmero (até 200 GB); persistência exige EFS.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Zero servidores para administrar | Preço por vCPU/GB ~20–30% maior que EC2 equivalente |
| Escala por Task, isolamento por Task (microVM) | Sem acesso ao host; limites de CPU/memória por Task |
| Deploy com rollback automático | *Lock-in* moderado (Task Definition é específica do ECS) |
| Integração nativa com ALB, IAM, Secrets, CloudWatch | Cold start de Task (~30–60 s) maior que Lambda |
| Mesmo artefato (imagem) em todos os ambientes | Precisa aprender Docker e o modelo de rede `awsvpc` |
| Fargate Spot até ~70% mais barato para cargas toleráveis | Spot pode ser interrompido (aviso de 2 min) |

```mermaid
flowchart LR
    EC2["🖥️ EC2<br/>mais controle<br/>mais trabalho"] --- ECS["📦 ECS Fargate<br/>equilíbrio"] --- AR["🚀 App Runner<br/>mais simples<br/>menos controle"]
    style ECS fill:#FFF3E0,stroke:#ED7100,stroke-width:2px
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 4/5 | `████████░░` |
| Velocidade de deploy | 4/5 | `████████░░` |
| Elasticidade | 4/5 | `████████░░` |
| Controle do ambiente | 3/5 | `██████░░░░` |
| Portabilidade (imagem) | 4/5 | `████████░░` |
| Custo em carga estável | 3/5 | `██████░░░░` |
| Custo em carga baixa | 3/5 | `██████░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Simplicidade x Flexibilidade
    x-axis Pouco flexivel --> Muito flexivel
    y-axis Complexo --> Simples
    quadrant-1 Ideal
    quadrant-2 Simples mas limitado
    quadrant-3 Evitar
    quadrant-4 Flexivel mas complexo
    App Runner: [0.3, 0.9]
    ECS Fargate: [0.62, 0.72]
    Lambda: [0.25, 0.82]
    EC2: [0.75, 0.4]
    EKS: [0.9, 0.2]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Configuração | Cálculo aproximado | Mensal |
|---|---|---|
| 1 Task 0,5 vCPU / 1 GB (x86) | 730 h × (0,5 × US$ 0,0405 + 1 × US$ 0,0045) | ≈ US$ 18 |
| 2 Tasks 1 vCPU / 2 GB (ARM) | ~20% mais barato que x86 | ≈ US$ 60 |
| ALB | fixo + LCU | ≈ US$ 20–30 |
| **HA mínimo (2 Tasks + ALB)** | | **≈ US$ 60–90** |

💡 Compute Savings Plans também valem para Fargate (até ~50% de desconto).

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Conta de Fargate muito alta com uso estável e alto | ECS com capacity provider **EC2** ou [EC2](../ec2/README.md) com Savings Plans |
| Muitos serviços, necessidade de service mesh, operadores, CRDs | [EKS](../eks/README.md) |
| Tráfego caiu para poucas requisições por hora | [Serverless](../serverless/README.md) |
| Jobs pesados no mesmo container da API | Separe workers → [distribuído em ECS](../../distribuido/container-gerenciado/README.md) |

## 🔁 Alternativas

- **App Runner** (AWS), **Cloud Run** (GCP), **Azure Container Apps** — mesmo conceito, ainda mais simples.
- **ECS em EC2** — mesma API do ECS, servidores seus, custo menor em escala.
- **Elastic Beanstalk (Docker)** — PaaS clássico.

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
