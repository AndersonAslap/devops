# 🖥️ Sistema Distribuído em Amazon EC2

> Cada componente (API, workers, scheduler) roda em seu **próprio Auto Scaling Group** de instâncias EC2. A API fica atrás de um **ALB**; os workers **não recebem tráfego HTTP** — eles fazem *long polling* no **Amazon SQS** e o ASG deles **escala pela quantidade de mensagens na fila**. Cache em **ElastiCache (Redis/Valkey)** e banco no **RDS**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída em EC2](arquitetura.svg)

---

## 1. Como funciona

| Componente | Recurso AWS | Escala por |
|---|---|---|
| API | ASG `api` + ALB | CPU média ou `RequestCountPerTarget` |
| Workers | ASG `worker` (sem ALB) | **Mensagens visíveis por instância** (backlog) |
| Scheduler | EventBridge Scheduler → SQS (ou ASG `scheduler` com 1 instância) | Fixo |
| Fila | SQS Standard + DLQ | Gerenciado (praticamente ilimitado) |
| Cache/sessão | ElastiCache Redis/Valkey (Multi-AZ) | Tipo de nó / shards |
| Banco | RDS/Aurora (Multi-AZ + réplicas de leitura) | Vertical + réplicas |
| Arquivos | S3 | Ilimitado |

### Fluxo de um job assíncrono

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant A as API (EC2)
    participant Q as SQS
    participant W as Worker (EC2)
    participant D as RDS
    participant S as S3
    C->>A: POST /relatorios
    A->>D: INSERT relatorio (status=PENDENTE)
    A->>Q: SendMessage {id}
    A-->>C: 202 Accepted {id}
    loop long polling (20 s)
        W->>Q: ReceiveMessage
    end
    Q-->>W: mensagem {id} (fica invisível)
    W->>D: lê dados
    W->>S: PutObject relatorio.pdf
    W->>D: UPDATE status=PRONTO
    W->>Q: DeleteMessage
    C->>A: GET /relatorios/{id}
    A-->>C: 200 {status: PRONTO, url}
```

### Escalando workers pela fila (*backlog per instance*)

A métrica certa não é "mensagens na fila", e sim **mensagens por instância** comparadas ao que **uma instância consegue processar** no tempo aceitável:

```
backlog_por_instancia = ApproximateNumberOfMessagesVisible / instâncias_em_serviço
alvo = (latência aceitável em s) / (tempo médio por mensagem em s)
ex.: aceita 60 s de atraso, cada msg leva 2 s → alvo = 30 msgs por instância
```

```mermaid
flowchart LR
    Q[SQS: msgs visíveis] --> M[Métrica calculada<br/>backlog/instância]
    ASG[ASG workers:<br/>InService] --> M
    M --> TT[Target tracking<br/>alvo = 30]
    TT -->|acima| UP[+ instâncias]
    TT -->|abaixo| DOWN[- instâncias]
```

---

## 2. Como fazer — passo a passo

> A base de rede, ALB e ASG da API é idêntica ao [monolito em EC2](../../monolito/ec2/README.md). Abaixo, o que **muda** no distribuído.

### Passo 1 — Fila com DLQ

```bash
aws sqs create-queue --queue-name jobs-dlq \
  --attributes MessageRetentionPeriod=1209600          # 14 dias

aws sqs create-queue --queue-name jobs --attributes '{
  "VisibilityTimeout": "300",
  "ReceiveMessageWaitTimeSeconds": "20",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:sa-east-1:123456789012:jobs-dlq\",\"maxReceiveCount\":\"5\"}"
}'
```

| Atributo | Valor | Por quê |
|---|---|---|
| `VisibilityTimeout` | ≥ 6× o tempo de processamento | Evita que dois workers peguem a mesma mensagem |
| `ReceiveMessageWaitTimeSeconds` | 20 | *Long polling*: menos chamadas vazias, menor custo |
| `maxReceiveCount` | 3–5 | Após N falhas, vai para a DLQ |

### Passo 2 — Cache (ElastiCache)

```bash
aws elasticache create-replication-group --replication-group-id app-cache \
  --replication-group-description "sessao e cache" \
  --engine valkey --cache-node-type cache.t4g.small \
  --num-node-groups 1 --replicas-per-node-group 1 \
  --automatic-failover-enabled --multi-az-enabled \
  --transit-encryption-enabled --cache-subnet-group-name app-cache-subnets \
  --security-group-ids sg-cache
```

### Passo 3 — Dois Launch Templates, mesma AMI/artefato

O mesmo pacote roda em modos diferentes via variável `ROLE`:

```bash
#!/bin/bash
# user data do Launch Template "worker-lt" (no "api-lt" troque para APP_ROLE=api)
APP_ROLE=worker
echo "APP_ROLE=${APP_ROLE}" >> /opt/app/.env
systemctl enable --now "app-${APP_ROLE}"
```

`/etc/systemd/system/app-worker.service`:

```ini
[Unit]
Description=Worker
After=network-online.target

[Service]
User=app
EnvironmentFile=/opt/app/.env
ExecStart=/opt/app/bin/app worker --concurrency=8
Restart=always
KillSignal=SIGTERM
TimeoutStopSec=330        # > tempo máximo de uma mensagem: termina o job antes de morrer

