# 🌍 Frontend com Amazon CloudFront + S3

> O **CloudFront** é a CDN da AWS: centenas de *edge locations* no mundo guardam cópias dos seus arquivos perto dos usuários. Na arquitetura padrão para frontends estáticos, o **bucket S3 fica privado** e só o CloudFront consegue lê-lo (via **Origin Access Control — OAC**). O CloudFront entrega **HTTPS** com certificado do **ACM**, aplica **WAF**, reescreve rotas da SPA com **CloudFront Functions** e pode encaminhar `/api/*` para o **backend** — tudo no mesmo domínio.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend com CloudFront](arquitetura.svg)

---

## 1. Como funciona

### Componentes de uma distribuição

| Componente | O que é | No nosso caso |
|---|---|---|
| **Distribuição** | A "CDN" com domínio `dxxxx.cloudfront.net` | `app.empresa.com` (alias) |
| **Origem (origin)** | De onde o CloudFront busca o conteúdo | S3 privado (assets) e ALB (API) |
| **Behavior** | Regra por padrão de caminho → origem + política de cache | `/api/*` → ALB sem cache; `*` → S3 com cache |
| **Cache policy** | O que compõe a chave do cache e o TTL | `CachingOptimized` para S3; `CachingDisabled` para API |
| **Origin request policy** | O que é repassado à origem | Cabeçalhos/cookies/query para a API |
| **Response headers policy** | Cabeçalhos adicionados na resposta | HSTS, CSP, X-Frame-Options |
| **OAC** | Identidade que assina requisições ao S3 | Bucket nega todo o resto |
| **CloudFront Functions** | JS leve executado na borda (< 1 ms) | Reescrever rotas da SPA para `/index.html` |
| **ACM** | Certificado TLS | **Precisa estar em `us-east-1`** |
| **AWS WAF** | Firewall de aplicação | Regras gerenciadas, rate limit |

### Cache HIT × MISS

```mermaid
sequenceDiagram
    autonumber
    participant U as Navegador (São Paulo)
    participant E as Edge location GRU
    participant R as Regional edge cache
    participant S as S3 (privado, sa-east-1)
    U->>E: GET /assets/app.3f9a.js
    alt HIT na borda
        E-->>U: 200 (≈ 10 ms)
    else MISS
        E->>R: tem?
        alt HIT regional
            R-->>E: objeto
        else MISS regional
            R->>S: GET assinado com SigV4 (OAC)
            S-->>R: objeto + Cache-Control
        end
        E-->>U: 200 e guarda cópia
    end
```

### Behaviors (roteamento por caminho)

```mermaid
flowchart LR
    U((Usuário)) --> CF[CloudFront<br/>app.empresa.com]
    CF -->|"/api/*<br/>sem cache, repassa auth"| ALB[ALB → Backend]
    CF -->|"/assets/*<br/>cache 1 ano"| S3[(S3 privado)]
    CF -->|"* (default)<br/>Function: rota → /index.html"| S3
```

---

## 2. Como fazer — passo a passo (Terraform)

### Passo 1 — Bucket privado

```hcl
resource "aws_s3_bucket" "site" {
  bucket = "app-empresa-frontend-prod"
}

resource "aws_s3_bucket_public_access_block" "site" {
  bucket                  = aws_s3_bucket.site.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "site" {
  bucket = aws_s3_bucket.site.id
  versioning_configuration { status = "Enabled" }
}
```

### Passo 2 — Certificado (us-east-1)

```hcl
provider "aws" {
  alias  = "virginia"
  region = "us-east-1"
}

resource "aws_acm_certificate" "site" {
  provider          = aws.virginia
  domain_name       = "app.empresa.com"
  validation_method = "DNS"
}
# + registros de validação no Route 53 e aws_acm_certificate_validation
```

### Passo 3 — CloudFront Function para rotas da SPA

```js
// spa-rewrite.js — runtime cloudfront-js-2.0
function handler(event) {
  var req = event.request;
  var uri = req.uri;
  // Se não tem extensão (ex.: /pedidos/42), é rota da SPA → index.html
  if (!uri.includes('.') ) {
    req.uri = '/index.html';
  }
  return req;
}
```

```hcl
resource "aws_cloudfront_function" "spa" {
  name    = "spa-rewrite"
  runtime = "cloudfront-js-2.0"
  publish = true
  code    = file("${path.module}/spa-rewrite.js")
}
```

> Vantagem sobre *custom error responses* (403/404 → index.html): as rotas retornam **200** de verdade e erros reais do S3 não são mascarados.

### Passo 4 — Distribuição

