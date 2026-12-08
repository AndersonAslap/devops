# 📦 Microsserviços em ECS Fargate

> Cada microsserviço é um **ECS Service** com sua **Task Definition**, **repositório ECR**, **IAM Role**, **banco** e **pipeline**. A entrada é um **API Gateway** (auth JWT, throttling) que chega por **VPC Link** a um **ALB interno** com regras por caminho. Entre serviços, o **ECS Service Connect** dá nomes estáveis (`http://payments:8080`), balanceamento, retries e métricas via um proxy Envoy **gerenciado pela AWS**. Eventos de domínio vão para o **EventBridge**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços em ECS Fargate](arquitetura.svg)

---

## 1. Como funciona

### Por serviço

| Recurso | Exemplo para `orders` |
|---|---|
| Repositório ECR | `orders` (scan on push, *lifecycle policy*) |
| Task Definition | `orders:57` — imagem, CPU/memória, segredos, logs |
| Service | `orders` (desired 2–20, circuit breaker, Service Connect) |
| Target group (se público) | `tg-orders` ligado à regra `/orders/*` do ALB interno |
| Task Role | `orders-task` — só a tabela/fila/tópico do `orders` |
| Banco | DynamoDB `orders` ou Aurora próprio |
| Log group | `/ecs/orders` |
| Pipeline | Repositório `orders` → build → deploy só do `orders` |

### ECS Service Connect

```mermaid
flowchart LR
    subgraph NS["Namespace Service Connect: prod.internal"]
        subgraph TO["Task orders"]
            O[orders app] -->|"http://payments:8080"| EO[Envoy gerenciado]
        end
        subgraph TP1["Task payments #1"]
            EP1[Envoy] --> P1[payments app]
        end
        subgraph TP2["Task payments #2"]
            EP2[Envoy] --> P2[payments app]
        end
        EO -->|balanceia + retry + métricas| EP1
        EO --> EP2
    end
```

| Recurso | Service Connect | Cloud Map (DNS puro) | ALB interno |
|---|---|---|---|
| Nome curto (`payments:8080`) | ✅ | `payments.prod.internal` | DNS do ALB |
| Balanceamento | ✅ no cliente (Envoy) | DNS round-robin | ✅ |
| Retries/timeouts/outlier detection | ✅ | ❌ | Parcial |
| Métricas por chamada | ✅ CloudWatch | ❌ | ✅ |
| Custo extra | Recursos do proxy na Task | Baixo | ALB (~US$ 20+/mês) |

