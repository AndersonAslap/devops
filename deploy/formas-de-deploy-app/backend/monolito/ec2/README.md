# 🖥️ Monolito em Amazon EC2

> Rodar o monolito em **instâncias EC2** gerenciadas por um **Auto Scaling Group (ASG)**, atrás de um **Application Load Balancer (ALB)**, com banco no **RDS Multi-AZ**. É o "deploy clássico na nuvem": você controla o sistema operacional, a AWS cuida do hardware.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito em EC2](arquitetura.svg)

---

## 1. Como funciona

| Peça | Papel |
|---|---|
| **Route 53** | DNS: `api.empresa.com` → alias para o ALB |
| **ACM** | Certificado TLS gratuito, anexado ao listener 443 do ALB |
| **ALB** | Recebe HTTPS, faz *health check* em `/health` e distribui para instâncias saudáveis |
| **Launch Template** | "Receita" da instância: AMI, tipo (ex.: `t3.medium`), Security Group, IAM Role, *user data* |
| **Auto Scaling Group** | Mantém N instâncias vivas (mín/desejado/máx), em **2+ AZs**; substitui as que falham e escala por métrica |
| **EC2** | Executa o monolito como serviço do sistema (`systemd`) ou como container Docker |
| **RDS Multi-AZ** | Banco gerenciado com *standby* síncrono em outra AZ e failover automático |
| **Secrets Manager / SSM Parameter Store** | Senhas e configs lidas no boot ou pela aplicação |
| **CloudWatch** | Logs (via agente), métricas e alarmes |
| **CodeDeploy / SSM** | Leva a nova versão para as instâncias (rolling, blue/green) |

### Fluxo de uma requisição

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuário
    participant R as Route 53
    participant A as ALB
    participant E as EC2 (monolito)
    participant D as RDS
    U->>R: api.empresa.com?
    R-->>U: IPs do ALB
    U->>A: HTTPS GET /pedidos/42
    A->>A: termina TLS, escolhe alvo saudável
    A->>E: HTTP :8080 /pedidos/42
    E->>D: SELECT ... FROM pedidos
    D-->>E: linhas
    E-->>A: 200 JSON
    A-->>U: 200 JSON
```

### Rede (VPC) recomendada

```mermaid
flowchart TB
    subgraph VPC["VPC 10.0.0.0/16"]
        subgraph PUB["Subnets públicas (2 AZs)"]
            ALB[ALB]
            NAT[NAT Gateway]
        end
        subgraph APP["Subnets privadas de app (2 AZs)"]
            EC2a[EC2 AZ-a]
            EC2b[EC2 AZ-b]
        end
        subgraph DATA["Subnets privadas de dados (2 AZs)"]
            RDS[(RDS Multi-AZ)]
        end
    end
    Internet((Internet)) --> ALB
    ALB --> EC2a & EC2b
    EC2a & EC2b --> RDS
    EC2a & EC2b -.saída p/ internet.-> NAT
```

**Security Groups (encadeados por referência, não por IP):**

| SG | Entrada permitida |
|---|---|
| `sg-alb` | 443 de `0.0.0.0/0` (e 80 apenas para redirecionar) |
| `sg-app` | 8080 **somente de `sg-alb`** |
| `sg-db` | 5432 **somente de `sg-app`** |

> Nenhuma instância precisa de IP público nem de porta 22 aberta: acesso administrativo via **SSM Session Manager**.

---

## 2. Como fazer — passo a passo

### Passo 0 — Pré-requisitos da aplicação

- [ ] Endpoint de saúde: `GET /health` → `200` (checa só o processo; `/ready` pode checar o banco)
- [ ] Logs em **stdout** ou arquivo coletado pelo CloudWatch Agent
- [ ] Configuração via variáveis de ambiente
- [ ] *Graceful shutdown*: ao receber `SIGTERM`, parar de aceitar conexões e terminar as em andamento
- [ ] Sem estado local (sessão/arquivos) — ver [README do monolito](../README.md)

### Passo 1 — Rede e segurança (Terraform resumido)

```hcl
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  name    = "app"
  cidr    = "10.0.0.0/16"
  azs             = ["sa-east-1a", "sa-east-1b"]
  public_subnets  = ["10.0.1.0/24", "10.0.2.0/24"]
  private_subnets = ["10.0.11.0/24", "10.0.12.0/24"]
  database_subnets = ["10.0.21.0/24", "10.0.22.0/24"]
  enable_nat_gateway = true
  single_nat_gateway = true   # produção crítica: um por AZ
}

