# ⚖️ Microsserviços em VMs — Quando usar, quando não usar e trade-offs

> **Veredito:** é a forma **mais difícil** de operar microsserviços: você constrói e mantém sozinho o "plano de controle" (descoberta, gateway, eventos, observabilidade, deploy). Só se justifica com **restrição forte a nuvem pública e a containers**, ou com um time de plataforma experiente. Na maioria dos cenários on-prem, **Kubernetes** (OpenShift, Rancher) ou **Nomad** é uma escolha melhor sobre as mesmas VMs.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | On-prem regulado sem containers, legado que precisa conviver com serviços novos, organizações com HashiCorp stack |
| **Evite se** | Pode usar Kubernetes ou nuvem; time de plataforma pequeno |
| **Complexidade operacional** | 🟥🟥🟥🟥🟥 (5/5) |
| **Infra de plataforma mínima** | ~12–15 VMs **antes** do primeiro serviço de negócio |
| **Tempo até o 1º deploy** | Semanas a meses |

---

## ✅ Quando usar

1. **Proibição de nuvem pública** e de containers em produção (acontece em alguns setores).
2. **Serviços com requisitos de host** muito específicos (hardware, licenças por VM).
3. **Migração gradual de legado on-prem** — serviços novos ao lado dos sistemas atuais, usando Consul para descoberta mista.
4. **Empresa já padronizada em HashiCorp** (Consul, Vault, Nomad, Terraform) — Nomad dá orquestração simples sem Kubernetes.
5. **Isolamento por VM** exigido por auditoria.

## ❌ Quando NÃO usar

1. **Qualquer cenário em que Kubernetes ou nuvem sejam permitidos** — você está reinventando a plataforma.
2. **Muitos serviços pequenos** — VMs por serviço custam caro e pesam.
3. **Time sem experiência em Consul/Kafka/Patroni** — cada um é um sistema distribuído com seus próprios modos de falha.
4. **Necessidade de elasticidade** e ambientes efêmeros.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle total, conformidade, nenhum *lock-in* | Operar Consul, Kafka, gateway, N bancos, observabilidade |
| Isolamento forte por VM | Densidade baixa; muitas VMs ociosas |
| Tecnologias abertas e portáveis | Automação de deploy por serviço feita sob medida |
| Pode conviver com legado na mesma rede | Ambientes de teste caros (replicar tudo) |
| Nomad como caminho intermediário simples | Ecossistema menor que o do Kubernetes |

```mermaid
flowchart LR
    A[Microsserviços<br/>em VMs puras] -->|+ orquestração leve| B[Nomad + Consul]
    B -->|+ ecossistema completo| C[Kubernetes on-prem]
    A -.mais trabalho manual.-> A
    C -.mais padronização.-> C
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 1/5 | `██░░░░░░░░` |
| Custo por serviço | 1/5 | `██░░░░░░░░` |
| Controle e conformidade | 5/5 | `██████████` |
| Portabilidade | 5/5 | `██████████` |
| Velocidade de entrega | 2/5 | `████░░░░░░` |
| Elasticidade | 1/5 | `██░░░░░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Conformidade on-prem x Produtividade do time
    x-axis Baixa produtividade --> Alta produtividade
    y-axis Pouca aderencia on-prem --> Muita aderencia on-prem
    quadrant-1 On-prem moderno
    quadrant-2 On-prem tradicional
    quadrant-3 Evitar
    quadrant-4 Nuvem publica
    VMs + Consul + Ansible: [0.2, 0.92]
    Nomad + Consul: [0.45, 0.88]
    Kubernetes on-prem: [0.65, 0.85]
    EKS: [0.75, 0.2]
    ECS Fargate: [0.85, 0.1]
```

---

## 💰 Custo (como pensar)

- **Plataforma** (Consul ×3, Kafka ×3, gateway ×2, observabilidade ×3, bancos): **~12–15 VMs fixas**.
- **Serviços**: 2 VMs por serviço (HA) × N.
- **Pessoas**: time de plataforma dedicado (3+ pessoas) para manter tudo 24×7.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Plataforma caseira consome mais esforço que os serviços | Nomad ou Kubernetes on-prem |
| Liberação para nuvem pública | [EKS](../eks/README.md) / [ECS](../container-gerenciado/README.md) |
| Poucos serviços, muita complexidade | Voltar para [monolito modular](../../monolito/vm/README.md) |

## 🔁 Alternativas

- **HashiCorp Nomad** — orquestrador simples nas mesmas VMs.
- **OpenShift / Rancher (RKE2) / k3s** — Kubernetes on-prem.
- **[Monolito modular em VMs](../../monolito/vm/README.md)** — se o motivo dos microsserviços não for forte.

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