### Entrada (norte-sul)

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant G as API Gateway (HTTP API)
    participant V as VPC Link
    participant A as ALB interno
    participant O as orders (Task)
    C->>G: POST /orders (JWT)
    G->>G: valida JWT (Cognito/OIDC) + throttling
    G->>V: integração privada
    V->>A: HTTP
    A->>O: regra /orders/* → tg-orders
    O-->>C: 201 (caminho inverso)
```

---

## 2. Como fazer — passo a passo

### Passo 1 — Namespace e cluster

```bash
aws ecs create-cluster --cluster-name prod \
  --capacity-providers FARGATE FARGATE_SPOT \
  --service-connect-defaults namespace=prod.internal
```

### Passo 2 — Service com Service Connect

```bash
aws ecs create-service --cluster prod --service-name payments \
  --task-definition payments --desired-count 2 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-a,subnet-b],securityGroups=[sg-payments]}" \
  --service-connect-configuration '{
    "enabled": true,
    "namespace": "prod.internal",
    "services": [{
      "portName": "http",
      "discoveryName": "payments",
      "clientAliases": [{ "port": 8080, "dnsName": "payments" }],
      "timeout": { "perRequestTimeoutSeconds": 5 }
    }],
    "logConfiguration": { "logDriver": "awslogs", "options": {
      "awslogs-group": "/ecs/service-connect", "awslogs-region": "sa-east-1", "awslogs-stream-prefix": "payments" } }
  }' \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true}"
```

Na Task Definition, a porta precisa de **nome** (`"portMappings": [{"name": "http", "containerPort": 8080, "appProtocol": "http"}]`).

O `orders` (cliente) habilita Service Connect **sem** `services` (só consome) e chama `http://payments:8080`.

### Passo 3 — Entrada: ALB interno + API Gateway

```bash
# Regra por serviço no listener do ALB interno
aws elbv2 create-rule --listener-arn <listener> --priority 20 \
  --conditions Field=path-pattern,Values='/orders/*' \
  --actions Type=forward,TargetGroupArn=<tg-orders>

# API Gateway HTTP API com VPC Link
aws apigatewayv2 create-vpc-link --name prod-link --subnet-ids subnet-a subnet-b --security-group-ids sg-vpclink
aws apigatewayv2 create-integration --api-id <api> --integration-type HTTP_PROXY \
  --integration-method ANY --connection-type VPC_LINK --connection-id <vpclink> \
  --integration-uri <listener-arn-do-alb-interno> --payload-format-version 1.0
aws apigatewayv2 create-route --api-id <api> --route-key 'ANY /orders/{proxy+}' \
  --target integrations/<integration-id> --authorization-type JWT --authorizer-id <authorizer>
```

### Passo 4 — Eventos com EventBridge

```bash
aws events create-event-bus --name dominio
aws events put-rule --event-bus-name dominio --name payments-escuta-pedidos \
  --event-pattern '{"source":["orders"],"detail-type":["OrderCreated"]}'
aws events put-targets --event-bus-name dominio --rule payments-escuta-pedidos \
  --targets 'Id=fila,Arn=arn:aws:sqs:sa-east-1:123456789012:payments-in'
```

`orders` publica com `PutEvents`; `payments` consome a **sua** fila (`payments-in`) — com DLQ e idempotência.

### Passo 5 — IaC por serviço (CDK, exemplo em TypeScript)

```ts
// lib/microservice.ts — construct reutilizado por todos os serviços
export class Microservice extends Construct {
  constructor(scope: Construct, id: string, props: {
    cluster: ecs.ICluster; listener: elbv2.IApplicationListener;
    pathPattern: string; priority: number; cpu?: number; memory?: number;
  }) {
    super(scope, id);
    const repo = new ecr.Repository(this, 'Repo', { repositoryName: id, imageScanOnPush: true });
    const td = new ecs.FargateTaskDefinition(this, 'Td', {
      cpu: props.cpu ?? 512, memoryLimitMiB: props.memory ?? 1024,
      runtimePlatform: { cpuArchitecture: ecs.CpuArchitecture.ARM64 },
    });
    td.addContainer('app', {
      image: ecs.ContainerImage.fromEcrRepository(repo, process.env.IMAGE_TAG ?? 'latest'),
      portMappings: [{ name: 'http', containerPort: 8080, appProtocol: ecs.AppProtocol.http }],
      logging: ecs.LogDrivers.awsLogs({ streamPrefix: id }),
    });
    const svc = new ecs.FargateService(this, 'Svc', {
      cluster: props.cluster, taskDefinition: td, desiredCount: 2,
      circuitBreaker: { rollback: true },
      serviceConnectConfiguration: { services: [{ portMappingName: 'http', dnsName: id, port: 8080 }] },
    });
    props.listener.addTargets(id, {
      priority: props.priority, port: 8080,
      conditions: [elbv2.ListenerCondition.pathPatterns([props.pathPattern])],
      targets: [svc], healthCheck: { path: `/${id}/health` },
    });
    svc.autoScaleTaskCount({ minCapacity: 2, maxCapacity: 20 })
       .scaleOnCpuUtilization('cpu', { targetUtilizationPercent: 60 });
  }
}
```

### Passo 6 — Pipeline por serviço

```mermaid
flowchart LR
    A[push em orders/] --> B{paths alterados?}
    B -->|só orders| C[testes + contrato]
    C --> D[docker push orders:sha]
    D --> E[nova Task Definition orders]
    E --> F[deploy blue/green ou rolling<br/>só do Service orders]
    F --> G{alarmes ok?}
    G -->|sim| H[✅]
    G -->|não| I[rollback automático]
```

Em monorepo, use filtros de caminho (`on.push.paths: ["services/orders/**"]`) para que cada pipeline rode só quando o seu serviço muda.

---

## 3. Observabilidade

- **Service Connect** publica métricas por serviço cliente/servidor (requisições, 5xx, latência) no CloudWatch.
- **ADOT** (OpenTelemetry) como sidecar → X-Ray: trace de API Gateway → ALB → orders → payments → EventBridge → SQS.
- **CloudWatch Application Signals** para SLOs por serviço.

## 4. Checklist de produção

- [ ] Construct/módulo padrão por serviço (mesmos *defaults* de segurança e logs)
- [ ] Task Role exclusiva por serviço; segredos via Secrets Manager
- [ ] Service Connect com timeouts; clientes com retries limitados e idempotência
- [ ] Circuit breaker de deploy + alarmes de rollback
- [ ] EventBridge com DLQ nos alvos e *archive/replay* habilitado
- [ ] Contratos versionados e testados (Pact)
- [ ] VPC endpoints para reduzir NAT

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `orders` não resolve `payments` | Cliente sem Service Connect habilitado / namespace diferente | Habilitar no Service cliente, mesmo namespace |
| Chamadas falham logo após deploy | Novas Tasks ainda não registradas | Health check + `minimumHealthyPercent=100` |
| Eventos perdidos | Alvo sem DLQ e sem retry | `DeadLetterConfig` e `RetryPolicy` no target |
| Custo de Fargate alto com muitos serviços pequenos | 2 Tasks mínimas × N serviços | Tasks menores (0,25 vCPU), Spot em não-prod, consolidar serviços |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
