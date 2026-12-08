# ⚖️ Monolito no EKS — Quando usar, quando não usar e trade-offs

> **Veredito:** Kubernetes é uma plataforma para **muitas aplicações**. Para **um único monolito**, EKS costuma ser **exagero** — a menos que a empresa **já opere clusters** (aí o monolito "pega carona" na plataforma) ou que o monolito esteja **começando a ganhar serviços ao redor**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Empresas com plataforma Kubernetes existente; monolitos em transição para serviços; portabilidade entre nuvens |
| **Evite se** | É a única aplicação, o time é pequeno e ninguém conhece Kubernetes |
| **Complexidade operacional** | 🟥🟥🟥🟥⬜ (4/5) — ou 2/5 se um time de plataforma já cuida do cluster |
| **Custo base mínimo** | ~US$ 73/mês só do control plane + nós + ALB |
| **Tempo até o 1º deploy** | Semanas para montar a plataforma; minutos se ela já existe |

---

## ✅ Quando usar

1. **Já existe um cluster EKS** com observabilidade, segurança, GitOps e time de plataforma — o custo marginal do monolito é baixo.
2. **O monolito está sendo "estrangulado"** (*strangler fig*): novos serviços nascem ao lado dele no mesmo cluster.
3. **Portabilidade** — os mesmos manifests rodam em EKS, AKS, GKE ou on-prem (OpenShift, Rancher).
4. **Muitos ambientes** (dev, QA, staging, previews por PR) — namespaces são baratos e rápidos de criar.
5. **Workloads acessórios** (cron jobs, workers, sidecars, *batch*) convivendo com o monolito, padronizados.
6. **Escala elástica rápida** com HPA + Karpenter (segundos para Pods, ~1 min para novos nós).

## ❌ Quando NÃO usar

1. **Um único monolito, sem plataforma existente** — você vai operar API server upgrades, add-ons, CNI, ingress controller, RBAC… para rodar um processo.
2. **Time sem experiência em Kubernetes** — a curva de aprendizado (probes, recursos, redes, RBAC) atrasa o produto.
3. **Orçamento apertado** — o control plane custa ~US$ 73/mês por cluster, mais nós com folga para o scheduler.
4. **Requisitos simples** de "N cópias atrás de um load balancer" — [ECS Fargate](../container-gerenciado/README.md) entrega isso sem cluster.
5. **Carga muito baixa/intermitente** — [Lambda](../serverless/README.md) fica muito mais barato.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Padrão de mercado, portável entre nuvens | Complexidade alta (dezenas de conceitos e add-ons) |
| Self-healing, rolling update, HPA nativos | Upgrades de versão a cada ~1 ano (obrigatórios) |
| Ecossistema enorme (Helm, Argo CD, Karpenter, OPA) | Custo fixo do control plane + capacidade ociosa nos nós |
| Densidade: várias apps compartilhando nós | Mais superfície de segurança (RBAC, NetworkPolicy, imagens) |
| GitOps e ambientes efêmeros fáceis | Depuração mais difícil (rede, DNS, probes) |
| Caminho natural para microsserviços | Exige pessoas com conhecimento específico |

```mermaid
flowchart LR
    subgraph Custo["Custo/complexidade de Kubernetes"]
        F[Fixo: cluster, add-ons,<br/>pessoas, upgrades]
    end
    subgraph Ganho["Benefício"]
        G[Cresce com o nº de<br/>aplicações na plataforma]
    end
    F -->|1 app: ❌ não compensa| X((Ponto de<br/>equilíbrio))
    G -->|10+ apps: ✅ compensa| X
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 2/5 | `████░░░░░░` |
| Velocidade de deploy | 5/5 | `██████████` |
| Elasticidade | 4/5 | `████████░░` |
| Controle do ambiente | 4/5 | `████████░░` |
| Portabilidade | 5/5 | `██████████` |
| Custo para 1 aplicação | 2/5 | `████░░░░░░` |
| Custo para muitas aplicações | 4/5 | `████████░░` |

## 🗺️ Onde EKS fica no mapa

```mermaid
quadrantChart
    title Esforco inicial x Beneficio em escala (n de apps)
    x-axis Esforco inicial baixo --> Esforco inicial alto
    y-axis Beneficio baixo em escala --> Beneficio alto em escala
    quadrant-1 Investimento que se paga
    quadrant-2 Ideal
    quadrant-3 Bom para comecar
    quadrant-4 Evitar
    EKS: [0.82, 0.88]
    ECS Fargate: [0.35, 0.62]
    EC2 ASG: [0.55, 0.45]
    Lambda: [0.15, 0.5]
    VM: [0.75, 0.3]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Valor aproximado |
|---|---|
| Control plane EKS (suporte padrão) | US$ 0,10/h ≈ **US$ 73/mês** por cluster |
| Control plane em suporte estendido | US$ 0,60/h ≈ US$ 438/mês (evite: mantenha versões em dia) |
| Nós: 3× m7g.large | ≈ US$ 180/mês (menos com Spot/Savings Plans) |
| ALB | ≈ US$ 20–40/mês |
| NAT Gateway | ≈ US$ 35+/mês |
| **Total mínimo realista** | **≈ US$ 300–350/mês** antes do banco |

---

## 🚦 Sinais de que (não) era a hora

| Sinal | Ação |
|---|---|
| Time gasta mais tempo no cluster do que no produto | Migre o monolito para [ECS Fargate](../container-gerenciado/README.md) |
| Upgrades de versão sempre atrasados | Adote EKS Auto Mode ou repense o uso |
| Já há 5+ serviços e vários times | Ótimo: evolua para [microsserviços no EKS](../../microsservicos/eks/README.md) |

## 🔁 Alternativas

- **[ECS Fargate](../container-gerenciado/README.md)** — containers sem cluster para administrar.
- **EKS Auto Mode / EKS em Fargate** — reduzem o trabalho com nós.
- **[EC2 + ASG](../ec2/README.md)** — se não quiser containers.

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
