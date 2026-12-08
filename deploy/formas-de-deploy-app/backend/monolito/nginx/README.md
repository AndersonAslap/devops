# 🟩 Monolito atrás do NGINX (Reverse Proxy)

> **NGINX** é um servidor web e *reverse proxy* de alta performance. No deploy de um monolito ele fica **na frente da aplicação** — no mesmo servidor ou em servidores próprios — e cuida de **TLS, compressão, arquivos estáticos, limites, cache e balanceamento** entre vários processos/instâncias do app. Não é uma "plataforma" sozinho: é um **componente** que se combina com [EC2](../ec2/README.md) ou [VM](../vm/README.md) (e aparece dentro de containers e do Kubernetes como Ingress).

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito atrás do NGINX](arquitetura.svg)

---

## 1. Como funciona

### Por que colocar um proxy na frente da aplicação?

```mermaid
flowchart LR
    C((Cliente)) -->|"HTTPS :443<br/>HTTP/2, gzip"| N[NGINX]
    N -->|"/static/* → disco"| S[(Arquivos)]
    N -->|"/* → HTTP :8001-8003<br/>keep-alive"| A1[App 1]
    N --> A2[App 2]
    N --> A3[App 3]
```

| Responsabilidade | Sem NGINX (app exposta direto) | Com NGINX |
|---|---|---|
| TLS/HTTPS | App precisa lidar com certificados | NGINX termina TLS; app fala HTTP local |
| Clientes lentos | Prendem *threads/workers* da app | NGINX faz *buffering*; app responde e é liberada |
| Arquivos estáticos | App gasta CPU servindo CSS/JS/imagens | `sendfile` do NGINX, muito mais eficiente |
| Compressão | Implementada na app | `gzip`/`brotli` no proxy |
| Várias instâncias | Precisa de outro balanceador | `upstream` com round-robin/least_conn |
| Proteção | Nenhuma | `limit_req`, `limit_conn`, tamanho máximo de corpo, bloqueio de rotas |
| Deploy sem downtime | Difícil | Retira/adiciona instâncias do upstream e `nginx -s reload` |

### Modelo de processos

```mermaid
flowchart TB
    M["master process<br/>(lê config, gerencia workers)"] --> W1["worker 1<br/>event loop"]
    M --> W2["worker 2<br/>event loop"]
    M --> W3["worker N (= nº de CPUs)"]
    W1 -.milhares de conexões<br/>não bloqueantes.- X((clientes))
```

O NGINX usa um modelo **orientado a eventos**: cada *worker* atende milhares de conexões simultâneas com pouca memória. `nginx -s reload` sobe *workers* novos com a nova configuração e encerra os antigos **sem derrubar conexões** — base do deploy sem downtime.

### Como a aplicação roda atrás dele

| Stack | Processo da aplicação | Gerenciado por |
|---|---|---|
| Python | Gunicorn/Uvicorn (`--workers 4`) | systemd |
| Node.js | `node server.js` (várias instâncias) ou PM2 cluster | systemd / PM2 |
| Java | `java -jar app.jar` | systemd |
| PHP | PHP-FPM (via `fastcgi_pass`) | systemd |
| Ruby | Puma | systemd |

---

## 2. Como fazer — passo a passo (Ubuntu 24.04)

### Passo 1 — Instalar

```bash
sudo apt update && sudo apt install -y nginx
sudo systemctl enable --now nginx
sudo ufw allow 'Nginx Full'     # 80 e 443
```

### Passo 2 — Subir a aplicação em várias portas (systemd *template*)

`/etc/systemd/system/app@.service` — o `%i` vira a porta:

```ini
[Unit]
Description=Monolito na porta %i
After=network-online.target

[Service]
User=app
WorkingDirectory=/opt/app/current
EnvironmentFile=/opt/app/.env
Environment=PORT=%i
ExecStart=/opt/app/current/venv/bin/gunicorn -w 4 -b 127.0.0.1:%i app.wsgi
Restart=always
KillSignal=SIGTERM
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now app@8001 app@8002 app@8003
```

> A aplicação escuta apenas em **127.0.0.1** — ninguém de fora acessa sem passar pelo NGINX.

### Passo 3 — Configuração do site

`/etc/nginx/sites-available/api.empresa.com`:

```nginx
# Limite de taxa: 10 req/s por IP, com rajada
limit_req_zone $binary_remote_addr zone=api_rl:10m rate=10r/s;

upstream app_servers {
    least_conn;
    server 127.0.0.1:8001 max_fails=3 fail_timeout=10s;
    server 127.0.0.1:8002 max_fails=3 fail_timeout=10s;
    server 127.0.0.1:8003 max_fails=3 fail_timeout=10s;
    keepalive 32;                       # reaproveita conexões com a app
}

server {
    listen 80;
    server_name api.empresa.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name api.empresa.com;

    ssl_certificate     /etc/letsencrypt/live/api.empresa.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.empresa.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    # Segurança básica
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    client_max_body_size 20m;
    server_tokens off;

    # Compressão
    gzip on;
    gzip_types application/json text/css application/javascript;
    gzip_min_length 1024;

    # Estáticos servidos direto do disco
    location /static/ {
        alias /opt/app/current/static/;
        expires 30d;
        access_log off;
    }

    # Health check local (não passa pelo rate limit)
    location = /health {
        proxy_pass http://app_servers;
    }

    # Tudo o mais vai para a aplicação
    location / {
        limit_req zone=api_rl burst=20 nodelay;

        proxy_pass http://app_servers;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
        proxy_next_upstream error timeout http_502 http_503;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/api.empresa.com /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

> ⚠️ Configure a aplicação para **confiar** nos cabeçalhos `X-Forwarded-*` vindos do proxy (ex.: `ProxyFix` no Flask, `trust proxy` no Express, `server.forward-headers-strategy` no Spring) — senão ela gera URLs `http://` e registra o IP errado.

