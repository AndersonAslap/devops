# 03 — Instalação do KEDA

## Índice

1. [Pré-requisitos](#1-pré-requisitos)
2. [Instalação com Helm](#2-instalação-com-helm)
3. [Verificação](#3-verificação)
4. [Configuração para produção (values)](#4-configuração-para-produção-values)
5. [Atualização](#5-atualização)
6. [Remoção](#6-remoção)
7. [Instalação via GitOps](#7-instalação-via-gitops)

---

# 1. Pré-requisitos

- Cluster Kubernetes em versão suportada pela versão do KEDA. **Confira a matriz de compatibilidade** em [keda.sh/docs](https://keda.sh/docs/) antes de escolher a versão.
- Helm 3 e permissão de administrador (o KEDA instala CRDs, `APIService` e ClusterRoles).
- Não ter outro adaptador de **métricas externas** instalado: só um provedor de `external.metrics.k8s.io` por cluster (conflito com outro adapter, como o `prometheus-adapter` configurado para métricas externas).

# 2. Instalação com Helm

```bash
helm repo add kedacore https://kedacore.github.io/charts
helm repo update

helm search repo kedacore/keda --versions | head      # escolha e FIXE uma versão

helm install keda kedacore/keda \
  --namespace keda --create-namespace \
  --version <VERSÃO> \
  --wait
```

Boa prática: instale o KEDA **uma vez por cluster**, em namespace próprio (`keda`), e gerencie via values versionados (seção 4).

# 3. Verificação

```bash
kubectl -n keda get pods
# keda-admission-webhooks-…            1/1  Running
# keda-operator-…                      1/1  Running
# keda-operator-metrics-apiserver-…    1/1  Running

kubectl get crd | grep keda.sh
# scaledjobs.keda.sh, scaledobjects.keda.sh, triggerauthentications.keda.sh,
# clustertriggerauthentications.keda.sh, ...

kubectl get apiservice v1beta1.external.metrics.k8s.io
# AVAILABLE deve ser True

kubectl -n keda logs deploy/keda-operator --tail=20
```

Se o `APIService` não estiver `Available`, o HPA não consegue ler métricas (veja troubleshooting em [05](05-boas-praticas.md#8-troubleshooting)).

Teste rápido com o demo sem dependências: [`exemplo/`](exemplo/README.md).

# 4. Configuração para produção (values)

Arquivo [`exemplo/keda-values-prod.yaml`](exemplo/keda-values-prod.yaml):

```yaml
operator:
  replicaCount: 2                  # alta disponibilidade (ativo/standby via leader election)

resources:
  operator:
    requests: { cpu: 100m, memory: 128Mi }
    limits:   { memory: 1Gi }
  metricServer:
    requests: { cpu: 100m, memory: 128Mi }
    limits:   { memory: 1Gi }
  webhooks:
    requests: { cpu: 50m, memory: 64Mi }
    limits:   { memory: 256Mi }

podDisruptionBudget:
  operator:
    minAvailable: 1

prometheus:
  operator:
    enabled: true                  # expõe métricas do operator
    serviceMonitor:
      enabled: true                # se usar prometheus-operator
  metricServer:
    enabled: true
    serviceMonitor:
      enabled: true

podSecurityContext:
  operator:
    runAsNonRoot: true
```

```bash
helm upgrade --install keda kedacore/keda -n keda \
  --version <VERSÃO> -f keda-values-prod.yaml --atomic
```

> Os nomes exatos de chaves variam entre versões do chart. Confira sempre com `helm show values kedacore/keda --version <VERSÃO>`.

Outras configurações relevantes:

| Configuração | Para quê |
|--------------|----------|
| `nodeSelector` / `tolerations` | Rodar o KEDA em nós de infraestrutura/estáveis (não em nós spot) |
| `priorityClassName` | Garantir que o KEDA não seja despejado antes das aplicações |
| `networkPolicy` | Restringir tráfego do operator |
| `logging.operator.level` | `info` em prod; `debug` só para investigar |
| `clusterName`, `env` | Metadados/proxy corporativo |

# 5. Atualização

```bash
helm repo update
helm show values kedacore/keda --version <NOVA> > novos-values.yaml     # compare com o atual
helm diff upgrade keda kedacore/keda -n keda --version <NOVA> -f keda-values-prod.yaml
helm upgrade keda kedacore/keda -n keda --version <NOVA> -f keda-values-prod.yaml --atomic
```

- **Leia as release notes e *breaking changes*** (campos depreciados são removidos entre versões).
- **CRDs**: o Helm **não atualiza CRDs** da pasta `crds/` em upgrades. A documentação do KEDA indica aplicar os CRDs da nova versão manualmente (ou usar a flag/mecanismo do chart da sua versão) **antes** de `helm upgrade`. Consulte as instruções da versão alvo.
- Atualize **um minor por vez**, primeiro em hml.
- Os `ScaledObject` existentes continuam funcionando durante o upgrade; a escala pausa apenas brevemente quando o operator reinicia (HA com 2 réplicas minimiza isso).

# 6. Remoção

Ordem importa; senão sobram `ScaledObject` órfãos e finalizers que travam a exclusão:

```bash
kubectl delete scaledobject,scaledjob -A --all      # 1. remova os objetos do KEDA primeiro
helm uninstall keda -n keda                         # 2. desinstale
kubectl delete crd $(kubectl get crd -o name | grep keda.sh)   # 3. CRDs não são removidos pelo Helm
```

Ao remover um `ScaledObject`, o KEDA apaga o HPA que criou. Se `advanced.restoreToOriginalReplicaCount: true`, o Deployment volta ao nº de réplicas que tinha antes do KEDA (senão fica onde estiver).

# 7. Instalação via GitOps

Argo CD (Application apontando o chart do KEDA):

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata: { name: keda, namespace: argocd }
spec:
  project: default
  source:
    repoURL: https://kedacore.github.io/charts
    chart: keda
    targetRevision: <VERSÃO>
    helm:
      valueFiles: [ $values/infra/keda/values-prod.yaml ]
  destination: { server: https://kubernetes.default.svc, namespace: keda }
  syncPolicy:
    automated: { prune: true, selfHeal: true }
    syncOptions: [ CreateNamespace=true, ServerSideApply=true ]   # CRDs grandes
```

Use **sync wave** para o KEDA subir **antes** das aplicações que criam `ScaledObject` (senão o CRD ainda não existe: `no matches for kind "ScaledObject"`).

Próximo: [04 — Usando ScaledObject e ScaledJob](04-usando-scaledobject-scaledjob.md)
