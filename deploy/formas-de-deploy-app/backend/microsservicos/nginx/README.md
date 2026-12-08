# 🟩 Microsserviços com NGINX como API Gateway

> Um **NGINX** (em par, para HA) é a **porta de entrada única** dos microsserviços: termina TLS, **valida a autenticação** com `auth_request` (ou JWT), aplica **rate limit** por cliente/rota, adiciona *request id* e **roteia cada caminho para o upstream do serviço dono** (`/users/` → `users`, `/orders/` → `orders`). Os serviços rodam em hosts Docker/VMs; entre si, preferem **eventos** a chamadas pelo gateway.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços com NGINX](arquitetura.svg)

---

## 1. Como funciona

### Responsabilidades do gateway

```mermaid
flowchart LR
    C((Cliente)) --> G
    subgraph G["NGINX Gateway"]
        direction TB
        T[TLS] --> RID[X-Request-ID] --> RL[limit_req por cliente] --> AU[auth_request /_auth] --> RT{location}
    end
    AU -.subrequest.-> AS[auth-svc<br/>valida token]
    RT -->|/users/| U[upstream users]
    RT -->|/orders/| O[upstream orders]
    RT -->|/payments/| P[upstream payments]
```

| Responsabilidade | Como no NGINX |
|---|---|
| Roteamento por serviço | `location /orders/ { proxy_pass http://orders; }` |
| Autenticação | `auth_request` → serviço de auth; repassa identidade em cabeçalhos |
| Rate limit | `limit_req_zone` por IP, por chave de API ou por usuário |
| Versionamento | `location /v2/orders/` → upstream `orders_v2` |
| Canary | `split_clients` por hash de usuário (ex.: 10% para `orders_canary`) |
| CORS e cabeçalhos de segurança | `add_header` centralizado |
| Observabilidade | Log JSON com `$request_id`, `$upstream_addr`, tempos |

### O que o gateway **não** deve fazer

- ❌ Regras de negócio (agregações complexas, orquestração) — vira um "monolito no gateway".
- ❌ Intermediar chamadas **entre** serviços (leste-oeste) — use descoberta direta, mesh ou **eventos**.

---

## 2. Como fazer — passo a passo

### Passo 1 — Serviços em containers (Docker Compose por host, exemplo)

```yaml
# host-a/docker-compose.yml
services:
  users:
    image: registry.interno/users:2.3.1
    ports: ["8081:8080"]
    environment: [DATABASE_URL=postgres://users@db-users/users]
    restart: unless-stopped
    healthcheck: { test: ["CMD", "wget", "-qO-", "http://localhost:8080/health"], interval: 10s }
  orders:
    image: registry.interno/orders:1.14.0
    ports: ["8082:8080"]
    restart: unless-stopped
  auth:
    image: registry.interno/auth:1.2.0
    ports: ["8090:8080"]
    restart: unless-stopped
```

Repita em `host-b` (e `host-c`) para ter réplicas em máquinas diferentes.

### Passo 2 — Upstreams por serviço

`/etc/nginx/conf.d/upstreams.conf`:

```nginx
upstream users {
    least_conn;
    zone users 64k;
    server 10.0.1.11:8081 max_fails=3 fail_timeout=10s;
    server 10.0.1.12:8081 max_fails=3 fail_timeout=10s;
    keepalive 16;
}
upstream orders {
    least_conn;
    zone orders 64k;
    server 10.0.1.11:8082 max_fails=3 fail_timeout=10s;
    server 10.0.1.12:8082 max_fails=3 fail_timeout=10s;
    server 10.0.1.13:8082 max_fails=3 fail_timeout=10s;
    keepalive 16;
}
upstream orders_canary {
    server 10.0.1.14:8082;
    keepalive 4;
}
upstream payments {
    least_conn;
    zone payments 64k;
    server 10.0.1.12:8083 max_fails=3 fail_timeout=10s;
    server 10.0.1.13:8083 max_fails=3 fail_timeout=10s;
    keepalive 16;
}
upstream auth {
    server 10.0.1.11:8090;
    server 10.0.1.12:8090;
    keepalive 16;
}
```

### Passo 3 — Gateway

`/etc/nginx/conf.d/gateway.conf`:

