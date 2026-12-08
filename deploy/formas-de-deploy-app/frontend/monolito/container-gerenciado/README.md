# 📦 Frontend em Container Gerenciado (ECS Fargate / App Runner)

> A forma mais prática de rodar **frontends SSR** (Next.js, Nuxt, Remix, SvelteKit, Angular SSR) na AWS sem administrar servidores: a imagem do servidor Node roda em **ECS Fargate** (ou **App Runner**), atrás de um **ALB**, com **CloudFront** na frente cacheando assets estáticos e, quando possível, páginas. A mesma abordagem serve para SPAs que **precisam** de servidor (ex.: BFF embutido), mas para SPA pura [CloudFront + S3](../cloudfront/README.md) é melhor.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend em container gerenciado](arquitetura.svg)

---

## 1. Como funciona

### Por que separar assets e páginas

```mermaid
flowchart LR
    U((Usuário)) --> CF[CloudFront]
    CF -->|"/_next/static/*<br/>cache 1 ano (HIT ≈ 100%)"| ORI1[(S3 assets<br/>ou o próprio ALB)]
    CF -->|"páginas SSR<br/>cache curto ou nenhum"| ALB[ALB]
    ALB --> T1[Task Next.js]
    ALB --> T2[Task Next.js]
    T1 & T2 -->|fetch| API[Backend API]
```

| Tipo de requisição | Quem responde | Cache |
|---|---|---|
| `/_next/static/*` (JS/CSS com hash) | CloudFront (origem S3 ou ALB) | 1 ano, imutável |
| `/images/*`, `/favicon.ico` (`public/`) | CloudFront | Horas/dias |
| Páginas estáticas/ISR | Task (com `Cache-Control: s-maxage`) | Segundos/minutos no CloudFront |
| Páginas dinâmicas (por usuário) | Task | `private, no-store` |
| `/api/*` do próprio Next (route handlers) | Task | Sem cache |

> ⚠️ **ISR e cache em múltiplas Tasks:** cada Task do Next.js tem seu próprio cache de ISR em disco. Com várias Tasks, configure um **cache handler compartilhado** (Redis/ElastiCache ou S3) — senão usuários veem versões diferentes da mesma página.

### ECS Fargate × App Runner para frontend SSR

| | ECS Fargate | App Runner |
|---|---|---|
| Configuração | VPC, ALB, Service, Task Definition | Imagem + CPU/memória |
| HTTPS/domínio | ALB + ACM (ou CloudFront) | Incluído |
| Escala | Target tracking | Por concorrência, automática |
| Acesso a recursos privados | Nativo | VPC Connector |
| Deploy | Rolling / blue-green nativo | Automático a cada push de imagem |
| Indicado para | Produção com controle fino | Times pequenos, projetos simples |

---

## 2. Como fazer — passo a passo (Next.js em ECS Fargate)

### Passo 1 — Imagem

