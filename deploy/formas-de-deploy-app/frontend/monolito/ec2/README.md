# 🖥️ Frontend em Amazon EC2

> Rodar o frontend em **instâncias EC2** de um **Auto Scaling Group** atrás de um **Application Load Balancer**. Cada instância tem **NGINX** servindo o build da SPA — ou um **servidor Node.js (SSR)** atrás do NGINX. Faz sentido principalmente para **SSR** quando não se quer containers, ou quando o frontend precisa conviver com software instalado no servidor. Para SPA estática, [CloudFront + S3](../cloudfront/README.md) costuma ser superior.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend em EC2](arquitetura.svg)

---

## 1. Como funciona

| Peça | Papel |
|---|---|
| **Route 53 + ACM** | Domínio e certificado TLS (no ALB) |
| **ALB** | HTTPS, health check `/healthz`, distribuição entre instâncias; regra `/api/*` para o backend |
| **ASG** | 2+ instâncias em 2 AZs; substitui as doentes; escala por CPU/requisições |
| **EC2 + NGINX** | Serve `/var/www/app/current` (SPA) ou faz proxy para `next start` (SSR) |
| **S3 (artefatos)** | Guarda `build-<sha>.zip` de cada versão |
| **CodeDeploy / SSM** | Distribui a nova versão para as instâncias |
| **CloudFront (recomendado)** | Na frente do ALB para cache global dos assets |

### SPA × SSR na instância

```mermaid
flowchart LR
    subgraph SPA["Instância — SPA"]
        N1[NGINX :80] --> F1[(/var/www/app/current)]
    end
    subgraph SSR["Instância — SSR (Next.js)"]
        N2[NGINX :80] -->|/_next/static| F2[(.next/static)]
        N2 -->|demais rotas| P1[node :3000]
        N2 --> P2[node :3001]
    end
    ALB[ALB :443] --> N1
    ALB --> N2
```

> Com o ALB terminando TLS, o NGINX da instância ouve **HTTP :80** apenas para o ALB (Security Group liberando só o `sg-alb`).

---

## 2. Como fazer — passo a passo

### Passo 1 — AMI/bootstrap da instância

*User data* (Amazon Linux 2023):

```bash
#!/bin/bash
set -euo pipefail
dnf install -y nginx ruby wget
# Node.js apenas se for SSR
# dnf install -y nodejs22
cd /tmp && wget https://aws-codedeploy-sa-east-1.s3.sa-east-1.amazonaws.com/latest/install && chmod +x install && ./install auto
mkdir -p /var/www/app/releases
cat > /etc/nginx/conf.d/app.conf <<'EOF'
server {
    listen 80 default_server;
    root /var/www/app/current;
    index index.html;
    location = /healthz { access_log off; return 200 "ok"; }
    location ^~ /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
        try_files $uri =404;
    }
    location / {
        add_header Cache-Control "no-cache";
        try_files $uri $uri/ /index.html;
    }
}
EOF
systemctl enable --now nginx
```

> Em produção, prefira uma **AMI pronta** (Packer) com NGINX e agente já instalados: boot mais rápido e previsível.

### Passo 2 — ALB, target group e ASG

