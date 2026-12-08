# 🗄️ Microsserviços em Máquinas Virtuais

> Microsserviços rodando em **VMs que você administra** (on-prem ou IaaS). Como não há plataforma pronta, você monta as peças: **API Gateway** em VMs (Kong ou NGINX), **grupos de VMs por serviço**, **Consul** para *service discovery*, *health checks* e configuração, **Kafka** para eventos, **um PostgreSQL por serviço** e **OpenTelemetry + Jaeger/Tempo** para tracing. Deploy por serviço com **Ansible** (ou **Nomad** como orquestrador leve).

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços em VMs](arquitetura.svg)

---

## 1. Como funciona

### Plano de controle "caseiro"

```mermaid
flowchart TB
    subgraph CP["Serviços de plataforma (você opera)"]
        CON[Consul servers ×3<br/>catálogo + health + KV]
        KAF[Kafka ×3 brokers<br/>KRaft]
        GW[Kong/NGINX ×2<br/>API Gateway]
        OBS[OTel Collector · Jaeger/Tempo<br/>Prometheus · Grafana · Loki]
        CI[CI/CD + Ansible/Nomad]
    end
    subgraph SV["Serviços de negócio"]
        U[users ×2 VMs] 
        O[orders ×2 VMs]
        P[payments ×2 VMs]
    end
    U & O & P -->|registro + health| CON
    GW -->|descobre upstreams| CON
    O -->|eventos| KAF
    KAF --> P
    U & O & P -->|traces/métricas/logs| OBS
```

### Service discovery com Consul

1. Cada VM roda um **Consul agent** que **registra** o serviço local (`orders` em `10.30.1.21:8080`) e executa o **health check**.
2. Outros serviços resolvem `payments.service.consul` via **DNS do Consul** (porta 8600, integrado ao `systemd-resolved`/dnsmasq) e recebem **só instâncias saudáveis**.
3. O gateway (Kong/NGINX) gera seus upstreams a partir do catálogo (`consul-template` ou integração nativa).

```mermaid
sequenceDiagram
    participant O as orders (VM)
    participant DNS as DNS local → Consul
    participant C as Consul catálogo
    participant P1 as payments-01
    participant P2 as payments-02 (falhando)
    P2--xC: health check falha → crítico
    O->>DNS: payments.service.consul?
    DNS->>C: consulta saudáveis
    C-->>O: 10.30.2.11 (só payments-01)
    O->>P1: POST /cobrancas
```

---

## 2. Como fazer — passo a passo

### Passo 1 — Serviços de plataforma

| Componente | VMs | Observação |
|---|---|---|
| Consul server | 3 | Quórum Raft; ACLs e TLS habilitados |
| Kafka (modo KRaft) | 3 | `replication.factor=3`, `min.insync.replicas=2` |
| Gateway (Kong ou NGINX) | 2 | Atrás de VIP/LB |
| Observabilidade | 2–3 | Prometheus, Grafana, Loki, Tempo/Jaeger |
| PostgreSQL | 2–3 **por serviço** (ou um cluster com bancos/usuários separados) | Patroni para HA |

### Passo 2 — Registro do serviço no Consul

`/etc/consul.d/orders.hcl` (em cada VM do orders):

```hcl
service {
  name = "orders"
  id   = "orders-01"
  port = 8080
  tags = ["v1.14.0"]
  check {
    http     = "http://localhost:8080/health"
    interval = "5s"
    timeout  = "2s"
    deregister_critical_service_after = "5m"
  }
}
```

```bash
consul reload
dig @127.0.0.1 -p 8600 orders.service.consul +short
```

### Passo 3 — Gateway gerado pelo catálogo

Com **NGINX + consul-template** (`/etc/consul-template/upstreams.ctmpl`):

```jinja
{{ range services }}{{ if in .Tags "public" }}
upstream {{ .Name }} {
  least_conn;
  {{ range service .Name }}server {{ .Address }}:{{ .Port }} max_fails=3 fail_timeout=10s;
  {{ else }}server 127.0.0.1:65535 down;{{ end }}
}
{{ end }}{{ end }}
```

```bash
consul-template -template "/etc/consul-template/upstreams.ctmpl:/etc/nginx/conf.d/upstreams.conf:nginx -t && nginx -s reload"
```

