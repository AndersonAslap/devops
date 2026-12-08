# ⚖️ Monolito em EC2 — Quando usar, quando não usar e trade-offs

> **Veredito:** ótima escolha para monolitos com **tráfego estável**, que precisam de **controle do sistema operacional** ou de **custo previsível**, e cujo time aceita cuidar de AMIs, patches e Auto Scaling. Se você não quer administrar servidores, prefira [container gerenciado](../container-gerenciado/QUANDO-USAR.md).

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Monolitos maduros, tráfego previsível, workloads com requisitos de SO/agentes/licenças |
| **Evite se** | Time pequeno sem experiência em infra, tráfego muito esporádico, deploys muitas vezes ao dia sem automação |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) |
| **Custo base mínimo (HA)** | ~US$ 100–200/mês (2× `t3.small` + ALB + RDS pequeno Multi-AZ) |
| **Tempo até o 1º deploy** | 1–3 dias com IaC pronta |

---

## ✅ Quando usar

1. **Você precisa de controle do sistema operacional** — agentes de segurança obrigatórios, kernel tuning, bibliotecas nativas, GPU, software licenciado por máquina.
2. **Tráfego estável ou previsível** — capacidade base coberta por Savings Plans/Reserved Instances sai **mais barata** que Fargate ou Lambda equivalentes.
3. **Migração *lift-and-shift*** de um monolito que hoje roda em servidor físico/VM: muda-se pouco no código.
4. **Processos de longa duração** — WebSockets, conexões persistentes, uploads grandes, jobs de horas (sem os limites de tempo de Lambda).
5. **O time já domina Linux/AWS** e tem (ou quer ter) IaC (Terraform/CloudFormation) e pipeline com CodeDeploy.
6. **Aplicação que ainda não está containerizada** e não há prazo para fazer isso.

## ❌ Quando NÃO usar

1. **Time sem ninguém para cuidar de infraestrutura** — patches de SO, AMIs, agentes, disco cheio e rotação de logs viram sua responsabilidade.
2. **Tráfego muito baixo ou intermitente** (ex.: API interna usada 2 h/dia) — você paga as instâncias 24×7; Lambda ou App Runner seriam mais baratos.
3. **Picos súbitos e enormes** (ex.: 10× em 30 segundos) — EC2 leva minutos para subir; serverless/containers escalam mais rápido.
4. **A empresa já padronizou Kubernetes** — rodar um monolito fora do padrão gera dois modelos operacionais.
5. **Você quer ambientes efêmeros por *pull request*** — possível, mas muito mais lento e caro do que com containers.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle total do SO, runtime, rede e disco | Responsabilidade por patches, hardening e AMIs |
| Custo mais baixo por unidade de CPU com Savings Plans | Paga instâncias ociosas fora do horário de pico |
| Sem limites de tempo de execução ou tamanho de pacote | Escala em **minutos** (boot + health check), não em segundos |
| Modelo mental simples: "servidor que roda meu app" | Deploy mais lento que trocar uma imagem de container |
| Funciona com qualquer linguagem/binário, sem containerizar | Risco de *configuration drift* se alguém alterar instância à mão |
| Ecossistema maduro (CodeDeploy, SSM, CloudWatch Agent) | Mais peças para montar: Launch Template, ASG, TG, ALB, SGs |

### Os 3 trade-offs que mais importam

```mermaid
flowchart LR
    A[Controle] <-->|quanto mais| B[Responsabilidade operacional]
    C[Custo por CPU baixo] <-->|exige| D[Capacidade reservada/ociosa]
    E[Sem limites de execução] <-->|em troca de| F[Escala mais lenta]
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 3/5 | `██████░░░░` |
| Velocidade de deploy | 3/5 | `██████░░░░` |
| Elasticidade | 3/5 | `██████░░░░` |
| Controle do ambiente | 5/5 | `██████████` |
| Custo em carga estável | 5/5 | `██████████` |
| Custo em carga baixa/intermitente | 2/5 | `████░░░░░░` |
| Portabilidade | 3/5 | `██████░░░░` |

## 🗺️ Onde EC2 fica no mapa

```mermaid
quadrantChart
    title Controle x Esforco operacional (monolito)
    x-axis Pouco esforco --> Muito esforco
    y-axis Pouco controle --> Muito controle
    quadrant-1 Poder com custo operacional
    quadrant-2 Melhor dos mundos
    quadrant-3 Simples e limitado
    quadrant-4 Evitar
    EC2: [0.58, 0.78]
    VM on-prem: [0.85, 0.9]
    EKS: [0.8, 0.72]
    ECS Fargate: [0.3, 0.5]
    Lambda: [0.12, 0.2]
```

---

## 💰 Custo de referência (ordem de grandeza)

> Valores aproximados de us-east-1 em preço sob demanda; use a [AWS Pricing Calculator](https://calculator.aws/) para o seu caso. São Paulo costuma ser 30–50% mais caro.

| Item | Pequeno (HA mínimo) | Médio |
|---|---|---|
| EC2 | 2× t3.small ≈ US$ 30 | 4× m6i.large ≈ US$ 280 |
| ALB | ≈ US$ 20 + LCUs | ≈ US$ 40 |
| RDS Multi-AZ | db.t4g.small ≈ US$ 50 | db.m6g.large ≈ US$ 260 |
| NAT Gateway | ≈ US$ 35 + dados | ≈ US$ 70 (2 AZs) |
| **Total aproximado** | **≈ US$ 135/mês** | **≈ US$ 650/mês** |

💡 Savings Plans de 1 ano reduzem EC2 em ~30–40%; instâncias Graviton (`t4g`, `m7g`) mais ~20%.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Time gasta mais tempo com servidores do que com produto | [Container gerenciado](../container-gerenciado/README.md) |
| Vários serviços novos surgindo ao redor do monolito | [EKS](../eks/README.md) ou [distribuído](../../distribuido/README.md) |
| Tráfego caiu e as instâncias ficam ociosas | [Serverless](../serverless/README.md) |
| Partes do monolito com perfis de carga muito diferentes | Extrair workers → [arquitetura distribuída](../../distribuido/ec2/README.md) |

## 🔁 Alternativas

- **Elastic Beanstalk** — empacota exatamente esta arquitetura (ASG + ALB + deploy) com menos configuração, ao custo de flexibilidade.
- **Lightsail** — VPS simples e barata para MVPs (sem ASG de verdade).
- **[Container gerenciado](../container-gerenciado/README.md)** — mesmo modelo de "N cópias atrás de um ALB", sem administrar servidores.

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
