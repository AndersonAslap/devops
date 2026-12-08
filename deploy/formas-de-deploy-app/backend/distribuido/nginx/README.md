# 🟩 Sistema Distribuído com NGINX como Load Balancer

> Quando a API roda em **vários servidores**, o NGINX deixa de ser só o proxy local e vira o **balanceador da camada de borda**. Para não ser um ponto único de falha, usamos **dois NGINX** (ativo/passivo) compartilhando um **IP virtual (VIP)** via **Keepalived/VRRP**. Atrás deles: nós de API *stateless*, **sessão compartilhada no Redis**, **fila** para os workers e banco compartilhado.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída com NGINX](arquitetura.svg)

---

## 1. Como funciona

### Camadas

```mermaid
flowchart TB
    DNS[DNS: api.empresa.com → VIP 203.0.113.10] --> VIP((VIP))
    VIP --> N1[NGINX lb-01<br/>MASTER]
    VIP -.failover.-> N2[NGINX lb-02<br/>BACKUP]
    N1 --> A1[api-1 :8080<br/>servidor A]
    N1 --> A2[api-2 :8080<br/>servidor B]
    N1 --> A3[api-3 :8080<br/>servidor C]
    A1 & A2 & A3 --> R[(Redis<br/>sessões/locks)]
    A1 & A2 & A3 --> Q[[Fila<br/>RabbitMQ/Redis]]
    Q --> W[Workers]
    A1 & A2 & A3 & W --> DB[(PostgreSQL)]
```

### Algoritmos de balanceamento do NGINX

| Algoritmo | Diretiva | Quando usar |
|---|---|---|
| Round-robin (padrão) | — | Nós iguais, requisições parecidas |
| Ponderado | `server x weight=3;` | Nós com capacidades diferentes / canary |
| Menos conexões | `least_conn;` | Requisições com duração variável (**recomendado para APIs**) |
| Hash por IP | `ip_hash;` | Afinidade simples por cliente (evite: prefira sessão no Redis) |
| Hash genérico | `hash $request_uri consistent;` | Afinidade por chave (ex.: cache local por recurso) |
| Aleatório com 2 escolhas | `random two least_conn;` | Vários balanceadores em paralelo |

### Health checks no NGINX open source

O NGINX OSS faz checagem **passiva**: marca o servidor como indisponível após `max_fails` falhas reais dentro de `fail_timeout`, e tenta de novo depois. Checagens **ativas** (`health_check`) existem no **NGINX Plus**; alternativas no OSS: módulo de terceiros, **HAProxy** ou um script/agente que remove o nó do upstream.

```mermaid
sequenceDiagram
    participant N as NGINX
    participant A as api-2
    N->>A: requisição 1 → erro/timeout (falha 1)
    N->>A: requisição 2 → erro (falha 2)
    N->>A: requisição 3 → erro (falha 3 = max_fails)
    Note over N: api-2 fora por fail_timeout (10s)<br/>requisições seguem para api-1/api-3<br/>(proxy_next_upstream reenvia a que falhou)
    N->>A: após 10s, tenta de novo
```

---

## 2. Como fazer — passo a passo

### Passo 1 — Nós da API stateless

- Sessão em **Redis** (ou JWT), nunca em memória local.
- Uploads em **object storage** (S3/MinIO), nunca em disco local.
- Jobs agendados com **lock distribuído**.
- Mesmo artefato e mesma configuração em todos os nós (Ansible/containers).

### Passo 2 — Configuração do NGINX de borda (igual nos dois LBs)

`/etc/nginx/conf.d/api.conf`:

```nginx
upstream api_cluster {
    least_conn;
    zone api_cluster 64k;                       # estado compartilhado entre workers
    server 10.0.1.11:8080 max_fails=3 fail_timeout=10s;   # servidor A
    server 10.0.1.12:8080 max_fails=3 fail_timeout=10s;   # servidor B
    server 10.0.1.13:8080 max_fails=3 fail_timeout=10s;   # servidor C
    server 10.0.1.14:8080 backup;               # só recebe se todos caírem
    keepalive 64;
}

limit_req_zone $binary_remote_addr zone=por_ip:20m rate=20r/s;

server {
    listen 443 ssl;
    http2 on;
    server_name api.empresa.com;
    ssl_certificate     /etc/nginx/tls/fullchain.pem;
    ssl_certificate_key /etc/nginx/tls/privkey.pem;

    # Identificador de requisição para rastrear entre os nós
    add_header X-Request-ID $request_id always;

    location / {
        limit_req zone=por_ip burst=40 nodelay;
        proxy_pass http://api_cluster;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Request-ID $request_id;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;

        proxy_next_upstream error timeout http_502 http_503 http_504;
        proxy_next_upstream_tries 2;            # evita "tempestade" de retries
        proxy_connect_timeout 2s;
        proxy_read_timeout 30s;
    }
}

log_format upstream_json escape=json
  '{"ts":"$time_iso8601","req_id":"$request_id","status":$status,'
  '"upstream":"$upstream_addr","upstream_time":"$upstream_response_time",'
  '"request_time":$request_time,"uri":"$uri"}';
access_log /var/log/nginx/api.json upstream_json;
```