Com **Kong** (DB-less, declarativo):

```yaml
_format_version: "3.0"
services:
  - name: orders
    host: orders.service.consul     # Kong resolve via DNS do Consul
    port: 8080
    routes: [{ name: orders, paths: ["/orders"] }]
    plugins:
      - name: rate-limiting
        config: { minute: 600, policy: local }
      - name: jwt
```

### Passo 4 — Eventos com Kafka

```bash
kafka-topics.sh --bootstrap-server kafka-01:9092 --create --topic orders.events \
  --partitions 12 --replication-factor 3 --config min.insync.replicas=2
```

- **Chave da mensagem = ID do agregado** (ex.: `order_id`) → ordem garantida por pedido.
- **Um *consumer group* por serviço consumidor** (`payments`, `notifications`) → cada serviço recebe todos os eventos.
- Produtor com `acks=all` e `enable.idempotence=true`.
- Outbox no banco do serviço + **Debezium** (CDC) publicando no Kafka.

### Passo 5 — Deploy independente por serviço

**Opção A — Ansible por serviço (rolling):**

```yaml
# services/orders/deploy.yml
- hosts: orders
  serial: 1
  tasks:
    - name: Colocar em manutenção no Consul (sai do DNS e do gateway)
      command: consul maint -enable -service=orders -reason="deploy {{ version }}"
    - pause: { seconds: 10 }                 # TTL do DNS + conexões em andamento
    - name: Publicar release
      unarchive: { src: "https://artefatos/orders/{{ version }}.tgz", dest: "/opt/orders/releases/{{ version }}", remote_src: true }
    - file: { src: "/opt/orders/releases/{{ version }}", dest: /opt/orders/current, state: link }
    - systemd: { name: orders, state: restarted }
    - uri: { url: http://localhost:8080/health }
      register: h
      until: h.status == 200
      retries: 30
      delay: 2
    - name: Sair da manutenção
      command: consul maint -disable -service=orders
```

**Opção B — HashiCorp Nomad** (orquestrador leve sobre as mesmas VMs, integrado ao Consul):

```hcl
job "orders" {
  datacenters = ["dc1"]
  group "api" {
    count = 2
    update {
      max_parallel     = 1
      canary           = 1
      auto_revert      = true
      auto_promote     = false
    }
    network { port "http" { to = 8080 } }
    service {
      name = "orders"
      port = "http"
      check {
        type     = "http"
        path     = "/health"
        interval = "5s"
        timeout  = "2s"
      }
    }
    task "orders" {
      driver = "docker"            # ou "exec"/"java" sem containers
      config { image = "registry.interno/orders:1.14.0" }
      resources {
        cpu    = 500
        memory = 512
      }
    }
  }
}
```

### Passo 6 — Observabilidade distribuída

```mermaid
flowchart LR
    S1[users] & S2[orders] & S3[payments] -->|OTLP| COL[OTel Collector<br/>em cada VM]
    COL -->|traces| T[Tempo/Jaeger]
    COL -->|métricas| P[Prometheus]
    COL -->|logs| L[Loki]
    T & P & L --> G[Grafana<br/>trace ↔ logs ↔ métricas]
```

---

## 3. Checklist de produção

- [ ] Consul com ACL + TLS (mTLS opcional via Consul Connect)
- [ ] Kafka com RF=3, `min.insync.replicas=2`, produtores idempotentes
- [ ] Banco por serviço, credenciais separadas (Vault)
- [ ] Gateway com autenticação, *rate limit* e upstreams dinâmicos
- [ ] Deploy por serviço com drenagem (`consul maint`) e rollback
- [ ] Tracing de ponta a ponta (HTTP + Kafka headers)
- [ ] Runbooks: perda de broker, perda de nó Consul, failover de banco

## 4. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Serviço chama instância morta | Cache de DNS longo no cliente | TTL baixo; checks agressivos; client-side retry |
| Gateway desatualizado | consul-template parado | Monitorar o processo; health do gateway |
| Lag de consumo no Kafka | Partições < consumidores ou consumidor lento | Mais partições/instâncias; otimizar |
| Eventos fora de ordem | Chave errada na mensagem | Chave = ID do agregado |
| "Inferno de dependências" no deploy | Contratos quebrados | Versionamento e testes de contrato |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
