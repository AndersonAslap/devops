# ☸️ Microsserviços no Amazon EKS

> O cenário para o qual o Kubernetes foi feito: **dezenas de serviços**, cada um com seu **namespace**, **Deployment**, **Service** (DNS interno automático), **HPA** e **pipeline**. Um **Ingress/Gateway** concentra a entrada; um **service mesh** (Istio, Linkerd ou Cilium) adiciona **mTLS, retries, timeouts e canary** sem mudar código; **Argo CD** aplica o estado desejado de cada serviço a partir do Git; **Prometheus/Grafana/Tempo/Loki** dão observabilidade ponta a ponta.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços no EKS](arquitetura.svg)

---

## 1. Como funciona

### Organização do cluster

```mermaid
flowchart TB
    subgraph Cluster["Cluster EKS"]
        subgraph plat["Namespaces de plataforma"]
            ing[istio-system / gateway]
            argo[argocd]
            mon[monitoring]
            kar[karpenter · keda · external-secrets]
        end
        subgraph users["ns: users (time Identidade)"]
            u1[Deployment users] --> us[Service users]
        end
        subgraph orders["ns: orders (time Pedidos)"]
            o1[Deployment orders] --> os[Service orders]
        end
        subgraph pay["ns: payments (time Pagamentos)"]
            p1[Deployment payments] --> ps[Service payments]
        end
    end
    o1 -->|"http://payments.payments.svc.cluster.local"| ps
```

| Conceito | Para que serve |
|---|---|
| **Namespace por serviço/time** | Isolamento de RBAC, quotas (`ResourceQuota`), NetworkPolicies |
| **Service + DNS** | `payments.payments.svc.cluster.local` — descoberta nativa, sem Consul |
| **Gateway API / Ingress** | Entrada norte-sul (clientes → serviços) |
| **Service mesh** | Tráfego leste-oeste (serviço ↔ serviço): mTLS, retries, timeouts, *traffic split* |
| **Argo CD (ApplicationSet)** | Uma `Application` por serviço, sincronizada do Git |
| **External Secrets + Pod Identity** | Segredos e permissões AWS por serviço |

### Norte-sul × leste-oeste com service mesh

```mermaid
sequenceDiagram
    participant C as Cliente
    participant G as Ingress Gateway (Envoy)
    participant SO as sidecar orders
    participant O as orders
    participant SP as sidecar payments
    participant P as payments
    C->>G: HTTPS /orders
    G->>SO: mTLS
    SO->>O: HTTP local
    O->>SO: GET http://payments/limite
    SO->>SP: mTLS + retry(2) + timeout(1s)
    SP->>P: HTTP local
    P-->>O: 200 (via sidecars)
    Note over SO,SP: métricas, traces e políticas<br/>sem alterar o código
```

> 💡 Meshes modernos oferecem modo **sem sidecar** (Istio *ambient*, Cilium) com menor custo de recursos.

---

## 2. Como fazer — passo a passo

### Passo 1 — Plataforma (uma vez)

```bash
# Cluster + Karpenter + LB Controller: ver monolito/eks e distribuido/eks
helm install argocd argo/argo-cd -n argocd --create-namespace
helm install external-secrets external-secrets/external-secrets -n external-secrets --create-namespace
helm install kube-prometheus-stack prometheus-community/kube-prometheus-stack -n monitoring --create-namespace
istioctl install --set profile=default -y        # ou: helm install linkerd ...
```

### Passo 2 — Estrutura de repositórios (GitOps)

```
platform-gitops/
├── apps/                       # ApplicationSet gera 1 Application por pasta
│   ├── users/
│   │   ├── values-prod.yaml    # image.tag atualizado pelo CI do users
│   │   └── values-staging.yaml
│   ├── orders/
│   └── payments/
└── charts/
    └── microservice/           # chart Helm PADRÃO usado por todos os serviços
        ├── templates/{deployment,service,hpa,pdb,servicemonitor,externalsecret,
        │              networkpolicy,httproute,serviceaccount}.yaml
        └── values.yaml
```