Mesma receita do [monolito backend em EC2](../../../backend/monolito/ec2/README.md#passo-4--launch-template--auto-scaling-group--alb), com:

- Target group **HTTP :80**, health check `/healthz`.
- Listener **443** com certificado ACM; regra `/api/*` → target group do backend (mesma origem, sem CORS).
- ASG `min=2` em 2 AZs; *scaling* por `ALBRequestCountPerTarget`.

### Passo 3 — Pacote do CodeDeploy

```
pacote/
├── appspec.yml
├── dist/                 # resultado do npm run build
└── scripts/
    ├── instalar.sh
    └── validar.sh
```

`appspec.yml`:

```yaml
version: 0.0
os: linux
files:
  - source: dist
    destination: /var/www/app/staging
hooks:
  AfterInstall:
    - location: scripts/instalar.sh
      timeout: 60
  ValidateService:
    - location: scripts/validar.sh
      timeout: 60
```

`scripts/instalar.sh`:

```bash
#!/bin/bash
set -euo pipefail
REL=/var/www/app/releases/$(date +%s)
mv /var/www/app/staging "$REL"
ln -sfn "$REL" /var/www/app/current.tmp && mv -Tf /var/www/app/current.tmp /var/www/app/current
ls -1dt /var/www/app/releases/* | tail -n +4 | xargs -r rm -rf
```

`scripts/validar.sh`:

```bash
#!/bin/bash
curl -fs http://localhost/healthz && curl -fs http://localhost/ | grep -q "<html"
```

### Passo 4 — Pipeline

```yaml
- run: npm ci && npm run build
- run: |
    mkdir -p pacote && cp -r dist appspec.yml scripts pacote/
    cd pacote && zip -qr ../build-${GITHUB_SHA}.zip .
- uses: aws-actions/configure-aws-credentials@v4
  with: { role-to-assume: arn:aws:iam::123456789012:role/gha-frontend, aws-region: sa-east-1 }
- run: |
    aws s3 cp build-${GITHUB_SHA}.zip s3://artefatos-frontend/
    aws deploy create-deployment --application-name frontend --deployment-group-name prod \
      --deployment-config-name CodeDeployDefault.HalfAtATime \
      --s3-location bucket=artefatos-frontend,key=build-${GITHUB_SHA}.zip,bundleType=zip
```

```mermaid
sequenceDiagram
    participant CI as Pipeline
    participant S3 as S3 artefatos
    participant CD as CodeDeploy
    participant ALB as ALB
    participant E1 as EC2 #1
    participant E2 as EC2 #2
    CI->>S3: build-sha.zip
    CI->>CD: create-deployment (HalfAtATime)
    CD->>ALB: desregistra EC2 #1
    CD->>E1: copia dist, troca symlink, valida
    CD->>ALB: registra EC2 #1
    CD->>ALB: desregistra EC2 #2
    CD->>E2: copia dist, troca symlink, valida
    CD->>ALB: registra EC2 #2
```

> ⚠️ **Assets durante o rolling:** por alguns segundos, instâncias diferentes servem versões diferentes. Um usuário pode receber o `index.html` novo de uma instância e pedir `app.NOVO.js` a outra que ainda está na versão antiga → **404**. Soluções: manter assets das versões anteriores nas instâncias (não apagar `assets/` antigos), servir assets de um **S3 + CloudFront** comum, ou usar **blue/green** (troca todas de uma vez).

### Passo 5 — CloudFront na frente (recomendado)

Origem = ALB; behavior `/assets/*` com cache longo; default com `CachingDisabled` ou TTL curto. Isso reduz carga nas instâncias e resolve latência global.

---

## 3. Variante SSR (Next.js) em EC2

- Build com `output: 'standalone'`; pacote contém `.next/standalone`, `.next/static` e `public`.
- `systemd` com dois processos (`next@3000`, `next@3001`) e NGINX com upstream dos dois.
- Escala do ASG por CPU (SSR consome CPU por requisição).
- Cache de dados (ISR) precisa ser **compartilhado** entre instâncias (ex.: *cache handler* em Redis/S3), senão cada instância tem seu próprio cache.

## 4. Checklist

- [ ] ASG mínimo 2 em 2 AZs; health check do ALB em `/healthz`
- [ ] Instâncias em subnet privada; SG aceita só o ALB
- [ ] Assets antigos preservados durante o rolling (ou blue/green)
- [ ] `index.html` sem cache; assets imutáveis
- [ ] CloudFront na frente para usuários distantes
- [ ] AMI atualizada periodicamente (patches) com Instance Refresh

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| 404 em `app.<hash>.js` logo após deploy | Instâncias em versões diferentes | Manter assets antigos / blue-green / assets no S3 |
| ALB marca instâncias como unhealthy | `/healthz` inexistente ou NGINX parado | Location `/healthz`; ver logs |
| SSR com dados diferentes por instância | Cache ISR local | Cache handler compartilhado |
| Deploy lento | Boot com instalação de pacotes | AMI pronta (Packer) |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