[Install]
WantedBy=multi-user.target
```

### Passo 4 — ASG dos workers com escala pela fila

```bash
aws autoscaling create-auto-scaling-group --auto-scaling-group-name worker-asg \
  --launch-template LaunchTemplateName=worker-lt,Version='$Latest' \
  --min-size 1 --desired-capacity 1 --max-size 20 \
  --vpc-zone-identifier "subnet-app-a,subnet-app-b" \
  --capacity-rebalance \
  --mixed-instances-policy file://spot-mix.json      # workers são ótimos para Spot

# Target tracking com métrica matemática: mensagens visíveis / instâncias
aws autoscaling put-scaling-policy --auto-scaling-group-name worker-asg \
  --policy-name backlog-por-instancia --policy-type TargetTrackingScaling \
  --target-tracking-configuration file://backlog.json
```

`backlog.json`:

```json
{
  "TargetValue": 30,
  "CustomizedMetricSpecification": {
    "Metrics": [
      { "Id": "m1", "ReturnData": false, "MetricStat": { "Stat": "Sum",
        "Metric": { "Namespace": "AWS/SQS", "MetricName": "ApproximateNumberOfMessagesVisible",
                    "Dimensions": [{ "Name": "QueueName", "Value": "jobs" }] } } },
      { "Id": "m2", "ReturnData": false, "MetricStat": { "Stat": "Average",
        "Metric": { "Namespace": "AWS/AutoScaling", "MetricName": "GroupInServiceInstances",
                    "Dimensions": [{ "Name": "AutoScalingGroupName", "Value": "worker-asg" }] } } },
      { "Id": "e1", "Label": "backlog por instância", "ReturnData": true,
        "Expression": "m1 / IF(m2 > 0, m2, 1)" }
    ]
  }
}
```

> `GroupInServiceInstances` exige habilitar métricas do grupo: `aws autoscaling enable-metrics-collection --auto-scaling-group-name worker-asg --granularity 1Minute`.

> 💡 **Proteção contra scale-in no meio de um job:** use *lifecycle hooks* (`autoscaling:EC2_INSTANCE_TERMINATING`) para o worker terminar a mensagem atual, ou *instance scale-in protection* enquanto processa.

### Passo 5 — Tarefas agendadas

```bash
aws scheduler create-schedule --name fechamento-diario \
  --schedule-expression "cron(0 3 * * ? *)" --schedule-expression-timezone "America/Sao_Paulo" \
  --flexible-time-window Mode=OFF \
  --target '{"Arn":"arn:aws:sqs:sa-east-1:123456789012:jobs","RoleArn":"arn:aws:iam::123456789012:role/scheduler-sqs","Input":"{\"tipo\":\"fechamento-diario\"}"}'
```

O agendador **só publica a mensagem**; quem executa é um worker comum — assim não existe "a instância especial do cron".

### Passo 6 — Deploy coordenado

```mermaid
flowchart LR
    A[Build único<br/>artefato v2] --> B[Migração expand<br/>compatível v1+v2]
    B --> C[Deploy workers v2<br/>CodeDeploy / Instance Refresh]
    C --> D[Deploy API v2]
    D --> E[Contract no<br/>próximo release]
```

- Workers e API podem ficar **minutos em versões diferentes**: mensagens precisam de **formato compatível** (inclua `versao` no payload; aceite campos novos opcionais).
- Use **Instance Refresh** para cada ASG (`aws autoscaling start-instance-refresh --auto-scaling-group-name worker-asg --preferences MinHealthyPercentage=90`).

---

## 3. Observabilidade

| O que medir | Métrica | Alerta |
|---|---|---|
| Atraso do processamento | `ApproximateAgeOfOldestMessage` | > SLA (ex.: 5 min) |
| Fila acumulando | `ApproximateNumberOfMessagesVisible` | Tendência crescente por 15 min |
| Falhas | Mensagens na **DLQ** | > 0 |
| Saúde da API | 5xx e latência p95 no ALB | > 1% / > 500 ms |
| Cache | `EngineCPUUtilization`, `Evictions` | > 70% / > 0 constante |

Use um **ID de correlação** gerado na API e propagado na mensagem para seguir o job nos logs.

## 4. Checklist de produção

- [ ] DLQ com alarme; *runbook* para reprocessar (`aws sqs start-message-move-task`)
- [ ] Workers idempotentes e com *graceful shutdown*
- [ ] `VisibilityTimeout` coerente com o tempo de job; *heartbeat* (`ChangeMessageVisibility`) para jobs longos
- [ ] Workers em Spot com *capacity rebalance*; API em On-Demand
- [ ] Sessão e locks no Redis; nada de estado local
- [ ] Pool de conexões do banco dimensionado para API + workers somados
- [ ] Contrato de mensagens versionado

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Job processado duas vezes | Visibilidade expirou antes de terminar | Aumentar `VisibilityTimeout` ou fazer *heartbeat*; idempotência |
| Fila cresce e workers não escalam | Métrica errada ou `max-size` atingido | Revisar *backlog per instance* e limites |
| Banco saturado em pico | Workers demais em paralelo | Limitar concorrência/máximo do ASG |
| Mensagens "envenenadas" travam o fluxo | Payload inválido falha sempre | DLQ com `maxReceiveCount` baixo |
| Scale-in mata job pela metade | Instância encerrada sem aviso | Lifecycle hook + `TimeoutStopSec` |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
