# ☸️ Monolito no Amazon EKS (Kubernetes)

> Empacotar o monolito em **uma imagem de container** e executá-lo no **Kubernetes gerenciado da AWS (EKS)** como um **Deployment** com várias réplicas, exposto por um **Ingress** que cria um **ALB**. Faz sentido principalmente quando a empresa **já tem uma plataforma Kubernetes**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito no EKS](arquitetura.svg)

---

## 1. Como funciona

### Divisão de responsabilidades

```mermaid
flowchart TB
    subgraph AWS["Gerenciado pela AWS"]
        CP["Control plane<br/>(API server, etcd, scheduler)"]
    end
    subgraph VOCE["Gerenciado por você"]
        subgraph NODES["Data plane: nós (EC2 Managed Node Group / Karpenter / Fargate)"]
            P1[Pod monolito]
            P2[Pod monolito]
            P3[Pod monolito]
        end
        ADD["Add-ons: AWS LB Controller, metrics-server,<br/>External Secrets, CloudWatch/Prometheus"]
        MAN["Manifests: Deployment, Service, Ingress, HPA, PDB"]
    end
    CP --> NODES
```

### Objetos Kubernetes usados

| Objeto | Para que serve no monolito |
|---|---|
| **Deployment** | Declara "quero 3 réplicas da imagem `app:1.8.0`" e faz *rolling update* |
| **Pod** | Instância em execução do container (efêmera) |
| **Service (ClusterIP)** | IP/DNS interno estável que balanceia entre os Pods |
| **Ingress** | Regra HTTP externa; o **AWS Load Balancer Controller** transforma em um **ALB** |
| **HPA** | Escala o número de Pods por CPU, memória ou métricas customizadas |
| **PodDisruptionBudget** | Garante réplicas mínimas durante manutenção de nós |
| **ConfigMap / Secret** | Configuração e segredos (de preferência sincronizados do Secrets Manager) |
| **ServiceAccount + IRSA / Pod Identity** | Dá ao Pod uma IAM Role (acesso a S3, SQS…) sem chaves |

### Fluxo de uma requisição

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuário
    participant A as ALB (Ingress)
    participant P as Pod (IP na VPC)
    participant D as RDS
    U->>A: HTTPS api.empresa.com
    Note over A: target-type: ip → o ALB<br/>envia direto ao IP do Pod
    A->>P: HTTP :8080
    P->>D: SQL
    D-->>P: resultado
    P-->>U: 200 OK (via ALB)
```

> Com o **VPC CNI**, cada Pod recebe um IP da VPC; o ALB envia tráfego **direto ao Pod** (`target-type: ip`), sem passar pelo `kube-proxy`.

---

## 2. Como fazer — passo a passo

### Passo 1 — Containerizar o monolito

```dockerfile
# Dockerfile (exemplo Java/Spring) — multi-stage
FROM eclipse-temurin:21-jdk AS build
WORKDIR /src
COPY . .
RUN ./mvnw -B -q package -DskipTests

FROM eclipse-temurin:21-jre
RUN useradd --system --uid 10001 app
WORKDIR /app
COPY --from=build /src/target/app.jar app.jar
USER 10001
EXPOSE 8080
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "app.jar"]
```

```bash
aws ecr create-repository --repository-name monolito --image-scanning-configuration scanOnPush=true
docker build -t monolito:1.8.0 .
docker tag monolito:1.8.0 123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:1.8.0
aws ecr get-login-password | docker login --username AWS --password-stdin 123456789012.dkr.ecr.sa-east-1.amazonaws.com
docker push 123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:1.8.0
```

### Passo 2 — Criar o cluster

```yaml
# cluster.yaml (eksctl)
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig
metadata:
  name: prod
  region: sa-east-1
  version: "1.33"
iam:
  withOIDC: true
managedNodeGroups:
  - name: general
    instanceTypes: ["m7g.large"]
    minSize: 2
    desiredCapacity: 3
    maxSize: 6
    privateNetworking: true
addons:
  - name: vpc-cni
  - name: coredns
  - name: kube-proxy
  - name: eks-pod-identity-agent
```

```bash
eksctl create cluster -f cluster.yaml
# AWS Load Balancer Controller (cria ALBs a partir de Ingress)
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system --set clusterName=prod --set serviceAccount.name=aws-load-balancer-controller
# metrics-server (necessário para o HPA)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

> Em produção, prefira criar o cluster com **Terraform** (`terraform-aws-modules/eks/aws`) e considerar **Karpenter** para provisionar nós sob demanda ou **EKS Auto Mode**, que gerencia nós e add-ons por você.

### Passo 3 — Manifests da aplicação

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: monolito
  namespace: monolito
spec:
  replicas: 3
  strategy:
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }   # nunca fica abaixo de 3
  selector: { matchLabels: { app: monolito } }
  template:
    metadata: { labels: { app: monolito } }
    spec:
      serviceAccountName: monolito
      topologySpreadConstraints:                           # espalha entre AZs
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector: { matchLabels: { app: monolito } }
      terminationGracePeriodSeconds: 40
      containers:
        - name: app
          image: 123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:1.8.0
          ports: [{ containerPort: 8080 }]
          envFrom: [{ secretRef: { name: monolito-env } }]
          resources:
            requests: { cpu: "500m", memory: "1Gi" }
            limits:   { memory: "1Gi" }
          readinessProbe: { httpGet: { path: /ready, port: 8080 }, periodSeconds: 5 }
          livenessProbe:  { httpGet: { path: /health, port: 8080 }, initialDelaySeconds: 30 }
          lifecycle:
            preStop: { exec: { command: ["sleep", "10"] } }  # dá tempo do ALB desregistrar
