# GitOps — One Page

## O que é?

Um conjunto de práticas que usa o **Git** (commits, branches, pull requests) para entregar **infraestrutura e aplicações**, não só código.

> Se tudo hoje já é código (manifesto Kubernetes, Docker Compose, Terraform, Ansible, Crossplane), por que não usar no deploy as mesmas boas práticas que usamos no desenvolvimento?

**Ideia central:** o repositório Git é a **fonte única de verdade**. Tudo o que roda no ambiente está declarado nele. Uma ferramenta (ex.: **Argo CD**) lê o repositório e aplica as mudanças no ambiente.

Criado em 2017 pela Weaveworks.

---

## Os 4 princípios

| # | Princípio | Em uma frase |
|---|-----------|--------------|
| 1 | **Declarativo** | Eu descrevo o estado que quero (ex.: manifesto YAML) e a ferramenta faz acontecer. Nada de comandos imperativos soltos. |
| 2 | **Versionado e imutável** | Todo estado fica no Git. Para mudar algo, crio um novo commit; nunca altero um que já existe. |
| 3 | **Pull automático** | Um agente busca o código do Git sozinho e aplica no ambiente. Ninguém "empurra" o deploy. |
| 4 | **Reconciliação contínua** | O agente compara sem parar o ambiente real com o Git. Se alguém mexer à mão (ex.: `kubectl edit`), ele desfaz e volta ao estado do repositório. |

---

## Como funciona

```
Dev → commit / pull request → Repositório Git (estado desejado)
                                      │
                              agente GitOps (Argo CD)
                              roda DENTRO do cluster
                                      │  compara e aplica
                                      ▼
                              Cluster Kubernetes (estado real)
```

Alguém alterou o cluster manualmente? O agente percebe a diferença e **volta ao que está no Git**.

---

## Benefícios

- **Fonte única de verdade:** o que está no Git é o que está rodando.
- **Segurança:** as credenciais do cluster ficam dentro dele. Não ficam espalhadas em pipelines ou no meu terminal.
- **Consistência:** mudanças manuais não previstas são desfeitas automaticamente.
- **Boas práticas prontas:** pull request, branches, GitFlow e GitHub Flow, com mais maturidade na entrega.
- **Auditoria e rastreabilidade:** o histórico de commits mostra o que mudou e quem mudou, e há fluxo de aprovação.
- **Recuperação rápida de desastres:** se o cluster cair, crio outro e aponto para o repositório. Tudo volta.

---

## Resumo em 3 linhas

1. **Git guarda** o estado desejado.
2. **Um agente aplica** esse estado no ambiente.
3. **O agente vigia** o ambiente e corrige qualquer desvio.