Use o Dockerfile SSR *standalone* de [Containers › Variante SSR](../containers/README.md#passo-7--variante-ssr-nextjs). Para servir os assets pelo S3, configure no `next.config.js`:

```js
module.exports = {
  output: 'standalone',
  assetPrefix: process.env.ASSET_PREFIX || undefined,   // ex.: https://app.empresa.com (CloudFront)
};
```

### Passo 2 — Publicar assets no S3 (opcional, recomendado)

```bash
# após o build, antes do deploy das Tasks
aws s3 sync .next/static s3://app-assets/_next/static --cache-control "public,max-age=31536000,immutable"
aws s3 sync public s3://app-assets/ --cache-control "public,max-age=86400"
```

Assim, **todas as versões** dos assets ficam disponíveis durante o rolling (evita 404 de `chunk.js` quando Tasks antigas e novas coexistem).

### Passo 3 — Task Definition e Service

```json
{
  "family": "frontend",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "512",
  "memory": "1024",
  "runtimePlatform": { "cpuArchitecture": "ARM64", "operatingSystemFamily": "LINUX" },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "containerDefinitions": [{
    "name": "web",
    "image": "123456789012.dkr.ecr.sa-east-1.amazonaws.com/frontend:abc123",
    "portMappings": [{ "containerPort": 3000 }],
    "environment": [
      { "name": "API_URL", "value": "http://api.internal:8080" },
      { "name": "NODE_OPTIONS", "value": "--max-old-space-size=768" }
    ],
    "healthCheck": {
      "command": ["CMD-SHELL", "wget -qO- http://127.0.0.1:3000/api/health || exit 1"],
      "interval": 15, "timeout": 5, "retries": 3, "startPeriod": 30
    },
    "logConfiguration": { "logDriver": "awslogs", "options": {
      "awslogs-group": "/ecs/frontend", "awslogs-region": "sa-east-1", "awslogs-stream-prefix": "web" } }
  }]
}
```

```bash
aws ecs create-service --cluster prod --service-name frontend \
  --task-definition frontend --desired-count 2 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-a,subnet-b],securityGroups=[sg-frontend]}" \
  --load-balancers "targetGroupArn=<tg-frontend>,containerName=web,containerPort=3000" \
  --deployment-configuration "minimumHealthyPercent=100,maximumPercent=200,deploymentCircuitBreaker={enable=true,rollback=true}"
```

Autoscaling por CPU (SSR é intensivo em CPU) ou `ALBRequestCountPerTarget` — mesmos comandos do [monolito backend em ECS](../../../backend/monolito/container-gerenciado/README.md#passo-4--autoscaling).

### Passo 4 — CloudFront na frente

| Behavior | Origem | Cache policy |
|---|---|---|
| `/_next/static/*` | S3 `app-assets` (OAC) | `CachingOptimized` |
| `/images/*`, `/favicon.ico` | S3 `app-assets` | `CachingOptimized` |
| `/api/*` | ALB | `CachingDisabled` + repassar cookies/headers |
| `*` (default) | ALB | Política customizada que **respeita `Cache-Control` da origem** (TTL mín. 0) e inclui na chave só os cookies/headers necessários |

> Proteja o ALB para aceitar apenas o CloudFront: Security Group com a *managed prefix list* `com.amazonaws.global.cloudfront.origin-facing` e/ou cabeçalho secreto validado no listener (ou use **VPC origins** com ALB interno).

### Passo 5 — Pipeline

```mermaid
flowchart LR
    A[push] --> B[npm ci + test]
    B --> C[docker build<br/>frontend:sha]
    C --> D[extrai .next/static<br/>da imagem → S3]
    D --> E[push ECR]
    E --> F[nova Task Definition]
    F --> G[ECS rolling<br/>circuit breaker]
    G --> H[invalida HTML<br/>no CloudFront se necessário]
```

```yaml
- name: Build
  run: docker build -t $ECR/frontend:${{ github.sha }} --build-arg ASSET_PREFIX=https://app.empresa.com .
- name: Publicar assets estáticos a partir da imagem
  run: |
    id=$(docker create $ECR/frontend:${{ github.sha }})
    docker cp $id:/app/.next/static ./static && docker rm $id
    aws s3 sync ./static s3://app-assets/_next/static --cache-control "public,max-age=31536000,immutable"
- name: Push e deploy
  run: |
    docker push $ECR/frontend:${{ github.sha }}
    # render da task definition + amazon-ecs-deploy-task-definition (ver backend/monolito/container-gerenciado)
```

### Alternativa — App Runner (mínimo de configuração)

```bash
aws apprunner create-service --service-name frontend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "123456789012.dkr.ecr.sa-east-1.amazonaws.com/frontend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": { "Port": "3000", "RuntimeEnvironmentVariables": { "API_URL": "https://api.empresa.com" } }
    },
    "AutoDeploymentsEnabled": true,
    "AuthenticationConfiguration": { "AccessRoleArn": "arn:aws:iam::123456789012:role/AppRunnerECRAccess" }
  }' \
  --instance-configuration '{"Cpu":"1 vCPU","Memory":"2 GB"}'
aws apprunner associate-custom-domain --service-arn <arn> --domain-name app.empresa.com
```

> Outras opções gerenciadas para SSR: **AWS Amplify Hosting** (suporte nativo a Next.js), **Google Cloud Run**, **Azure Container Apps**, **Vercel**.

---

## 3. Observabilidade

- **Logs** do Next.js no CloudWatch (`/ecs/frontend`), em JSON se possível.
- **Métricas:** CPU/memória por Task, latência p95 do ALB, `CacheHitRate` do CloudFront.
- **RUM / Web Vitals** (CloudWatch RUM, Sentry) — o que o usuário realmente sente.
- **Tracing** com OpenTelemetry (Next.js tem suporte via `instrumentation.ts`).

## 4. Checklist

- [ ] `output: 'standalone'`; imagem enxuta; usuário não-root
- [ ] Assets em S3/CloudFront com cache imutável, preservando versões antigas
- [ ] Cache handler compartilhado se usar ISR com várias Tasks
- [ ] `Cache-Control` explícito em cada tipo de página
- [ ] ALB acessível só pelo CloudFront
- [ ] Circuit breaker + health check em rota leve
- [ ] Autoscaling por CPU/requisições; mínimo 2 Tasks

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `ChunkLoadError` após deploy | Asset da versão antiga/nova ausente em parte das Tasks | Assets no S3 com todas as versões |
| Páginas diferentes por refresh | ISR com cache local por Task | Cache handler compartilhado |
| Usuário vê dados de outro | Página personalizada cacheada no CloudFront | `Cache-Control: private` e chave de cache correta |
| Memória estourando (OOM) | Heap Node maior que a Task | `--max-old-space-size` < memória da Task |
| TTFB alto | Cold start de Tasks em scale-out / SSR pesado | Mínimo de Tasks maior, cache, streaming |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
