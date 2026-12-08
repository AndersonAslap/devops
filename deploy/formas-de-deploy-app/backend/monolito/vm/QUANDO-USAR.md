# ⚖️ Monolito em VMs — Quando usar, quando não usar e trade-offs

> **Veredito:** use quando **a nuvem pública não é opção** (regulação, soberania de dados, contrato, data center já pago) ou quando você quer **custo previsível e portabilidade total**. Em troca, você assume **todo o trabalho operacional** que a nuvem faria por você.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Ambientes on-premises, setores regulados, empresas com data center próprio, multi-cloud "neutro" |
| **Evite se** | Você não tem time de infraestrutura, precisa de elasticidade rápida ou está começando do zero na nuvem |
| **Complexidade operacional** | 🟥🟥🟥🟥⬜ (4/5) |
| **Custo** | Previsível (capex/aluguel fixo); barato **se** a infraestrutura já existe |
| **Tempo até o 1º deploy** | Dias a semanas (pedido de VM, rede, firewall, certificados) |

---

## ✅ Quando usar

1. **Requisitos regulatórios ou contratuais** exigem dados em infraestrutura própria (bancos, governo, saúde, defesa).
2. **A empresa já tem data center/virtualização** amortizada — o custo marginal de mais VMs é baixo.
3. **Portabilidade máxima:** VMs Linux + Ansible rodam igual em qualquer provedor; zero dependência de serviços proprietários.
4. **Carga estável e conhecida** — não há ganho em elasticidade; capacidade fixa é suficiente.
5. **Integrações com sistemas legados** na rede interna (mainframe, ERPs, impressoras, hardware específico).
6. **Nuvens IaaS mais baratas** (Hetzner, OCI, DigitalOcean) para projetos sensíveis a custo, aceitando operar mais coisas.

## ❌ Quando NÃO usar

1. **Time pequeno de produto sem SRE/infra** — patches, backup, failover e certificados vão consumir o time.
2. **Carga sazonal ou imprevisível** (Black Friday, campanhas de TV) — escalar VM leva horas/dias se depender de outro time ou compra de hardware.
3. **Você já está na AWS/GCP/Azure** e poderia usar serviços gerenciados — reinventar LB, banco HA e monitoração é desperdício.
4. **Precisa de muitos ambientes efêmeros** (por branch/PR) — VMs são pesadas para isso.
5. **Necessidade de alcance global** com baixa latência — exige múltiplos data centers.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle absoluto (hardware, rede, SO, dados) | Responsabilidade absoluta (falhas, segurança, capacidade) |
| Nenhum *lock-in* de provedor | Precisa construir o que a nuvem oferece pronto (LB HA, banco HA, backup, DNS) |
| Custo previsível e, em escala, potencialmente menor | Capacidade ociosa: dimensiona-se para o pico |
| Conformidade e soberania de dados facilitadas | Elasticidade muito limitada |
| Latência baixíssima para sistemas internos | Processo de mudança mais lento (tickets, janelas) |
| Conhecimento Linux/infra transferível | Dependência de pessoas-chave ("só o fulano sabe o failover") |

```mermaid
flowchart LR
    subgraph Voce["Você é responsável por (VM)"]
        direction TB
        a1[Hardware/Hypervisor*] --> a2[Rede e firewall] --> a3[Sistema operacional] --> a4[Runtime] --> a5[Aplicação] --> a6[Banco + backup] --> a7[LB + TLS + DNS]
    end
    subgraph EC2["Você é responsável por (EC2)"]
        direction TB
        b3[Sistema operacional] --> b4[Runtime] --> b5[Aplicação]
    end
```

<sub>* em IaaS de nuvem o provedor cuida do hardware e hypervisor.</sub>

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 1/5 | `██░░░░░░░░` |
| Velocidade de deploy | 3/5 | `██████░░░░` |
| Elasticidade | 1/5 | `██░░░░░░░░` |
| Controle do ambiente | 5/5 | `██████████` |
| Portabilidade | 5/5 | `██████████` |
| Custo previsível | 5/5 | `██████████` |
| Resiliência "pronta" | 2/5 | `████░░░░░░` |

## 🗺️ Onde VM fica no mapa

```mermaid
quadrantChart
    title Portabilidade x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Muito lock-in --> Portavel
    quadrant-1 Portavel mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Facil mas preso
    quadrant-4 Pior caso
    VM: [0.88, 0.92]
    EKS: [0.78, 0.75]
    EC2: [0.58, 0.45]
    ECS Fargate: [0.3, 0.3]
    Lambda: [0.12, 0.12]
```

---

## 💰 Custo (como pensar)

| Componente | On-premises | IaaS (ex.: Azure/GCP/Hetzner) |
|---|---|---|
| Computação | Servidores (capex) + energia + refrigeração + espaço | VM por hora/mês |
| Licenças | Hypervisor (ex.: VMware), SO (RHEL), backup | Geralmente incluídas ou opcionais |
| Pessoas | **Maior custo**: operação 24×7, plantão | Ainda alto, mas sem hardware |
| Rede | Links, firewall, IP público | Tráfego de saída cobrado |

> ⚠️ O custo "invisível" é o **tempo do time**: um failover mal ensaiado ou um backup que não restaura custa mais que anos de serviço gerenciado.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| "Funciona na VM 1 e não na VM 2" com frequência | Containers ([Docker](../../../frontend/monolito/containers/README.md) / [EKS](../eks/README.md)) |
| Mudanças levam semanas por causa de tickets de infra | Nuvem: [EC2](../ec2/README.md) ou [container gerenciado](../container-gerenciado/README.md) |
| Picos de demanda derrubam o sistema | Nuvem com autoscaling |
| Várias aplicações disputando as mesmas VMs | Kubernetes on-prem (OpenShift, Rancher) |

## 🔁 Alternativas

- **[EC2](../ec2/README.md)** — mesmo modelo, com LB, banco e escala gerenciados.
- **Kubernetes on-prem** (OpenShift, Rancher/RKE2, k3s) — padroniza deploy em VMs próprias.
- **[NGINX](../nginx/README.md)** — complemento natural das VMs como proxy/LB.

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