### Passo 4 — Certificado TLS gratuito (Let's Encrypt)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d api.empresa.com --redirect -m ops@empresa.com --agree-tos
sudo systemctl list-timers | grep certbot     # renovação automática
```

> Atrás de um **ALB** da AWS, deixe o TLS no ALB (ACM) e o NGINX ouvindo HTTP na porta 80/8080 da instância.

### Passo 5 — Deploy sem downtime

Estrutura de releases:

```
/opt/app/
├── releases/
│   ├── 2026-10-10_1530/
│   └── 2026-10-14_0910/
├── current -> releases/2026-10-14_0910
└── .env
```

Script de deploy rolling (uma instância por vez):

```bash
#!/usr/bin/env bash
set -euo pipefail
NOVA=/opt/app/releases/$(date +%F_%H%M)
mkdir -p "$NOVA" && tar -xzf /tmp/build.tgz -C "$NOVA"
ln -sfn "$NOVA" /opt/app/current

for PORTA in 8001 8002 8003; do
  # 1) tira do upstream
  sed -i "s/server 127.0.0.1:$PORTA /server 127.0.0.1:$PORTA down /" /etc/nginx/sites-available/api.empresa.com
  nginx -s reload && sleep 5                     # espera requisições em andamento
  # 2) reinicia com a nova versão
  systemctl restart app@$PORTA
  until curl -fs "http://127.0.0.1:$PORTA/health" >/dev/null; do sleep 1; done
  # 3) devolve ao upstream
  sed -i "s/server 127.0.0.1:$PORTA down /server 127.0.0.1:$PORTA /" /etc/nginx/sites-available/api.empresa.com
  nginx -t && nginx -s reload
done
echo "✅ deploy concluído"
```

```mermaid
sequenceDiagram
    participant D as Script de deploy
    participant N as NGINX
    participant A as app@8001
    D->>N: marca 8001 como down + reload
    Note over N: requisições novas vão<br/>para 8002/8003
    D->>A: systemctl restart (nova versão)
    D->>A: GET /health até 200
    D->>N: devolve 8001 + reload
    Note over D: repete para 8002 e 8003
```

Rollback: `ln -sfn /opt/app/releases/<anterior> /opt/app/current` e repetir o loop.

---

## 3. Recursos úteis do NGINX para o monolito

| Recurso | Diretiva | Uso |
|---|---|---|
| Cache de respostas | `proxy_cache_path` + `proxy_cache` | Cachear GETs públicos por alguns segundos |
| Página de manutenção | `error_page 502 503 /manutencao.html` | Mensagem amigável se a app cair |
| Bloqueio de rotas internas | `location /admin { allow 10.0.0.0/8; deny all; }` | Proteção simples por IP |
| WebSocket | `proxy_set_header Upgrade $http_upgrade; Connection "upgrade"` | Conexões persistentes |
| Logs em JSON | `log_format json escape=json '{...}'` | Ingestão em Loki/ELK |
| Métricas | `stub_status` + nginx-prometheus-exporter | Conexões, requisições/s |

## 4. Checklist de produção

- [ ] `nginx -t` no pipeline antes de qualquer reload
- [ ] App ouvindo só em `127.0.0.1` (ou rede privada)
- [ ] TLS 1.2+ com renovação automática testada
- [ ] `client_max_body_size`, timeouts e `limit_req` definidos
- [ ] Cabeçalhos `X-Forwarded-*` repassados e confiáveis na app
- [ ] Logs com rotação (`logrotate` já vem configurado)
- [ ] Monitoração de 5xx e latência do upstream (`$upstream_response_time` no log)
- [ ] Se for o único servidor: plano de redundância (2º servidor + VIP/LB — ver [distribuído com NGINX](../../distribuido/nginx/README.md))

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `502 Bad Gateway` | App parada ou porta errada no upstream | `systemctl status app@8001`, `ss -tlnp` |
| `504 Gateway Time-out` | App demorou mais que `proxy_read_timeout` | Otimize/assíncrono; ajuste timeout |
| `413 Request Entity Too Large` | Upload maior que `client_max_body_size` | Aumente o limite na `location` |
| Redirecionamento infinito HTTP↔HTTPS | App não sabe que a origem é HTTPS | Repassar `X-Forwarded-Proto` e configurar a app |
| IP de todos os clientes = 127.0.0.1 | App lê `REMOTE_ADDR` | Usar `X-Real-IP`/`X-Forwarded-For` |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