resource "aws_security_group" "app" {
  vpc_id = module.vpc.vpc_id
  ingress {
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

### Passo 2 — Banco de dados (RDS Multi-AZ)

```bash
aws rds create-db-instance \
  --db-instance-identifier app-db \
  --engine postgres --engine-version 16 \
  --db-instance-class db.t4g.medium \
  --allocated-storage 50 --storage-type gp3 \
  --multi-az \
  --master-username app \
  --manage-master-user-password \
  --db-subnet-group-name app-db-subnets \
  --vpc-security-group-ids sg-db \
  --backup-retention-period 7 \
  --no-publicly-accessible
```

> `--manage-master-user-password` guarda a senha no **Secrets Manager** automaticamente.

### Passo 3 — Imagem da instância (AMI) ou bootstrap

Duas estratégias:

| Estratégia | Como | Prós | Contras |
|---|---|---|---|
| **AMI "assada"** (*golden image*) | Packer gera AMI com runtime + app | Boot rápido, imutável | Pipeline de AMI a cada release |
| **AMI base + user data / CodeDeploy** | Instância baixa o artefato no boot | Simples de começar | Boot mais lento, depende do S3/rede |

Exemplo de *user data* (Amazon Linux 2023, app Java):

```bash
#!/bin/bash
set -euo pipefail
dnf install -y java-21-amazon-corretto-headless amazon-cloudwatch-agent ruby wget
# agente do CodeDeploy
cd /tmp && wget https://aws-codedeploy-sa-east-1.s3.sa-east-1.amazonaws.com/latest/install
chmod +x install && ./install auto
useradd --system --home /opt/app app || true
mkdir -p /opt/app && chown app:app /opt/app
```

Unit do `systemd` (`/etc/systemd/system/app.service`):

```ini
[Unit]
Description=Monolito
After=network-online.target

[Service]
User=app
WorkingDirectory=/opt/app
EnvironmentFile=/opt/app/.env
ExecStart=/usr/bin/java -Xms512m -Xmx1g -jar /opt/app/app.jar
Restart=always
RestartSec=5
TimeoutStopSec=30
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

### Passo 4 — Launch Template + Auto Scaling Group + ALB

```bash
# Target group com health check
aws elbv2 create-target-group --name app-tg --protocol HTTP --port 8080 \
  --vpc-id vpc-xxx --health-check-path /health --health-check-interval-seconds 15 \
  --healthy-threshold-count 2 --unhealthy-threshold-count 3

# ALB + listener HTTPS
aws elbv2 create-load-balancer --name app-alb --type application \
  --subnets subnet-pub-a subnet-pub-b --security-groups sg-alb
aws elbv2 create-listener --load-balancer-arn <alb-arn> --protocol HTTPS --port 443 \
  --certificates CertificateArn=<acm-arn> \
  --default-actions Type=forward,TargetGroupArn=<tg-arn>

# ASG em 2 AZs, ligado ao target group
aws autoscaling create-auto-scaling-group --auto-scaling-group-name app-asg \
  --launch-template LaunchTemplateName=app-lt,Version='$Latest' \
  --min-size 2 --desired-capacity 2 --max-size 6 \
  --vpc-zone-identifier "subnet-app-a,subnet-app-b" \
  --target-group-arns <tg-arn> \
  --health-check-type ELB --health-check-grace-period 120

# Escala por CPU média de 60%
aws autoscaling put-scaling-policy --auto-scaling-group-name app-asg \
  --policy-name cpu60 --policy-type TargetTrackingScaling \
  --target-tracking-configuration '{"PredefinedMetricSpecification":{"PredefinedMetricType":"ASGAverageCPUUtilization"},"TargetValue":60}'
```

> 💡 Prefira `--health-check-type ELB`: assim o ASG substitui instâncias que o **ALB** considera doentes, não só as que a AWS considera desligadas.

### Passo 5 — Pipeline de deploy (CodeDeploy)

`appspec.yml` no pacote:

```yaml
version: 0.0
os: linux
files:
  - source: app.jar
    destination: /opt/app
hooks:
  ApplicationStop:
    - location: scripts/stop.sh      # systemctl stop app
      timeout: 60
  AfterInstall:
    - location: scripts/configure.sh # busca segredos, gera .env
  ApplicationStart:
    - location: scripts/start.sh     # systemctl start app
  ValidateService:
    - location: scripts/health.sh    # curl -f localhost:8080/health (com retry)
      timeout: 120
```

GitHub Actions (resumo):

```yaml
name: deploy
on: { push: { branches: [main] } }
permissions: { id-token: write, contents: read }   # OIDC, sem chave fixa
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: ./mvnw -B package -DskipTests=false
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: arn:aws:iam::123456789012:role/gha-deploy, aws-region: sa-east-1 }
      - run: |
          zip -r bundle.zip appspec.yml scripts target/app.jar
          aws s3 cp bundle.zip s3://app-artifacts/app-${GITHUB_SHA}.zip
          aws deploy create-deployment --application-name app \
            --deployment-group-name prod \
            --deployment-config-name CodeDeployDefault.OneAtATime \
            --s3-location bucket=app-artifacts,key=app-${GITHUB_SHA}.zip,bundleType=zip
```

### Passo 6 — Migrações de banco

Rode migrações (**Flyway, Liquibase, Alembic, Prisma, Rails**) **antes** de trocar o código, em um único lugar (job do pipeline ou hook com *lock*), seguindo o padrão **expand → migrate → contract**:

```mermaid
flowchart LR
    A[1. Expand<br/>adiciona coluna nova<br/>compatível com v1 e v2] --> B[2. Deploy v2<br/>escreve nas duas]
    B --> C[3. Backfill<br/>dados antigos]
    C --> D[4. Contract<br/>remove coluna antiga<br/>no release seguinte]
```

---

## 3. Estratégias de atualização

| Estratégia | Como no EC2 | Downtime | Rollback | Custo extra |
|---|---|---|---|---|
| **In-place rolling** | CodeDeploy `OneAtATime` / `HalfAtATime` | Zero (com ≥2 instâncias) | Redeploy da versão anterior (minutos) | Nenhum |
| **ASG Instance Refresh** | Novo Launch Template (nova AMI) + `start-instance-refresh` | Zero | Novo refresh com o template antigo | Nenhum |
| **Blue/Green** | CodeDeploy cria um ASG novo e troca o target group | Zero | Instantâneo (volta o tráfego) | 2× durante o deploy |
| **Canary** | Dois target groups com pesos no listener (ex.: 90/10) | Zero | Instantâneo | Pequeno |

```mermaid
flowchart LR
    subgraph Rolling
      direction LR
      r1[v1 v1 v1] --> r2[v2 v1 v1] --> r3[v2 v2 v1] --> r4[v2 v2 v2]
    end
    subgraph BlueGreen["Blue/Green"]
      direction LR
      b1[ALB → Blue v1] --> b2[sobe Green v2<br/>e testa] --> b3[ALB → Green v2] --> b4[desliga Blue]
    end
```

---

## 4. Observabilidade e operação

- **Logs:** CloudWatch Agent enviando `/var/log/app/*.log` ou `journald`; retenção de 30 dias.
- **Métricas mínimas:** `TargetResponseTime` p95, `HTTPCode_Target_5XX_Count`, `HealthyHostCount`, CPU/memória (memória precisa do agente).
- **Alarmes:** 5xx > 1% por 5 min; `HealthyHostCount < 2`; CPU do RDS > 80%; conexões do RDS próximas do limite.
- **Patching do SO:** SSM Patch Manager em janela de manutenção, ou nova AMI + Instance Refresh (preferível).
- **Acesso:** SSM Session Manager (sem SSH, auditado).

## 5. Checklist de produção

- [ ] ASG com mínimo 2 instâncias em 2 AZs
- [ ] Health check do ALB em endpoint leve; *deregistration delay* ≈ 30 s
- [ ] Instâncias em subnet privada; sem porta 22; IMDSv2 obrigatório
- [ ] IAM Role da instância com privilégio mínimo (S3 do artefato, Secrets, CloudWatch)
- [ ] RDS Multi-AZ, backups automáticos, *deletion protection*
- [ ] TLS 1.2+ no ALB; HTTP → HTTPS redirecionado
- [ ] AWS WAF no ALB se a API for pública
- [ ] Alarmes + dashboard; *runbook* de rollback testado
- [ ] Savings Plans/Reserved Instances para a capacidade base

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| 502 Bad Gateway | App não ouve na porta do target group ou caiu | Ver `systemctl status app`, porta e SG |
| 504 Gateway Timeout | Requisição > *idle timeout* do ALB (60 s) | Otimize ou torne assíncrono; ajuste o timeout |
| Instâncias entram e saem em loop | *Grace period* curto demais para o boot | Aumente `health-check-grace-period` |
| Usuário "deslogado" aleatoriamente | Sessão em memória | Sessão em Redis/JWT; *sticky sessions* só como paliativo |
| Job agendado roda em dobro | Cada instância roda o cron | Lock distribuído (ShedLock, Redis) ou EventBridge Scheduler |
| "Too many connections" no RDS | Pool por instância × nº de instâncias | Dimensione o pool; use RDS Proxy |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
