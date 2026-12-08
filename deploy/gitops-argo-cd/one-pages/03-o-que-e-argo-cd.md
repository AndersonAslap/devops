# O que é o Argo CD — One Page

## Em uma frase

O **Argo CD** é um **agente de GitOps** para Kubernetes. Ele lê o que está declarado no Git e garante que o cluster fique **exatamente assim**.

- Você declara infraestrutura e recursos em **repositórios Git**.
- Ele **sincroniza periodicamente** e compara o estado atual com o declarado.
- Se houver diferença, ele corrige. O Git continua sendo a **fonte única de verdade**.

Ou seja, ele aplica os 4 pilares do GitOps: declarativo, versionado e imutável, pull automático e reconciliação contínua.

---

## De onde ele vem

O Argo CD faz parte do **Projeto Argo**, um conjunto de ferramentas open source para Kubernetes (workflows, gerenciamento de clusters e GitOps).

| Ferramenta | Para que serve |
|---|---|
| **Argo CD** | Entrega contínua com GitOps (o foco aqui) |
| **Argo Workflows** | Executar workflows |
| **Argo Rollouts** | Estratégias de entrega mais seguras |
| **Argo Events** | Reagir a eventos |

- Criado pela **Intuit**, empresa de tecnologia do setor financeiro.
- Hoje pertence à **CNCF** e é um **projeto graduado**, ou seja, maduro e muito usado no mercado.

---

## Principais recursos

| Recurso | O que significa |
|---|---|
| **Interface web** | Dá para visualizar todo o processo de entrega e verificar o estado das aplicações. |
| **CLI** | Também dá para operar pelo terminal, sem depender só de cliques. |
| **Manifestos Kubernetes (CRDs)** | Ele funciona com recursos próprios do Kubernetes. Vale entender o que é CRD (*Custom Resource Definition*). |
| **Qualquer cluster Kubernetes** | Kind, K3D, AKS, EKS, on-premise. Todos servem para estudar e usar. |
| **Um ou vários clusters** | Pode atuar no cluster onde roda ou ser o ponto central de deploy de **vários clusters**. |
| **Várias formas de declarar o deploy** | YAML puro, **Helm**, **Kustomize** e **Jsonnet**. |
| **Multi-tenancy** | Vários clientes e equipes usam a **mesma instância**, sem precisar de uma por equipe. |
| **Webhooks e hooks de deploy** | Executa ações **antes e depois** do deploy. Exemplo: rodar uma *migration* no banco antes de subir a aplicação. |

---

## Resumo em 3 linhas

1. **Argo CD = agente de GitOps** que mantém o cluster igual ao Git.
2. É um projeto **maduro** (Intuit → CNCF), com **interface web e CLI**.
3. Funciona em **qualquer cluster**, com **YAML, Helm, Kustomize ou Jsonnet**, para **várias equipes e clusters**.
