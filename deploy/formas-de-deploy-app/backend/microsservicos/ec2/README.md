# 🖥️ Microsserviços em Amazon EC2

> Cada microsserviço tem seu **próprio Auto Scaling Group**, **Launch Template**, **target group** e **banco**. Um **ALB** único roteia por **caminho** (`/users/*`, `/orders/*`, `/payments/*`) para o target group de cada serviço; chamadas internas usam **Cloud Map** (DNS privado) ou ALBs internos; eventos de domínio fluem por **SNS → SQS** (*fan-out*).

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços em EC2](arquitetura.svg)

---

## 1. Como funciona

### Recursos por microsserviço

```mermaid
flowchart TB
    subgraph SVC["Para CADA serviço (ex.: orders)"]
        LT[Launch Template<br/>AMI orders-v42] --> ASG[ASG orders<br/>min 2 / max 8]
        ASG --> TG[Target Group orders<br/>health /orders/health]
        SG[Security Group<br/>sg-orders]
        IAM[IAM Role<br/>orders-role]
        DB[(Banco orders)]
        Q[[Fila orders-in]]
        PIPE[Pipeline orders]
    end
    ALB[ALB compartilhado] -->|"regra: path /orders/*"| TG
```

> 🔁 Multiplique isso por **N serviços**. É por isso que EC2 é a forma **mais trabalhosa** de operar microsserviços na AWS — mas também a mais controlável.

### Roteamento no ALB

| Prioridade | Condição | Ação |
|---|---|---|
| 10 | `path-pattern: /users/*` | forward → `tg-users` |
| 20 | `path-pattern: /orders/*` | forward → `tg-orders` |
| 30 | `path-pattern: /payments/*` | forward → `tg-payments` |
| padrão | — | 404 fixo |

> Limites: até 100 regras por listener e cada regra com até 5 condições — suficiente para dezenas de serviços. Para autenticação central e *throttling* por cliente, coloque um **API Gateway** na frente (VPC Link → ALB interno).

### Comunicação entre serviços

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant A as ALB
    participant O as orders
    participant CM as Cloud Map (DNS)
    participant P as payments
    participant SNS as SNS orders-events
    participant Q as SQS payments-in
    C->>A: POST /orders
    A->>O: forward (tg-orders)
    O->>CM: resolve payments.internal
    CM-->>O: IPs saudáveis
    O->>P: GET /payments/limite?cliente=7 (timeout 2s)
    P-->>O: 200
    O->>O: grava pedido + outbox
    O->>SNS: OrderCreated
    SNS->>Q: fan-out
    Q-->>P: consumido de forma assíncrona
    O-->>C: 201
```

---

## 2. Como fazer — passo a passo

### Passo 1 — Módulo Terraform reutilizável por serviço

```hcl
# modules/microservice/main.tf (resumo)
variable "name"        {}
variable "ami_id"      {}
variable "path"        {}          # "/orders/*"
variable "priority"    {}
variable "port"        { default = 8080 }
variable "min"         { default = 2 }
variable "max"         { default = 8 }

resource "aws_lb_target_group" "this" {
  name        = "tg-${var.name}"
  port        = var.port
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  health_check { path = "/${var.name}/health" }
  deregistration_delay = 30
}

resource "aws_lb_listener_rule" "this" {
  listener_arn = var.listener_arn
  priority     = var.priority
  condition { path_pattern { values = [var.path] } }
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.this.arn
  }
}

resource "aws_launch_template" "this" {
  name_prefix   = "${var.name}-"
  image_id      = var.ami_id
  instance_type = var.instance_type
  iam_instance_profile { name = aws_iam_instance_profile.this.name }
  vpc_security_group_ids = [aws_security_group.this.id]
  metadata_options { http_tokens = "required" }   # IMDSv2
}

resource "aws_autoscaling_group" "this" {
  name                = "asg-${var.name}"
  min_size            = var.min
  max_size            = var.max
  vpc_zone_identifier = var.private_subnets
  target_group_arns   = [aws_lb_target_group.this.arn]
  health_check_type   = "ELB"
  launch_template {
    id      = aws_launch_template.this.id
    version = "$Latest"
  }
  instance_refresh {
    strategy = "Rolling"
    preferences { min_healthy_percentage = 90 }
  }
}
```

```hcl
# envs/prod/main.tf
locals {
  servicos = {
    users    = { path = "/users/*",    priority = 10 }
    orders   = { path = "/orders/*",   priority = 20 }
    payments = { path = "/payments/*", priority = 30 }
  }
}

