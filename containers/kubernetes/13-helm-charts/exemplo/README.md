# Projeto de exemplo — chart `web-app`

Chart real e funcional (validado com `helm lint --strict` e `helm template` nos três ambientes) que serve de laboratório para entender **como o Helm gera e aplica objetos no Kubernetes**.

```text
exemplo/
├── web-app/                  ← O CHART
│   ├── Chart.yaml            ← identidade e versões
│   ├── values.yaml           ← defaults seguros e documentados
│   ├── values.schema.json    ← validação dos values
│   ├── .helmignore
│   └── templates/
│       ├── _helpers.tpl      ← nomes e labels reutilizáveis
│       ├── deployment.yaml   ← Pods da aplicação
│       ├── service.yaml      ← endpoint estável (ClusterIP)
│       ├── serviceaccount.yaml
│       ├── configmap.yaml    ← variáveis de ambiente não sensíveis
│       ├── ingress.yaml      ← (opcional) acesso externo
│       ├── hpa.yaml          ← (opcional) autoscaling por CPU
│       ├── keda-scaledobject.yaml ← (opcional) autoscaling por eventos (módulo 14)
│       ├── pdb.yaml          ← (opcional) PodDisruptionBudget
│       ├── NOTES.txt         ← mensagem pós-instalação
│       └── tests/test-connection.yaml  ← helm test
└── envs/                     ← valores POR AMBIENTE
    ├── values-dev.yaml
    ├── values-hml.yaml
    ├── values-prod.yaml
    └── values-keda-cron.yaml ← camada extra: troca HPA por KEDA (módulo 14)
```

## Índice