```hcl
resource "aws_cloudfront_origin_access_control" "s3" {
  name                              = "site-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

data "aws_cloudfront_cache_policy" "otimizado" { name = "Managed-CachingOptimized" }
data "aws_cloudfront_cache_policy" "sem_cache" { name = "Managed-CachingDisabled" }
data "aws_cloudfront_origin_request_policy" "tudo_menos_host" { name = "Managed-AllViewerExceptHostHeader" }
data "aws_cloudfront_response_headers_policy" "seguranca" { name = "Managed-SecurityHeadersPolicy" }

resource "aws_cloudfront_distribution" "site" {
  enabled             = true
  aliases             = ["app.empresa.com"]
  default_root_object = "index.html"
  price_class         = "PriceClass_All"     # PriceClass_100 = só América do Norte/Europa (mais barato)
  http_version        = "http2and3"
  web_acl_id          = aws_wafv2_web_acl.site.arn

  origin {
    origin_id                = "s3"
    domain_name              = aws_s3_bucket.site.bucket_regional_domain_name
    origin_access_control_id = aws_cloudfront_origin_access_control.s3.id
  }

  origin {
    origin_id   = "api"
    domain_name = "api-alb-123.sa-east-1.elb.amazonaws.com"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  # /api/* → backend, sem cache
  ordered_cache_behavior {
    path_pattern             = "/api/*"
    target_origin_id         = "api"
    viewer_protocol_policy   = "https-only"
    allowed_methods          = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods           = ["GET", "HEAD"]
    cache_policy_id          = data.aws_cloudfront_cache_policy.sem_cache.id
    origin_request_policy_id = data.aws_cloudfront_origin_request_policy.tudo_menos_host.id
  }

  # default → S3 com rewrite de SPA
  default_cache_behavior {
    target_origin_id           = "s3"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = data.aws_cloudfront_cache_policy.otimizado.id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.seguranca.id
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.spa.arn
    }
  }

  viewer_certificate {
    acm_certificate_arn      = aws_acm_certificate.site.arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }
}
```

> A função de rewrite está apenas no *default behavior*, então `/api/*` nunca é reescrito.

### Passo 5 — Política do bucket: só a distribuição lê

```hcl
resource "aws_s3_bucket_policy" "site" {
  bucket = aws_s3_bucket.site.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "SomenteCloudFront"
      Effect    = "Allow"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.site.arn}/*"
      Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.site.arn } }
    }]
  })
}
```

### Passo 6 — DNS

```hcl
resource "aws_route53_record" "app" {
  zone_id = var.zone_id
  name    = "app.empresa.com"
  type    = "A"
  alias {
    name                   = aws_cloudfront_distribution.site.domain_name
    zone_id                = aws_cloudfront_distribution.site.hosted_zone_id
    evaluate_target_health = false
  }
}
# repita com type = "AAAA" para IPv6
```

### Passo 7 — Pipeline de deploy

```yaml
- run: npm ci && npm run build
- uses: aws-actions/configure-aws-credentials@v4
  with: { role-to-assume: arn:aws:iam::123456789012:role/gha-frontend, aws-region: sa-east-1 }
- name: Publicar assets (primeiro) e index (por último)
  run: |
    aws s3 sync dist/ s3://app-empresa-frontend-prod/ --exclude "index.html" \
      --cache-control "public,max-age=31536000,immutable"
    aws s3 cp dist/index.html s3://app-empresa-frontend-prod/index.html \
      --cache-control "no-cache"
- name: Invalidar apenas o HTML
  run: |
    aws cloudfront create-invalidation --distribution-id E1234567890 --paths "/index.html" "/"
```

```mermaid
flowchart LR
    A[build] --> B[sync assets com hash<br/>cache 1 ano]
    B --> C[upload index.html<br/>no-cache]
    C --> D[invalidation<br/>/index.html]
    D --> E[✅ usuários recebem<br/>a nova versão]
```

> 💡 Com assets versionados por hash, **não é preciso invalidar `/*`** — só o HTML. Invalidações: 1.000 caminhos/mês grátis, depois US$ 0,005 por caminho.

### Passo 8 (opcional) — Deploy com rollback instantâneo

Publique cada versão em um **prefixo** (`/releases/v1.4.2/`) e altere o *origin path* da distribuição (ou use **CloudFront continuous deployment** com uma *staging distribution* e porcentagem de tráfego para testar antes de promover).

---

## 3. Observabilidade

- **Métricas** (CloudWatch, região us-east-1): `Requests`, `BytesDownloaded`, `4xxErrorRate`, `5xxErrorRate`, `CacheHitRate` (métricas adicionais).
- **Logs** padrão ou em tempo real (Kinesis) para análise por caminho/país.
- **RUM** (CloudWatch RUM) para medir Web Vitals reais dos usuários.

## 4. Checklist de produção

- [ ] Bucket privado com OAC; *Block Public Access* ligado
- [ ] Certificado ACM em **us-east-1**; TLS mínimo 1.2
- [ ] `redirect-to-https` e HSTS (response headers policy)
- [ ] CloudFront Function para rotas da SPA (ou error responses)
- [ ] Assets com hash + cache longo; `index.html` com `no-cache`
- [ ] WAF com regras gerenciadas e *rate limit*
- [ ] `/api/*` sem cache e com os cabeçalhos necessários repassados
- [ ] Logs habilitados; alarmes de 5xx
- [ ] IPv6 (registro AAAA) e HTTP/3

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `AccessDenied` (XML do S3) | Política do bucket sem o ARN da distribuição / OAC ausente | Passo 5 |
| Rota da SPA dá 403 no F5 | Sem rewrite / error response | CloudFront Function |
| Usuários com versão antiga | `index.html` cacheado na borda | `no-cache` + invalidação de `/index.html` |
| Certificado não aparece | Criado fora de us-east-1 | Recriar em us-east-1 |
| API recebe `Host` errado / 403 do ALB | Política de origin request incorreta | `AllViewerExceptHostHeader` |
| CORS quebrado em fontes | Cabeçalho `Origin` não repassado/cacheado | Incluir `Origin` na cache policy dos assets de fonte |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
