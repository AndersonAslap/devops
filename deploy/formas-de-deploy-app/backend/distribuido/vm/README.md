# 🗄️ Sistema Distribuído em Máquinas Virtuais

> Cada componente roda em seu **pool de VMs**: balanceador (HAProxy em par com VIP), **API**, **broker de mensagens (RabbitMQ em cluster)**, **workers**, **Redis** com Sentinel e **PostgreSQL** em alta disponibilidade (Patroni). Tudo provisionado com **Terraform** e configurado/implantado com **Ansible** — em data center próprio ou em qualquer IaaS.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída em VMs](arquitetura.svg)

---

## 1. Como funciona

### Mapa de VMs (exemplo mínimo de produção)

| Pool | Nº de VMs | Software | Por que esse número |
|---|---|---|---|
| `lb` | 2 | HAProxy + Keepalived | Ativo/passivo com VIP |
| `api` | 3 | App (modo `serve`) | Tolerar 1 falha com folga |
| `mq` | 3 | RabbitMQ (quorum queues) | Quórum Raft precisa de maioria (2 de 3) |
| `worker` | N | App (modo `worker`) | Pela vazão desejada |
| `redis` | 3 | Redis + Sentinel | Sentinel precisa de quórum para failover |
| `db` | 3 | PostgreSQL + Patroni + etcd | Failover automático com quórum |
| `obs` | 1–2 | Prometheus, Grafana, Loki, Alertmanager | Observabilidade |
| `storage` | 4 | MinIO (erasure coding) | Object storage compatível com S3 |

> 🧮 Total: **~20 VMs** para um sistema "pequeno" altamente disponível. Esse é o custo real de não usar serviços gerenciados.

### Por que RabbitMQ (e não só Redis) como broker

| Requisito | RabbitMQ | Redis (listas/streams) |
|---|---|---|
| Confirmação (ack) e reentrega | ✅ nativo | Streams: ✅ (consumer groups); listas: manual |
| DLQ | ✅ *dead-letter exchange* | Manual |
| Durabilidade replicada | ✅ quorum queues | Depende de AOF/replicação |
| Roteamento (topic, fanout) | ✅ exchanges | Limitado |
| Simplicidade | Média | Alta |

### Fluxo com RabbitMQ

```mermaid
flowchart LR
    API[API] -->|publish<br/>routing key: relatorio.gerar| EX{{exchange: jobs<br/>type: topic}}
    EX -->|relatorio.*| Q1[[fila: relatorios<br/>quorum]]
    EX -->|email.*| Q2[[fila: emails<br/>quorum]]
    Q1 --> W1[Workers relatórios]
    Q2 --> W2[Workers e-mail]
    Q1 -.após 5 falhas.-> DLX{{dead-letter exchange}} --> DLQ[[fila: dlq]]
```

---

## 2. Como fazer — passo a passo

### Passo 1 — Provisionar os pools (Terraform)

```hcl
locals {
  pools = {
    lb     = { count = 2, cpu = 2, mem = 2048 }
    api    = { count = 3, cpu = 2, mem = 4096 }
    mq     = { count = 3, cpu = 2, mem = 4096 }
    worker = { count = 4, cpu = 4, mem = 8192 }
    redis  = { count = 3, cpu = 2, mem = 4096 }
    db     = { count = 3, cpu = 4, mem = 16384 }
  }
}

module "pool" {
  for_each = local.pools
  source   = "./modules/vm"          # módulo do seu hypervisor/nuvem
  name     = each.key
  count_   = each.value.count
  cpu      = each.value.cpu
  memory   = each.value.mem
  anti_affinity_group = each.key     # réplicas em hosts diferentes
}
```

### Passo 2 — Inventário Ansible por papel

```ini
[lb]
lb-0[1:2]
[api]
api-0[1:3]
[mq]
mq-0[1:3]
[worker]
worker-0[1:4]
[redis]
redis-0[1:3]
[db]
db-0[1:3]

[app:children]
api
worker
```

Use **roles** reutilizáveis da comunidade quando possível (`geerlingguy.*`, `vitabaks/postgresql_cluster` para Patroni, roles oficiais do RabbitMQ).

### Passo 3 — RabbitMQ em cluster

```yaml
# roles/rabbitmq/tasks/main.yml (trecho)
- name: Mesmo Erlang cookie em todos os nós
  copy: { content: "{{ vault_erlang_cookie }}", dest: /var/lib/rabbitmq/.erlang.cookie, mode: "0400", owner: rabbitmq }

- name: Configuração
  copy:
    dest: /etc/rabbitmq/rabbitmq.conf
    content: |
      cluster_formation.peer_discovery_backend = classic_config
      cluster_formation.classic_config.nodes.1 = rabbit@mq-01
      cluster_formation.classic_config.nodes.2 = rabbit@mq-02
      cluster_formation.classic_config.nodes.3 = rabbit@mq-03
      default_queue_type = quorum
      vm_memory_high_watermark.relative = 0.6
```

Definição de filas (aplicada via `rabbitmqadmin` ou arquivo de *definitions*):

```bash
rabbitmqadmin declare exchange name=jobs type=topic durable=true
rabbitmqadmin declare exchange name=jobs.dlx type=fanout durable=true
rabbitmqadmin declare queue name=relatorios durable=true \
  arguments='{"x-queue-type":"quorum","x-dead-letter-exchange":"jobs.dlx","x-delivery-limit":5}'
rabbitmqadmin declare binding source=jobs destination=relatorios routing_key='relatorio.*'
```

