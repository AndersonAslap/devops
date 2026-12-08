# 🟩 Frontend servido pelo NGINX

> O **NGINX** é o servidor web mais usado para entregar frontends quando você tem um servidor (VM, EC2, container). Ele serve os arquivos do build com eficiência máxima (`sendfile`, compressão, HTTP/2), resolve o **roteamento da SPA** com `try_files`, aplica **políticas de cache** diferentes para HTML e assets, adiciona **cabeçalhos de segurança** e pode atuar como **proxy reverso** para a API (`/api`) ou para um servidor **SSR** (Next.js/Nuxt). Este documento é a **referência de configuração** usada também nas páginas de [VM](../vm/README.md), [EC2](../ec2/README.md) e [Containers](../containers/README.md).

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Como o NGINX decide o que responder](arquitetura.svg)

---

## 1. Como funciona

### Como o NGINX escolhe a `location`

```mermaid
flowchart TD
    R[Requisição: GET /pedidos/42] --> E{"location = exata?<br/>(ex.: = /index.html)"}
    E -->|não| P{"prefixo ^~ mais longo?<br/>(ex.: ^~ /assets/)"}
    P -->|não| X{"regex ~ ou ~* na ordem do arquivo?"}
    X -->|não| L["maior prefixo comum<br/>(location /)"]
    L --> T["try_files $uri $uri/ /index.html"]
    T --> F{"existe /pedidos/42 no disco?"}
    F -->|não| I["serve /index.html (200)<br/>→ SPA renderiza a rota"]
```

### Três tipos de resposta num frontend

| Requisição | Location | Resposta | Cache |
|---|---|---|---|
| `/assets/app.3f9a.js` | `^~ /assets/` | Arquivo do disco | 1 ano, `immutable` |
| `/`, `/pedidos/42` | `/` com `try_files` | `index.html` | `no-cache` |
| `/api/pedidos` | `/api/` | `proxy_pass` para o backend | Nenhum (decidido pelo backend) |

---

## 2. Como fazer — configuração completa

### Passo 1 — Estrutura de diretórios com releases

```
/var/www/app/
├── releases/
│   ├── 2026-10-10_1530/   (index.html, assets/…)
│   └── 2026-10-14_0910/
└── current -> releases/2026-10-14_0910
```

### Passo 2 — Server block para SPA (`/etc/nginx/sites-available/app.empresa.com`)

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name app.empresa.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name app.empresa.com;

    ssl_certificate     /etc/letsencrypt/live/app.empresa.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.empresa.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_cache shared:SSL:10m;

    root  /var/www/app/current;
    index index.html;
    server_tokens off;

    # ---------- Compressão ----------
    gzip on;
    gzip_comp_level 5;
    gzip_min_length 1024;
    gzip_vary on;
    gzip_types text/css application/javascript application/json image/svg+xml
               text/plain application/xml font/woff2;
    # brotli on;  brotli_static on;   # se o módulo ngx_brotli estiver instalado
    gzip_static on;                    # serve .gz pré-comprimidos gerados no build

    # ---------- Cabeçalhos de segurança ----------
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; img-src 'self' data: https:; connect-src 'self' https://api.empresa.com; frame-ancestors 'none'" always;

    # ---------- Assets versionados (hash no nome) ----------
    location ^~ /assets/ {
        expires 1y;
        add_header Cache-Control "public, max-age=31536000, immutable" always;
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
        access_log off;
        try_files $uri =404;           # asset inexistente é 404, nunca index.html
    }

    # ---------- Arquivos na raiz sem hash ----------
    location ~* \.(?:ico|png|svg|webmanifest|txt)$ {
        expires 1h;
        try_files $uri =404;
    }

    # ---------- API na mesma origem (sem CORS) ----------
    location /api/ {
        proxy_pass http://10.0.2.10:8080;   # ou upstream / ALB interno
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 30s;
    }

    # ---------- SPA fallback ----------
    location / {
        add_header Cache-Control "no-cache" always;   # HTML sempre revalidado
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
        try_files $uri $uri/ /index.html;
    }

    # Healthcheck para load balancers
    location = /healthz { access_log off; return 200 "ok"; }
}
```

> ⚠️ **Pegadinha do `add_header`:** se uma `location` define qualquer `add_header`, ela **não herda** os do nível `server`. Por isso o HSTS é repetido nas `location`s que definem outros cabeçalhos (ou use `include snippets/security-headers.conf;` em cada uma).

```bash
sudo ln -s /etc/nginx/sites-available/app.empresa.com /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### Passo 3 — Variante: NGINX na frente de um servidor SSR (Next.js)

