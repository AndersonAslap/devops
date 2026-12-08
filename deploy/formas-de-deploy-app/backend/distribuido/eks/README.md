# ☸️ Sistema Distribuído no Amazon EKS

> Cada papel vira um **objeto Kubernetes**: a API é um **Deployment** com HPA e Ingress; os workers são outro **Deployment** escalado pelo **KEDA** com base no tamanho da fila **SQS** (inclusive **até zero**); as tarefas agendadas são **CronJobs**. Os serviços de estado (SQS, ElastiCache, RDS) ficam **fora do cluster**, gerenciados pela AWS. **Karpenter** cria e remove nós conforme a demanda.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída no EKS](arquitetura.svg)

---

## 1. Como funciona

### Papéis → objetos Kubernetes

| Papel | Objeto | Escala |
|---|---|---|
| API | `Deployment` + `Service` + `Ingress` (ALB) | `HorizontalPodAutoscaler` (CPU / req) |
| Worker | `Deployment` (sem Service) | **KEDA `ScaledObject`** (mensagens no SQS) — pode ir a 0 |
| Job agendado | `CronJob` (`concurrencyPolicy: Forbid`) | 1 execução por agenda |
| Job pontual (migração, reprocessamento) | `Job` | — |
| Nós | Karpenter `NodePool` (On-Demand para API, Spot para workers) | Por Pods pendentes |

### Como KEDA + Karpenter escalam juntos

```mermaid
sequenceDiagram
    participant Q as SQS (fila)
    participant K as KEDA
    participant H as HPA (gerado pelo KEDA)
    participant S as Scheduler K8s
    participant KP as Karpenter
    participant N as Novo nó (Spot)
    Q->>K: 1.200 mensagens visíveis
    K->>H: métrica externa = 1200 (alvo: 20 por Pod)
    H->>H: réplicas desejadas = 60
    H->>S: cria 58 Pods worker
    S-->>KP: 40 Pods Pending (sem espaço)
    KP->>N: lança instâncias Spot adequadas (~60 s)
    N-->>S: nós Ready → Pods agendados
    Note over Q,N: Fila esvazia → KEDA reduz réplicas → Karpenter consolida e remove nós
```

---

## 2. Como fazer — passo a passo

> Cluster, ECR, AWS Load Balancer Controller e manifests da API seguem o [monolito no EKS](../../monolito/eks/README.md). Abaixo, o que é específico do distribuído.

### Passo 1 — Instalar KEDA e Karpenter

```bash
helm repo add kedacore https://kedacore.github.io/charts
helm install keda kedacore/keda -n keda --create-namespace

# Karpenter (resumo — siga o guia oficial para IAM/SQS de interrupção)
helm install karpenter oci://public.ecr.aws/karpenter/karpenter -n kube-system \
  --set settings.clusterName=prod \
  --set settings.interruptionQueue=prod-karpenter
```

### Passo 2 — NodePools: API em On-Demand, workers em Spot

```yaml
apiVersion: karpenter.sh/v1
kind: NodePool
metadata: { name: workers-spot }
spec:
  template:
    metadata: { labels: { workload: worker } }
    spec:
      nodeClassRef: { group: karpenter.k8s.aws, kind: EC2NodeClass, name: default }
      requirements:
        - { key: karpenter.sh/capacity-type, operator: In, values: ["spot"] }
        - { key: kubernetes.io/arch, operator: In, values: ["arm64"] }
        - { key: karpenter.k8s.aws/instance-category, operator: In, values: ["c", "m"] }
      taints:
        - { key: workload, value: worker, effect: NoSchedule }
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 2m
  limits: { cpu: "200" }
```

### Passo 3 — Permissões AWS por ServiceAccount (Pod Identity)

```bash
aws eks create-pod-identity-association --cluster-name prod --namespace app \
  --service-account worker --role-arn arn:aws:iam::123456789012:role/app-worker
```

A role `app-worker` tem `sqs:ReceiveMessage`, `sqs:DeleteMessage`, `sqs:ChangeMessageVisibility` na fila `jobs` e `s3:PutObject` no bucket de saída. A da API tem apenas `sqs:SendMessage`.

### Passo 4 — Deployment dos workers + KEDA

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: worker, namespace: app }
spec:
  replicas: 0                              # KEDA controla
  selector: { matchLabels: { app: worker } }
  template:
    metadata: { labels: { app: worker } }
    spec:
      serviceAccountName: worker
      terminationGracePeriodSeconds: 330   # > tempo máximo de 1 mensagem
      tolerations: [{ key: workload, value: worker, effect: NoSchedule }]
      nodeSelector: { workload: worker }
      containers:
        - name: worker
          image: 123456789012.dkr.ecr.sa-east-1.amazonaws.com/app:abc123
          args: ["worker", "--concurrency=4"]
          envFrom: [{ secretRef: { name: app-env } }]
          resources:
            requests: { cpu: "500m", memory: "512Mi" }
            limits:   { memory: "512Mi" }
