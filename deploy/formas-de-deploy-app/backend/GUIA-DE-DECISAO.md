# 🧭 Guia de Decisão — Deploy de Backend

> Duas decisões, nesta ordem: **(1) qual estilo de arquitetura** (monolito, distribuído, microsserviços) e **(2) qual plataforma** (EC2, VM, EKS, container gerenciado, serverless — com ou sem NGINX). Misturar as duas decisões é a causa mais comum de arquiteturas caras e complexas demais.

![Estilos de arquitetura](estilos-arquiteturais.svg)

---

## Passo 1 — Escolha o estilo de arquitetura

```mermaid
flowchart TD
    A{Quantos times<br/>trabalham no backend?} -->|1 a 3| B{Há processamento<br/>pesado/lento ou agendado?}
    A -->|4 ou mais, com domínios<br/>bem separados| C{Precisam de deploy<br/>independente de verdade?}
    B -->|Não| M[🧱 Monolito<br/>modular]
    B -->|Sim| D[🔀 Distribuído<br/>API + fila + workers]
    C -->|Sim, e há CI/CD, IaC<br/>e observabilidade maduros| S[🧩 Microsserviços]
    C -->|Não / maturidade baixa| D
```

| Estilo | Escolha quando… | Evite quando… |
|---|---|---|
| [🧱 Monolito](monolito/README.md) | Produto novo, 1–3 times, domínio ainda mudando | Partes com escalas/ciclos muito diferentes travam umas às outras |
| [🔀 Distribuído](distribuido/README.md) | Há jobs lentos, picos de processamento, integrações instáveis | Tudo é rápido e síncrono (a fila só adicionaria complexidade) |
| [🧩 Microsserviços](microsservicos/README.md) | Muitos times, domínios estáveis, necessidade real de autonomia | Time pequeno, sem automação/observabilidade, domínio indefinido |

> **Caminho evolutivo recomendado:** monolito modular → extrair workers (distribuído) → extrair serviços onde houver dor concreta (microsserviços, via *strangler fig*).

---

## Passo 2 — Escolha a plataforma

```mermaid
flowchart TD
    P{Pode usar<br/>nuvem pública?} -->|Não| V[🗄️ VM + 🟩 NGINX<br/>ou Kubernetes on-prem]
    P -->|Sim| T{Tráfego baixo,<br/>intermitente ou orientado a eventos?}
    T -->|Sim| L[λ Serverless]
    T -->|Não| K{Já existe plataforma<br/>Kubernetes / time de plataforma?}
    K -->|Sim| E[☸️ EKS]
    K -->|Não| R{Precisa de controle do host<br/>GPU, agentes, licenças?}
    R -->|Sim| C2[🖥️ EC2]
    R -->|Não| F[📦 Container gerenciado<br/>ECS Fargate / App Runner]
```

### Matriz estilo × plataforma

| | 🖥️ EC2 | 🗄️ VM | ☸️ EKS | 📦 Container gerenciado | λ Serverless | 🟩 NGINX |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| **🧱 Monolito** | ✅ bom | ⚠️ on-prem | ⚠️ só com plataforma | ⭐ **recomendado** | ✅ tráfego baixo | ✅ complemento |
| **🔀 Distribuído** | ✅ Spot p/ workers | ⚠️ difícil | ✅ KEDA | ⭐ **recomendado** | ⭐ eventos | ⚠️ on-prem |
| **🧩 Microsserviços** | ⚠️ caro | 🔴 muito difícil | ⭐ **em escala** | ⭐ **até ~30 serviços** | ✅ eventos | ⚠️ gateway simples |

⭐ recomendado · ✅ boa opção · ⚠️ só com motivo específico · 🔴 evite

### Links diretos

