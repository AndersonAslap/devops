# 📦 Sistema Distribuído em ECS Fargate

> Cada papel vira um **ECS Service** (ou **Scheduled Task**) usando a **mesma imagem** com comandos diferentes: o Service `api` fica atrás do ALB; o Service `worker` **não tem load balancer** e escala pela fila SQS; jobs periódicos rodam como **Tasks agendadas pelo EventBridge Scheduler**. Nenhum servidor ou cluster para administrar.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída em ECS Fargate](arquitetura.svg)

---

## 1. Como funciona

| Papel | Recurso ECS | Detalhe |
|---|---|---|
| API | Service `api` (FARGATE) + ALB | Target tracking por CPU ou `ALBRequestCountPerTarget` |
| Worker | Service `worker` (FARGATE_SPOT + FARGATE) | Sem ALB; *step scaling* por mensagens na fila; pode ir a 0 |
| Job agendado | Task Definition `job` + **EventBridge Scheduler** (`RunTask`) | Sobe, executa, termina — paga só a duração |
| Job pontual | `aws ecs run-task` | Migrações, reprocessamento |
| Fila | SQS + DLQ | — |

### Capacity providers: misturando On-Demand e Spot

```mermaid
flowchart LR
    S[Service worker<br/>desired = 10] --> CP{Estratégia}
    CP -->|base 1, weight 1| F[FARGATE<br/>1 + 20% das Tasks]
    CP -->|weight 4| FS[FARGATE_SPOT<br/>~80% das Tasks<br/>até ~70% mais barato]
```

### Escala do worker pela fila (step scaling)

```mermaid
flowchart TB
    M["CloudWatch: ApproximateNumberOfMessagesVisible"] --> A1{"> 0 por 1 min?"}
    A1 -->|sim| U1["0 → 1 Task (acorda)"]
    M --> A2{"> 100?"}
    A2 -->|sim| U2["+ 3 Tasks"]
    M --> A3{"> 500?"}
    A3 -->|sim| U3["+ 10 Tasks"]
    M --> A4{"= 0 por 10 min?"}
    A4 -->|sim| D1["→ 0 Tasks"]
```

---

## 2. Como fazer — passo a passo

> Imagem, ALB e Service da API seguem o [monolito em ECS](../../monolito/container-gerenciado/README.md). Abaixo, o que muda.

### Passo 1 — Mesma imagem, Task Definitions por papel

```json
{
  "family": "app-worker",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "512",
  "memory": "1024",
  "runtimePlatform": { "cpuArchitecture": "ARM64", "operatingSystemFamily": "LINUX" },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::123456789012:role/app-worker",
  "containerDefinitions": [{
    "name": "worker",
    "image": "123456789012.dkr.ecr.sa-east-1.amazonaws.com/app:abc123",
    "command": ["worker", "--concurrency=4"],
    "stopTimeout": 120,
    "secrets": [{ "name": "DATABASE_URL", "valueFrom": "arn:aws:secretsmanager:sa-east-1:123456789012:secret:prod/app-db" }],
    "logConfiguration": { "logDriver": "awslogs", "options": {
      "awslogs-group": "/ecs/app-worker", "awslogs-region": "sa-east-1", "awslogs-stream-prefix": "w" } }
  }]
}
```

> `stopTimeout` máximo no Fargate é **120 s**: jobs mais longos precisam ser idempotentes/retomáveis, pois uma Task pode ser parada por scale-in, deploy ou interrupção Spot (aviso de 2 min).

### Passo 2 — Service do worker (sem load balancer, com Spot)

```bash
aws ecs create-service --cluster prod --service-name worker \
  --task-definition app-worker --desired-count 0 \
  --capacity-provider-strategy capacityProvider=FARGATE,base=1,weight=1 capacityProvider=FARGATE_SPOT,weight=4 \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-app-a,subnet-app-b],securityGroups=[sg-worker]}" \
  --deployment-configuration "minimumHealthyPercent=0,maximumPercent=200,deploymentCircuitBreaker={enable=true,rollback=true}"
```

> Com `base=1` sempre há 1 Task On-Demand quando o Service está ativo; se quiser escalar a **zero**, remova o `base` (o desired pode ir a 0 de qualquer forma).

### Passo 3 — Escala por mensagens na fila

