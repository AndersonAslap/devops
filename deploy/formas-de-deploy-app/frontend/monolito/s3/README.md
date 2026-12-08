# 🪣 Frontend no Amazon S3 (Static Website Hosting)

> O **Amazon S3** guarda arquivos (objetos) com durabilidade altíssima. Com o recurso **Static Website Hosting**, um bucket passa a responder como um **servidor web**: entrega `index.html`, CSS, JS e imagens diretamente. É a forma **mais simples e barata** de publicar uma SPA/site estático — com uma limitação importante: o endpoint de website **não suporta HTTPS**. Para produção, combine com o [CloudFront](../cloudfront/README.md).

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend no S3](arquitetura.svg)

---

## 1. Como funciona

### Dois "endpoints" do S3

| | Endpoint REST (API) | Endpoint de **website** |
|---|---|---|
| URL | `https://bucket.s3.sa-east-1.amazonaws.com/index.html` | `http://bucket.s3-website-sa-east-1.amazonaws.com` |
| HTTPS | ✅ | ❌ **só HTTP** |
| Documento índice (`/` → `index.html`) | ❌ | ✅ |
| Documento de erro / redirecionamentos | ❌ | ✅ |
| Acesso | Público ou privado (IAM/OAC) | **Precisa ser público** |
| Uso típico | Origem privada do CloudFront | Site simples direto do S3 |

### O que acontece numa requisição

```mermaid
sequenceDiagram
    autonumber
    participant B as Navegador
    participant D as DNS (Route 53)
    participant S as S3 website endpoint
    B->>D: www.meusite.com.br?
    D-->>B: CNAME → bucket.s3-website-sa-east-1.amazonaws.com
    B->>S: GET / (HTTP)
    S-->>B: 200 index.html (IndexDocument)
    B->>S: GET /assets/app.3f9a.js
    S-->>B: 200 app.3f9a.js
    B->>S: GET /pedidos/42 (rota da SPA)
    S-->>B: 404 + index.html (ErrorDocument)
    Note over B: o roteador da SPA renderiza /pedidos/42,<br/>mas o status HTTP foi 404
```

> ⚠️ **Nome do bucket = domínio**: para usar `www.meusite.com.br` direto no S3, o bucket precisa se chamar exatamente `www.meusite.com.br`.

---

## 2. Como fazer — passo a passo

### Passo 1 — Build da aplicação

```bash
npm ci
npm run build          # gera dist/ (Vite) ou build/ (CRA) ou out/ (Next export)
```

### Passo 2 — Criar o bucket e liberar acesso público

```bash
BUCKET=www.meusite.com.br
REGION=sa-east-1

aws s3api create-bucket --bucket $BUCKET --region $REGION \
  --create-bucket-configuration LocationConstraint=$REGION

# O S3 bloqueia acesso público por padrão; para website é preciso liberar
aws s3api put-public-access-block --bucket $BUCKET \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=false,RestrictPublicBuckets=false

cat > policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "LeituraPublica",
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::$BUCKET/*"
  }]
}
EOF
aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json
```

### Passo 3 — Habilitar o website hosting

```bash
aws s3 website s3://$BUCKET/ --index-document index.html --error-document index.html
```

> `--error-document index.html` é o "truque" para SPAs: qualquer rota inexistente devolve o `index.html` (com status **404**).

### Passo 4 — Enviar os arquivos com cabeçalhos de cache corretos

```bash
# 1) Assets com hash: cache de 1 ano, imutável
aws s3 sync dist/ s3://$BUCKET/ \
  --exclude "index.html" \
  --cache-control "public,max-age=31536000,immutable"

# 2) index.html por último: sem cache
aws s3 cp dist/index.html s3://$BUCKET/index.html \
  --cache-control "no-cache" --content-type "text/html; charset=utf-8"

# 3) (opcional) remover arquivos antigos — faça isso só alguns dias depois
# aws s3 sync dist/ s3://$BUCKET/ --delete
```

### Passo 5 — Apontar o domínio

- **Route 53:** registro `A` **alias** para o *website endpoint* do S3 (o bucket deve ter o mesmo nome do registro).
- **Outro DNS:** `CNAME www → www.meusite.com.br.s3-website-sa-east-1.amazonaws.com`.

Para o domínio raiz (`meusite.com.br`), crie um **segundo bucket** com *redirect* para o `www`:

```bash
aws s3api create-bucket --bucket meusite.com.br --region $REGION --create-bucket-configuration LocationConstraint=$REGION
aws s3api put-bucket-website --bucket meusite.com.br \
  --website-configuration '{"RedirectAllRequestsTo":{"HostName":"www.meusite.com.br","Protocol":"http"}}'
```

### Passo 6 — Pipeline (GitHub Actions)

```yaml
name: deploy-s3
on: { push: { branches: [main] } }
permissions: { id-token: write, contents: read }
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22, cache: npm }
      - run: npm ci && npm run build
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: arn:aws:iam::123456789012:role/gha-site, aws-region: sa-east-1 }
      - run: |
          aws s3 sync dist/ s3://www.meusite.com.br/ --exclude index.html \
            --cache-control "public,max-age=31536000,immutable"
          aws s3 cp dist/index.html s3://www.meusite.com.br/index.html --cache-control no-cache
```

### Passo 7 — Versionamento e rollback

```bash
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled
```

Rollback = publicar novamente o build anterior (guarde artefatos por versão, ex.: `s3://artefatos/site/v1.4.2.zip`) — ou restaurar a versão anterior do `index.html`, já que os assets antigos ainda existem.

---

## 3. Evoluindo para produção

```mermaid
flowchart LR
    A["S3 website<br/>(HTTP, público)"] -->|"+ HTTPS, CDN, bucket privado"| B["CloudFront + S3 (OAC)"]
    B -->|"+ WAF, headers, edge functions"| C["Produção completa"]
```

➡️ [Frontend com CloudFront](../cloudfront/README.md)

## 4. Checklist

- [ ] Bucket com nome do domínio (se for usar website endpoint direto)
- [ ] Política pública **somente** `s3:GetObject` no bucket do site (nada sensível nele!)
- [ ] `index.html` com `no-cache`; assets com hash e cache longo
- [ ] Versionamento do bucket habilitado
- [ ] Pipeline com credencial temporária (OIDC), sem chaves fixas
- [ ] Se tiver usuários reais: migrar para CloudFront (HTTPS)

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `403 Forbidden` | Bucket sem política pública / Block Public Access ativo | Passo 2 |
| Rota `/pedidos/42` dá 404 no F5 | Sem ErrorDocument | `--error-document index.html` |
| Usuários veem versão antiga | `index.html` cacheado | `Cache-Control: no-cache` no index |
| JS baixado como `binary/octet-stream` | Content-Type errado (upload manual) | `aws s3 sync` detecta; ou `--content-type` |
| Navegador alerta "Não seguro" | Website endpoint é só HTTP | CloudFront + ACM |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