1. [O que a aplicação faz](#1-o-que-a-aplicação-faz)
2. [Como tudo se encaixa](#2-como-tudo-se-encaixa)
3. [Passo a passo prático](#3-passo-a-passo-prático)
4. [Experimentos para entender o Helm](#4-experimentos-para-entender-o-helm)
5. [Comparando os ambientes](#5-comparando-os-ambientes)
6. [Limpeza](#6-limpeza)

---

# 1. O que a aplicação faz

Um servidor web `nginx` (imagem `nginxinc/nginx-unprivileged`, roda sem root na porta 8080). O foco **não** é a aplicação, e sim tudo que o chart constrói ao redor dela: Service, Ingress, configuração, autoscaling, disponibilidade e segurança.

# 2. Como tudo se encaixa

## 2.1 Do chart ao cluster

```mermaid
flowchart TB
    subgraph ENTRADA["O que VOCÊ fornece"]
        direction LR
        CH["Chart web-app<br/>(templates + values.yaml)"]
        EV["envs/values-prod.yaml"]
        SET["--set image.tag=…<br/>(opcional, da pipeline)"]
    end

    ENTRADA --> HELM["helm upgrade --install<br/>(no seu terminal / CI)"]

    HELM --> R1["① Mescla values<br/>defaults < values-prod < --set"]
    R1 --> R2["② Valida com values.schema.json"]
    R2 --> R3["③ Renderiza templates → YAML"]
    R3 --> API["④ kube-apiserver<br/>(aplica os objetos)"]

    subgraph CLUSTER["Namespace prod"]
        SA["ServiceAccount"]
        CM["ConfigMap"]
        DEP["Deployment"]
        RS["ReplicaSet"]
        POD["Pods (3-10)"]
        SVC["Service"]
        ING["Ingress"]
        HPA["HPA"]
        PDB["PDB"]
        REL["Secret sh.helm.release.v1.web-app.v1<br/>(estado do release)"]
    end

    API --> SA & CM & DEP & SVC & ING & HPA & PDB & REL
    DEP --> RS --> POD
    CM -- "envFrom" --> POD
    SA -- "serviceAccountName" --> POD
    SVC -- "selector = labels dos pods" --> POD
    ING -- "backend" --> SVC
    HPA -- "ajusta replicas" --> DEP
    PDB -- "limita evictions" --> POD
```

## 2.2 Caminho de uma requisição

```mermaid
flowchart LR
    U["Usuário"] --> DNS["web-app.example.com"]
    DNS --> IC["Ingress Controller<br/>(nginx-ingress)"]
    IC -- "regra do objeto Ingress" --> S["Service web-app<br/>:80"]
    S -- "balanceia entre pods Ready<br/>(selector)" --> P1["Pod :8080"] & P2["Pod :8080"] & P3["Pod :8080"]
```

A `readinessProbe` decide quais pods entram no balanceamento do Service: durante um rolling update o tráfego só chega em pods novos quando estiverem prontos.

## 2.3 Por que as labels importam (o "fio" que liga tudo)

O helper `web-app.selectorLabels` gera as mesmas duas labels em todos os lugares:

```text
app.kubernetes.io/name:     web-app
app.kubernetes.io/instance: <nome do release>
```

| Objeto | Usa as labels como… |
|--------|---------------------|
| Deployment | `spec.selector.matchLabels` (quais pods são dele) |
| Pod template | `metadata.labels` (identidade dos pods) |
| Service | `spec.selector` (para quais pods enviar tráfego) |
| PDB | `spec.selector` (quais pods proteger) |
| topologySpread | `labelSelector` (quais pods espalhar) |

Como todos nascem do **mesmo helper**, nunca divergem. Esse é o principal valor do `_helpers.tpl`.

## 2.4 Recursos opcionais: o mesmo chart, ambientes diferentes

```mermaid
flowchart LR
    V["values do ambiente"] --> Q1{"ingress.enabled?"} -- "true" --> I["Ingress"]
    V --> Q2{"autoscaling.enabled?"} -- "true" --> H["HPA<br/>(e Deployment SEM replicas)"]
    V --> Q3{"keda.enabled?"} -- "true" --> K["ScaledObject"]
    V --> Q4{"pdb.enabled?"} -- "true" --> P["PodDisruptionBudget"]
    V --> Q5{"config não vazio?"} -- "true" --> C["ConfigMap + checksum no Pod"]
    V --> Q6{"existingSecret?"} -- "informado" --> S["envFrom → secretRef"]
```

# 3. Passo a passo prático

Pré-requisitos: um cluster local ([kind](https://kind.sigs.k8s.io/): `kind create cluster`, ou minikube) e Helm instalado.

Todos os comandos a partir de `13-helm-charts/exemplo/`.

## 3.1 Inspecionar sem instalar nada

```bash
helm lint web-app --strict -f envs/values-dev.yaml     # 1 chart linted, 0 failed
helm template web-app web-app -f envs/values-dev.yaml  # veja o YAML que seria aplicado
helm template web-app web-app -f envs/values-dev.yaml -s templates/deployment.yaml
```

> `helm template` não precisa de cluster. É a melhor forma de **ver** o que os templates produzem.

## 3.2 Instalar em "dev"

```bash
helm upgrade --install web-app web-app \
  -n dev --create-namespace \
  -f envs/values-dev.yaml --wait

helm list -n dev
kubectl -n dev get deploy,rs,pods,svc,cm,sa,ingress
kubectl -n dev get secret -l owner=helm        # o estado do release
```

O Ingress será criado mas ficará sem endereço se não houver Ingress Controller instalado; para o estudo, use o port-forward:

```bash
kubectl -n dev port-forward svc/web-app 8080:80
curl -I http://localhost:8080          # HTTP/1.1 200 OK
```

## 3.3 Rodar o teste do chart

```bash
helm test web-app -n dev --logs        # cria o Pod de teste, que faz wget no Service
```

## 3.4 Ver os "values" e o manifesto que o Helm guardou

```bash
helm get values   web-app -n dev        # só o que você informou (-f)
helm get values   web-app -n dev --all  # defaults + seus values
helm get manifest web-app -n dev        # exatamente o que foi aplicado
```

# 4. Experimentos para entender o Helm

## 4.1 Upgrade e a revisão do release

```bash
helm upgrade web-app web-app -n dev -f envs/values-dev.yaml --set replicaCount=3 --wait
helm history web-app -n dev                 # revisões 1 e 2
kubectl -n dev get pods                     # 3 pods
```

## 4.2 Rollback

```bash
helm rollback web-app 1 -n dev --wait
helm history web-app -n dev                 # revisão 3 = cópia da 1
kubectl -n dev get pods                     # volta a 1 pod
```

## 4.3 O checksum do ConfigMap reinicia os Pods

```bash
kubectl -n dev get pods                                  # anote os nomes
helm upgrade web-app web-app -n dev -f envs/values-dev.yaml --set config.LOG_LEVEL=error --wait
kubectl -n dev get pods                                  # nomes novos: rolling update!
kubectl -n dev get deploy web-app -o jsonpath='{.spec.template.metadata.annotations}'
```

Sem o `checksum/config` o ConfigMap mudaria e os Pods continuariam com o valor antigo.

## 4.4 O schema protege você

```bash
helm template x web-app --set service.type=Foo         # erro ANTES de tocar no cluster
helm template x web-app --set autoscaling.enabled=true --set keda.enabled=true   # erro: mutuamente exclusivos
```

## 4.5 O Helm é só quem gera o YAML

```bash
helm template web-app web-app -f envs/values-dev.yaml | kubectl -n dev apply -f -
```

Funciona igual a `helm install` do ponto de vista dos objetos, mas **sem histórico, rollback ou release**. É a diferença que o Helm acrescenta.

## 4.6 Autoscaling (HPA)

Requer o `metrics-server` no cluster (kind: `kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml` e ajustar `--kubelet-insecure-tls`).

```bash
helm upgrade --install web-app web-app -n hml --create-namespace -f envs/values-hml.yaml --wait
kubectl -n hml get hpa                       # e note: o Deployment NÃO tem spec.replicas fixo
kubectl -n hml get deploy web-app -o jsonpath='{.spec.replicas}'
```

## 4.7 KEDA (opcional, depois do módulo 14)

Com o KEDA instalado, troque HPA por `ScaledObject`:

```bash
helm upgrade --install web-app web-app -n hml -f envs/values-hml.yaml \
  -f envs/values-keda-cron.yaml
kubectl -n hml get scaledobject,hpa          # o KEDA cria um HPA "keda-hpa-web-app"
```

# 5. Comparando os ambientes

```bash
for e in dev hml prod; do
  echo "== $e"; helm template web-app web-app -f envs/values-$e.yaml | grep -E '^kind:' | sort | uniq -c
done
```

Resultado esperado (resumo):

| Recurso | dev | hml | prod |
|---------|:---:|:---:|:----:|
| Deployment, Service, ServiceAccount, ConfigMap | ✅ | ✅ | ✅ |
| Ingress | ✅ | ✅ (TLS) | ✅ (TLS + redirect) |
| HPA | ❌ | ✅ (2-3) | ✅ (3-10) |
| PodDisruptionBudget | ❌ | ✅ | ✅ (min 2) |
| Secret externo (`existingSecret`) | ❌ | ❌ | ✅ |
| startupProbe + topologySpread | ❌ | ❌ | ✅ |

Compare dois ambientes lado a lado:

```bash
diff <(helm template web-app web-app -f envs/values-dev.yaml) \
     <(helm template web-app web-app -f envs/values-prod.yaml)
```

> **Para rodar `values-prod.yaml` em um cluster de estudo**: o Secret `web-app-prod-secrets` precisa existir antes (`kubectl -n prod create secret generic web-app-prod-secrets --from-literal=API_KEY=teste`) e o cluster precisa de nós/recursos para 3 réplicas.

# 6. Limpeza

```bash
helm uninstall web-app -n dev
helm uninstall web-app -n hml
kubectl delete namespace dev hml
```