```nginx
# Limites: por IP (anônimo) e por credencial
# Obs.: limit_req roda na fase "preaccess", ANTES do auth_request (fase "access"),
# então a chave por usuário usa o próprio token, não a variável preenchida pelo auth.
limit_req_zone $binary_remote_addr  zone=por_ip:20m   rate=30r/s;
limit_req_zone $http_authorization  zone=por_user:20m rate=10r/s;
limit_req_status 429;

# 10% dos usuários vão para o canary do orders (decisão estável por usuário)
split_clients "${usuario_id}" $orders_backend {
    10%  orders_canary;
    *    orders;
}

server {
    listen 443 ssl;
    http2 on;
    server_name api.empresa.com;
    ssl_certificate     /etc/nginx/tls/fullchain.pem;
    ssl_certificate_key /etc/nginx/tls/privkey.pem;

    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header Host $host;
    proxy_set_header X-Request-ID $request_id;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto https;
    add_header X-Request-ID $request_id always;

    # ---- Autenticação centralizada ----
    location = /_auth {
        internal;
        proxy_pass http://auth/validate;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Authorization $http_authorization;
        proxy_set_header X-Original-URI $request_uri;
    }
    # auth-svc responde 200 com X-User-Id, ou 401/403
    auth_request /_auth;
    auth_request_set $usuario_id $upstream_http_x_user_id;
    proxy_set_header X-User-Id $usuario_id;

    limit_req zone=por_ip burst=60 nodelay;

    # ---- Rotas públicas (sem auth) ----
    location = /users/login {
        auth_request off;
        limit_req zone=por_ip burst=5;      # protege contra força bruta
        proxy_pass http://users;
    }

    # ---- Rotas por serviço ----
    location /users/ {
        limit_req zone=por_user burst=20 nodelay;
        proxy_pass http://users;            # sem barra final: mantém /users/ no caminho
    }
    location /orders/ {
        limit_req zone=por_user burst=20 nodelay;
        proxy_pass http://$orders_backend;
    }
    location /payments/ {
        limit_req zone=por_user burst=10 nodelay;
        client_max_body_size 1m;
        proxy_read_timeout 15s;
        proxy_pass http://payments;
    }

    # Saúde do gateway (sem auth)
    location = /healthz { auth_request off; return 200 "ok"; }

    # Erros padronizados em JSON
    error_page 401 = @401;
    location @401 { default_type application/json; return 401 '{"erro":"nao_autenticado"}'; }
    error_page 429 = @429;
    location @429 { default_type application/json; return 429 '{"erro":"limite_excedido"}'; }
}
```

> 💡 **Validação de JWT local** (sem chamar o auth-svc a cada requisição) é possível com o módulo **njs** (JavaScript no NGINX), com módulos de terceiros (OpenResty/`lua-resty-jwt`) ou com o **NGINX Plus** (`auth_jwt`). Alternativa: cachear a resposta do `/_auth` por alguns segundos com `proxy_cache` chaveado pelo token.

### Passo 4 — HA e configuração como código

- Dois gateways com **VIP/Keepalived** (on-prem) ou atrás de **NLB** (nuvem) — veja [distribuído com NGINX](../../distribuido/nginx/README.md#passo-3--alta-disponibilidade-com-keepalived).
- `upstreams.conf` **gerado** a partir do inventário (Ansible) ou do catálogo de serviços (**consul-template**), para que adicionar uma réplica não exija editar à mão.
- Pipeline do gateway separado: `nginx -t` em container de teste → deploy nos dois nós → `reload`.

### Passo 5 — Deploy independente por serviço

```mermaid
sequenceDiagram
    participant CI as CI do orders
    participant R as Registry
    participant H as Hosts (A, B, C)
    participant G as Gateway
    CI->>R: push orders:1.15.0
    CI->>H: host-d: sobe canary orders:1.15.0
    Note over G: split_clients: 10% → orders_canary
    CI->>CI: compara erro/latência canary × estável (logs/Prometheus)
    CI->>H: rolling nos hosts A, B, C (um por vez, drenando no upstream)
    CI->>G: canary volta a apontar para a versão estável
```

O deploy de um serviço **não** exige reiniciar o gateway, exceto quando muda a **lista de upstreams** (então `reload`, que não derruba conexões).

---

## 3. Observabilidade

```nginx
log_format gw escape=json '{"ts":"$time_iso8601","rid":"$request_id","user":"$usuario_id",'
  '"method":"$request_method","uri":"$uri","status":$status,'
  '"svc":"$proxy_host","upstream":"$upstream_addr","ut":"$upstream_response_time","rt":$request_time}';
access_log /var/log/nginx/gateway.json gw;
```

- Painel por serviço (`svc`): taxa, erros, latência p95.
- `X-Request-ID` propagado pelos serviços e incluído nos eventos para correlação.
- Para tracing completo, use o módulo **OpenTelemetry** do NGINX (`ngx_otel_module`) gerando o *span* raiz.

## 4. Checklist de produção

- [ ] Gateway redundante (2 nós) e configuração versionada
- [ ] `auth_request` (ou JWT local) em todas as rotas, com exceções explícitas
- [ ] Rate limit por IP e por usuário; respostas 429 padronizadas
- [ ] Timeouts por serviço (`proxy_read_timeout`) coerentes com o SLO
- [ ] Upstreams gerados automaticamente; nada editado à mão em produção
- [ ] Gateway sem regra de negócio; serviços falam entre si por eventos
- [ ] Logs JSON com `request_id` e serviço de destino

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| 404 no serviço, mas a rota existe | `proxy_pass` com/sem barra final alterando o caminho | Entender a regra: com URI no `proxy_pass` o prefixo é substituído |
| Latência extra em todas as rotas | `auth_request` chamando o auth-svc sempre | Cache da validação ou JWT local |
| 429 para usuários legítimos atrás de NAT | Limite só por IP | Limitar por usuário/chave de API |
| Gateway virou gargalo de deploy | Lógica de negócio e rotas demais nele | Mover lógica para serviços/BFF; gerar config automaticamente |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