> ⚠️ `proxy_next_upstream` reenvia a requisição para outro nó — seguro para `GET`, mas para `POST` não idempotente o NGINX **por padrão não reenvia** se a requisição já foi enviada ao upstream (`non_idempotent` desligado). Mantenha assim.

### Passo 3 — Alta disponibilidade com Keepalived

`/etc/keepalived/keepalived.conf` em **lb-01**:

```conf
global_defs { enable_script_security }

vrrp_script chk_nginx {
    script "/usr/bin/curl -fs -o /dev/null http://127.0.0.1/nginx-health"
    interval 2
    fall 2
    rise 2
}

vrrp_instance VI_API {
    state MASTER
    interface eth0
    virtual_router_id 60
    priority 150
    advert_int 1
    unicast_src_ip 10.0.0.5
    unicast_peer { 10.0.0.6 }          # unicast evita problemas com multicast
    authentication { auth_type PASS auth_pass s3nh4VRRP }
    virtual_ipaddress { 10.0.0.10/24 }
    track_script { chk_nginx }
}
```

Em **lb-02**: `state BACKUP`, `priority 100`, `unicast_src_ip 10.0.0.6`, `unicast_peer { 10.0.0.5 }`.

Endpoint local de saúde do NGINX:

```nginx
server {
    listen 127.0.0.1:80;
    location = /nginx-health { return 200 "ok"; access_log off; }
}
```

> ☁️ **Na nuvem pública**, VIP com VRRP normalmente **não funciona** (sem multicast/ARP gratuito). Alternativas: um **NLB** na frente dos NGINX, IP elástico movido por script (`aws ec2 associate-address`) ou **DNS com health check** (Route 53 failover).

### Passo 4 — Sincronizar configuração e certificados

- Configuração do NGINX versionada no Git e aplicada nos **dois** LBs pelo Ansible (`nginx -t` antes de `reload`).
- Certificados: emitidos em um ponto central (certbot com desafio DNS, ou PKI interna) e distribuídos aos dois LBs.

```yaml
# ansible: roles/nginx_lb/tasks/main.yml (trecho)
- name: Upstream gerado a partir do inventário
  template: { src: api.conf.j2, dest: /etc/nginx/conf.d/api.conf }
  notify: validar e recarregar
- name: Certificado
  copy: { src: "tls/{{ dominio }}/", dest: /etc/nginx/tls/, mode: "0600" }
  notify: validar e recarregar
# handlers
- name: validar e recarregar
  shell: nginx -t && systemctl reload nginx
```

`api.conf.j2` (upstream sempre igual ao inventário):

```jinja
upstream api_cluster {
    least_conn;
    zone api_cluster 64k;
{% for h in groups['api'] %}
    server {{ hostvars[h].ansible_host }}:8080 max_fails=3 fail_timeout=10s;
{% endfor %}
    keepalive 64;
}
```

### Passo 5 — Deploy rolling entre servidores

```mermaid
sequenceDiagram
    participant CI as Pipeline
    participant LB as NGINX (lb-01 e lb-02)
    participant B as Servidor B
    CI->>LB: marca api-2 como "down" no upstream + reload (ambos LBs)
    Note over LB: conexões existentes terminam,<br/>novas vão para A e C
    CI->>B: atualiza app + restart
    CI->>B: /health até 200
    CI->>LB: remove "down" + reload
    Note over CI: repete para A e C
```

Com Ansible: `serial: 1`, `pre_tasks` que reescrevem o template com o host em `down` nos LBs (`delegate_to`), e `post_tasks` que o devolvem.

### Passo 6 — Workers e fila

Workers **não passam pelo NGINX**: consomem a fila diretamente (RabbitMQ/Redis). Veja os detalhes em [distribuído em VMs](../vm/README.md#passo-3--rabbitmq-em-cluster).

---

## 3. Observabilidade

- `stub_status` + **nginx-prometheus-exporter**: conexões ativas, requisições/s.
- Logs JSON com `upstream_addr` e `upstream_response_time` → descubra **qual nó** está lento.
- Alertas: troca de MASTER no Keepalived (log/`notify` script), 5xx por upstream, nó marcado como falho com frequência.

## 4. Checklist de produção

- [ ] 2 LBs com VIP (on-prem) ou NLB/Route 53 failover (nuvem)
- [ ] Configuração idêntica nos LBs, gerada a partir do inventário
- [ ] `least_conn`, `max_fails`, `proxy_next_upstream_tries` limitados
- [ ] Nós de API stateless; sessão no Redis
- [ ] `X-Request-ID` propagado até os logs da aplicação e dos workers
- [ ] Teste de failover do VIP (desligar lb-01) e de nó de API em homologação
- [ ] Limites (`limit_req`, `client_max_body_size`) e timeouts definidos

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Os dois LBs com o VIP | Multicast bloqueado | `unicast_peer` |
| Usuário perde sessão | Sessão em memória em um nó | Redis/JWT |
| Um nó lento afeta todos | Sem `least_conn` / timeouts longos | `least_conn`, `proxy_read_timeout` menor |
| Pico de 502 no deploy | Nó reiniciado sem drenagem | Marcar `down` antes de reiniciar |
| Requisição duplicada | `proxy_next_upstream` com `non_idempotent` | Não habilitar para POST |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
