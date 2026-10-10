# 08 — CI/CD e GitOps com Helm

## Índice

1. [Dois modelos de entrega](#1-dois-modelos-de-entrega)
2. [Organização do repositório](#2-organização-do-repositório)
3. [Modelo Push: pipeline com Helm](#3-modelo-push-pipeline-com-helm)
4. [Modelo Pull (GitOps): Argo CD](#4-modelo-pull-gitops-argo-cd)
5. [Modelo Pull (GitOps): Flux](#5-modelo-pull-gitops-flux)
6. [Promoção entre ambientes](#6-promoção-entre-ambientes)
7. [Cuidados específicos com Helm + GitOps](#7-cuidados-específicos-com-helm--gitops)

---

# 1. Dois modelos de entrega

```mermaid
flowchart TB
    subgraph PUSH["PUSH: a pipeline aplica no cluster"]
        direction LR
        P1["Git"] --> P2["CI/CD<br/>(GitHub Actions, GitLab…)"]
        P2 -- "helm upgrade --install<br/>(credencial do cluster na CI)" --> P3["Cluster"]
    end
    subgraph PULL["PULL / GitOps: o cluster se sincroniza com o Git"]
        direction LR
        G1["Git<br/>(chart + values)"] --> G2["Argo CD / Flux<br/>(dentro do cluster)"]
        G2 -- "renderiza e aplica<br/>reconcilia continuamente" --> G3["Cluster"]
        G3 -. "detecta drift" .-> G2
    end
```

| | Push (Helm na CI) | Pull (GitOps) |
|---|---|---|
| Credencial do cluster | Fica na CI (risco) | Fica dentro do cluster |
| Detecção de *drift* (alguém alterou na mão) | Não | **Sim**, reverte/alerta |
| Estado desejado | No pipeline (efêmero) | **No Git** (fonte da verdade) |
| Rollback | `helm rollback` | `git revert` |
| `helm list` mostra releases | Sim | Argo: não (usa `helm template`); Flux: sim |
| Complexidade inicial | Baixa | Maior |

GitOps é o padrão moderno para produção; push com `--atomic` é válido e mais simples para começar.

# 2. Organização do repositório

Duas opções comuns:

**A) Monorepo app + chart + envs** (simples, bom para estudo e times pequenos):

```text
meu-servico/
├── src/
├── Dockerfile
└── deploy/
    ├── chart/                 ← o chart
    └── envs/values-{dev,hml,prod}.yaml
```

**B) Repositório de configuração separado** (recomendado em GitOps/escala): separa o ritmo de mudança do código e o do ambiente, e permite permissões distintas (quem aprova prod).

```text
repo "charts"          → charts versionados e publicados em OCI
repo "gitops-config"   → apps/web-app/{dev,hml,prod}/values.yaml  (só a versão do chart + values)
```

# 3. Modelo Push: pipeline com Helm

Exemplo (GitHub Actions) com validação, deploy em hml e prod com aprovação:

```yaml
name: deploy
on:
  push:
    branches: [main]

env:
  CHART: deploy/chart
  IMAGE_TAG: ${{ github.sha }}

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: azure/setup-helm@v4
      - name: Lint e render de TODOS os ambientes
        run: |
          for env in dev hml prod; do
            helm lint $CHART --strict -f deploy/envs/values-$env.yaml
            helm template web-app $CHART -f deploy/envs/values-$env.yaml --set image.tag=$IMAGE_TAG \
              | kubeconform -strict -ignore-missing-schemas -summary
          done

  deploy-hml:
    needs: validate
    runs-on: ubuntu-latest
    environment: hml                     # environment do GitHub (segredos/aprovação por ambiente)
    steps:
      - uses: actions/checkout@v4
      - uses: azure/setup-helm@v4
      # credencial do cluster via OIDC (sem chave de longa duração) — configure conforme seu provedor
      - name: Deploy
        run: |
          helm upgrade --install web-app $CHART -n hml \
            -f deploy/envs/values-hml.yaml --set image.tag=$IMAGE_TAG \
            --atomic --timeout 5m
          helm test web-app -n hml --logs

  deploy-prod:
    needs: deploy-hml
    runs-on: ubuntu-latest
    environment: production              # configure "required reviewers" = aprovação manual
    steps:
      - uses: actions/checkout@v4
      - uses: azure/setup-helm@v4
      - name: Diff (para auditoria)
        run: helm diff upgrade web-app $CHART -n prod -f deploy/envs/values-prod.yaml --set image.tag=$IMAGE_TAG
      - name: Deploy
        run: |
          helm upgrade --install web-app $CHART -n prod \
            -f deploy/envs/values-prod.yaml --set image.tag=$IMAGE_TAG \
            --atomic --timeout 5m --history-max 15
```

Boas práticas do pipeline:

- **Autenticação sem segredo de longa duração** (OIDC federado com o provedor de nuvem).
- A mesma `IMAGE_TAG` (SHA do commit) é usada em hml e prod: **promoção do mesmo artefato**.
- Credencial de prod somente no *environment* `production` com aprovadores.
- `concurrency:` por ambiente para evitar dois deploys simultâneos no mesmo release (o Helm bloqueia com `another operation is in progress`).

# 4. Modelo Pull (GitOps): Argo CD

O Argo CD observa o Git, **renderiza o chart (`helm template`)** e aplica o resultado.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-prod
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/minha-org/meu-servico.git
    targetRevision: main
    path: deploy/chart
    helm:
      valueFiles:
        - ../envs/values-prod.yaml
      parameters:
        - name: image.tag
          value: "1.27.3-alpine"
  destination:
    server: https://kubernetes.default.svc
    namespace: prod
  syncPolicy:
    automated:
      prune: true          # remove o que saiu do Git
      selfHeal: true       # reverte alterações manuais (drift)
    syncOptions:
      - CreateNamespace=true
```

```mermaid
sequenceDiagram
    participant Dev
    participant Git
    participant Argo as Argo CD
    participant K8s as Cluster
    Dev->>Git: PR: altera values-prod.yaml (tag 1.27.4)
    Git-->>Dev: Revisão + merge
    Argo->>Git: Detecta novo commit (poll/webhook)
    Argo->>Argo: helm template (chart + values)
    Argo->>K8s: Compara desejado × real e aplica o diff
    K8s-->>Argo: Saúde dos recursos
    Argo-->>Dev: Synced / Healthy
```

Chart vindo de registry OCI como fonte: `repoURL: ghcr.io/minha-org/charts`, `chart: web-app`, `targetRevision: 0.4.2`.

# 5. Modelo Pull (GitOps): Flux

O Flux usa o **helm-controller**, executando de fato `helm install/upgrade` (os releases aparecem em `helm list`):

```yaml
apiVersion: source.toolkit.fluxcd.io/v1
kind: HelmRepository
metadata: { name: minha-org, namespace: flux-system }
spec:
  type: oci
  interval: 10m
  url: oci://ghcr.io/minha-org/charts
---
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata: { name: web-app, namespace: prod }
spec:
  interval: 5m
  chart:
    spec:
      chart: web-app
      version: "0.4.x"
      sourceRef: { kind: HelmRepository, name: minha-org, namespace: flux-system }
  values:
    image: { tag: "1.27.3-alpine" }
  valuesFrom:
    - kind: Secret
      name: web-app-prod-values       # values sensíveis fora do Git
  upgrade:
    remediation: { retries: 3 }       # equivalente ao --atomic
```

# 6. Promoção entre ambientes

```mermaid
flowchart LR
    A["CI constrói imagem<br/>app:SHA"] --> B["PR automático altera<br/>values-dev: image.tag=SHA"]
    B --> C["Deploy dev (auto)"]
    C -- "testes OK" --> D["PR altera values-hml"]
    D --> E["Deploy hml (auto)"]
    E -- "aprovação" --> F["PR altera values-prod"]
    F --> G["Deploy prod"]
```

A "promoção" é **um commit que muda a versão** no values do ambiente seguinte. Isso dá histórico, autoria, revisão e rollback (`git revert`) gratuitos. Ferramentas como Argo CD Image Updater, Flux Image Automation e Renovate automatizam o PR.

# 7. Cuidados específicos com Helm + GitOps

| Tema | Cuidado |
|------|---------|
| **`replicas` e autoscaler** | O template omite `replicas` quando há HPA/KEDA; ainda assim, no Argo use `ignoreDifferences` em `/spec/replicas` se algum recurso o definir |
| **Hooks** | Argo converte hooks Helm em seus próprios (`pre-install`→`PreSync`, etc.); `helm.sh/hook-delete-policy` é respeitado de forma parcial. Teste |
| **Helm `lookup`** | Não funciona em renderização offline do Argo (retorna vazio) |
| **`randAlpha`, `now`** | Funções não determinísticas geram *drift* perpétuo; evite em templates |
| **Segredos** | Não pode ir em Git em claro: External Secrets, Sealed Secrets ou SOPS |
| **CRDs** | Use `ServerSideApply=true` para CRDs grandes; considere instalar CRDs em um Application separado |
| **Ordem** | Use *sync waves* (Argo) / `dependsOn` (Flux) para infra antes de apps (ex.: KEDA antes do chart que cria `ScaledObject`) |
| **Rollback** | Reverta no Git; rollback manual no cluster é revertido pelo `selfHeal` |

Próximo: [09 — Boas práticas e troubleshooting](09-boas-praticas-e-troubleshooting.md)