---
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata: { name: worker, namespace: app }
spec:
  scaleTargetRef: { name: worker }
  minReplicaCount: 0
  maxReplicaCount: 50
  pollingInterval: 15
  cooldownPeriod: 120
  triggers:
    - type: aws-sqs-queue
      authenticationRef: { name: keda-aws }
      metadata:
        queueURL: https://sqs.sa-east-1.amazonaws.com/123456789012/jobs
        queueLength: "20"                  # mensagens por réplica
        awsRegion: sa-east-1
---
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata: { name: keda-aws, namespace: app }
spec:
  podIdentity: { provider: aws }           # usa a identidade do operador KEDA
```

> Para `podIdentity: aws`, associe ao ServiceAccount do **operador KEDA** uma role com `sqs:GetQueueAttributes` na fila.

### Passo 5 — CronJob para tarefas agendadas

```yaml
apiVersion: batch/v1
kind: CronJob
metadata: { name: fechamento-diario, namespace: app }
spec:
  schedule: "0 3 * * *"
  timeZone: "America/Sao_Paulo"
  concurrencyPolicy: Forbid                # nunca roda duas ao mesmo tempo
  startingDeadlineSeconds: 600
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 5
  jobTemplate:
    spec:
      backoffLimit: 2
      activeDeadlineSeconds: 3600
      template:
        spec:
          restartPolicy: Never
          serviceAccountName: worker
          containers:
            - name: job
              image: 123456789012.dkr.ecr.sa-east-1.amazonaws.com/app:abc123
              args: ["job", "fechamento-diario"]
              envFrom: [{ secretRef: { name: app-env } }]
```

### Passo 6 — Empacotar tudo com Helm

```
charts/app/
├── Chart.yaml
├── values.yaml            # image.tag, réplicas, recursos por papel
└── templates/
    ├── api-deployment.yaml
    ├── api-hpa.yaml
    ├── api-ingress.yaml
    ├── worker-deployment.yaml
    ├── worker-scaledobject.yaml
    ├── cronjobs.yaml      # range sobre .Values.cronjobs
    └── migrate-job.yaml   # hook pre-upgrade
```

```bash
helm upgrade --install app charts/app -n app \
  --set image.tag=${GIT_SHA} --atomic --timeout 10m
```

`--atomic` desfaz o release se algo não ficar saudável.

### Passo 7 — Pipeline

```mermaid
flowchart LR
    A[push] --> B[testes]
    B --> C[1 imagem<br/>app:sha]
    C --> D[Argo CD / helm upgrade]
    D --> E[pre-upgrade: Job migrate]
    E --> F[rolling: worker]
    E --> G[rolling: api]
    F & G --> H[✅ saudável]
```

---

## 3. Desligamento gracioso dos workers

Quando o KEDA reduz réplicas ou o Karpenter remove um nó Spot:

1. Pod recebe `SIGTERM` → worker **para de buscar** mensagens.
2. Termina a mensagem atual e faz `DeleteMessage`.
3. Sai antes de `terminationGracePeriodSeconds`.
4. Se morrer antes, a mensagem **volta à fila** após o *visibility timeout* (por isso: idempotência).

> Interrupção Spot dá **2 minutos** de aviso; jobs mais longos que isso precisam de *checkpoint* ou rodar em On-Demand.

## 4. Observabilidade

- **KEDA** expõe métricas Prometheus (`keda_scaler_metrics_value`) — compare réplicas × mensagens.
- **CloudWatch:** `ApproximateAgeOfOldestMessage` e DLQ.
- **Dashboards:** Pods por papel, Pods `Pending`, nós por *capacity type*, interrupções Spot, falhas de CronJob (`kube_job_status_failed`).

## 5. Checklist de produção

- [ ] Imagem única com *entrypoints* por papel; tag imutável (sha)
- [ ] `requests` realistas (Karpenter dimensiona nós por eles)
- [ ] PDB para a API; workers podem ser interrompidos (sem PDB restritivo)
- [ ] `concurrencyPolicy: Forbid` nos CronJobs
- [ ] Pod Identity/IRSA com permissões separadas para API, worker e KEDA
- [ ] DLQ com alarme e *runbook* de reprocessamento
- [ ] Limites de Karpenter (`limits.cpu`) e `maxReplicaCount` para não estourar o banco

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Workers não sobem do zero | KEDA sem permissão para ler a fila | Role do operador KEDA com `sqs:GetQueueAttributes` |
| Pods `Pending` por minutos | Karpenter sem tipos de instância/Spot disponíveis | Ampliar `requirements` (mais famílias/tamanhos) |
| CronJob não executa | `startingDeadlineSeconds` perdido / fuso | Ajustar `timeZone` e *deadline* |
| Jobs duplicados | Mensagem reapareceu após timeout | Idempotência + *heartbeat* de visibilidade |
| Banco saturado em picos | 50 workers × pool de conexões | Reduzir `maxReplicaCount` ou usar RDS Proxy/PgBouncer |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
