# Módulo 13 — Helm Charts

Documentação completa de Helm: do conceito até a operação em ambientes **não produtivos** e **produtivos**, com um chart de exemplo funcional e validado (`helm lint --strict` e `helm template` passam em dev, hml e prod).

## Ordem de leitura

| #  | Arquivo | Conteúdo |
|----|---------|----------|
| 01 | [01-fundamentos.md](01-fundamentos.md) | O que é Helm, o problema que resolve, Chart/Release/Repository, arquitetura (Helm 3), como conversa com o Kubernetes |
| 02 | [02-anatomia-do-chart.md](02-anatomia-do-chart.md) | Cada arquivo e pasta de um chart e para que serve, mapeado para o chart de exemplo |
| 03 | [03-templates-e-values.md](03-templates-e-values.md) | Linguagem de templates (Go), objetos built-in, funções, controle de fluxo, helpers, precedência de values |
| 04 | [04-ciclo-de-vida-e-comandos.md](04-ciclo-de-vida-e-comandos.md) | install, upgrade, rollback, uninstall, hooks, tests, como o Helm guarda o estado, 3-way merge |
| 05 | [05-ambiente-nao-produtivo.md](05-ambiente-nao-produtivo.md) | Dev/Hml: velocidade de iteração, configuração, validação local, preview environments |
| 06 | [06-ambiente-produtivo.md](06-ambiente-produtivo.md) | Prod: versão fixa, HA, segurança, segredos, recursos, deploy seguro, rollback, checklist |
| 07 | [07-dependencias-repositorios-e-oci.md](07-dependencias-repositorios-e-oci.md) | Subcharts, repositórios, registries OCI, versionamento, assinatura |
| 08 | [08-cicd-e-gitops.md](08-cicd-e-gitops.md) | Pipeline de promoção entre ambientes, Argo CD e Flux com Helm |
| 09 | [09-boas-praticas-e-troubleshooting.md](09-boas-praticas-e-troubleshooting.md) | Boas práticas, erros comuns e como depurar |
| —  | [exemplo/](exemplo/README.md) | **Projeto de exemplo**: chart `web-app` + values por ambiente + passo a passo para rodar |

> Sugestão: leia 01 → 02, depois rode o [exemplo](exemplo/README.md) para ver a teoria funcionando, e só então siga para 03 em diante.

## Mapa do módulo

```mermaid
flowchart LR
    A["01 Fundamentos"] --> B["02 Anatomia"]
    B --> X["exemplo/ (mão na massa)"]
    B --> C["03 Templates e values"]
    C --> D["04 Ciclo de vida"]
    D --> E["05 Não produtivo"]
    D --> F["06 Produtivo"]
    E --> G["08 CI/CD e GitOps"]
    F --> G
    D --> H["07 Dependências e OCI"]
    G --> I["09 Boas práticas"]
    H --> I
```

## Estrutura de pastas

```text
13-helm-charts/
├── README.md
├── 01-fundamentos.md … 09-boas-praticas-e-troubleshooting.md
└── exemplo/
    ├── README.md              ← passo a passo do projeto
    ├── web-app/               ← O CHART (é isto que se versiona, empacota e publica)
    │   ├── Chart.yaml
    │   ├── values.yaml        ← defaults seguros
    │   ├── values.schema.json ← validação dos values
    │   ├── .helmignore
    │   └── templates/         ← deployment, service, ingress, hpa, pdb, keda, tests…
    └── envs/                  ← values por ambiente (pertencem a quem FAZ O DEPLOY)
        ├── values-dev.yaml
        ├── values-hml.yaml
        └── values-prod.yaml
```

Os módulos seguintes se conectam: o autoscaling por eventos está no [módulo 14 — KEDA](../14-keda/README.md) e o chart de exemplo já tem template opcional de `ScaledObject`.

## Pré-requisitos

- `kubectl` e um cluster (kind, minikube ou Docker Desktop servem para o exemplo).
- Helm 3.14+ ([instalação](https://helm.sh/docs/intro/install/)).
- Conhecimento do [módulo 01](../01-primeiros-passos/resumo.md) (Pod, Deployment, Service) e [02](../02-gerenciamento-de-configuracao) (ConfigMap, Secret).
