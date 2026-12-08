# ⚖️ Microsserviços em ECS Fargate — Quando usar, quando não usar e trade-offs

> **Veredito:** o **caminho mais curto** para microsserviços em produção na AWS: deploy independente por serviço, descoberta e resiliência com Service Connect, sem cluster para administrar. Fica aquém do Kubernetes em **ecossistema** (mesh avançado, operadores, políticas) e em **portabilidade**, e o custo cresce com **muitos serviços pequenos**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | 3 a ~30 serviços, times de produto sem time de plataforma grande, empresa 100% AWS |
| **Evite se** | Precisa de portabilidade multicloud, CRDs/operadores, mesh com recursos avançados; centenas de serviços minúsculos |
| **Complexidade operacional** | 🟩🟩⬜⬜⬜ (2/5) |
| **Custo mínimo por serviço** | ~US$ 15–40/mês (2 Tasks pequenas) |
| **Tempo até o 1º serviço em produção** | Dias |

---

## ✅ Quando usar

1. **Quer microsserviços sem montar plataforma Kubernetes** — o ECS é o "control plane" gerenciado.
2. **Times pequenos/médios** que querem *ownership* do serviço inteiro (código + infra via CDK/Terraform).
3. **Integração profunda com AWS** — IAM por Task, Secrets, CloudWatch, EventBridge, API Gateway.
4. **Resiliência básica entre serviços** (timeouts, retries, outlier detection) sem service mesh para operar.
5. **Segurança por isolamento** — cada Task Fargate roda em microVM própria.

## ❌ Quando NÃO usar

1. **Portabilidade é requisito** — Task Definitions, Service Connect e ALB são AWS.
2. **Recursos avançados de plataforma** — canary por cabeçalho, *fault injection*, políticas OPA, operadores de banco: Kubernetes tem mais opções.
3. **Centenas de serviços pequenos** — custo mínimo por Task e limites de conta/serviço pesam; EKS com *bin packing* é mais eficiente.
4. **GPU ou acesso ao host** — Fargate não oferece (ECS em EC2 sim).

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Sem cluster, sem nós, sem upgrades de control plane | Ecossistema menor que o do Kubernetes |
| Deploy independente com rollback automático | *Lock-in* em ECS/Service Connect |
| Service Connect: descoberta + métricas + retries prontos | Menos controle de roteamento que um mesh completo |
| Isolamento forte (microVM por Task) | Custo por vCPU maior; mínimo de Tasks por serviço |
| IaC simples com CDK/Terraform | Cada serviço com ALB rule/TG/role: precisa de módulo padrão |

```mermaid
flowchart LR
    subgraph ECS["ECS Fargate"]
        a1[Você: Task Definition + Service] --> a2[AWS: orquestração, hosts, patches, proxy]
    end
    subgraph EKS["EKS"]
        b1[Você: cluster, add-ons, mesh, upgrades, manifests] --> b2[AWS: control plane]
    end
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 4/5 | `████████░░` |
| Deploy independente | 5/5 | `██████████` |
| Recursos de tráfego/mesh | 3/5 | `██████░░░░` |
| Custo marginal por serviço | 3/5 | `██████░░░░` |
| Portabilidade | 2/5 | `████░░░░░░` |
| Segurança/isolamento | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Tempo ate producao x Riqueza da plataforma
    x-axis Rapido --> Lento
    y-axis Plataforma simples --> Plataforma rica
    quadrant-1 Rico mas demorado
    quadrant-2 Ideal
    quadrant-3 Rapido e suficiente
    quadrant-4 Evitar
    ECS Fargate: [0.25, 0.55]
    Serverless: [0.15, 0.4]
    EKS + mesh: [0.8, 0.92]
    EC2 por servico: [0.65, 0.3]
    VMs + Consul: [0.9, 0.45]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | 10 serviços |
|---|---|
| Tasks: 10 × 2 × (0,5 vCPU / 1 GB, ARM) | ≈ US$ 290 |
| ALB interno + API Gateway (10 M req) | ≈ US$ 30 + US$ 10 |
| Service Connect | sem cobrança extra (consome CPU/memória da Task) |
| EventBridge (5 M eventos) | ≈ US$ 5 |
| **Total (sem bancos)** | **≈ US$ 335** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Mais de ~30 serviços, necessidade de padrões de plataforma | [EKS](../eks/README.md) |
| Muitos serviços com tráfego quase nulo | [Serverless](../serverless/README.md) para esses serviços |
| Fatura de Fargate alta com carga estável | ECS com capacity provider EC2 (+ Savings Plans) |

## 🔁 Alternativas

- **ECS em EC2** — mesma API, *bin packing* em instâncias suas.
- **[EKS](../eks/README.md)** — ecossistema completo.
- **App Runner** — para serviços HTTP simples, ainda menos configuração.

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
