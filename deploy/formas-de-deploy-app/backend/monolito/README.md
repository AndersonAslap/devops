# 🧱 Backend Monolito — Formas de Deploy

> Um **monolito** é uma aplicação em que todos os módulos (usuários, pedidos, pagamentos, relatórios…) são compilados e implantados **juntos**, como **uma única unidade de deploy**, normalmente com **um único banco de dados**.

![Estilos de arquitetura](../estilos-arquiteturais.svg)

## O que caracteriza um monolito

```mermaid
flowchart LR
    subgraph APP["📦 Um artefato (jar / binário / imagem)"]
        direction TB
        U[Módulo Usuários]
        P[Módulo Pedidos]
        G[Módulo Pagamentos]
        R[Módulo Relatórios]
    end
    C((Cliente)) -->|HTTP| APP
    APP -->|SQL| DB[(Banco único)]
```

| Característica | No monolito |
|---|---|
| Unidade de deploy | **1** artefato (ex.: `app.jar`, binário Go, imagem Docker) |
| Comunicação entre módulos | Chamada de função em memória (rápida, transacional) |
| Banco de dados | Normalmente **1**, com transações ACID entre módulos |
| Escala | Horizontal: **mais cópias idênticas** atrás de um load balancer |
| Falha | Um bug grave pode derrubar a aplicação toda |
| Time ideal | 1 a ~3 times trabalhando no mesmo código |

> 💡 **Monolito não é sinônimo de "código ruim".** Um *monolito modular* (módulos bem separados internamente) é a arquitetura recomendada para a maioria dos produtos no início — e para muitos produtos durante toda a vida.

## Requisito-chave para escalar um monolito: ser *stateless*

Para rodar várias cópias atrás de um balanceador, a aplicação **não pode guardar estado local**:

- **Sessão** → em cookie assinado/JWT ou em Redis, nunca em memória.
- **Uploads** → em S3/objeto, nunca no disco local.
- **Jobs agendados** → com *lock* distribuído (ou uma instância eleita), senão rodam N vezes.
- **Configuração** → em variáveis de ambiente / Secrets Manager / Parameter Store.

## As 6 formas de deploy deste material

| Forma | Ideia em uma linha | Operação | Doc |
|---|---|---|---|
| 🖥️ **EC2** | Instâncias na AWS com ALB + Auto Scaling | Média | [ec2/](ec2/README.md) |
| 🗄️ **VM** | Máquinas virtuais em qualquer lugar (on-prem/qualquer nuvem) | Alta | [vm/](vm/README.md) |
| ☸️ **EKS** | Kubernetes gerenciado: Deployment + HPA + Ingress | Alta | [eks/](eks/README.md) |
| 📦 **Container gerenciado** | ECS Fargate / App Runner: só a imagem, sem servidor | Baixa | [container-gerenciado/](container-gerenciado/README.md) |
| λ **Serverless** | O monolito inteiro dentro de uma Lambda ("Lambdalith") | Muito baixa | [serverless/](serverless/README.md) |
| 🟩 **NGINX** | Reverse proxy na frente do monolito (complementa EC2/VM) | Média | [nginx/](nginx/README.md) |

Cada pasta tem:

- `README.md` → **como funciona** e **como fazer** (passo a passo com comandos e arquivos de exemplo);
- `QUANDO-USAR.md` → **quando usar, quando não usar e trade-offs**;
- `arquitetura.svg` → desenho da solução.

## Comparativo rápido

| Critério | EC2 | VM | EKS | Container gerenciado | Serverless | NGINX (+EC2/VM) |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Tempo até o 1º deploy | 🟡 | 🔴 | 🔴 | 🟢 | 🟢 | 🟡 |
| Esforço de operação | 🟡 | 🔴 | 🔴 | 🟢 | 🟢 | 🟡 |
| Controle do ambiente | 🟢 | 🟢 | 🟢 | 🟡 | 🔴 | 🟢 |
| Custo com tráfego baixo | 🟡 | 🟡 | 🔴 | 🟡 | 🟢 | 🟢 |
| Custo com tráfego alto e constante | 🟢 | 🟢 | 🟢 | 🟡 | 🔴 | 🟢 |
| Elasticidade | 🟡 | 🔴 | 🟢 | 🟢 | 🟢 | 🔴 |
| Portabilidade (sem lock-in) | 🟡 | 🟢 | 🟢 | 🟡 | 🔴 | 🟢 |

🟢 bom · 🟡 médio · 🔴 fraco

## Árvore de decisão

```mermaid
flowchart TD
    A{Tem time de<br/>plataforma/infra?} -->|Não| B{Tráfego é<br/>intermitente ou baixo?}
    A -->|Sim| F{Já existe cluster<br/>Kubernetes na empresa?}
    B -->|Sim| C[λ Serverless<br/>Lambdalith]
    B -->|Não| D[📦 Container gerenciado<br/>ECS Fargate / App Runner]
    F -->|Sim| G[☸️ EKS]
    F -->|Não| H{Precisa rodar fora<br/>da AWS / on-prem?}
    H -->|Sim| I[🗄️ VM + 🟩 NGINX]
    H -->|Não| J[🖥️ EC2 + ALB + ASG]
```

➡️ Veja também o [guia de decisão do backend](../GUIA-DE-DECISAO.md).