`ApplicationSet`:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata: { name: microsservicos, namespace: argocd }
spec:
  generators:
    - git:
        repoURL: https://github.com/empresa/platform-gitops
        revision: main
        directories: [{ path: apps/* }]
  template:
    metadata: { name: "{{path.basename}}" }
    spec:
      project: default
      source:
        repoURL: https://github.com/empresa/platform-gitops
        path: charts/microservice
        helm:
          valueFiles: ["../../apps/{{path.basename}}/values-prod.yaml"]
      destination:
        server: https://kubernetes.default.svc
        namespace: "{{path.basename}}"
      syncPolicy:
        automated: { prune: true, selfHeal: true }
        syncOptions: [CreateNamespace=true]
```

### Passo 3 — Valores de um serviço

```yaml
# apps/orders/values-prod.yaml
name: orders
image:
  repository: 123456789012.dkr.ecr.sa-east-1.amazonaws.com/orders
  tag: "7f3c2a1"                    # o CI do orders atualiza só esta linha
replicas: { min: 3, max: 20 }
resources:
  requests: { cpu: 250m, memory: 384Mi }
  limits:   { memory: 384Mi }
route:
  hostname: api.empresa.com
  pathPrefix: /orders
awsRoleArn: arn:aws:iam::123456789012:role/orders     # Pod Identity
secrets: [prod/orders/db]
networkPolicy:
  allowFrom: [istio-system]         # só o gateway (e quem mais for listado) acessa
  allowTo: [payments]
```

### Passo 4 — Roteamento de entrada (Gateway API)

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: { name: orders, namespace: orders }
spec:
  parentRefs: [{ name: public-gateway, namespace: istio-system }]
  hostnames: ["api.empresa.com"]
  rules:
    - matches: [{ path: { type: PathPrefix, value: /orders } }]
      backendRefs: [{ name: orders, port: 80 }]
```

### Passo 5 — Resiliência leste-oeste (Istio)

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata: { name: payments, namespace: payments }
spec:
  hosts: [payments.payments.svc.cluster.local]
  http:
    - timeout: 2s
      retries: { attempts: 2, perTryTimeout: 800ms, retryOn: "5xx,reset,connect-failure" }
      route: [{ destination: { host: payments.payments.svc.cluster.local } }]
---
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata: { name: payments, namespace: payments }
spec:
  host: payments.payments.svc.cluster.local
  trafficPolicy:
    outlierDetection:                 # "circuit breaker": ejeta Pods com erro
      consecutive5xxErrors: 5
      interval: 10s
      baseEjectionTime: 30s
---
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata: { name: default, namespace: istio-system }
spec:
  mtls: { mode: STRICT }              # mTLS obrigatório em todo o mesh
```

### Passo 6 — Pipeline por serviço

```mermaid
flowchart LR
    subgraph CI_orders["CI do orders (repo orders)"]
        A[push] --> B[testes unit + contrato]
        B --> C[build imagem<br/>orders:7f3c2a1]
        C --> D[scan + assinatura<br/>cosign]
        D --> E[commit em platform-gitops:<br/>apps/orders/values-prod.yaml]
    end
    E --> F[Argo CD sincroniza<br/>só a app orders]
    F --> G[Argo Rollouts: canary<br/>10% → 50% → 100%<br/>com análise Prometheus]
    G -->|métricas ruins| H[rollback automático]
```

Canary com **Argo Rollouts** (trecho):

```yaml
strategy:
  canary:
    steps:
      - setWeight: 10
      - pause: { duration: 5m }
      - analysis: { templates: [{ templateName: taxa-de-erro }] }
      - setWeight: 50
      - pause: { duration: 10m }
    trafficRouting:
      istio: { virtualService: { name: orders } }
```

### Passo 7 — Eventos

- **Amazon MSK** (Kafka gerenciado) ou **SNS/SQS/EventBridge**, acessados com Pod Identity.
- Outbox por serviço; consumidores idempotentes; escala de consumidores com **KEDA** (*scaler* Kafka/SQS).

---

## 3. Observabilidade

| Sinal | Ferramenta | Dica |
|---|---|---|
| Métricas | Prometheus (kube-prometheus-stack ou Amazon Managed Prometheus) | `ServiceMonitor` no chart padrão |
| Traces | OpenTelemetry → Tempo/X-Ray | Mesh gera spans de rede; SDK gera spans de negócio |
| Logs | Fluent Bit → Loki/CloudWatch | Sempre com `trace_id` |
| SLOs | Sloth/Pyrra + alertas por *burn rate* | Um SLO por serviço |

## 4. Checklist de produção

- [ ] Chart padrão único (probes, recursos, PDB, NetworkPolicy, ServiceMonitor) — serviços só mudam *values*
- [ ] Namespace + RBAC + ResourceQuota por time
- [ ] mTLS STRICT; NetworkPolicies *default deny*
- [ ] Pod Identity por serviço; segredos via External Secrets
- [ ] Canary com análise automática para serviços críticos
- [ ] Imagens assinadas e verificadas (Kyverno/Gatekeeper)
- [ ] Plano de upgrade do cluster e dos add-ons (trimestral)

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Latência extra em todas as chamadas | Sidecars + mTLS | Mesh *ambient*/eBPF; recursos adequados aos proxies |
| `503 UF/URX` no Envoy | Pod sem endpoints prontos / retries esgotados | Readiness, PDB, `outlierDetection` calibrado |
| Serviço não acessa outro | NetworkPolicy/AuthorizationPolicy | Liberar explicitamente no *values* |
| Argo CD "OutOfSync" eterno | Campos mutados por controladores | `ignoreDifferences` para esses campos |
| Cluster "de todos" sem dono | Falta de governança | Time de plataforma + padrões + *golden path* |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