```nginx
upstream next_app {
    server 127.0.0.1:3000;
    server 127.0.0.1:3001;      # 2 processos para deploy sem downtime
    keepalive 32;
}

server {
    listen 443 ssl;
    http2 on;
    server_name app.empresa.com;
    # ... TLS e cabeçalhos como acima ...

    # Assets do Next com hash: servidos direto do disco
    location /_next/static/ {
        alias /var/www/next/current/.next/static/;
        add_header Cache-Control "public, max-age=31536000, immutable";
        access_log off;
    }

    location / {
        proxy_pass http://next_app;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Passo 4 — Configuração em runtime (mesmo build para todos os ambientes)

```nginx
location = /config.json {
    add_header Cache-Control "no-cache" always;
    alias /etc/app/config.json;      # arquivo diferente por ambiente
}
```

```json
{ "apiUrl": "https://app.empresa.com/api", "sentryDsn": "...", "featureFlags": { "novoCheckout": true } }
```

### Passo 5 — Deploy atômico com symlink

```bash
#!/usr/bin/env bash
set -euo pipefail
REL=/var/www/app/releases/$(date +%F_%H%M%S)
mkdir -p "$REL"
tar -xzf /tmp/dist.tgz -C "$REL"
ln -sfn "$REL" /var/www/app/current.tmp && mv -Tf /var/www/app/current.tmp /var/www/app/current   # troca atômica
nginx -t && systemctl reload nginx            # opcional para estáticos; garante caches de open_file
ls -1dt /var/www/app/releases/* | tail -n +6 | xargs -r rm -rf   # mantém as 5 últimas
```

> O `mv -T` faz a troca do symlink de forma **atômica**: nenhum usuário recebe um estado "meio novo, meio antigo". Rollback = apontar `current` para a release anterior.

---

## 3. Performance — o que medir

| Recurso | Diretiva | Ganho |
|---|---|---|
| HTTP/2 / HTTP/3 | `http2 on;` / `listen 443 quic;` (NGINX ≥ 1.25) | Multiplexação, menos latência |
| Pré-compressão | `gzip_static on;` (`brotli_static`) | Sem custo de CPU por requisição |
| Cache de descritores | `open_file_cache max=10000 inactive=60s;` | Menos syscalls |
| `sendfile` + `tcp_nopush` | Padrão no Ubuntu | Envio zero-copy |
| Cache longo para assets | `immutable` | Visitas repetidas sem rede |

## 4. Checklist

- [ ] `try_files ... /index.html` só na `location /` (assets inexistentes → 404)
- [ ] `index.html` com `no-cache`; assets com hash e `immutable`
- [ ] HTTPS com renovação automática; HTTP → HTTPS
- [ ] Cabeçalhos de segurança (HSTS, CSP, nosniff, frame-ancestors)
- [ ] gzip/brotli (de preferência pré-comprimido no build)
- [ ] Deploy por release + symlink atômico; 5 releases guardadas
- [ ] `nginx -t` antes de todo reload

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| F5 em `/pedidos/42` dá 404 | Falta `try_files` | `try_files $uri $uri/ /index.html;` |
| JS ausente retorna HTML ("Unexpected token <") | Fallback aplicado em `/assets/` | `try_files $uri =404;` nos assets |
| Cabeçalhos de segurança somem em algumas rotas | Herança do `add_header` | Repetir/`include` em cada `location` |
| Usuários presos na versão antiga | `index.html` com cache | `no-cache` no HTML |
| `/api` retorna 404 do backend | `proxy_pass` com/sem barra final | `proxy_pass http://backend;` mantém `/api/`; `http://backend/;` remove |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
