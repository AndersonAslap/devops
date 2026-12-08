# 📦 Monolito em Container Gerenciado (ECS Fargate / App Runner)

> Você entrega **uma imagem de container** e a nuvem **executa, escala e substitui** os containers — **sem servidores e sem cluster para administrar**. Na AWS as opções são **ECS com Fargate** (mais controle) e **App Runner** (mais simples). Equivalentes em outras nuvens: **Google Cloud Run** e **Azure Container Apps**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito em ECS Fargate](arquitetura.svg)

---

## 1. Como funciona

### Conceitos do ECS

```mermaid
flowchart LR
    TD["📄 Task Definition<br/>(imagem, CPU, memória,<br/>portas, env, secrets, logs)"] --> SV
    subgraph CL["Cluster ECS (agrupamento lógico)"]
        SV["⚙️ Service<br/>desired = 2..10<br/>deploy: rolling/blue-green"] --> T1["Task 1 (Fargate)"]
        SV --> T2["Task 2 (Fargate)"]
    end
    SV <-->|registra IPs| TG["Target Group do ALB"]
```

| Conceito | Analogia | O que define |
|---|---|---|
| **Task Definition** | "docker-compose de 1 serviço" versionado | Imagem, CPU/memória, portas, variáveis, segredos, IAM Role, logs |
| **Task** | Um container rodando | Instância da Task Definition (com IP próprio na VPC) |
| **Service** | Supervisor | Mantém N Tasks, integra com ALB, faz deploy e autoscaling |
| **Cluster** | Pasta | Agrupa Services; no Fargate não tem servidores para você |
| **Fargate** | "Servidor invisível" | Provisiona a capacidade de cada Task sob demanda |

### ECS Fargate × App Runner

| | **ECS Fargate** | **App Runner** |
|---|---|---|
| Você configura | VPC, ALB, SG, Service, Task Definition | Só a imagem (ou o repositório) e CPU/memória |
| Load balancer | ALB seu | Embutido, com HTTPS e domínio |
| Autoscaling | Target tracking por CPU/memória/req | Por concorrência de requisições (automático) |
| Rede privada (RDS) | Nativa (Tasks na VPC) | Via VPC Connector |
| Workers/jobs sem HTTP | ✅ Sim | ❌ Só serviços HTTP |
| Ideal para | Produção com controle fino | MVPs, APIs simples, times sem infra |

> ⚠️ Avalie a disponibilidade do App Runner na região desejada e seu roadmap antes de adotá-lo para cargas críticas; ECS Fargate é a opção mais completa e estável.

### Fluxo de deploy (rolling)

```mermaid
sequenceDiagram
    participant CI as CI/CD
    participant ECR as ECR
    participant ECS as ECS Service
    participant ALB as ALB
    CI->>ECR: push app:sha123
    CI->>ECS: nova Task Definition (rev 42) + update-service
    ECS->>ECS: inicia Tasks rev 42 (minimumHealthyPercent=100, max=200)
    ECS->>ALB: registra novos IPs
    ALB->>ALB: health check OK
    ECS->>ALB: drena Tasks rev 41
    ECS->>ECS: para Tasks rev 41
    Note over ECS: Circuit breaker: se as novas<br/>não ficarem saudáveis → rollback automático
```

---

## 2. Como fazer — passo a passo (ECS Fargate)

### Passo 1 — Imagem no ECR

