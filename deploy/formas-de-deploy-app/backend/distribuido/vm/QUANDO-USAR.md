# ⚖️ Distribuído em VMs — Quando usar, quando não usar e trade-offs

> **Veredito:** só vale quando **nuvem pública não é opção** (ou quando você tem um time de infraestrutura forte e infraestrutura já paga). Operar **broker, cache e banco em alta disponibilidade** por conta própria é o trabalho mais difícil deste material — e é exatamente o que serviços gerenciados eliminam.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | On-premises regulado, soberania de dados, infraestrutura própria amortizada, ambientes isolados (*air-gapped*) |
| **Evite se** | Não há time de infraestrutura/SRE com experiência em RabbitMQ, Redis e PostgreSQL em HA |
| **Complexidade operacional** | 🟥🟥🟥🟥🟥 (5/5) |
| **Nº de VMs para HA real** | ~20 (veja o [mapa de VMs](README.md#mapa-de-vms-exemplo-mínimo-de-produção)) |
| **Tempo até o 1º deploy** | Semanas |

---

## ✅ Quando usar

1. **Regulação/contrato exige infraestrutura própria** e o sistema precisa de processamento assíncrono robusto.
2. **Ambientes desconectados** (*air-gapped*): indústria, defesa, órgãos públicos.
3. **Custo de nuvem proibitivo** para volumes muito altos e estáveis, com equipe capaz de operar.
4. **Já existem plataformas internas** de RabbitMQ/PostgreSQL/Redis mantidas por outros times (você só consome).
5. **Portabilidade total** entre provedores e on-prem.

## ❌ Quando NÃO usar

1. **Você está na nuvem pública** — SQS/ElastiCache/RDS entregam HA, backup e patch prontos.
2. **Time pequeno** — failover de broker, *split brain* e restauração de banco exigem gente experiente e plantão.
3. **Demanda variável** — workers em VM não escalam em minutos.
4. **Prazo curto** — montar e validar todos os clusters leva semanas.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle total de dados, rede e versões | Operar 5–6 sistemas distribuídos (LB, broker, cache, banco, storage, observabilidade) |
| Zero *lock-in* | Quórum, failover e backups são problema seu |
| Custo previsível, sem cobrança por requisição/mensagem | Capacidade ociosa dimensionada para o pico |
| RabbitMQ/Patroni são tecnologias abertas e maduras | Upgrades de cluster são delicados (versões de Erlang, PG major) |
| Latência baixa dentro do data center | Escala horizontal lenta (pedido de VM) |

```mermaid
pie showData
    title Onde vai o esforço do time (ilustrativo)
    "Operar broker, cache e banco" : 40
    "Rede, LB, TLS, firewall" : 15
    "Patches e hardening" : 15
    "Observabilidade e plantão" : 15
    "Pipeline de deploy" : 15
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 1/5 | `██░░░░░░░░` |
| Elasticidade | 1/5 | `██░░░░░░░░` |
| Controle e conformidade | 5/5 | `██████████` |
| Portabilidade | 5/5 | `██████████` |
| Custo previsível | 5/5 | `██████████` |
| Resiliência pronta | 1/5 | `██░░░░░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Controle dos dados x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Pouco controle --> Controle total
    quadrant-1 Soberania com custo alto
    quadrant-2 Ideal raro
    quadrant-3 Gerenciado
    quadrant-4 Evitar
    VMs on-prem: [0.93, 0.95]
    EKS on-prem: [0.85, 0.85]
    EC2: [0.6, 0.6]
    ECS Fargate: [0.3, 0.4]
    Serverless: [0.1, 0.2]
```

---

## 💰 Custo (como pensar)

| Componente | Observação |
|---|---|
| ~20 VMs | Hardware/licenças de virtualização ou aluguel IaaS |
| Licenças opcionais | RHEL, suporte comercial de RabbitMQ/PostgreSQL |
| **Pessoas** | Pelo menos 2–3 pessoas capazes de operar os clusters + plantão 24×7 |
| Ambientes extras | Homologação deve espelhar a produção (dobra o número de VMs) |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Incidentes recorrentes de broker/banco | Serviços gerenciados ([EC2](../ec2/README.md) + SQS/RDS) ou operadores Kubernetes |
| Muitos serviços pedindo VMs novas | Kubernetes on-prem (OpenShift, Rancher) — ver [EKS](../eks/README.md) |
| Pressão por elasticidade | Nuvem híbrida: picos na nuvem pública |

## 🔁 Alternativas

- **Kubernetes on-prem com operadores** (RabbitMQ Cluster Operator, CloudNativePG, Redis Operator) — automatiza parte do trabalho.
- **[EC2](../ec2/README.md) + serviços gerenciados** — se a restrição for apenas "não usar serverless".
- **Plataformas DBaaS internas** mantidas por um time central.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