```bash
aws application-autoscaling register-scalable-target --service-namespace ecs \
  --resource-id service/prod/worker --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 0 --max-capacity 30

# Política de subida em degraus
aws application-autoscaling put-scaling-policy --service-namespace ecs \
  --resource-id service/prod/worker --scalable-dimension ecs:service:DesiredCount \
  --policy-name worker-up --policy-type StepScaling \
  --step-scaling-policy-configuration '{
    "AdjustmentType": "ChangeInCapacity", "Cooldown": 60, "MetricAggregationType": "Maximum",
    "StepAdjustments": [
      {"MetricIntervalLowerBound": 0,   "MetricIntervalUpperBound": 100, "ScalingAdjustment": 1},
      {"MetricIntervalLowerBound": 100, "MetricIntervalUpperBound": 500, "ScalingAdjustment": 3},
      {"MetricIntervalLowerBound": 500, "ScalingAdjustment": 10}
    ]}'

# Alarme que dispara a política (mensagens visíveis > 0)
aws cloudwatch put-metric-alarm --alarm-name jobs-backlog \
  --namespace AWS/SQS --metric-name ApproximateNumberOfMessagesVisible \
  --dimensions Name=QueueName,Value=jobs --statistic Maximum --period 60 \
  --evaluation-periods 1 --threshold 0 --comparison-operator GreaterThanThreshold \
  --alarm-actions <arn-da-politica-worker-up>
```

Crie também a política `worker-down` (`ExactCapacity = 0`) acionada por um alarme "fila = 0 por 10 minutos".

> Alternativa mais precisa: **target tracking** com métrica matemática *backlog por Task* (`mensagens / RunningTaskCount`), como no [distribuído em EC2](../ec2/README.md#escalando-workers-pela-fila-backlog-per-instance).

### Passo 4 — Tarefas agendadas

```bash
aws scheduler create-schedule --name fechamento-diario \
  --schedule-expression "cron(0 3 * * ? *)" --schedule-expression-timezone "America/Sao_Paulo" \
  --flexible-time-window Mode=OFF \
  --target '{
    "Arn": "arn:aws:ecs:sa-east-1:123456789012:cluster/prod",
    "RoleArn": "arn:aws:iam::123456789012:role/scheduler-ecs",
    "EcsParameters": {
      "TaskDefinitionArn": "arn:aws:ecs:sa-east-1:123456789012:task-definition/app-job",
      "LaunchType": "FARGATE",
      "NetworkConfiguration": { "awsvpcConfiguration": { "Subnets": ["subnet-app-a"], "SecurityGroups": ["sg-worker"] } }
    },
    "Input": "{\"containerOverrides\":[{\"name\":\"job\",\"command\":[\"job\",\"fechamento-diario\"]}]}",
    "RetryPolicy": { "MaximumRetryAttempts": 2 }
  }'
```

### Passo 5 — Pipeline: uma imagem, três deploys

```yaml
# GitHub Actions (trecho, após build/push da imagem)
- name: Render task definitions
  run: |
    for papel in api worker job; do
      jq --arg IMG "$IMAGE" '.containerDefinitions[0].image = $IMG' taskdef-$papel.json > td-$papel.json
      aws ecs register-task-definition --cli-input-json file://td-$papel.json
    done
- name: Migração
  run: ./scripts/run-task-and-wait.sh app-job "migrate"
- name: Deploy worker e API
  run: |
    aws ecs update-service --cluster prod --service worker --task-definition app-worker
    aws ecs update-service --cluster prod --service api --task-definition app-api
    aws ecs wait services-stable --cluster prod --services worker api
```

> As Scheduled Tasks apontam para a família `app-job`; para usar sempre a revisão mais nova, atualize o `TaskDefinitionArn` do schedule no pipeline (ou referencie a família sem revisão).

---

## 3. Observabilidade

- **Container Insights:** CPU/memória por Service e por Task.
- **SQS:** idade da mensagem mais antiga, DLQ.
- **ECS events** → EventBridge → alerta quando Task parar com erro (`stoppedReason`).
- **Logs:** um *log group* por papel; `correlation_id` em todas as linhas.

## 4. Checklist de produção

- [ ] Uma imagem, Task Definitions por papel, todas com a mesma tag
- [ ] Task roles separadas (API só publica; worker consome; job o que precisar)
- [ ] Workers idempotentes, `stopTimeout` = 120 s, *visibility timeout* coerente
- [ ] Spot para workers; On-Demand para API
- [ ] Alarmes de scale-up **e** scale-down (senão o worker nunca volta a 0)
- [ ] VPC endpoints (ECR, S3, Logs, SQS, Secrets) para reduzir NAT
- [ ] DLQ + alarme + *runbook*

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Worker nunca escala para baixo | Faltou política/alarme de scale-in | Alarme "fila vazia por N min" → 0 |
| Job agendado não roda | Role do Scheduler sem `ecs:RunTask`/`iam:PassRole` | Ajustar a role |
| Jobs interrompidos no meio | Spot ou deploy parou a Task | Checkpoint/idempotência; jobs críticos em FARGATE |
| Escala lenta (1–2 min) | Alarme de 1 min + start da Task | Aceitável; para segundos use Lambda |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