Mesmo `Dockerfile` multi-stage do [EKS](../eks/README.md#passo-1--containerizar-o-monolito). Publique com a tag do commit:

```bash
IMAGE=123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:${GIT_SHA}
docker build --platform linux/arm64 -t $IMAGE .   # Graviton é ~20% mais barato
docker push $IMAGE
```

### Passo 2 — Task Definition

```json
{
  "family": "monolito",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "1024",
  "memory": "2048",
  "runtimePlatform": { "cpuArchitecture": "ARM64", "operatingSystemFamily": "LINUX" },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::123456789012:role/monolito-task",
  "containerDefinitions": [
    {
      "name": "app",
      "image": "123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:abc123",
      "essential": true,
      "portMappings": [{ "containerPort": 8080, "protocol": "tcp" }],
      "environment": [{ "name": "SPRING_PROFILES_ACTIVE", "value": "prod" }],
      "secrets": [
        { "name": "DB_PASSWORD", "valueFrom": "arn:aws:secretsmanager:sa-east-1:123456789012:secret:prod/db-AbCd:password::" }
      ],
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -fs http://localhost:8080/health || exit 1"],
        "interval": 15, "timeout": 5, "retries": 3, "startPeriod": 60
      },
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/monolito",
          "awslogs-region": "sa-east-1",
          "awslogs-stream-prefix": "app"
        }
      },
      "stopTimeout": 30
    }
  ]
}
```

| Role | Usada por | Precisa de |
|---|---|---|
| **Execution role** | Agente do ECS | Puxar imagem do ECR, ler Secrets, escrever logs |
| **Task role** | Seu código | S3, SQS, etc. — o que a aplicação acessa |

### Passo 3 — Cluster, ALB e Service

```bash
aws ecs create-cluster --cluster-name prod --capacity-providers FARGATE FARGATE_SPOT
aws ecs register-task-definition --cli-input-json file://taskdef.json

aws ecs create-service --cluster prod --service-name monolito \
  --task-definition monolito --desired-count 2 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-app-a,subnet-app-b],securityGroups=[sg-app],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=<tg-arn>,containerName=app,containerPort=8080" \
  --health-check-grace-period-seconds 60 \
  --deployment-configuration "minimumHealthyPercent=100,maximumPercent=200,deploymentCircuitBreaker={enable=true,rollback=true}"
```

> O target group do ALB deve ser do tipo **`ip`** (cada Task tem seu IP na VPC).

### Passo 4 — Autoscaling

```bash
aws application-autoscaling register-scalable-target --service-namespace ecs \
  --resource-id service/prod/monolito --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 --max-capacity 10

aws application-autoscaling put-scaling-policy --service-namespace ecs \
  --resource-id service/prod/monolito --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu60 --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{"TargetValue":60,"PredefinedMetricSpecification":{"PredefinedMetricType":"ECSServiceAverageCPUUtilization"},"ScaleInCooldown":120,"ScaleOutCooldown":30}'
```

### Passo 5 — Pipeline (GitHub Actions)

```yaml
name: deploy-ecs
on: { push: { branches: [main] } }
permissions: { id-token: write, contents: read }
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: arn:aws:iam::123456789012:role/gha-deploy, aws-region: sa-east-1 }
      - uses: aws-actions/amazon-ecr-login@v2
        id: ecr
      - run: |
          docker build -t ${{ steps.ecr.outputs.registry }}/monolito:${{ github.sha }} .
          docker push ${{ steps.ecr.outputs.registry }}/monolito:${{ github.sha }}
      - id: td
        uses: aws-actions/amazon-ecs-render-task-definition@v1
        with:
          task-definition: taskdef.json
          container-name: app
          image: ${{ steps.ecr.outputs.registry }}/monolito:${{ github.sha }}
      - name: Migração (task avulsa)
        run: |
          aws ecs run-task --cluster prod --launch-type FARGATE --task-definition monolito \
            --overrides '{"containerOverrides":[{"name":"app","command":["--migrate-only"]}]}' \
            --network-configuration "awsvpcConfiguration={subnets=[subnet-app-a],securityGroups=[sg-app]}"
      - uses: aws-actions/amazon-ecs-deploy-task-definition@v2
        with:
          task-definition: ${{ steps.td.outputs.task-definition }}
          service: monolito
          cluster: prod
          wait-for-service-stability: true
```

> Em produção, aguarde o término da Task de migração (`aws ecs wait tasks-stopped`) e verifique o *exit code* antes de seguir.

### Alternativa rápida — App Runner

```bash
aws apprunner create-service --service-name monolito \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "123456789012.dkr.ecr.sa-east-1.amazonaws.com/monolito:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": { "Port": "8080" }
    },
    "AutoDeploymentsEnabled": true,
    "AuthenticationConfiguration": { "AccessRoleArn": "arn:aws:iam::123456789012:role/AppRunnerECRAccess" }
  }' \
  --instance-configuration '{"Cpu":"1 vCPU","Memory":"2 GB"}' \
  --health-check-configuration '{"Protocol":"HTTP","Path":"/health"}'
```

Com `AutoDeploymentsEnabled`, todo *push* na tag publica uma nova versão automaticamente.

---

## 3. Estratégias de atualização

| Estratégia | No ECS | Rollback |
|---|---|---|
| **Rolling** | Padrão; `minimumHealthyPercent`/`maximumPercent` | Circuit breaker automático ou re-deploy da revisão anterior |
| **Blue/Green** | Nativo do ECS (ou via CodeDeploy) com 2 target groups e tráfego de teste | Instantâneo |
| **Canary / Linear** | Blue/green com deslocamento gradual (ex.: 10% a cada 5 min) | Automático por alarme do CloudWatch |

## 4. Observabilidade

- **Logs:** `awslogs` → CloudWatch Logs (ou FireLens → OpenSearch/Datadog/Loki).
- **Métricas:** CPU/memória por Service, `RunningTaskCount`, métricas do ALB; **Container Insights** para detalhes por Task.
- **Tracing:** sidecar do ADOT (OpenTelemetry) → X-Ray.
- **Debug:** `aws ecs execute-command` (ECS Exec) abre shell em uma Task, auditado.

## 5. Checklist de produção

- [ ] `desired ≥ 2` em subnets de 2 AZs
- [ ] Circuit breaker com rollback ligado
- [ ] Task role com privilégio mínimo; segredos via `secrets` (nunca em `environment`)
- [ ] Health check no container **e** no target group
- [ ] `stopTimeout` + *graceful shutdown* + *deregistration delay* coerentes
- [ ] Tasks em subnet privada; VPC endpoints para ECR/S3/Logs (economiza NAT)
- [ ] Fargate Spot para ambientes não produtivos
- [ ] Alarmes: 5xx, latência, `RunningTaskCount < desired`

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Task para com `CannotPullContainerError` | Sem rota para o ECR (NAT/endpoint) ou permissão | VPC endpoints `ecr.api`, `ecr.dkr`, `s3`; execution role |
| Tasks reiniciando em ciclo | Health check falhando no start | Aumentar `startPeriod` e `health-check-grace-period` |
| Deploy "preso" | Novas Tasks nunca ficam saudáveis | Ver eventos do Service; circuit breaker |
| Custo de NAT alto | Pull de imagem/logs pela internet | VPC endpoints |
| Cold start lento em scale-out | Imagem grande | Imagem enxuta, `SOCI`/lazy loading, mínimo de Tasks maior |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