module "svc" {
  for_each = local.servicos
  source   = "../../modules/microservice"
  name     = each.key
  path     = each.value.path
  priority = each.value.priority
  ami_id   = var.amis[each.key]      # cada pipeline atualiza só a AMI do seu serviço
}
```

### Passo 2 — Banco por serviço

| Serviço | Banco | Motivo |
|---|---|---|
| users | RDS PostgreSQL | Relacional, consultas variadas |
| orders | DynamoDB | Alto volume, acesso por chave |
| payments | Aurora PostgreSQL | Transações críticas, réplicas |

Cada banco aceita conexões **somente** do Security Group do serviço dono.

### Passo 3 — Service discovery com Cloud Map

```bash
aws servicediscovery create-private-dns-namespace --name internal --vpc vpc-xxx
aws servicediscovery create-service --name payments --namespace-id ns-xxx \
  --dns-config 'RoutingPolicy=MULTIVALUE,DnsRecords=[{Type=A,TTL=10}]' \
  --health-check-custom-config FailureThreshold=1
```

No boot (user data) e no desligamento (lifecycle hook), cada instância **registra/desregistra** seu IP:

```bash
aws servicediscovery register-instance --service-id srv-payments \
  --instance-id "$(ec2-metadata -i | cut -d' ' -f2)" \
  --attributes AWS_INSTANCE_IPV4="$(ec2-metadata -o | cut -d' ' -f2)",AWS_INSTANCE_PORT=8080
```

> Alternativa mais simples: **um ALB interno por serviço** (ou um ALB interno com regras por host) e DNS fixo (`payments.internal` → ALB). Custa mais, mas dá health check e balanceamento prontos.

### Passo 4 — Eventos com SNS → SQS

```bash
aws sns create-topic --name orders-events
aws sqs create-queue --queue-name payments-orders-in
aws sns subscribe --topic-arn arn:aws:sns:sa-east-1:123456789012:orders-events \
  --protocol sqs --notification-endpoint arn:aws:sqs:sa-east-1:123456789012:payments-orders-in \
  --attributes '{"RawMessageDelivery":"true","FilterPolicy":"{\"type\":[\"OrderCreated\"]}"}'
```

Cada serviço consumidor tem **sua própria fila** assinando os tópicos que lhe interessam — publicadores não sabem quem consome.

### Passo 5 — Pipeline independente por serviço

```mermaid
flowchart LR
    subgraph orders["Repositório/pasta orders"]
        A[push] --> B[testes + contrato]
        B --> C[Packer: AMI orders-v43]
        C --> D[terraform apply<br/>ami_orders = v43]
        D --> E[Instance Refresh<br/>asg-orders]
    end
    subgraph users["Repositório/pasta users"]
        F[push] --> G[...]
    end
```

Cada time faz deploy **somente do seu serviço**. Mudanças de contrato seguem **compatibilidade retroativa** (adicionar campos, nunca remover/renomear sem versão nova).

---

## 3. Observabilidade distribuída

- **OpenTelemetry** SDK em cada serviço + ADOT Collector (agente na instância) → **X-Ray** / CloudWatch.
- Propague `traceparent` (W3C) em chamadas HTTP **e** nos atributos das mensagens SNS/SQS.
- Dashboards **por serviço** (RED: *Rate, Errors, Duration*) e um mapa de serviços.

## 4. Checklist de produção

- [ ] Módulo IaC padronizado por serviço (evita "cada serviço de um jeito")
- [ ] ASG mínimo 2 em 2 AZs por serviço
- [ ] Banco e IAM Role exclusivos por serviço
- [ ] Timeouts, retries com backoff e *circuit breaker* nas chamadas síncronas
- [ ] Outbox + idempotência nos consumidores
- [ ] Tracing distribuído funcionando de ponta a ponta
- [ ] Regras do ALB versionadas; prioridade única por serviço

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Falha em cascata | Chamadas síncronas sem timeout | Timeouts curtos + circuit breaker |
| Conta da AWS explodindo | 2+ instâncias por serviço × N serviços ociosos | Instâncias menores, Graviton, ou migrar para containers |
| DNS do Cloud Map com IPs mortos | Instância encerrada sem desregistrar | Lifecycle hook de *terminating* |
| Regra do ALB "engolindo" outra | Prioridades/paths sobrepostos | Paths específicos, prioridades únicas |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
