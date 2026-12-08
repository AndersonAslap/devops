"""
Gera todos os diagramas de arquitetura (SVG) do material.

Uso (a partir da raiz do repositório):
    python3 _ferramentas/diagramas.py            # gera os SVGs
    python3 _ferramentas/diagramas.py --png DIR  # também gera PNGs (requer cairosvg)

Cada entrada de DIAGRAMAS é: caminho de saída -> especificação.
Coordenadas em células de grade: (coluna, linha). Ver svgkit.py.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgkit import render  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TAG_MONO = "BACKEND · MONOLITO"
TAG_DIST = "BACKEND · DISTRIBUÍDO"
TAG_MICRO = "BACKEND · MICROSSERVIÇOS"
TAG_FRONT = "FRONTEND · MONOLITO"

D: dict[str, dict] = {}

# ==========================================================================
# BACKEND · MONOLITO
# ==========================================================================
D["backend/monolito/ec2/arquitetura.svg"] = {
    "title": "Monolito em Amazon EC2",
    "subtitle": "ALB + Auto Scaling Group em 2 AZs + RDS Multi-AZ + deploy via CodeDeploy/SSM",
    "tag": TAG_MONO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.1, 4.45)},
        {"style": "region", "label": "Região (ex.: sa-east-1)", "box": (2.0, 0.25, 7.0, 4.35)},
        {"style": "vpc", "label": "VPC 10.0.0.0/16", "box": (2.08, 0.5, 6.92, 3.35)},
        {"style": "az", "label": "Availability Zone A", "box": (3.1, 0.72, 6.85, 2.0)},
        {"style": "az", "label": "Availability Zone B", "box": (3.1, 2.03, 6.85, 3.28)},
        {"style": "private", "label": "Subnet privada (app)", "box": (3.2, 0.97, 4.85, 1.95)},
        {"style": "private", "label": "Subnet privada (app)", "box": (3.2, 2.28, 4.85, 3.23)},
        {"style": "private", "label": "Subnet privada (dados)", "box": (5.0, 0.97, 6.75, 1.95)},
        {"style": "private", "label": "Subnet privada (dados)", "box": (5.0, 2.28, 6.75, 3.23)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.65)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.65)},
        {"id": "alb", "kind": "alb", "at": (2.1, 1.65), "sub": "subnets públicas + ACM"},
        {"id": "e1", "kind": "ec2", "at": (3.5, 1.05), "label": "EC2 · app", "sub": "ASG (min 2)"},
        {"id": "e2", "kind": "ec2", "at": (3.5, 2.33), "label": "EC2 · app", "sub": "ASG (min 2)"},
        {"id": "d1", "kind": "rds", "at": (5.35, 1.05), "label": "RDS primário"},
        {"id": "d2", "kind": "rds", "at": (5.35, 2.33), "label": "RDS standby", "sub": "réplica síncrona"},
        {"id": "gh", "kind": "github", "at": (0, 3.45)},
        {"id": "s3", "kind": "s3", "at": (2.3, 3.45), "label": "S3 (artefatos)"},
        {"id": "cd", "kind": "codedeploy", "at": (3.5, 3.45), "label": "CodeDeploy / SSM"},
        {"id": "sm", "kind": "secrets", "at": (4.6, 3.45)},
        {"id": "cw", "kind": "cloudwatch", "at": (5.75, 3.45), "sub": "logs · métricas · alarmes"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Usuário resolve api.empresa.com no Route 53"},
        {"from": "r53", "to": "alb", "step": 2, "desc": "HTTPS chega ao ALB (certificado do ACM)"},
        {"from": "alb", "to": "e1", "route": "vh", "step": 3, "desc": "ALB envia para instâncias saudáveis (health check)"},
        {"from": "alb", "to": "e2", "route": "vh"},
        {"from": "e1", "to": "d1", "step": 4, "desc": "Monolito lê/escreve no RDS (endpoint único)"},
        {"from": "e2", "to": "d1", "via": [(4.45, 2.33), (4.45, 1.05)], "color": "#7D8998"},
        {"from": "d1", "to": "d2", "dashed": True, "color": "#C925D1"},
        {"from": "gh", "to": "s3", "dashed": True, "step": 5, "desc": "CI gera o build e envia o artefato ao S3"},
        {"from": "s3", "to": "cd", "dashed": True, "step": 6, "desc": "CodeDeploy faz rolling/blue-green nas instâncias"},
        {"from": "cd", "to": "e2", "dashed": True, "color": "#C925D1"},
    ],
}

D["backend/monolito/vm/arquitetura.svg"] = {
    "title": "Monolito em Máquinas Virtuais",
    "subtitle": "On-premises ou qualquer nuvem (VMware, Proxmox, Azure VM, GCE, OCI) — VIP + LB + VMs de app + banco",
    "tag": TAG_MONO,
    "groups": [
        {"style": "datacenter", "label": "Data Center / Provedor de nuvem", "box": (1.9, 0, 7.75, 4.4)},
        {"style": "generic", "label": "Rede DMZ", "box": (2.0, 0.6, 4.0, 2.75)},
        {"style": "generic", "label": "Rede de aplicação", "box": (4.1, 0.25, 5.4, 3.25)},
        {"style": "generic", "label": "Rede de dados", "box": (5.5, 0.25, 7.0, 3.25)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.45)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.45), "label": "DNS"},
        {"id": "fw", "kind": "firewall", "at": (2.05, 1.45), "sub": "só 80/443"},
        {"id": "lb", "kind": "keepalived", "at": (3.0, 1.45), "label": "HAProxy/NGINX", "sub": "VIP ativo/passivo", "stack": 2},
        {"id": "a1", "kind": "vm", "at": (4.25, 0.5), "label": "VM app-01", "sub": "systemd · :8080"},
        {"id": "a2", "kind": "vm", "at": (4.25, 1.95), "label": "VM app-02", "sub": "systemd · :8080"},
        {"id": "p1", "kind": "db", "at": (5.75, 0.5), "label": "VM db-01", "sub": "PostgreSQL primário"},
        {"id": "p2", "kind": "db", "at": (5.75, 1.95), "label": "VM db-02", "sub": "réplica (streaming)"},
        {"id": "gh", "kind": "cicd", "at": (0, 3.45), "label": "Pipeline CI", "sub": "Jenkins/GitLab/GHA"},
        {"id": "an", "kind": "ansible", "at": (4.25, 3.45), "sub": "playbook de deploy"},
        {"id": "mon", "kind": "prometheus", "at": (6.7, 3.45), "label": "Prometheus\n+ Grafana"},
        {"id": "bk", "kind": "server", "at": (5.6, 3.45), "label": "Backup", "sub": "pgBackRest / snapshots"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "DNS aponta para o IP público (VIP)"},
        {"from": "dns", "to": "fw", "step": 2, "desc": "Firewall libera apenas 80/443 até o balanceador"},
        {"from": "fw", "to": "lb"},
        {"from": "lb", "to": "a1", "route": "vh", "step": 3, "desc": "Balanceador distribui entre as VMs de aplicação"},
        {"from": "lb", "to": "a2", "route": "vh"},
        {"from": "a1", "to": "p1", "step": 4, "desc": "Aplicação acessa o PostgreSQL primário"},
        {"from": "a2", "to": "p1", "via": [(5.0, 1.95), (5.0, 0.5)], "color": "#7D8998"},
        {"from": "p1", "to": "p2", "dashed": True, "label": "replicação", "color": "#336791"},
        {"from": "gh", "to": "an", "dashed": True, "step": 5, "desc": "CI chama o Ansible, que faz deploy VM a VM (rolling)"},
        {"from": "an", "to": "a2", "dashed": True, "color": "#EE0000"},
    ],
}

D["backend/monolito/eks/arquitetura.svg"] = {
    "title": "Monolito no Amazon EKS (Kubernetes)",
    "subtitle": "Uma única imagem, um Deployment com N réplicas, HPA e Ingress via AWS Load Balancer Controller",
    "tag": TAG_MONO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.15, 4.45)},
        {"style": "vpc", "label": "VPC", "box": (2.0, 0.25, 7.05, 3.15)},
        {"style": "k8s", "label": "Cluster EKS", "box": (3.05, 0.5, 5.45, 3.08)},
        {"style": "namespace", "label": "namespace: monolito", "box": (3.15, 0.75, 5.37, 3.0)},
        {"style": "private", "label": "Subnet privada (dados)", "box": (5.6, 1.6, 6.95, 3.0)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.85)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.85)},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.85), "sub": "criado pelo Ingress"},
        {"id": "svc", "kind": "ingress", "at": (3.2, 1.85), "label": "Service", "sub": "ClusterIP"},
        {"id": "pods", "kind": "pod", "at": (4.3, 1.85), "label": "Deployment", "sub": "3+ Pods", "stack": 3},
        {"id": "hpa", "kind": "k8s", "at": (4.3, 0.8), "label": "HPA", "sub": "CPU / req/s"},
        {"id": "rds", "kind": "rds", "at": (5.85, 1.85), "label": "Amazon RDS"},
        {"id": "gh", "kind": "github", "at": (0, 3.4)},
        {"id": "ecr", "kind": "ecr", "at": (4.3, 3.4)},
        {"id": "argo", "kind": "argocd", "at": (2.6, 3.4), "sub": "GitOps (opcional)"},
        {"id": "cw", "kind": "cloudwatch", "at": (5.85, 3.4), "label": "CloudWatch / Prometheus"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "DNS resolve para o ALB"},
        {"from": "r53", "to": "alb", "step": 2, "desc": "ALB (provisionado pelo Ingress) termina TLS"},
        {"from": "alb", "to": "svc", "step": 3, "desc": "Tráfego vai ao Service, que balanceia entre Pods"},
        {"from": "svc", "to": "pods"},
        {"from": "hpa", "to": "pods", "dashed": True, "label": "escala", "color": "#326CE5"},
        {"from": "pods", "to": "rds", "step": 4, "desc": "Pods acessam o RDS fora do cluster"},
        {"from": "gh", "to": "argo", "dashed": True, "step": 5, "desc": "CI faz build da imagem e atualiza o manifest (tag)"},
        {"from": "argo", "to": "ecr", "dashed": True, "noarrow": True, "color": "#BFC6D1"},
        {"from": "ecr", "to": "pods", "dashed": True, "label": "pull", "step": 6,
         "desc": "Rolling update: novos Pods puxam a imagem do ECR"},
    ],
}

D["backend/monolito/container-gerenciado/arquitetura.svg"] = {
    "title": "Monolito em Container Gerenciado (ECS Fargate)",
    "subtitle": "Sem servidores para administrar: Task Definition + Service + ALB. Alternativas: App Runner, Cloud Run, Azure Container Apps",
    "tag": TAG_MONO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.15, 4.45)},
        {"style": "vpc", "label": "VPC", "box": (2.0, 0.25, 7.05, 3.15)},
        {"style": "cluster", "label": "Cluster ECS", "box": (3.05, 0.5, 5.4, 3.08)},
        {"style": "service", "label": "Service: monolito (desired=2)", "box": (3.15, 0.78, 4.6, 3.0)},
        {"style": "private", "label": "Subnet privada (dados)", "box": (5.6, 1.15, 6.95, 2.3)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.45)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.45)},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.45), "sub": "target type: ip"},
        {"id": "t1", "kind": "fargate", "at": (3.4, 0.88), "label": "Task (Fargate)", "sub": "AZ A"},
        {"id": "t2", "kind": "fargate", "at": (3.4, 1.98), "label": "Task (Fargate)", "sub": "AZ B"},
        {"id": "as", "kind": "cloudwatch", "at": (4.55, 1.45), "label": "Auto Scaling", "sub": "target tracking"},
        {"id": "rds", "kind": "rds", "at": (5.85, 1.25), "label": "Amazon RDS"},
        {"id": "gh", "kind": "github", "at": (0, 3.4)},
        {"id": "ecr", "kind": "ecr", "at": (3.4, 3.4)},
        {"id": "sm", "kind": "secrets", "at": (4.55, 3.4), "sub": "injetado na Task"},
        {"id": "cw", "kind": "cloudwatch", "at": (5.85, 3.4), "label": "CloudWatch Logs", "sub": "awslogs driver"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "DNS resolve para o ALB"},
        {"from": "r53", "to": "alb", "step": 2, "desc": "ALB termina TLS e encaminha para o target group"},
        {"from": "alb", "to": "t1", "route": "vh", "step": 3, "desc": "Targets são os IPs das Tasks (awsvpc)"},
        {"from": "alb", "to": "t2", "route": "vh"},
        {"from": "t1", "to": "rds", "via": [(5.0, 0.88), (5.0, 1.25)], "step": 4, "desc": "Tasks acessam o RDS (Security Group liberado)"},
        {"from": "gh", "to": "ecr", "dashed": True, "step": 5, "desc": "CI faz push da imagem e registra nova Task Definition"},
        {"from": "ecr", "to": "t2", "dashed": True, "label": "pull", "step": 6, "desc": "ECS troca Tasks (rolling ou blue/green)"},
    ],
}

D["backend/monolito/serverless/arquitetura.svg"] = {
    "title": "Monolito Serverless (\"Lambdalith\")",
    "subtitle": "Toda a API em uma única função Lambda atrás do API Gateway — framework web + adapter (Mangum, Lambda Web Adapter, serverless-http)",
    "tag": TAG_MONO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.15, 3.95)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 7.05, 3.85)},
        {"style": "vpc", "label": "VPC (opcional — só se usar RDS)", "box": (4.45, 0.55, 6.95, 2.55)},
        {"style": "private", "label": "Subnet privada", "box": (4.55, 0.82, 6.85, 2.47)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.3)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.3)},
        {"id": "api", "kind": "apigw", "at": (2.1, 1.3), "label": "API Gateway", "sub": "HTTP API · /{proxy+}"},
        {"id": "fn", "kind": "lambda", "at": (3.3, 1.3), "label": "Lambda: api", "sub": "monolito inteiro"},
        {"id": "px", "kind": "rds", "at": (4.7, 1.3), "label": "RDS Proxy", "sub": "pool de conexões"},
        {"id": "db", "kind": "aurora", "at": (5.85, 1.3), "label": "Aurora Serverless v2"},
        {"id": "ddb", "kind": "dynamodb", "at": (3.3, 0.15), "sub": "alternativa sem VPC"},
        {"id": "s3", "kind": "s3", "at": (3.3, 2.75), "label": "S3", "sub": "uploads / arquivos"},
        {"id": "cfn", "kind": "cicd", "at": (2.1, 2.75), "label": "CloudFormation", "sub": "versão + alias", "color": "#E7157B"},
        {"id": "sam", "kind": "cicd", "at": (0, 2.75), "label": "SAM / CDK / Serverless", "sub": "deploy via CloudFormation"},
        {"id": "sm", "kind": "secrets", "at": (4.7, 2.75), "label": "Secrets Manager"},
        {"id": "cw", "kind": "cloudwatch", "at": (5.85, 2.75), "sub": "logs + X-Ray"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "DNS (domínio customizado) aponta para o API Gateway"},
        {"from": "r53", "to": "api", "step": 2, "desc": "API Gateway valida, aplica throttling e chama a Lambda"},
        {"from": "api", "to": "fn", "step": 3, "desc": "Lambda roteia internamente (Express/FastAPI/Spring)"},
        {"from": "fn", "to": "px", "step": 4, "desc": "Conexões ao banco passam pelo RDS Proxy"},
        {"from": "px", "to": "db"},
        {"from": "fn", "to": "ddb", "dashed": True, "color": "#C925D1"},
        {"from": "fn", "to": "s3", "dashed": True, "color": "#7AA116"},
        {"from": "sam", "to": "cfn", "dashed": True, "step": 5,
         "desc": "Deploy: empacota código, publica versão e move o alias (canary)"},
        {"from": "cfn", "to": "api", "dashed": True, "color": "#E7157B", "label": "atualiza stack"},
    ],
}

D["backend/monolito/nginx/arquitetura.svg"] = {
    "title": "Monolito atrás do NGINX (reverse proxy)",
    "subtitle": "NGINX termina TLS, serve estáticos, comprime, limita taxa e balanceia entre processos/instâncias da aplicação",
    "tag": TAG_MONO,
    "groups": [
        {"style": "server", "label": "Servidor Linux (EC2, VM ou bare metal)", "box": (1.9, 0.0, 5.15, 3.55)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.4)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.4), "label": "DNS"},
        {"id": "ng", "kind": "nginx", "at": (2.2, 1.4), "sub": "upstream app_servers"},
        {"id": "cb", "kind": "certbot", "at": (2.2, 2.55), "sub": "renovação automática"},
        {"id": "st", "kind": "static", "at": (2.2, 0.25), "label": "/var/www/static", "sub": "servido direto"},
        {"id": "a1", "kind": "app", "at": (3.8, 0.55), "label": "App :8001", "sub": "systemd · gunicorn/pm2"},
        {"id": "a2", "kind": "app", "at": (3.8, 1.55), "label": "App :8002", "sub": "systemd"},
        {"id": "a3", "kind": "app", "at": (3.8, 2.55), "label": "App :8003", "sub": "systemd"},
        {"id": "db", "kind": "db", "at": (5.6, 1.55), "label": "PostgreSQL", "sub": "gerenciado ou outra VM"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "DNS aponta o domínio para o IP do servidor"},
        {"from": "dns", "to": "ng", "step": 2, "desc": "NGINX recebe :443, termina TLS, aplica gzip/rate-limit"},
        {"from": "cb", "to": "ng", "dashed": True, "color": "#DD344C"},
        {"from": "ng", "to": "st", "label": "location /static", "color": "#7AA116", "step": 3,
         "desc": "Arquivos estáticos são servidos pelo próprio NGINX"},
        {"from": "ng", "to": "a1", "via": [(3.05, 1.4), (3.05, 0.55)]},
        {"from": "ng", "to": "a2", "via": [(3.05, 1.4), (3.05, 1.55)], "step": 4, "lseg": 0,
         "desc": "Demais rotas vão para o upstream (least_conn / round-robin)"},
        {"from": "ng", "to": "a3", "via": [(3.05, 1.4), (3.05, 2.55)]},
        {"from": "a2", "to": "db", "step": 5, "desc": "Aplicação acessa o banco"},
    ],
}

# ==========================================================================
# BACKEND · DISTRIBUÍDO
# ==========================================================================
D["backend/distribuido/ec2/arquitetura.svg"] = {
    "title": "Sistema Distribuído em Amazon EC2",
    "subtitle": "API stateless + fila + workers assíncronos, cada camada com seu Auto Scaling Group",
    "tag": TAG_DIST,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 4.45)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 8.0, 4.35)},
        {"style": "private", "label": "ASG · API", "box": (3.1, 1.15, 4.35, 2.4)},
        {"style": "private", "label": "ASG · Workers", "box": (5.6, 1.2, 6.85, 2.4)},
        {"style": "private", "label": "Dados", "box": (5.6, 2.7, 6.85, 3.85)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.3)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.3)},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.3)},
        {"id": "api", "kind": "ec2", "at": (3.25, 1.3), "label": "EC2 · API", "sub": "stateless", "stack": 3},
        {"id": "sqs", "kind": "sqs", "at": (4.45, 1.3), "sub": "jobs + DLQ"},
        {"id": "wk", "kind": "ec2", "at": (5.75, 1.3), "label": "EC2 · Worker", "sub": "consome a fila", "stack": 3},
        {"id": "s3", "kind": "s3", "at": (7.0, 1.3), "sub": "arquivos gerados"},
        {"id": "ec", "kind": "elasticache", "at": (3.25, 0.12), "label": "ElastiCache Redis", "sub": "sessão + cache"},
        {"id": "rds", "kind": "rds", "at": (5.75, 2.8), "label": "Amazon RDS", "sub": "Multi-AZ"},
        {"id": "cw", "kind": "cloudwatch", "at": (4.45, 2.8), "label": "CloudWatch", "sub": "escala pela fila"},
        {"id": "sch", "kind": "eventbridge", "at": (7.0, 2.8), "label": "EventBridge Scheduler", "sub": "publica jobs agendados"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Cliente resolve o domínio"},
        {"from": "r53", "to": "alb", "step": 2, "desc": "ALB distribui entre as instâncias da API"},
        {"from": "alb", "to": "api"},
        {"from": "api", "to": "ec", "dashed": True, "color": "#C925D1"},
        {"from": "api", "to": "sqs", "step": 3, "desc": "API responde rápido e enfileira o trabalho pesado"},
        {"from": "sqs", "to": "wk", "step": 4, "desc": "Workers fazem long polling e processam em paralelo"},
        {"from": "wk", "to": "s3", "color": "#7AA116"},
        {"from": "api", "to": "rds", "via": [(3.25, 3.65), (5.75, 3.65)], "step": 5, "lseg": 1, "desc": "API e workers compartilham o banco"},
        {"from": "wk", "to": "rds"},
        {"from": "sqs", "to": "cw", "dashed": True, "color": "#E7157B", "step": 6,
         "desc": "Alarme de profundidade da fila escala o ASG de workers"},
    ],
}

D["backend/distribuido/vm/arquitetura.svg"] = {
    "title": "Sistema Distribuído em Máquinas Virtuais",
    "subtitle": "Camadas separadas em grupos de VMs: balanceador, API, broker de mensagens, workers, cache e banco",
    "tag": TAG_DIST,
    "groups": [
        {"style": "datacenter", "label": "Data Center / Nuvem (IaaS)", "box": (1.9, 0, 8.1, 4.1)},
        {"style": "generic", "label": "Pool API", "box": (3.1, 1.02, 4.35, 2.3)},
        {"style": "generic", "label": "Cluster broker", "box": (4.4, 1.02, 5.6, 2.3)},
        {"style": "generic", "label": "Pool Workers", "box": (5.65, 1.02, 6.9, 2.3)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.25)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.25), "label": "DNS"},
        {"id": "lb", "kind": "keepalived", "at": (2.05, 1.25), "label": "HAProxy", "sub": "VIP + Keepalived", "stack": 2},
        {"id": "api", "kind": "vm", "at": (3.25, 1.25), "label": "VMs · API", "sub": "3 nós", "stack": 3},
        {"id": "mq", "kind": "rabbitmq", "at": (4.5, 1.25), "label": "RabbitMQ", "sub": "quorum queues", "stack": 3},
        {"id": "wk", "kind": "vm", "at": (5.75, 1.25), "label": "VMs · Workers", "sub": "N nós", "stack": 3},
        {"id": "obj", "kind": "s3", "at": (7.0, 1.25), "label": "MinIO / Object Storage"},
        {"id": "rd", "kind": "redis", "at": (3.25, 0.05), "label": "Redis", "sub": "Sentinel"},
        {"id": "pg", "kind": "db", "at": (5.75, 2.75), "label": "PostgreSQL", "sub": "primário + réplicas (Patroni)", "stack": 2},
        {"id": "mon", "kind": "prometheus", "at": (4.5, 2.75), "label": "Prometheus/Grafana", "sub": "+ Loki"},
        {"id": "an", "kind": "ansible", "at": (2.05, 2.75), "sub": "provisiona + deploy"},
        {"id": "cr", "kind": "scheduler", "at": (7.0, 2.75), "label": "Scheduler", "sub": "cron / Quartz (líder)"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "DNS aponta para o VIP do balanceador"},
        {"from": "dns", "to": "lb"},
        {"from": "lb", "to": "api", "step": 2, "desc": "HAProxy balanceia as VMs da API (health checks)"},
        {"from": "api", "to": "rd", "dashed": True, "color": "#D82C20"},
        {"from": "api", "to": "mq", "step": 3, "desc": "API publica mensagens no RabbitMQ"},
        {"from": "mq", "to": "wk", "step": 4, "desc": "Workers consomem com ack manual e retry"},
        {"from": "wk", "to": "obj", "color": "#7AA116"},
        {"from": "api", "to": "pg", "via": [(3.25, 2.75), (3.85, 2.75), (3.85, 3.55), (5.75, 3.55)],
         "step": 5, "desc": "Todos compartilham o PostgreSQL em HA"},
        {"from": "wk", "to": "pg"},
        {"from": "an", "to": "api", "dashed": True, "color": "#EE0000", "via": [(2.65, 2.75), (2.65, 1.95), (3.25, 1.95)]},
        {"from": "cr", "to": "mq", "dashed": True, "via": [(7.0, 2.2), (4.5, 2.2)], "color": "#FF6600"},
    ],
}

D["backend/distribuido/eks/arquitetura.svg"] = {
    "title": "Sistema Distribuído no Amazon EKS",
    "subtitle": "Deployments separados para API e workers, KEDA escalando pela fila, CronJob para tarefas agendadas",
    "tag": TAG_DIST,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.3, 4.55)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 7.2, 4.47)},
        {"style": "k8s", "label": "Cluster EKS", "box": (3.05, 0.5, 5.9, 4.4)},
        {"style": "namespace", "label": "ns: app", "box": (3.15, 0.75, 5.8, 4.32)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 0.95)},
        {"id": "r53", "kind": "route53", "at": (0.95, 0.95)},
        {"id": "alb", "kind": "alb", "at": (2.05, 0.95), "sub": "Ingress"},
        {"id": "api", "kind": "pod", "at": (3.3, 0.95), "label": "Deployment: api", "sub": "HPA (CPU)", "stack": 3},
        {"id": "keda", "kind": "k8s", "at": (3.3, 2.25), "label": "KEDA", "sub": "ScaledObject"},
        {"id": "wk", "kind": "pod", "at": (4.6, 2.25), "label": "Deployment: worker", "sub": "0..50 réplicas · grava no S3", "stack": 3},
        {"id": "cj", "kind": "scheduler", "at": (4.6, 3.3), "label": "CronJob", "sub": "relatórios 02:00", "color": "#326CE5"},
        {"id": "sqs", "kind": "sqs", "at": (6.2, 2.25), "sub": "+ DLQ"},
        {"id": "ec", "kind": "elasticache", "at": (6.2, 0.95), "label": "ElastiCache"},
        {"id": "rds", "kind": "rds", "at": (6.2, 3.3), "label": "Amazon RDS"},
        {"id": "gh", "kind": "github", "at": (0, 3.3)},
        {"id": "ecr", "kind": "ecr", "at": (2.05, 3.3)},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Requisição chega pelo DNS"},
        {"from": "r53", "to": "alb"},
        {"from": "alb", "to": "api", "step": 2, "desc": "ALB/Ingress encaminha para os Pods da API"},
        {"from": "api", "to": "ec", "dashed": True, "color": "#C925D1", "label": "cache"},
        {"from": "api", "to": "sqs", "via": [(3.3, 1.6), (6.2, 1.6)], "step": 3, "lseg": 1,
         "desc": "API publica o job na fila (IRSA dá permissão)"},
        {"from": "sqs", "to": "wk", "step": 4, "desc": "Workers consomem; KEDA escala por mensagens visíveis"},
        {"from": "keda", "to": "wk", "dashed": True, "color": "#326CE5", "label": "escala"},
        {"from": "cj", "to": "rds", "step": 5, "desc": "CronJob e Pods acessam o RDS"},
        {"from": "gh", "to": "ecr", "dashed": True, "step": 6, "desc": "CI publica imagens versionadas; Helm/Argo CD aplica"},
    ],
}

D["backend/distribuido/container-gerenciado/arquitetura.svg"] = {
    "title": "Sistema Distribuído em ECS Fargate",
    "subtitle": "Um Service para a API, outro para os workers (escala pela fila) e Scheduled Tasks para jobs periódicos",
    "tag": TAG_DIST,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.2, 4.55)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 8.1, 4.47)},
        {"style": "cluster", "label": "Cluster ECS (Fargate)", "box": (3.05, 0.5, 5.9, 4.38)},
        {"style": "service", "label": "Service: api", "box": (3.15, 0.75, 4.4, 1.88)},
        {"style": "service", "label": "Service: worker", "box": (4.45, 2.1, 5.8, 3.2)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 0.95)},
        {"id": "r53", "kind": "route53", "at": (0.95, 0.95)},
        {"id": "alb", "kind": "alb", "at": (2.05, 0.95)},
        {"id": "api", "kind": "fargate", "at": (3.3, 0.95), "label": "Tasks API", "sub": "2..10", "stack": 3},
        {"id": "wk", "kind": "fargate", "at": (4.6, 2.25), "label": "Tasks Worker", "sub": "0..30 (Spot)", "stack": 3},
        {"id": "job", "kind": "fargate", "at": (3.3, 3.35), "label": "Scheduled Task", "sub": "RunTask"},
        {"id": "sqs", "kind": "sqs", "at": (6.2, 2.25)},
        {"id": "ec", "kind": "elasticache", "at": (6.2, 0.95)},
        {"id": "rds", "kind": "rds", "at": (6.2, 3.35), "label": "Amazon RDS"},
        {"id": "eb", "kind": "eventbridge", "at": (2.05, 3.35), "label": "EventBridge Scheduler", "sub": "cron(0 2 * * ? *)"},
        {"id": "cw", "kind": "cloudwatch", "at": (7.25, 2.25), "label": "Alarme", "sub": "msgs na fila"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Requisição chega ao ALB"},
        {"from": "r53", "to": "alb"},
        {"from": "alb", "to": "api", "step": 2, "desc": "Service da API registra as Tasks no target group"},
        {"from": "api", "to": "ec", "dashed": True, "color": "#C925D1", "label": "cache"},
        {"from": "api", "to": "sqs", "via": [(3.3, 1.6), (6.2, 1.6)], "step": 3, "lseg": 1, "desc": "API enfileira jobs"},
        {"from": "sqs", "to": "wk", "step": 4, "desc": "Workers (sem ALB) consomem a fila"},
        {"from": "sqs", "to": "cw", "dashed": True, "color": "#E7157B", "step": 5,
         "desc": "Step scaling ajusta o desired count dos workers"},
        {"from": "eb", "to": "job", "step": 6, "desc": "Scheduler dispara a Task agendada"},
        {"from": "job", "to": "rds"},
    ],
}

D["backend/distribuido/serverless/arquitetura.svg"] = {
    "title": "Sistema Distribuído Serverless",
    "subtitle": "Funções desacopladas por filas e eventos: API síncrona, processamento assíncrono e orquestração com Step Functions",
    "tag": TAG_DIST,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 3.1)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 8.0, 3.0)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 0.55)},
        {"id": "r53", "kind": "route53", "at": (0.95, 0.55)},
        {"id": "api", "kind": "apigw", "at": (2.1, 0.55), "label": "API Gateway"},
        {"id": "fa", "kind": "lambda", "at": (3.3, 0.55), "label": "Lambda: api", "sub": "síncrona"},
        {"id": "sqs", "kind": "sqs", "at": (4.55, 0.55), "sub": "+ DLQ"},
        {"id": "fw", "kind": "lambda", "at": (5.8, 0.55), "label": "Lambda: worker", "sub": "batch 10 msgs"},
        {"id": "ddb", "kind": "dynamodb", "at": (3.3, 1.95), "sub": "on-demand"},
        {"id": "sf", "kind": "stepfunctions", "at": (5.8, 1.95), "sub": "fluxo longo / retries"},
        {"id": "s3", "kind": "s3", "at": (7.05, 0.55)},
        {"id": "eb", "kind": "eventbridge", "at": (4.55, 1.95), "label": "EventBridge", "sub": "agenda + eventos"},
        {"id": "cw", "kind": "cloudwatch", "at": (2.1, 1.95), "sub": "logs · X-Ray"},
        {"id": "fj", "kind": "lambda", "at": (7.05, 1.95), "label": "Lambdas de etapa"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Cliente chama a API"},
        {"from": "r53", "to": "api"},
        {"from": "api", "to": "fa", "step": 2, "desc": "Lambda da API valida, grava e responde 202"},
        {"from": "fa", "to": "ddb", "color": "#C925D1"},
        {"from": "fa", "to": "sqs", "step": 3, "desc": "Trabalho pesado vai para a fila"},
        {"from": "sqs", "to": "fw", "step": 4, "desc": "Event source mapping invoca o worker em lotes"},
        {"from": "fw", "to": "s3", "color": "#7AA116"},
        {"from": "eb", "to": "sf", "step": 5, "desc": "Regra/agenda inicia a Step Function"},
        {"from": "sf", "to": "fj", "step": 6, "desc": "Step Functions orquestra etapas com retry/compensação"},
    ],
}

D["backend/distribuido/nginx/arquitetura.svg"] = {
    "title": "Sistema Distribuído com NGINX como Load Balancer",
    "subtitle": "Par de NGINX em alta disponibilidade (VIP) balanceando nós de API em vários servidores; workers e broker atrás",
    "tag": TAG_DIST,
    "groups": [
        {"style": "generic", "label": "Camada de borda (HA)", "box": (1.9, 0.0, 3.1, 3.0)},
        {"style": "server", "label": "Servidor A", "box": (3.3, 0.0, 4.55, 1.3)},
        {"style": "server", "label": "Servidor B", "box": (3.3, 1.4, 4.55, 2.7)},
        {"style": "server", "label": "Servidor C", "box": (3.3, 2.8, 4.55, 4.1)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.4)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.4), "label": "DNS"},
        {"id": "vip", "kind": "keepalived", "at": (2.0, 0.2), "label": "VIP", "sub": "Keepalived (VRRP)"},
        {"id": "ng", "kind": "nginx", "at": (2.0, 1.4), "label": "NGINX ativo", "sub": "+ standby", "stack": 2},
        {"id": "a1", "kind": "app", "at": (3.45, 0.12), "label": "api-1 :8080"},
        {"id": "a2", "kind": "app", "at": (3.45, 1.52), "label": "api-2 :8080"},
        {"id": "a3", "kind": "app", "at": (3.45, 2.92), "label": "api-3 :8080"},
        {"id": "mq", "kind": "rabbitmq", "at": (5.0, 1.4), "label": "RabbitMQ / Redis", "sub": "fila"},
        {"id": "wk", "kind": "worker", "at": (6.2, 1.4), "label": "Workers", "stack": 3},
        {"id": "db", "kind": "db", "at": (6.2, 2.92), "label": "PostgreSQL"},
        {"id": "rd", "kind": "redis", "at": (5.0, 0.12), "label": "Redis", "sub": "sessões compartilhadas"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "DNS aponta para o IP virtual (VIP)"},
        {"from": "dns", "to": "ng", "step": 2, "desc": "NGINX que detém o VIP recebe e termina TLS"},
        {"from": "vip", "to": "ng", "dashed": True, "color": "#5A6B86"},
        {"from": "ng", "to": "a1", "via": [(2.75, 1.4), (2.75, 0.12)], "step": 3, "lseg": 2, "desc": "upstream least_conn + max_fails entre os servidores"},
        {"from": "ng", "to": "a2", "via": [(2.75, 1.4), (2.75, 1.52)]},
        {"from": "ng", "to": "a3", "via": [(2.75, 1.4), (2.75, 2.92)]},
        {"from": "a2", "to": "mq", "via": [(4.6, 1.52), (4.6, 1.4)], "step": 4, "desc": "API publica jobs; workers processam"},
        {"from": "a1", "to": "rd", "dashed": True, "color": "#D82C20"},
        {"from": "mq", "to": "wk"},
        {"from": "wk", "to": "db", "step": 5, "desc": "Estado persistido no banco compartilhado"},
        {"from": "a3", "to": "db"},
    ],
}

# ==========================================================================
# BACKEND · MICROSSERVIÇOS
# ==========================================================================
D["backend/microsservicos/ec2/arquitetura.svg"] = {
    "title": "Microsserviços em Amazon EC2",
    "subtitle": "ALB com roteamento por caminho, um ASG por serviço, banco por serviço e eventos via SNS/SQS",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 4.45)},
        {"style": "vpc", "label": "VPC", "box": (2.0, 0.25, 8.0, 4.35)},
        {"style": "private", "label": "ASG · users", "box": (3.15, 0.5, 4.4, 1.55)},
        {"style": "private", "label": "ASG · orders", "box": (3.15, 1.75, 4.4, 2.8)},
        {"style": "private", "label": "ASG · payments", "box": (3.15, 3.0, 4.4, 4.05)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.8)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.8)},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.8), "sub": "regras por path"},
        {"id": "s1", "kind": "ec2", "at": (3.3, 0.55), "label": "users-svc", "stack": 2},
        {"id": "s2", "kind": "ec2", "at": (3.3, 1.8), "label": "orders-svc", "stack": 2},
        {"id": "s3", "kind": "ec2", "at": (3.3, 3.05), "label": "payments-svc", "stack": 2},
        {"id": "d1", "kind": "rds", "at": (4.75, 0.55), "label": "RDS users"},
        {"id": "d2", "kind": "dynamodb", "at": (4.75, 1.8), "label": "DynamoDB orders"},
        {"id": "d3", "kind": "rds", "at": (4.75, 3.05), "label": "RDS payments"},
        {"id": "sns", "kind": "sns", "at": (6.1, 1.8), "label": "SNS", "sub": "OrderCreated"},
        {"id": "q", "kind": "sqs", "at": (7.1, 3.05), "label": "SQS payments"},
        {"id": "cm", "kind": "cloudmap", "at": (6.1, 0.55), "sub": "service discovery"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Cliente chama api.empresa.com"},
        {"from": "r53", "to": "alb"},
        {"from": "alb", "to": "s1", "route": "vh", "label": "/users/*", "step": 2,
         "desc": "Listener rules do ALB roteiam por path para cada target group"},
        {"from": "alb", "to": "s2", "label": "/orders/*"},
        {"from": "alb", "to": "s3", "route": "vh", "label": "/payments/*"},
        {"from": "s1", "to": "d1", "step": 3, "desc": "Cada serviço é dono do seu banco (database per service)"},
        {"from": "s2", "to": "d2"},
        {"from": "s3", "to": "d3"},
        {"from": "s2", "to": "sns", "via": [(4.15, 1.8), (4.15, 2.45), (6.1, 2.45)], "step": 4,
         "desc": "orders publica evento de domínio no SNS"},
        {"from": "sns", "to": "q", "route": "hv", "via": [(6.1, 3.05)], "step": 5,
         "desc": "Fan-out para a fila do payments (assíncrono)"},
        {"from": "q", "to": "s3", "via": [(7.1, 3.78), (3.3, 3.78)], "dashed": True, "color": "#E7157B"},
    ],
}

D["backend/microsservicos/vm/arquitetura.svg"] = {
    "title": "Microsserviços em Máquinas Virtuais",
    "subtitle": "API Gateway em VMs, serviços em grupos de VMs, Consul para descoberta/config e Kafka para eventos",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "datacenter", "label": "Data Center / Nuvem (IaaS)", "box": (1.9, 0, 8.1, 4.3)},
        {"style": "generic", "label": "VMs users", "box": (3.15, 0.25, 4.45, 1.4)},
        {"style": "generic", "label": "VMs orders", "box": (3.15, 1.6, 4.45, 2.75)},
        {"style": "generic", "label": "VMs payments", "box": (3.15, 2.95, 4.45, 4.1)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.65)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.65), "label": "DNS"},
        {"id": "gw", "kind": "apigw", "at": (2.05, 1.65), "label": "API Gateway", "sub": "Kong / NGINX (2 VMs)", "stack": 2},
        {"id": "s1", "kind": "vm", "at": (3.3, 0.35), "label": "users-svc", "stack": 2},
        {"id": "s2", "kind": "vm", "at": (3.3, 1.7), "label": "orders-svc", "stack": 2},
        {"id": "s3", "kind": "vm", "at": (3.3, 3.05), "label": "payments-svc", "stack": 2},
        {"id": "d1", "kind": "db", "at": (4.75, 0.35), "label": "PG users"},
        {"id": "d2", "kind": "db", "at": (4.75, 1.7), "label": "PG orders"},
        {"id": "d3", "kind": "db", "at": (4.75, 3.05), "label": "PG payments"},
        {"id": "k", "kind": "kafka", "at": (6.1, 1.7), "label": "Kafka", "sub": "3 brokers", "stack": 3},
        {"id": "c", "kind": "consul", "at": (6.1, 0.35), "sub": "discovery + KV"},
        {"id": "mon", "kind": "otel", "at": (6.1, 3.05), "label": "OTel + Jaeger", "sub": "tracing distribuído"},
        {"id": "an", "kind": "ansible", "at": (7.2, 1.7), "sub": "deploy por serviço"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "Cliente chega ao API Gateway"},
        {"from": "dns", "to": "gw"},
        {"from": "gw", "to": "s1", "route": "vh", "step": 2, "desc": "Gateway autentica, limita taxa e roteia por rota"},
        {"from": "gw", "to": "s2", "via": [(2.8, 1.65), (2.8, 1.7)]},
        {"from": "gw", "to": "s3", "route": "vh"},
        {"from": "s1", "to": "d1"},
        {"from": "s2", "to": "d2", "step": 3, "desc": "Banco por serviço (instâncias/schemas separados)"},
        {"from": "s3", "to": "d3"},
        {"from": "s2", "to": "k", "via": [(4.1, 1.7), (4.1, 2.45), (6.1, 2.45)], "step": 4,
         "desc": "Serviços trocam eventos pelo Kafka"},
        {"from": "c", "to": "k", "dashed": True, "noarrow": True, "color": "#BFC6D1"},
    ],
}

D["backend/microsservicos/eks/arquitetura.svg"] = {
    "title": "Microsserviços no Amazon EKS",
    "subtitle": "Namespace por domínio, service mesh (Istio/Linkerd) com mTLS, GitOps com Argo CD e observabilidade completa",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 5.0)},
        {"style": "k8s", "label": "Cluster EKS + Service Mesh", "box": (2.0, 0.25, 6.0, 4.9)},
        {"style": "namespace", "label": "ns: users", "box": (3.25, 0.5, 4.45, 1.55)},
        {"style": "namespace", "label": "ns: orders", "box": (3.25, 1.75, 4.45, 2.8)},
        {"style": "namespace", "label": "ns: payments", "box": (3.25, 3.0, 4.45, 4.05)},
        {"style": "obs", "label": "Observabilidade", "box": (4.55, 3.62, 5.9, 4.82)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.8)},
        {"id": "alb", "kind": "alb", "at": (0.95, 1.8), "label": "ALB / NLB"},
        {"id": "gw", "kind": "ingress", "at": (2.1, 1.8), "label": "Ingress Gateway", "sub": "Istio / Gateway API"},
        {"id": "s1", "kind": "pod", "at": (3.35, 0.55), "label": "users", "sub": "pod + sidecar", "stack": 2},
        {"id": "s2", "kind": "pod", "at": (3.35, 1.8), "label": "orders", "sub": "pod + sidecar", "stack": 2},
        {"id": "s3", "kind": "pod", "at": (3.35, 3.05), "label": "payments", "sub": "pod + sidecar", "stack": 2},
        {"id": "mesh", "kind": "appmesh", "at": (4.7, 1.8), "label": "Mesh", "sub": "mTLS · retries · canary"},
        {"id": "obs", "kind": "grafana", "at": (4.72, 3.75), "label": "Prometheus/Grafana", "sub": "+ Tempo/Loki"},
        {"id": "d1", "kind": "rds", "at": (6.3, 0.55), "label": "RDS users"},
        {"id": "d2", "kind": "dynamodb", "at": (6.3, 1.8), "label": "DynamoDB orders"},
        {"id": "d3", "kind": "aurora", "at": (6.3, 3.05), "label": "Aurora payments"},
        {"id": "msk", "kind": "kafka", "at": (7.3, 1.8), "label": "MSK / SQS", "sub": "eventos"},
        {"id": "argo", "kind": "argocd", "at": (2.1, 3.15), "sub": "1 app por serviço"},
        {"id": "gh", "kind": "github", "at": (0, 3.15)},
    ],
    "edges": [
        {"from": "u", "to": "alb", "step": 1, "desc": "NLB/ALB entrega o tráfego ao Ingress Gateway"},
        {"from": "alb", "to": "gw"},
        {"from": "gw", "to": "s1", "via": [(2.55, 1.8), (2.55, 0.55)], "lseg": 2, "step": 2, "desc": "Gateway roteia por host/path (VirtualService/HTTPRoute)"},
        {"from": "gw", "to": "s2"},
        {"from": "gw", "to": "s3", "via": [(2.55, 1.8), (2.55, 3.05)]},
        {"from": "s2", "to": "mesh", "dashed": True, "color": "#326CE5", "both": True, "step": 3,
         "desc": "Chamadas leste-oeste passam pelo mesh com mTLS"},
        {"from": "s1", "to": "d1", "step": 4, "desc": "Banco por serviço, credenciais via IRSA/Pod Identity"},
        {"from": "mesh", "to": "d2", "noarrow": True, "color": "#BFC6D1", "dashed": True},
        {"from": "d2", "to": "msk", "dashed": True, "noarrow": True, "color": "#BFC6D1", "step": 5,
         "desc": "Eventos assíncronos (outbox) via MSK ou SQS/SNS"},
        {"from": "s3", "to": "d3"},
        {"from": "gh", "to": "argo", "dashed": True, "step": 6, "desc": "CI atualiza o repo GitOps; Argo CD sincroniza cada serviço"},
    ],
}

D["backend/microsservicos/container-gerenciado/arquitetura.svg"] = {
    "title": "Microsserviços em ECS Fargate",
    "subtitle": "Um ECS Service por microsserviço, ECS Service Connect para chamadas internas e EventBridge para eventos",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.4, 4.45)},
        {"style": "cluster", "label": "Cluster ECS · namespace Service Connect", "box": (3.05, 0.25, 6.0, 4.35)},
        {"style": "service", "label": "svc users", "box": (3.15, 0.5, 4.4, 1.55)},
        {"style": "service", "label": "svc orders", "box": (3.15, 1.75, 4.4, 2.8)},
        {"style": "service", "label": "svc payments", "box": (3.15, 3.0, 4.4, 4.05)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.8)},
        {"id": "api", "kind": "apigw", "at": (0.95, 1.8), "label": "API Gateway", "sub": "auth JWT"},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.8), "label": "ALB interno", "sub": "VPC Link"},
        {"id": "s1", "kind": "fargate", "at": (3.3, 0.55), "label": "users", "stack": 2},
        {"id": "s2", "kind": "fargate", "at": (3.3, 1.8), "label": "orders", "stack": 2},
        {"id": "s3", "kind": "fargate", "at": (3.3, 3.05), "label": "payments", "stack": 2},
        {"id": "sc", "kind": "cloudmap", "at": (4.7, 1.8), "label": "Service Connect", "sub": "proxy Envoy gerenciado"},
        {"id": "d1", "kind": "rds", "at": (6.3, 0.55), "label": "RDS users"},
        {"id": "d2", "kind": "dynamodb", "at": (6.3, 1.8), "label": "DynamoDB orders"},
        {"id": "eb", "kind": "eventbridge", "at": (6.3, 3.05), "label": "EventBridge", "sub": "barramento de eventos"},
        {"id": "ecr", "kind": "ecr", "at": (2.05, 3.4), "sub": "1 repo por serviço"},
        {"id": "gh", "kind": "github", "at": (0, 3.4), "sub": "1 pipeline por serviço"},
    ],
    "edges": [
        {"from": "u", "to": "api", "step": 1, "desc": "API Gateway valida JWT e aplica throttling"},
        {"from": "api", "to": "alb", "step": 2, "desc": "VPC Link leva ao ALB interno (regras por path)"},
        {"from": "alb", "to": "s1", "via": [(2.45, 1.8), (2.45, 0.55)]},
        {"from": "alb", "to": "s2"},
        {"from": "alb", "to": "s3", "via": [(2.45, 1.8), (2.45, 3.05)]},
        {"from": "s2", "to": "sc", "both": True, "dashed": True, "color": "#8C4FFF", "step": 3,
         "desc": "orders chama payments via http://payments:8080 (Service Connect)"},
        {"from": "s1", "to": "d1", "step": 4, "desc": "Cada serviço com seu banco"},
        {"from": "sc", "to": "d2", "noarrow": True, "dashed": True, "color": "#BFC6D1"},
        {"from": "s3", "to": "eb", "step": 5, "desc": "Eventos de domínio publicados no EventBridge"},
        {"from": "gh", "to": "ecr", "dashed": True, "step": 6, "desc": "Cada serviço tem pipeline e imagem próprios (deploy independente)"},
    ],
}

D["backend/microsservicos/serverless/arquitetura.svg"] = {
    "title": "Microsserviços Serverless",
    "subtitle": "Cada serviço = conjunto de funções + tabela própria + stack própria; integração por eventos (EventBridge) e sagas",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 4.45)},
        {"style": "service", "label": "Stack users", "box": (3.15, 0.25, 5.6, 1.45)},
        {"style": "service", "label": "Stack orders", "box": (3.15, 1.6, 5.6, 2.8)},
        {"style": "service", "label": "Stack payments", "box": (3.15, 2.95, 5.6, 4.25)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.65)},
        {"id": "cg", "kind": "cognito", "at": (0.95, 0.4), "sub": "JWT"},
        {"id": "api", "kind": "apigw", "at": (2.05, 1.65), "label": "API Gateway", "sub": "rotas → funções"},
        {"id": "f1", "kind": "lambda", "at": (3.3, 0.35), "label": "users-fn"},
        {"id": "t1", "kind": "dynamodb", "at": (4.55, 0.35), "label": "tabela users"},
        {"id": "f2", "kind": "lambda", "at": (3.3, 1.7), "label": "orders-fn"},
        {"id": "t2", "kind": "dynamodb", "at": (4.55, 1.7), "label": "tabela orders"},
        {"id": "f3", "kind": "lambda", "at": (3.3, 3.05), "label": "payments-fn"},
        {"id": "t3", "kind": "dynamodb", "at": (4.55, 3.05), "label": "tabela payments"},
        {"id": "eb", "kind": "eventbridge", "at": (6.0, 1.7), "label": "EventBridge", "sub": "bus de domínio"},
        {"id": "sf", "kind": "stepfunctions", "at": (7.1, 1.7), "label": "Step Functions", "sub": "saga de checkout"},
    ],
    "edges": [
        {"from": "u", "to": "cg", "route": "vh", "dashed": True, "color": "#DD344C"},
        {"from": "u", "to": "api", "step": 1, "desc": "Cliente autenticado (Cognito) chama a API"},
        {"from": "api", "to": "f1", "route": "vh", "step": 2, "desc": "Cada rota invoca a função do serviço dono"},
        {"from": "api", "to": "f2", "via": [(2.75, 1.65), (2.75, 1.7)]},
        {"from": "api", "to": "f3", "route": "vh"},
        {"from": "f1", "to": "t1"},
        {"from": "f2", "to": "t2", "step": 3, "desc": "Cada serviço grava na sua tabela"},
        {"from": "f3", "to": "t3"},
        {"from": "t2", "to": "eb", "step": 4, "desc": "DynamoDB Streams / Pipes publicam OrderCreated"},
        {"from": "eb", "to": "sf", "step": 5, "desc": "Regra do bus inicia a saga (pagamento, estoque, compensação)"},
        {"from": "eb", "to": "f3", "via": [(6.0, 3.68), (3.3, 3.68)], "dashed": True, "color": "#E7157B"},
    ],
}

D["backend/microsservicos/nginx/arquitetura.svg"] = {
    "title": "Microsserviços com NGINX como API Gateway",
    "subtitle": "NGINX roteia por location para upstreams de cada serviço, valida auth com auth_request e aplica rate limit",
    "tag": TAG_MICRO,
    "groups": [
        {"style": "server", "label": "Hosts Docker / VMs", "box": (3.1, 0.0, 5.75, 4.1)},
    ],
    "nodes": [
        {"id": "u", "kind": "user", "at": (0, 1.6)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.6), "label": "DNS"},
        {"id": "ng", "kind": "nginx", "at": (2.05, 1.6), "label": "NGINX Gateway", "sub": "TLS · limit_req · auth"},
                {"id": "auth", "kind": "iam", "at": (2.05, 0.15), "label": "auth-svc", "sub": "auth_request"},
        {"id": "s1", "kind": "container", "at": (3.3, 0.15), "label": "users ×2", "sub": "upstream users", "stack": 2},
        {"id": "s2", "kind": "container", "at": (3.3, 1.6), "label": "orders ×3", "sub": "upstream orders", "stack": 3},
        {"id": "s3", "kind": "container", "at": (3.3, 2.95), "label": "payments ×2", "sub": "upstream payments", "stack": 2},
        {"id": "d1", "kind": "db", "at": (4.6, 0.15), "label": "DB users"},
        {"id": "d2", "kind": "db", "at": (4.6, 1.6), "label": "DB orders"},
        {"id": "d3", "kind": "db", "at": (4.6, 2.95), "label": "DB payments"},
        {"id": "mq", "kind": "rabbitmq", "at": (6.15, 1.6), "label": "Broker de eventos"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "Todo o tráfego externo entra por um único NGINX"},
        {"from": "dns", "to": "ng"},
        {"from": "ng", "to": "auth", "dashed": True, "color": "#DD344C", "step": 2,
         "desc": "auth_request valida o token antes de rotear"},
        {"from": "ng", "to": "s1", "via": [(2.75, 1.6), (2.75, 0.15)], "label": "/users/", "lseg": 2, "step": 3,
         "desc": "location /users/, /orders/, /payments/ → upstreams diferentes"},
        {"from": "ng", "to": "s2", "label": "/orders/"},
        {"from": "ng", "to": "s3", "via": [(2.75, 1.6), (2.75, 2.95)], "lseg": 2, "label": "/payments/"},
        {"from": "s1", "to": "d1"},
        {"from": "s2", "to": "d2"},
        {"from": "s3", "to": "d3"},
        {"from": "d2", "to": "mq", "noarrow": True, "dashed": True, "color": "#BFC6D1", "step": 4,
         "desc": "Serviços se comunicam por eventos, não pelo gateway"},
    ],
}

# ==========================================================================
# FRONTEND · MONOLITO
# ==========================================================================
D["frontend/monolito/ec2/arquitetura.svg"] = {
    "title": "Frontend em Amazon EC2",
    "subtitle": "ASG de instâncias com NGINX servindo o build (SPA) ou Node.js rodando SSR, atrás de um ALB",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.1, 4.0)},
        {"style": "vpc", "label": "VPC", "box": (2.0, 0.25, 7.0, 3.9)},
        {"style": "private", "label": "Auto Scaling Group (2 AZs)", "box": (3.1, 0.55, 5.6, 2.75)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.5)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.5)},
        {"id": "alb", "kind": "alb", "at": (2.05, 1.5), "sub": "HTTPS (ACM)"},
        {"id": "e1", "kind": "ec2", "at": (3.3, 0.7), "label": "EC2 · NGINX", "sub": "/var/www/app (SPA)"},
        {"id": "e2", "kind": "ec2", "at": (3.3, 1.75), "label": "EC2 · NGINX", "sub": "/var/www/app (SPA)"},
        {"id": "ssr", "kind": "ssr", "at": (4.55, 1.2), "label": "ou Node SSR", "sub": "next start / pm2"},
        {"id": "be", "kind": "alb", "at": (6.0, 1.5), "label": "Backend API", "sub": "/api → outro ALB"},
        {"id": "s3", "kind": "s3", "at": (3.3, 3.0), "label": "S3 (build.zip)"},
        {"id": "gh", "kind": "github", "at": (0, 3.0)},
        {"id": "cd", "kind": "codedeploy", "at": (4.55, 3.0), "label": "CodeDeploy / SSM"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Navegador resolve app.empresa.com"},
        {"from": "r53", "to": "alb", "step": 2, "desc": "ALB termina TLS e distribui entre as instâncias"},
        {"from": "alb", "to": "e1", "via": [(2.75, 1.5), (2.75, 0.7)]},
        {"from": "alb", "to": "e2", "via": [(2.75, 1.5), (2.75, 1.75)], "lseg": 2, "step": 3, "desc": "NGINX entrega index.html + assets (ou Node renderiza)"},
        {"from": "e2", "to": "be", "via": [(5.4, 1.75), (5.4, 1.5)], "dashed": True, "step": 4,
         "desc": "Chamadas /api seguem para o backend"},
        {"from": "gh", "to": "s3", "dashed": True, "step": 5, "desc": "CI faz npm run build e envia o pacote"},
        {"from": "s3", "to": "cd", "dashed": True, "step": 6, "desc": "CodeDeploy copia o build e recarrega o NGINX"},
    ],
}

D["frontend/monolito/vm/arquitetura.svg"] = {
    "title": "Frontend em Máquina Virtual",
    "subtitle": "Uma (ou duas) VMs Linux com NGINX servindo os arquivos do build — on-premises ou em qualquer nuvem",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "datacenter", "label": "Data Center / Provedor (VMware, Proxmox, Azure, GCP, DigitalOcean…)", "box": (1.9, 0, 7.1, 3.9)},
        {"style": "server", "label": "VM web-01 (Ubuntu)", "box": (3.05, 0.3, 5.5, 2.75)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.4)},
        {"id": "dns", "kind": "dns", "at": (0.95, 1.4), "label": "DNS"},
        {"id": "fw", "kind": "firewall", "at": (2.0, 1.4), "sub": "80/443"},
        {"id": "ng", "kind": "nginx", "at": (3.2, 1.4), "sub": "TLS · gzip · cache"},
        {"id": "www", "kind": "static", "at": (4.4, 1.4), "label": "/var/www/app", "sub": "releases/ + symlink current"},
        {"id": "cb", "kind": "certbot", "at": (3.2, 0.4)},
        {"id": "be", "kind": "server", "at": (6.0, 1.4), "label": "Backend API"},
        {"id": "ci", "kind": "cicd", "at": (0, 3.0), "label": "Pipeline CI"},
                {"id": "rs", "kind": "ssm", "at": (4.4, 3.0), "label": "rsync via SSH", "sub": "troca de symlink"},
    ],
    "edges": [
        {"from": "u", "to": "dns", "step": 1, "desc": "DNS aponta para o IP público da VM"},
        {"from": "dns", "to": "fw"},
        {"from": "fw", "to": "ng", "step": 2, "desc": "NGINX termina TLS (Let's Encrypt)"},
        {"from": "cb", "to": "ng", "dashed": True, "color": "#DD344C"},
        {"from": "ng", "to": "www", "step": 3, "desc": "Serve index.html e assets com try_files (SPA)"},
        {"from": "ng", "to": "be", "via": [(3.2, 2.45), (6.0, 2.45)], "dashed": True, "label": "location /api",
         "step": 4, "desc": "Proxy reverso para a API (evita CORS)"},
        {"from": "ci", "to": "rs", "dashed": True, "step": 5, "desc": "CI envia o build para releases/<versão> e troca o symlink"},
        {"from": "rs", "to": "www", "dashed": True},
    ],
}

D["frontend/monolito/nginx/arquitetura.svg"] = {
    "title": "Frontend servido pelo NGINX",
    "subtitle": "Como o NGINX decide o que responder: assets com cache longo, rotas da SPA via try_files e /api via proxy_pass",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "server", "label": "NGINX (server block app.empresa.com)", "box": (1.9, 0, 5.4, 3.95)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.6)},
        {"id": "ng", "kind": "nginx", "at": (2.05, 1.6), "label": "listen 443 ssl http2", "sub": "gzip/brotli · headers"},
        {"id": "a", "kind": "static", "at": (3.6, 0.2), "label": "location /assets/", "sub": "Cache-Control: 1 ano, immutable"},
                {"id": "s", "kind": "static", "at": (3.6, 1.6), "label": "location /", "sub": "try_files $uri /index.html"},
        {"id": "p", "kind": "lb", "at": (3.6, 2.95), "label": "location /api/", "sub": "proxy_pass upstream"},
        {"id": "be", "kind": "server", "at": (5.8, 2.95), "label": "Backend API"},
        {"id": "idx", "kind": "browser", "at": (5.8, 1.6), "label": "index.html", "sub": "Cache-Control: no-cache"},
    ],
    "edges": [
        {"from": "u", "to": "ng", "step": 1, "desc": "Requisição HTTPS chega ao server block"},
        {"from": "ng", "to": "a", "route": "vh", "step": 2, "desc": "/assets/app.3f9a.js → arquivo com hash, cache de 1 ano"},
        {"from": "ng", "to": "s", "step": 3, "desc": "/pedidos/42 não existe em disco → devolve index.html"},
        {"from": "s", "to": "idx", "dashed": True},
        {"from": "ng", "to": "p", "route": "vh", "step": 4, "desc": "/api/... → proxy para o backend (mesma origem, sem CORS)"},
        {"from": "p", "to": "be"},
    ],
}

D["frontend/monolito/cloudfront/arquitetura.svg"] = {
    "title": "Frontend com Amazon CloudFront + S3",
    "subtitle": "CDN global na frente de um bucket privado (OAC), com TLS, WAF, cache por comportamento e /api para o backend",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 7.15, 4.0)},
        {"style": "edge", "label": "Edge locations (600+ PoPs)", "box": (2.0, 0.25, 4.45, 3.9)},
        {"style": "region", "label": "Região de origem", "box": (4.6, 0.25, 7.05, 3.9)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.5)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.5), "sub": "alias A/AAAA"},
        {"id": "waf", "kind": "waf", "at": (2.15, 0.45)},
        {"id": "cf", "kind": "cloudfront", "at": (2.15, 1.5), "sub": "cache na borda"},
        {"id": "fn", "kind": "edge", "at": (3.3, 1.5), "label": "CloudFront Function", "sub": "rewrite SPA / headers"},
        {"id": "acm", "kind": "acm", "at": (2.15, 2.7), "sub": "us-east-1"},
        {"id": "s3", "kind": "s3", "at": (5.6, 0.7), "label": "S3 privado", "sub": "acesso só via OAC"},
        {"id": "alb", "kind": "alb", "at": (5.6, 2.45), "label": "ALB → Backend", "sub": "behavior /api/*"},
        {"id": "gh", "kind": "github", "at": (3.3, 2.95), "sub": "s3 sync + invalidation"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "DNS (alias) aponta para a distribuição"},
        {"from": "r53", "to": "cf", "step": 2, "desc": "PoP mais próximo responde do cache (HIT)"},
        {"from": "waf", "to": "cf", "dashed": True, "color": "#DD344C"},
        {"from": "acm", "to": "cf", "dashed": True, "color": "#DD344C"},
        {"from": "cf", "to": "fn"},
        {"from": "fn", "to": "s3", "route": "hv", "via": [(4.2, 1.5), (4.2, 0.7)], "step": 3,
         "desc": "MISS: busca no S3 assinando a requisição com OAC"},
        {"from": "fn", "to": "alb", "via": [(4.0, 1.5), (4.0, 2.45)], "dashed": True, "step": 4,
         "desc": "Behavior /api/* vai para o ALB sem cache"},
        {"from": "gh", "to": "s3", "via": [(4.85, 2.95), (4.85, 1.35), (5.6, 1.35)], "dashed": True, "color": "#24292F", "step": 5,
         "desc": "Deploy: sync do build + invalidação de /index.html"},
    ],
}

D["frontend/monolito/s3/arquitetura.svg"] = {
    "title": "Frontend no Amazon S3 (Static Website Hosting)",
    "subtitle": "A forma mais simples e barata — o bucket vira um servidor web. Sem HTTPS próprio: para produção, use CloudFront",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 6.0, 3.6)},
        {"style": "region", "label": "Região", "box": (2.0, 0.25, 5.9, 3.5)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.2)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.2), "sub": "CNAME/alias"},
        {"id": "s3", "kind": "s3", "at": (2.6, 1.2), "label": "Bucket app.empresa.com", "sub": "website endpoint (HTTP)"},
        {"id": "idx", "kind": "static", "at": (4.2, 0.45), "label": "index.html", "sub": "IndexDocument"},
        {"id": "err", "kind": "static", "at": (4.2, 1.85), "label": "index.html", "sub": "ErrorDocument (SPA)"},
        {"id": "gh", "kind": "github", "at": (0, 2.6)},
                {"id": "cli", "kind": "ssm", "at": (2.6, 2.6), "label": "aws s3 sync", "sub": "--delete", "color": "#232F3E"},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Domínio = nome do bucket (CNAME para o website endpoint)"},
        {"from": "r53", "to": "s3", "step": 2, "desc": "Requisição HTTP chega ao endpoint de website do bucket"},
        {"from": "s3", "to": "idx", "route": "vh", "step": 3, "desc": "Objeto existe → é devolvido"},
        {"from": "s3", "to": "err", "route": "vh", "dashed": True, "step": 4,
         "desc": "Rota da SPA não existe → ErrorDocument (status 404!)"},
        {"from": "gh", "to": "cli", "dashed": True, "step": 5, "desc": "CI faz build e sincroniza a pasta dist/"},
        {"from": "cli", "to": "s3", "dashed": True},
    ],
}

D["frontend/monolito/containers/arquitetura.svg"] = {
    "title": "Frontend em Containers (Docker)",
    "subtitle": "Imagem multi-stage (Node para build → NGINX para servir), executada com Docker/Compose em um host",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "server", "label": "Host Docker (EC2, VM, bare metal)", "box": (1.9, -0.12, 5.75, 2.5)},
        {"style": "pipeline", "label": "Build (Dockerfile multi-stage)", "box": (0.0, 2.7, 3.85, 3.95)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 0.95)},
        {"id": "px", "kind": "nginx", "at": (2.05, 0.95), "label": "Traefik / NGINX", "sub": "proxy + TLS"},
        {"id": "c1", "kind": "container", "at": (3.3, 0.1), "label": "frontend:1.4.2", "sub": "nginx:alpine :8080"},
        {"id": "c2", "kind": "container", "at": (3.3, 1.5), "label": "frontend:1.4.2", "sub": "réplica"},
        {"id": "api", "kind": "container", "at": (4.75, 0.95), "label": "api", "sub": "container do backend"},
        {"id": "b1", "kind": "app", "at": (0.15, 2.85), "label": "stage 1: node", "sub": "npm ci && npm run build"},
        {"id": "b2", "kind": "nginx", "at": (1.4, 2.85), "label": "stage 2: nginx", "sub": "COPY dist/"},
        {"id": "reg", "kind": "ecr", "at": (2.65, 2.85), "label": "Registry", "sub": "ECR / GHCR / Harbor"},
    ],
    "edges": [
        {"from": "u", "to": "px", "step": 1, "desc": "Proxy de borda termina TLS e roteia por host/path"},
        {"from": "px", "to": "c1", "via": [(2.7, 0.95), (2.7, 0.1)], "lseg": 2, "step": 2,
         "desc": "Containers NGINX servem o build estático"},
        {"from": "px", "to": "c2", "via": [(2.7, 0.95), (2.7, 1.5)]},
        {"from": "px", "to": "api", "dashed": True, "label": "/api", "step": 3, "desc": "/api é roteado ao container do backend"},
        {"from": "b1", "to": "b2", "step": 4, "desc": "Build gera dist/, copiado para imagem NGINX enxuta (~25 MB)"},
        {"from": "b2", "to": "reg", "step": 5, "desc": "Imagem versionada é publicada no registry"},
        {"from": "reg", "to": "c2", "dashed": True, "label": "pull && up -d", "lseg": 1, "step": 6,
         "desc": "Host puxa a nova tag (docker compose pull) e recria os containers"},
    ],
}

D["frontend/monolito/container-gerenciado/arquitetura.svg"] = {
    "title": "Frontend em Container Gerenciado",
    "subtitle": "SSR (Next.js, Nuxt, Remix, Angular SSR) em ECS Fargate ou App Runner, com CloudFront cacheando os assets",
    "tag": TAG_FRONT,
    "groups": [
        {"style": "cloud", "label": "AWS Cloud", "box": (1.9, 0, 8.1, 3.95)},
        {"style": "vpc", "label": "VPC", "box": (3.3, 0.25, 8.0, 3.85)},
        {"style": "cluster", "label": "ECS Service: web (Fargate)", "box": (4.45, 0.55, 6.1, 2.35)},
    ],
    "nodes": [
        {"id": "u", "kind": "browser", "at": (0, 1.15)},
        {"id": "r53", "kind": "route53", "at": (0.95, 1.15)},
        {"id": "cf", "kind": "cloudfront", "at": (2.15, 1.15), "sub": "cache /_next/static/*"},
        {"id": "s3", "kind": "s3", "at": (2.15, 2.75), "label": "S3 (assets)", "sub": "opcional"},
        {"id": "alb", "kind": "alb", "at": (3.45, 1.15)},
        {"id": "t", "kind": "fargate", "at": (4.85, 1.15), "label": "Tasks Next.js", "sub": "node server.js :3000", "stack": 3},
        {"id": "api", "kind": "server", "at": (6.6, 1.15), "label": "Backend API"},
        {"id": "ecr", "kind": "ecr", "at": (4.85, 2.75)},
        {"id": "ar", "kind": "apprunner", "at": (6.6, 2.75), "label": "Alternativas", "sub": "App Runner · Amplify"},
        {"id": "gh", "kind": "github", "at": (0, 2.75)},
    ],
    "edges": [
        {"from": "u", "to": "r53", "step": 1, "desc": "Navegador chega à distribuição CloudFront"},
        {"from": "r53", "to": "cf"},
        {"from": "cf", "to": "s3", "dashed": True, "color": "#7AA116", "step": 2,
         "desc": "Assets estáticos com hash: cache longo na borda"},
        {"from": "cf", "to": "alb", "step": 3, "desc": "Páginas dinâmicas (SSR/ISR) vão para a origem ALB"},
        {"from": "alb", "to": "t"},
        {"from": "t", "to": "api", "step": 4, "desc": "Servidor SSR chama a API pela rede interna"},
        {"from": "gh", "to": "s3", "dashed": True, "label": "sync assets"},
        {"from": "gh", "to": "ecr", "via": [(0, 3.55), (4.85, 3.55)], "dashed": True, "step": 5, "lseg": 1,
         "desc": "CI publica a imagem; ECS faz rolling deploy"},
        {"from": "ecr", "to": "t", "dashed": True, "label": "pull"},
    ],
}

# ==========================================================================
# VISÕES GERAIS
# ==========================================================================
D["backend/estilos-arquiteturais.svg"] = {
    "title": "Estilos de arquitetura de backend",
    "subtitle": "O estilo define O QUE você implanta; a plataforma (EC2, VM, EKS, Fargate, Lambda, NGINX) define ONDE",
    "tag": "VISÃO GERAL",
    "groups": [
        {"style": "service", "label": "1 · MONOLITO — um deploy, um banco", "box": (0.0, 0.0, 2.3, 3.6)},
        {"style": "service", "label": "2 · DISTRIBUÍDO — poucos componentes", "box": (2.45, 0.0, 5.05, 3.6)},
        {"style": "service", "label": "3 · MICROSSERVIÇOS — muitos serviços", "box": (5.2, 0.0, 8.3, 3.6)},
    ],
    "nodes": [
        {"id": "m", "kind": "app", "at": (0.65, 0.4), "label": "Aplicação única", "sub": "todos os módulos", "stack": 2},
        {"id": "mdb", "kind": "db", "at": (0.65, 2.15), "label": "1 banco"},
        {"id": "da", "kind": "app", "at": (2.55, 0.4), "label": "API", "stack": 2},
        {"id": "dq", "kind": "sqs", "at": (3.75, 0.4), "label": "Fila"},
        {"id": "dw", "kind": "worker", "at": (3.75, 1.4), "label": "Workers", "stack": 2},
        {"id": "dc", "kind": "redis", "at": (2.55, 1.4), "label": "Cache"},
        {"id": "ddb", "kind": "db", "at": (3.15, 2.45), "label": "banco compartilhado"},
        {"id": "g", "kind": "apigw", "at": (5.35, 1.4), "label": "Gateway"},
        {"id": "s1", "kind": "service", "at": (6.45, 0.4), "label": "users"},
        {"id": "s2", "kind": "service", "at": (6.45, 1.4), "label": "orders"},
        {"id": "s3", "kind": "service", "at": (6.45, 2.4), "label": "payments"},
        {"id": "b1", "kind": "db", "at": (7.45, 0.4), "label": "db"},
        {"id": "b2", "kind": "dynamodb", "at": (7.45, 1.4), "label": "db"},
        {"id": "b3", "kind": "db", "at": (7.45, 2.4), "label": "db"},
    ],
    "edges": [
        {"from": "m", "to": "mdb"},
        {"from": "da", "to": "dq"},
        {"from": "dq", "to": "dw"},
        {"from": "da", "to": "dc", "dashed": True},
        {"from": "dc", "to": "ddb", "noarrow": True, "color": "#BFC6D1", "dashed": True},
        {"from": "dw", "to": "ddb", "via": [(3.75, 2.45)]},
        {"from": "g", "to": "s1", "route": "vh"},
        {"from": "g", "to": "s2"},
        {"from": "g", "to": "s3", "route": "vh"},
        {"from": "s1", "to": "b1"},
        {"from": "s2", "to": "b2"},
        {"from": "s3", "to": "b3"},
    ],
    "notes": [
        "Monolito: simples de operar, ótimo até times médios. Distribuído: separa carga síncrona de assíncrona, escala por camada.",
        "Microsserviços: autonomia de times e deploy independente, ao custo de complexidade operacional e de dados.",
    ],
}

D["frontend/monolito/mapa-de-deploy.svg"] = {
    "title": "Mapa de deploy de frontend",
    "subtitle": "Do mais simples ao mais flexível — escolha pelo tipo de app (estático/SPA vs SSR) e pela operação que você aceita",
    "tag": "VISÃO GERAL",
    "groups": [
        {"style": "edge", "label": "Estático / SPA (só arquivos)", "box": (0.0, 0.0, 4.35, 1.6)},
        {"style": "server", "label": "Servidor que você administra", "box": (0.0, 1.75, 4.35, 3.35)},
        {"style": "cluster", "label": "Containers", "box": (4.5, 0.0, 7.1, 3.35)},
    ],
    "nodes": [
        {"id": "s3", "kind": "s3", "at": (0.15, 0.25), "label": "S3 Website", "sub": "★ simples, sem HTTPS"},
        {"id": "cf", "kind": "cloudfront", "at": (1.55, 0.25), "label": "CloudFront + S3", "sub": "★ padrão recomendado"},
        {"id": "edge", "kind": "edge", "at": (2.95, 0.25), "label": "Edge Functions", "sub": "rewrite / headers"},
        {"id": "vm", "kind": "vm", "at": (0.15, 2.0), "label": "VM + NGINX", "sub": "controle total"},
        {"id": "ec2", "kind": "ec2", "at": (1.55, 2.0), "label": "EC2 + ALB + ASG", "sub": "SPA ou SSR"},
        {"id": "ng", "kind": "nginx", "at": (2.95, 2.0), "label": "NGINX", "sub": "a peça comum"},
        {"id": "dk", "kind": "docker", "at": (4.65, 0.25), "label": "Docker / Compose", "sub": "imagem portátil"},
        {"id": "fg", "kind": "fargate", "at": (5.85, 0.25), "label": "ECS Fargate", "sub": "SSR gerenciado"},
        {"id": "ar", "kind": "apprunner", "at": (5.85, 2.0), "label": "App Runner", "sub": "o mais simples p/ SSR"},
        {"id": "k8", "kind": "k8s", "at": (4.65, 2.0), "label": "Kubernetes", "sub": "se já existe"},
    ],
    "edges": [
        {"from": "s3", "to": "cf", "dashed": True, "label": "evolui"},
        {"from": "cf", "to": "edge", "dashed": True},
        {"from": "vm", "to": "ec2", "dashed": True, "label": "evolui"},
        {"from": "ec2", "to": "ng", "dashed": True, "noarrow": True},
        {"from": "dk", "to": "fg", "dashed": True, "label": "evolui"},
    ],
}


def main() -> None:
    png_dir = None
    if "--png" in sys.argv:
        png_dir = sys.argv[sys.argv.index("--png") + 1]
        import cairosvg  # type: ignore
    for rel, spec in D.items():
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        svg = render(spec)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        if png_dir:
            os.makedirs(png_dir, exist_ok=True)
            out = os.path.join(png_dir, rel.replace("/", "__").replace(".svg", ".png"))
            cairosvg.svg2png(bytestring=svg.encode(), write_to=out)
        print("ok", rel)


if __name__ == "__main__":
    main()