---
apiVersion: v1
kind: Service
metadata: { name: monolito, namespace: monolito }
spec:
  selector: { app: monolito }
  ports: [{ port: 80, targetPort: 8080 }]
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: monolito
  namespace: monolito
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/listen-ports: '[{"HTTPS":443}]'
    alb.ingress.kubernetes.io/certificate-arn: arn:aws:acm:sa-east-1:123456789012:certificate/abc
    alb.ingress.kubernetes.io/healthcheck-path: /ready
spec:
  ingressClassName: alb
  rules:
    - host: api.empresa.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend: { service: { name: monolito, port: { number: 80 } } }
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: { name: monolito, namespace: monolito }
spec:
  scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: monolito }
  minReplicas: 3
  maxReplicas: 12
  metrics:
    - type: Resource
      resource: { name: cpu, target: { type: Utilization, averageUtilization: 65 } }
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: { name: monolito, namespace: monolito }
spec:
  minAvailable: 2
  selector: { matchLabels: { app: monolito } }
```

### Passo 4 — Segredos

Use o **External Secrets Operator** para sincronizar do Secrets Manager:

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata: { name: monolito-env, namespace: monolito }
spec:
  refreshInterval: 1h
  secretStoreRef: { kind: ClusterSecretStore, name: aws-secrets-manager }
  target: { name: monolito-env }
  dataFrom:
    - extract: { key: prod/monolito }
```

### Passo 5 — Migrações de banco

Rode como **Job** antes do rollout (hook `pre-upgrade` do Helm, ou *PreSync* do Argo CD):

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: monolito-migrate-1-8-0
  annotations: { argocd.argoproj.io/hook: PreSync }
spec:
  backoffLimit: 1
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: 123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:1.8.0
          args: ["--migrate-only"]
          envFrom: [{ secretRef: { name: monolito-env } }]
```

### Passo 6 — Pipeline (CI push + GitOps)

```mermaid
flowchart LR
    A[git push app] --> B[CI: testes + build]
    B --> C[docker push ECR<br/>tag = git sha]
    C --> D[CI abre PR/commit no<br/>repo de manifests:<br/>image: app:sha]
    D --> E[Argo CD detecta mudança]
    E --> F[PreSync: Job de migração]
    F --> G[Rolling update do Deployment]
    G --> H{readiness ok?}
    H -->|sim| I[✅ Synced/Healthy]
    H -->|não| J[Rollout trava;<br/>git revert = rollback]
```

Sem GitOps, o equivalente simples é:

```bash
kubectl -n monolito set image deploy/monolito app=123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:${GIT_SHA}
kubectl -n monolito rollout status deploy/monolito --timeout=5m || kubectl -n monolito rollout undo deploy/monolito
```

---

## 3. Estratégias de atualização

| Estratégia | Ferramenta | Comentário |
|---|---|---|
| **Rolling update** | Nativo do Deployment | `maxSurge`/`maxUnavailable`; readiness probe é essencial |
| **Blue/Green** | Argo Rollouts, ou dois Deployments + troca do Service | Rollback instantâneo |
| **Canary** | Argo Rollouts / Flagger + pesos no ALB | Promove por métrica (erro, latência) |
| **Rollback** | `kubectl rollout undo` ou `git revert` (GitOps) | Segundos |

## 4. Observabilidade

- **Logs:** Fluent Bit (DaemonSet) → CloudWatch Logs ou Loki.
- **Métricas:** Container Insights ou Prometheus (kube-prometheus-stack / Amazon Managed Prometheus) + Grafana.
- **Tracing:** OpenTelemetry Collector → X-Ray/Tempo.
- **Painéis mínimos:** réplicas prontas vs desejadas, reinícios de Pod, *throttling* de CPU, OOMKilled, latência p95 e 5xx no ALB.

## 5. Checklist de produção

- [ ] `requests`/`limits` definidos (sem eles o HPA e o scheduler não funcionam bem)
- [ ] readiness ≠ liveness; `preStop` + `terminationGracePeriodSeconds` para *graceful shutdown*
- [ ] PDB + `topologySpreadConstraints` por AZ
- [ ] Imagem com usuário não-root, scan de vulnerabilidades no ECR
- [ ] IRSA/Pod Identity — nenhuma chave AWS em Secret
- [ ] NetworkPolicies limitando quem fala com quem
- [ ] Upgrades de versão do EKS planejados (cada versão tem ~14 meses de suporte padrão)
- [ ] Backup dos manifests = Git (GitOps); backup do banco à parte

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| 502 durante deploy | Pod encerrado antes do ALB desregistrar | `preStop sleep` + *deregistration delay* menor |
| Pods `Pending` | Falta de capacidade nos nós | Cluster Autoscaler/Karpenter; revisar `requests` |
| `OOMKilled` | Limite de memória baixo / heap mal configurado | Ajustar `limits` e `MaxRAMPercentage` |
| `CrashLoopBackOff` | App falha no start (config/segredo) | `kubectl logs --previous`, conferir Secret |
| Subnet sem IPs | VPC CNI consome muitos IPs | Prefix delegation ou subnets maiores |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