| | EC2 | VM | EKS | Container gerenciado | Serverless | NGINX |
|---|---|---|---|---|---|---|
| Monolito | [como](monolito/ec2/README.md) · [quando](monolito/ec2/QUANDO-USAR.md) | [como](monolito/vm/README.md) · [quando](monolito/vm/QUANDO-USAR.md) | [como](monolito/eks/README.md) · [quando](monolito/eks/QUANDO-USAR.md) | [como](monolito/container-gerenciado/README.md) · [quando](monolito/container-gerenciado/QUANDO-USAR.md) | [como](monolito/serverless/README.md) · [quando](monolito/serverless/QUANDO-USAR.md) | [como](monolito/nginx/README.md) · [quando](monolito/nginx/QUANDO-USAR.md) |
| Distribuído | [como](distribuido/ec2/README.md) · [quando](distribuido/ec2/QUANDO-USAR.md) | [como](distribuido/vm/README.md) · [quando](distribuido/vm/QUANDO-USAR.md) | [como](distribuido/eks/README.md) · [quando](distribuido/eks/QUANDO-USAR.md) | [como](distribuido/container-gerenciado/README.md) · [quando](distribuido/container-gerenciado/QUANDO-USAR.md) | [como](distribuido/serverless/README.md) · [quando](distribuido/serverless/QUANDO-USAR.md) | [como](distribuido/nginx/README.md) · [quando](distribuido/nginx/QUANDO-USAR.md) |
| Microsserviços | [como](microsservicos/ec2/README.md) · [quando](microsservicos/ec2/QUANDO-USAR.md) | [como](microsservicos/vm/README.md) · [quando](microsservicos/vm/QUANDO-USAR.md) | [como](microsservicos/eks/README.md) · [quando](microsservicos/eks/QUANDO-USAR.md) | [como](microsservicos/container-gerenciado/README.md) · [quando](microsservicos/container-gerenciado/QUANDO-USAR.md) | [como](microsservicos/serverless/README.md) · [quando](microsservicos/serverless/QUANDO-USAR.md) | [como](microsservicos/nginx/README.md) · [quando](microsservicos/nginx/QUANDO-USAR.md) |

---

## O mapa geral das plataformas

```mermaid
quadrantChart
    title Esforco operacional x Controle (todas as plataformas)
    x-axis Pouco esforco --> Muito esforco
    y-axis Pouco controle --> Muito controle
    quadrant-1 Controle com custo operacional
    quadrant-2 Raro e valioso
    quadrant-3 Gerenciado e opinativo
    quadrant-4 Evitar
    Lambda: [0.1, 0.18]
    App Runner: [0.18, 0.32]
    ECS Fargate: [0.32, 0.52]
    EC2 + ASG: [0.58, 0.78]
    EKS: [0.8, 0.75]
    VM on-prem: [0.92, 0.95]
    NGINX: [0.6, 0.85]
```

## Responsabilidades: quem cuida do quê

| Camada | VM on-prem | EC2 | EKS | ECS Fargate | Lambda |
|---|:-:|:-:|:-:|:-:|:-:|
| Hardware, data center | 👤 | ☁️ | ☁️ | ☁️ | ☁️ |
| Virtualização | 👤 | ☁️ | ☁️ | ☁️ | ☁️ |
| Sistema operacional e patches | 👤 | 👤 | 👤 (nós)* | ☁️ | ☁️ |
| Orquestração / escalonamento | 👤 | 👤 (ASG) | 👤 + ☁️ | ☁️ | ☁️ |
| Runtime (JVM, Node, Python) | 👤 | 👤 | 👤 (imagem) | 👤 (imagem) | ☁️ (ou imagem) |
| Código, configuração, dados | 👤 | 👤 | 👤 | 👤 | 👤 |

👤 você · ☁️ provedor · \* EKS Auto Mode/Fargate transferem parte para a AWS

## As perguntas que decidem 80% dos casos

1. **Quem vai operar isso às 3 da manhã?** Se a resposta for "ninguém", escolha gerenciado/serverless.
2. **Como é a curva de tráfego?** Plana e alta → EC2/containers com reserva. Irregular → serverless/containers com autoscaling.
3. **Há restrição de nuvem ou de dados?** Sim → VM/on-prem (ou Kubernetes on-prem).
4. **Quantos serviços e times?** 1 time → monolito em container gerenciado. Muitos → plataforma (EKS) ou ECS bem padronizado.
5. **Qual o custo do *lock-in* para o negócio?** Alto → containers/Kubernetes. Baixo → serverless.

⬅️ [Voltar ao README principal](../README.md)