### Passo 4 — Redis com Sentinel e PostgreSQL com Patroni

```conf
# /etc/redis/sentinel.conf (em cada nó)
sentinel monitor app-redis 10.20.2.11 6379 2
sentinel down-after-milliseconds app-redis 5000
sentinel failover-timeout app-redis 60000
```

```yaml
# patroni.yml (trecho)
scope: app-db
etcd3: { hosts: "10.20.3.11:2379,10.20.3.12:2379,10.20.3.13:2379" }
bootstrap:
  dcs:
    ttl: 30
    loop_wait: 10
    maximum_lag_on_failover: 1048576
    synchronous_mode: true          # não perde transação no failover
postgresql:
  listen: 0.0.0.0:5432
  data_dir: /var/lib/postgresql/16/main
```

O HAProxy (ou PgBouncer + HAProxy) expõe uma porta para o **primário** (checa `GET /primary` na API REST do Patroni) e outra para **réplicas** de leitura:

```haproxy
listen postgres_rw
    bind :5000
    option httpchk GET /primary
    http-check expect status 200
    default-server inter 3s fall 3 rise 2 on-marked-down shutdown-sessions
    server db-01 10.20.3.11:5432 check port 8008
    server db-02 10.20.3.12:5432 check port 8008
    server db-03 10.20.3.13:5432 check port 8008
```

### Passo 5 — Workers como serviço

```ini
# /etc/systemd/system/app-worker@.service — várias instâncias por VM
[Unit]
Description=Worker %i
After=network-online.target

[Service]
User=app
EnvironmentFile=/opt/app/.env
ExecStart=/opt/app/current/bin/app worker --queue=relatorios --prefetch=4
Restart=always
KillSignal=SIGTERM
TimeoutStopSec=300

[Install]
WantedBy=multi-user.target
```

```bash
systemctl enable --now app-worker@{1..4}     # 4 processos por VM
```

### Passo 6 — Scheduler sem duplicidade

Opções, da mais simples à mais robusta:

1. **Uma VM dedicada** com `cron`/`systemd timer` publicando mensagens no RabbitMQ (ponto único de falha aceitável para jobs não críticos).
2. **Lock distribuído** no Redis/PostgreSQL (`pg_try_advisory_lock`) — todas as APIs tentam, só uma executa.
3. **Eleição de líder** (Quartz em cluster JDBC, ShedLock, etcd).

### Passo 7 — Deploy (rolling por papel)

```yaml
# deploy.yml
- import_playbook: migrate.yml          # roda 1 vez, em 1 host (run_once)
- hosts: worker
  serial: "25%"                         # 1/4 dos workers por vez
  roles: [app_release]
  vars: { app_mode: worker }
- hosts: api
  serial: 1                             # com drenagem no HAProxy (ver monolito/vm)
  roles: [app_release]
  vars: { app_mode: serve }
```

```mermaid
gantt
    title Ordem de um deploy distribuído em VMs
    dateFormat mm:ss
    axisFormat %M:%S
    section Banco
    Migração expand          :a1, 00:00, 01:00
    section Workers
    worker-01..02           :a2, after a1, 01:30
    worker-03..04           :a3, after a2, 01:30
    section API
    api-01                  :a4, after a3, 00:40
    api-02                  :a5, after a4, 00:40
    api-03                  :a6, after a5, 00:40
```

---

## 3. Observabilidade

- **Exporters:** `node_exporter` (todas), `rabbitmq_prometheus` (plugin), `redis_exporter`, `postgres_exporter`, `haproxy` (endpoint Prometheus nativo).
- **Alertas críticos:** fila com mensagens prontas crescendo; consumidores = 0; nó do RabbitMQ fora do cluster; failover do Redis/Patroni; *replication lag*; disco do broker > 70% (RabbitMQ bloqueia publishers no *disk alarm*).
- **Logs:** promtail/Fluent Bit → Loki/ELK com `correlation_id` nas mensagens.

## 4. Checklist de produção

- [ ] Quórum ímpar (3) para RabbitMQ, Sentinel/etcd e Patroni, em hosts físicos diferentes
- [ ] Quorum queues + DLX + `x-delivery-limit`
- [ ] Publisher confirms na API (não perde mensagem se o broker cair)
- [ ] Workers idempotentes, `prefetch` ajustado, ack manual após concluir
- [ ] Backups: PostgreSQL (pgBackRest), definições do RabbitMQ, MinIO replicado
- [ ] Testes de *chaos*: desligar 1 VM de cada pool em homologação
- [ ] Toda mudança via Ansible/Terraform no Git

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Publishers bloqueados | Alarme de memória/disco do RabbitMQ | Mais consumidores, limites, disco maior |
| *Split brain* no cluster RabbitMQ | Partição de rede | `cluster_partition_handling = pause_minority` |
| Mensagem processada 2× | Worker morreu antes do ack | Idempotência |
| Failover do banco não acontece | etcd sem quórum | 3 nós de etcd em hosts distintos |
| Aplicação conecta no Redis antigo | Cliente sem suporte a Sentinel | Usar cliente com descoberta via Sentinel |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
