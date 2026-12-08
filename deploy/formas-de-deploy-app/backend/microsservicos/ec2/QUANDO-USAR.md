# ⚖️ Microsserviços em EC2 — Quando usar, quando não usar e trade-offs

> **Veredito:** possível e às vezes necessário (requisitos de SO, licenças, workloads especiais), mas é a forma **mais cara e trabalhosa** de rodar microsserviços na AWS: cada serviço carrega o custo fixo de **um ASG com ≥ 2 instâncias**, uma AMI e um pipeline de imagem. Para a maioria dos casos, **containers** ([ECS](../container-gerenciado/README.md) ou [EKS](../eks/README.md)) são o caminho natural.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Poucos serviços (3–6) com necessidades de SO/hardware específicas, ou empresas sem containers |
| **Evite se** | Muitos serviços pequenos; time sem automação forte de AMIs/IaC |
| **Complexidade operacional** | 🟥🟥🟥🟥⬜ (4/5) |
| **Custo fixo por serviço** | ≈ 2 instâncias + target group (~US$ 30–150/mês por serviço) |
| **Tempo de deploy por serviço** | 10–20 min (AMI + Instance Refresh) |

---

## ✅ Quando usar

1. **Poucos serviços grandes** (às vezes chamados de "*macrosserviços*") com carga relevante cada um.
2. **Requisitos de host**: GPU, NVMe local, kernel/agentes específicos, software licenciado por máquina.
3. **Organização ainda sem containers**, mas que já precisa separar serviços por time/isolamento.
4. **Isolamento forte** entre serviços (instâncias, contas ou VPCs separadas — ex.: PCI para pagamentos).
5. **Times que já dominam AMIs imutáveis** (Packer) e Instance Refresh.

## ❌ Quando NÃO usar

1. **Dezenas de serviços pequenos** — custo e operação crescem linearmente; containers compartilham hosts.
2. **Deploys muito frequentes** — gerar AMI a cada mudança é lento.
3. **Ambientes efêmeros por PR** — subir N ASGs por ambiente é caro e demorado.
4. **Necessidade de service mesh, descoberta e configuração dinâmica** — você vai reconstruir o que o Kubernetes/ECS já oferece.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Isolamento total por serviço (instância, SG, role) | Custo fixo multiplicado por N serviços |
| Liberdade de SO, hardware e runtime por serviço | AMI + Launch Template + ASG + TG por serviço |
| Não exige containers nem orquestrador | Service discovery, config e deploy montados à mão |
| Escala independente por serviço | Escala lenta (minutos) e granularidade de instância |
| Ferramentas AWS maduras (CodeDeploy, SSM) | Baixa densidade: muita CPU ociosa |

```mermaid
xychart-beta
    title "Custo mínimo de infraestrutura x nº de serviços (ilustrativo)"
    x-axis "nº de microsserviços" [2, 5, 10, 20, 40]
    y-axis "US$/mês" 0 --> 3000
    line [120, 300, 600, 1200, 2400]
    line [380, 420, 500, 650, 950]
```

<sub>Linha que cresce rápido: EC2 (2× t3.small por serviço + extras). Linha mais plana: EKS compartilhando nós (control plane fixo + nós). Valores ilustrativos.</sub>

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 1/5 | `██░░░░░░░░` |
| Custo por serviço | 2/5 | `████░░░░░░` |
| Isolamento | 5/5 | `██████████` |
| Velocidade de deploy | 2/5 | `████░░░░░░` |
| Controle do host | 5/5 | `██████████` |
| Ecossistema de microsserviços | 2/5 | `████░░░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo por servico adicional x Isolamento
    x-axis Custo marginal baixo --> Custo marginal alto
    y-axis Isolamento baixo --> Isolamento alto
    quadrant-1 Isolado e caro
    quadrant-2 Ideal
    quadrant-3 Compartilhado e barato
    quadrant-4 Evitar
    EC2 por servico: [0.85, 0.9]
    ECS Fargate: [0.45, 0.75]
    Lambda: [0.1, 0.7]
    EKS compartilhado: [0.25, 0.45]
    VMs: [0.9, 0.85]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Serviços | Instâncias (2× t4g.small cada) | ALB | Bancos (pequenos) | Total aproximado |
|---|---|---|---|---|
| 3 | ≈ US$ 75 | US$ 25 | US$ 150 | **≈ US$ 250** |
| 10 | ≈ US$ 245 | US$ 30 | US$ 500 | **≈ US$ 775** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Mais de ~6 serviços ou serviços pequenos | [ECS Fargate](../container-gerenciado/README.md) / [EKS](../eks/README.md) |
| Tempo de deploy (AMI) atrasando times | Containers |
| Ociosidade alta nas instâncias | Containers compartilhando hosts ou [serverless](../serverless/README.md) |

## 🔁 Alternativas

- **ECS em EC2** — mantém instâncias (controle/custo), mas com deploy de containers e *bin packing*.
- **[EKS com nós gerenciados](../eks/README.md)** — densidade e ecossistema.
- **[Microsserviços serverless](../serverless/README.md)** — custo marginal ≈ 0 por serviço.

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
